#!/usr/bin/env python3
"""只读生成默认配置（generation-config.json），输出专家开工用的偏好摘要。

用法: python3 read_generation_config.py [配置文件路径]
      默认读专家包根目录 ../generation-config.json

硬约束（写在输出里给专家看）：
- 配置只是「推荐默认值」，不是生成授权，不跳过任何确认门禁。
- 后端与清晰度仍按 libtv-route.md §2/§2.5、resolution-selection.md 用 AskUserQuestion 问一次；
  用户点头才生效，配置不得直接下单。
- 模型名是运行时事实：配置里的「模型偏好」只是挑选倾向，真实可用模型每次生成前用
  search_models 查，不凭本文件写死模型名、不保证偏好模型一定存在。
- 只读脚本：不创建、不修改、不删除任何文件。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, os.pardir, "generation-config.json")
PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT

VALID_BACKEND = {"libtv", "miora", "ask", "api"}
VALID_RES = {"480P", "720P", "1080P"}
VALID_PROTOCOL = {"openai-compatible"}

print("== 生成默认配置（只读）==")
print("配置文件: %s" % os.path.abspath(PATH))

if not os.path.isfile(PATH):
    print("[警告] 配置文件不存在，本次按「无偏好」处理：后端与清晰度照常逐项询问，不套用任何默认值。")
    sys.exit(0)

try:
    with open(PATH, encoding="utf-8") as f:
        cfg = json.load(f)
except Exception as e:
    print("[警告] 配置文件无法解析（%s），本次按「无偏好」处理，照常逐项询问。" % type(e).__name__)
    sys.exit(0)

enabled = cfg.get("启用配置", True)
if enabled is not True:
    print("启用配置: 否 → 本次不使用任何配置默认值，全部按正常询问流程走。")
    sys.exit(0)

print("启用配置: 是")

def show(label, key, valid=None, cast=None):
    raw = cfg.get(key, "")
    val = str(raw).strip() if raw is not None else ""
    note = ""
    if valid is not None:
        # 归一化：后端用小写、清晰度用大写，避免 720P / 1080p 大小写误判
        norm = val.lower() if all(x.isalpha() or x in "-_" for x in val) and not any(x.isdigit() for x in val) else val.upper()
        if norm in valid:
            val = norm
        elif val not in ("", None):
            note = "  [警告] 取值「%s」不合法（可用 %s），本次按「每次询问」处理" % (
                val, " / ".join(sorted(valid)))
            val = "ask"
    if cast == "bool":
        if isinstance(raw, bool):
            val = "是" if raw else "否"
        elif str(raw).strip().lower() in ("true", "1", "yes", "是"):
            val = "是"
        elif str(raw).strip().lower() in ("false", "0", "no", "否", ""):
            val = "否"
        else:
            note = "  [警告] 布尔值不合法，本次按「否」处理"
            val = "否"
    print("%s: %s%s" % (label, val or "（空，按每次询问）", note))
    return val

vb = show("生视频后端", "生视频后端", VALID_BACKEND)
vg = show("生图后端", "生图后端", VALID_BACKEND)
res = show("清晰度默认档", "清晰度默认档", VALID_RES)
cmp_ = show("样片对比", "样片对比", cast="bool")
for label, key in [("生视频模型偏好", "生视频模型偏好"), ("生图模型偏好", "生图模型偏好")]:
    show(label, key)

uses_api = vb == "api" or vg == "api"
if uses_api:
    print("-- 自定义 API（仅当选 api 后端时生效）--")
    show("自定义API基础地址", "自定义API基础地址")
    show("自定义API生图端点", "自定义API生图端点")
    show("自定义API生视频端点", "自定义API生视频端点")
    show("自定义API生图模型", "自定义API生图模型")
    show("自定义API生视频模型", "自定义API生视频模型")
    show("自定义API协议", "自定义API协议", VALID_PROTOCOL)
    import os as _os
    print("密钥环境变量 CUSTOM_API_KEY: %s" % ("已设置（不显示值）" if _os.environ.get("CUSTOM_API_KEY") else "[未设置] 提交生成前必须设置，否则禁止调用"))

print("-- 给专家的执行约束 --")
print("1. 以上只是推荐默认值：用 AskUserQuestion 问一次（生视频后端 §2、生图后端 §2.5、清晰度档位），用户点头才生效；配置不得直接下单。")
print("2. 后端 libtv/miora/api/ask：ask 表示每次必问；其余也要复述确认，不跳过询问。")
print("3. 样片对比=%s：为「是」时在询问里把「两边各出 1 镜对比」作为推荐选项，仍由用户拍板。" % cmp_)
print("4. 模型偏好仅是挑选倾向：真实可用模型每次生成前用 search_models / get_model 查，不写死模型名、不保证偏好模型存在；不满足就按 libtv-route.md §4 换候选。")
print("5. 选后端 ≠ 生成授权；首帧锚点确认、生成参数确认、全镜门禁、四类动作门禁一律不豁免。")
print("6. 本脚本只读；改偏好请直接编辑配置文件，改动只影响之后的生成，不追溯已确认版本。")
if uses_api:
    print("7. 自定义 API 后端：密钥由官方 Token 授权声明（.mcp.json 的 tokenSchema）收集并回填，禁止写进配置文件或对话；提交前跑 scripts/custom_api_generate.py --check 自检；端点 / 模型是运行时事实，按 custom-api-route.md 核对，不写死。")
    print("8. 选 api 后端同样不豁免任何确认门禁（首帧锚点 / 生成参数 / 全镜 / 四类动作），且要如实告知用户数据会发往第三方地址、按其规则计费。")
