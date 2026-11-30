#!/usr/bin/env python3
"""通用第三方生成 API 客户端（OpenAI 兼容协议，标准库实现）。

只在用户选 api 后端、且拿到生成授权（首帧确认 + 生成参数确认）后才调用。
本脚本只负责「提交 → 轮询 → 下载 → 落盘」，不判断能不能生成、不替用户授权。

密钥：只从环境变量 CUSTOM_API_KEY 读取，绝不写进配置文件、命令行或对话。
配置：专家包根目录 generation-config.json（可由 --config 指定其它文件）。

用法:
  # 只读自检（不发请求、不计费；提交前必跑）
  python3 custom_api_generate.py --check [ --config PATH ]

  # 生图
  python3 custom_api_generate.py image --prompt "白猫坐在窗台" --out out.png \
      [--ref ref.png] [--size 1024x1024] [--model M] [--endpoint /images/generations]

  # 生视频
  python3 custom_api_generate.py video --prompt "白猫转身" --out out.mp4 \
      [--first-frame a.png] [--last-frame b.png] [--duration 5] [--ratio 16:9] \
      [--model M] [--endpoint /videos/generations]

协议约定（openai-compatible）：
  POST  {基础地址}{端点}   Authorization: Bearer $CUSTOM_API_KEY
        body: {"model":..., "prompt":..., 以及可选 size/duration/ratio/image}
  响应  {"id": "task-id"} 或 {"data":[{"url": ...}]} 或 {"output": {"url": ...}}
  轮询  GET {基础地址}/tasks/{id}（可用 --poll-path 覆盖），返回 {"status": "succeeded"|"failed", ...}
  取件  结果里的 url / b64_json / output.url 下载到 --out

各家 API 的端点与字段可能不同：endpoint / model / poll-path 均可命令行覆盖，
不写死在脚本里；适配细节见 miora-creative-core/references/custom-api-route.md。
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, os.pardir, "generation-config.json")
KEY_ENV = "CUSTOM_API_KEY"
TIMEOUT_SEC = 600
POLL_INTERVAL = 3


def die(msg, code=1):
    print("[错误] %s" % msg, file=sys.stderr)
    sys.exit(code)


def load_config(path):
    if not os.path.isfile(path):
        die("配置文件不存在: %s" % path)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        die("配置文件无法解析（%s）: %s" % (type(e).__name__, path))


def pick(cfg, kind, arg, key_name):
    """命令行覆盖 > 配置文件；返回 (值, 来源)。"""
    if arg:
        return arg, "命令行"
    val = str(cfg.get(key_name, "") or "").strip()
    return val, "配置"


def do_check(cfg, args):
    print("== 自定义 API 只读自检（不发请求、不计费）==")
    key = os.environ.get(KEY_ENV, "")
    print("密钥 %s: %s" % (KEY_ENV, "已设置（不显示值）" if key else "[缺失] 请通过官方 Token 授权弹窗完成授权，禁止写进配置文件"))
    for label, key_name in [("基础地址", "自定义API基础地址"),
                            ("生图端点", "自定义API生图端点"),
                            ("生视频端点", "自定义API生视频端点"),
                            ("生图模型", "自定义API生图模型"),
                            ("生视频模型", "自定义API生视频模型")]:
        print("%s: %s" % (label, str(cfg.get(key_name, "") or "（空）").strip()))
    proto = str(cfg.get("自定义API协议", "") or "").strip()
    print("协议: %s" % (proto or "（空）"))
    problems = []
    if not key:
        problems.append("密钥未设置")
    if not str(cfg.get("自定义API基础地址", "") or "").strip():
        problems.append("基础地址为空")
    if proto and proto.lower() != "openai-compatible":
        problems.append("协议「%s」本脚本不支持，需按 custom-api-route.md 适配" % proto)
    base = str(cfg.get("自定义API基础地址", "") or "").strip()
    if base and not base.startswith(("http://", "https://")):
        problems.append("基础地址必须以 http:// 或 https:// 开头")
    need = "自定义API生图端点" if args.check_kind == "image" else "自定义API生视频端点"
    if not str(cfg.get(need, "") or "").strip():
        problems.append("%s为空" % need)
    if problems:
        print("[未就绪] " + "；".join(problems))
        sys.exit(2)
    print("[就绪] 可提交；仍须先过首帧锚点确认 + 生成参数确认，未经确认禁止调用。")


def urlopen_json(req, timeout=60):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        die("HTTP %s: %s" % (e.code, body))
    except urllib.error.URLError as e:
        die("网络错误: %s" % e.reason)
    try:
        return json.loads(raw)
    except Exception:
        die("响应不是合法 JSON: %s" % raw[:300])


def post_json(url, payload, key):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={"Authorization": "Bearer %s" % key, "Content-Type": "application/json"},
        method="POST")
    return urlopen_json(req)


def get_json(url, key):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer %s" % key})
    return urlopen_json(req)


def find_task_id(obj):
    for k in ("id", "task_id", "taskId", "request_id"):
        if isinstance(obj, dict) and obj.get(k):
            return str(obj[k])
    return None


def find_media(obj):
    """从各种常见响应形态里找可下载的 url 或 b64。"""
    if not isinstance(obj, dict):
        return None, None
    for k in ("url", "video_url", "image_url", "output_url"):
        if obj.get(k):
            return str(obj[k]), None
    if obj.get("b64_json"):
        return None, str(obj["b64_json"])
    data = obj.get("data")
    if isinstance(data, list) and data:
        return find_media(data[0])
    for k in ("output", "result"):
        if isinstance(obj.get(k), dict):
            found = find_media(obj[k])
            if found[0] or found[1]:
                return found
    return None, None


def find_status(obj):
    if not isinstance(obj, dict):
        return ""
    for k in ("status", "state"):
        if obj.get(k):
            return str(obj[k]).lower()
    return ""


def download(spec, out, key):
    parent = os.path.dirname(os.path.abspath(out))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    if spec[1]:
        with open(out, "wb") as f:
            f.write(base64.b64decode(spec[1]))
    elif spec[0]:
        req = urllib.request.Request(spec[0], headers={"Authorization": "Bearer %s" % key})
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, open(out, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
        except urllib.error.URLError as e:
            die("下载产物失败: %s" % e.reason)
    else:
        die("响应里没有可下载的图片/视频地址，请检查端点返回格式")
    if not os.path.isfile(out) or os.path.getsize(out) == 0:
        die("产物文件为空或不存在: %s" % out)
    print("已落盘: %s (%d 字节)" % (out, os.path.getsize(out)))


def image_arg(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    ext = os.path.splitext(path)[1].lstrip(".").lower() or "png"
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else ("image/webp" if ext == "webm" else "image/png")
    return "data:%s;base64,%s" % (mime, b64)


def main():
    p = argparse.ArgumentParser(description="通用第三方生成 API 客户端（OpenAI 兼容）")
    p.add_argument("--config", default=DEFAULT_CONFIG, help="配置文件路径")
    p.add_argument("--check", action="store_true", help="只读自检，不发请求")
    p.add_argument("--check-kind", choices=["image", "video"], default="video", help="自检检查哪个端点")
    p.add_argument("kind", nargs="?", choices=["image", "video"], help="生成类型")
    p.add_argument("--prompt", help="生成提示词（最终版，用户已确认）")
    p.add_argument("--out", help="产物输出路径（不会覆盖已存在文件，除非 --force）")
    p.add_argument("--force", action="store_true", help="允许覆盖已存在的输出文件")
    p.add_argument("--ref", help="参考图（image 用，作为 image 字段传入）")
    p.add_argument("--first-frame", help="首帧图（video 用）")
    p.add_argument("--last-frame", help="尾帧图（video 用）")
    p.add_argument("--size", help="生图尺寸，如 1024x1024")
    p.add_argument("--duration", type=int, help="视频时长秒")
    p.add_argument("--ratio", help="画幅，如 16:9 / 9:16")
    p.add_argument("--model", help="覆盖配置里的模型名")
    p.add_argument("--endpoint", help="覆盖配置里的端点路径")
    p.add_argument("--poll-path", help="轮询路径模板，默认 /tasks/{id}")
    p.add_argument("--base", help="覆盖配置里的基础地址")
    args = p.parse_args()

    cfg = load_config(args.config)
    if args.check:
        do_check(cfg, args)
        return

    if not args.kind or not args.prompt or not args.out:
        die("提交生成必须给 kind / --prompt / --out；不确定就先跑 --check")

    key = os.environ.get(KEY_ENV, "")
    if not key:
        die("未设置 %s，禁止提交（密钥不得写进配置文件或命令行）" % KEY_ENV)

    if os.path.exists(args.out) and not args.force:
        die("输出已存在， refusing to overwrite: %s（如确需覆盖加 --force）" % args.out)

    base = (args.base or str(cfg.get("自定义API基础地址", "") or "").strip()).rstrip("/")
    endpoint_key = "自定义API生图端点" if args.kind == "image" else "自定义API生视频端点"
    model_key = "自定义API生图模型" if args.kind == "image" else "自定义API生视频模型"
    endpoint, endpoint_src = pick(cfg, args.kind, args.endpoint, endpoint_key)
    model, model_src = pick(cfg, args.kind, args.model, model_key)
    if not base:
        die("基础地址为空：请在 generation-config.json 填「自定义API基础地址」或用 --base")
    if not endpoint:
        die("%s为空：请填配置或用 --endpoint" % endpoint_key)
    if not model:
        die("%s为空：请填配置或用 --model" % model_key)

    payload = {"model": model, "prompt": args.prompt}
    if args.kind == "image":
        if args.size:
            payload["size"] = args.size
        if args.ref:
            if not os.path.isfile(args.ref):
                die("参考图不存在: %s" % args.ref)
            payload["image"] = image_arg(args.ref)
    else:
        if args.duration:
            payload["duration"] = args.duration
        if args.ratio:
            payload["ratio"] = args.ratio
        for label, path, field in [("首帧", args.first_frame, "first_frame"),
                                   ("尾帧", args.last_frame, "last_frame")]:
            if path:
                if not os.path.isfile(path):
                    die("%s图不存在: %s" % (label, path))
                payload[field] = image_arg(path)

    url = base + (endpoint if endpoint.startswith("/") else "/" + endpoint)
    print("提交: %s | 模型 %s（%s）| 端点来源 %s" % (url, model, model_src, endpoint_src))
    resp = post_json(url, payload, key)
    print("提交响应: %s" % json.dumps(resp, ensure_ascii=False)[:400])

    task_id = find_task_id(resp)
    media = find_media(resp)
    if media[0] or media[1]:
        download(media, args.out, key)
        return

    if not task_id:
        die("响应里既没有产物地址也没有任务 id，无法继续；检查端点返回格式")

    poll_tpl = args.poll_path or "/tasks/{id}"
    poll_url = base + poll_tpl.replace("{id}", urllib.parse.quote(task_id))
    print("任务 id=%s，轮询: %s" % (task_id, poll_url))
    deadline = time.time() + TIMEOUT_SEC
    while time.time() < deadline:
        time.sleep(POLL_INTERVAL)
        state = get_json(poll_url, key)
        status = find_status(state)
        print("状态: %s" % (status or "(无 status 字段)"))
        if status in ("succeeded", "success", "completed", "done", "finished"):
            media = find_media(state)
            if not (media[0] or media[1]):
                die("任务成功但响应里没有产物地址: %s" % json.dumps(state, ensure_ascii=False)[:400])
            download(media, args.out, key)
            print("完成。")
            return
        if status in ("failed", "error", "cancelled", "canceled"):
            die("任务失败（%s）: %s" % (status, json.dumps(state, ensure_ascii=False)[:400]))
    die("轮询超时（%d 秒）；未拿回结果不等于失败，先去后端查该任务状态，不要重复提交" % TIMEOUT_SEC)


if __name__ == "__main__":
    main()
