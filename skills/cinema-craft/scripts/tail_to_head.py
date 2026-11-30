#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tail_to_head.py — 把「A 镜尾帧」变成「B 镜首帧主参考」的交接执行器。

它做四件事：
  1. 判断这一对镜头是否「需要承接」（读 03_work/continuity-cards.md 的衔接卡；
     没有衔接卡 / 明确跨场景跨时间层 → 阻断，不许硬接）；
  2. 从 A 镜成片抽稳定尾帧（调用 frame_handoff_check.py pick，避开片尾漂移区），
     **先定切点再抽尾帧**：后期裁到几秒就传 --out-point 几秒，叠转场再传 --overlap；
     按包规范命名为 s01_sh07_end_v1.png；
  3. 输出一张「首帧请求包」：写明哪张图做主参考、附加参考图怎么标角色、
     三段式首帧提示词（自动带入衔接卡的 A 结束画面）、按后端怎么真实传图；
  4. 追加一行交接记录到 03_work/frame-handoff.md，留抽帧位置与报告路径。

重要边界：本脚本只负责「抽出并交付那张参考图 + 生成请求包」，不会替你调用生图工具。
真正把图传进 AI 的动作由专家按请求包执行（miora_edit_image / create_node 等）。
数值 PASS 之后仍必须肉眼看两帧：脚本看不见身份、道具数量、AI 标识。

用法：
  python3 tail_to_head.py \
    --clip 02_assets/generated/ep01/s01_sh07_clip_v1.mp4 \
    --b-shot s01_sh08 \
    --out-point 3.5 --overlap 0.5 \
    --continuity 03_work/continuity-cards.md \
    --backend miora
  # 若 --clip 已是最终成片、不再裁切：把 --out-point/--overlap 换成 --final-cut
  # 两者都不给 → 退出码 5 阻断

**硬门禁**：镜 1 的成片出点必须锁定——传 --out-point（裁到几秒），或传 --final-cut
声明素材即成片不再裁切。两者都不给直接退出码 5 阻断，不再"只警告继续做"。

退出码：0 = 交接图与请求包已就绪；3 = 不满足承接条件；5 = 出点未锁定；
其他非 0 = 抽帧失败。
"""

import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "frame_handoff_check.py")

SHOT_RE = re.compile(r"(s\d+_sh\d+)")
VER_RE = re.compile(r"_v(\d+)")


def die(msg, code=1):
    sys.stderr.write("[T2H] 阻断：%s\n" % msg)
    return code


def guess_shot(path):
    m = SHOT_RE.search(os.path.basename(path))
    return m.group(1) if m else None


def guess_version(path, fallback=1):
    m = VER_RE.search(os.path.basename(path))
    return int(m.group(1)) if m else fallback


def shot_num(shot):
    m = re.search(r"sh(\d+)", shot or "")
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------- 承接判断

def read_continuity_card(path, b_shot):
    """返回 (card_text, reason)。找不到返回 (None, 原因)。"""
    if not path:
        return None, "未指定衔接卡文件（--continuity）"
    if not os.path.isfile(path):
        return None, "衔接卡文件不存在：%s" % path
    text = open(path, encoding="utf-8").read()
    bnum = shot_num(b_shot)
    if not bnum:
        return None, "无法从 --b-shot 解析镜号：%s" % b_shot
    # 衔接卡格式：### 衔接 C07：镜 07（A）→ 镜 08（B） ... 直到下一张卡
    cards = re.split(r"(?=^###\s+衔接\s+C\d+)", text, flags=re.M)
    for card in cards:
        if not re.match(r"^###\s+衔接\s+C\d+", card):
            continue
        # 目标 B 镜：匹配「镜 08（B）」或 b_shot 本身
        if (re.search(r"镜\s*0*%d\s*[（(]\s*B\s*[)）]" % bnum, card)
                or b_shot in card or re.search(r"\bsh0*%d\b" % bnum, card)):
            return card, None
    return None, "衔接卡中没有以 %s 为 B 镜的条目" % b_shot


def judge_handoff(card):
    """返回 (need: bool, reason: str)。"""
    if card is None:
        return False, "没有衔接卡：按包规则，没有衔接卡的镜头对不许拿去确认或生成"
    # 明确不承接的标记
    bad = re.search(r"(不承接|跨场景|跨时间层|回忆|闪回|非连续|有意反差蒙太奇)", card)
    if bad:
        return False, ("衔接卡标记为不连续（命中：%s），应走转场而不是把 A 尾帧接到 B 首帧"
                       % bad.group(1))
    return True, "衔接卡存在且未标记跨场景/跨时间层，判定为需要承接"


def field(card, name):
    m = re.search(r"^-\s*%s[：:]\s*(.+?)(?=^-|\Z)" % re.escape(name),
                  card or "", flags=re.M | re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", m.group(1)).strip()


# ---------------------------------------------------------------- 请求包

BACKEND_NOTE = {
    "miora": (
        "调用 `miora_edit_image`：上面那张 A 尾帧作为【主图】输入；"
        "定妆图 / 场景图作为附加参考图，提示词里标清每张图的角色。"
        "提示词只写「承接状态 + 这一镜改什么」，不要把整个画面重新描述一遍。"
    ),
    "libtv": (
        "`create_node` 时把上面那张 A 尾帧作为素材挂上，`generation_submit` 前先确认。"
        "若后端支持首末帧双锚点，start = A 尾帧，end = 本镜预期结束状态图。"
        "LibTV 无 camera-control 参数，运镜写进提示词，不要靠参数。"
    ),
    "generic": (
        "把上面那张 A 尾帧作为首帧主参考真实上传（不是只用文字描述）。"
        "若工具不支持以图改图，退到「照尾帧构图重画」，但必须如实告知一致性更差，"
        "并把该镜标为高风险、样片阶段重点看。"
    ),
}


def build_request(args, tail_png, pick_report, card, a_shot, version):
    a_end = field(card, "A 结束画面") or "（衔接卡未写 A 结束画面，请补写后再生成）"
    b_head = field(card, "B 首帧画面") or "（衔接卡未写 B 首帧画面，请补写后再生成）"
    shared = field(card, "共享锚点") or "（未写）"
    change = field(card, "有意变化项") or "无"
    offset = pick_report.get("chosen_tail_offset_sec")
    pair = "%s→%s" % (a_shot, args.b_shot)
    out_point = pick_report.get("out_point_sec")
    overlap = pick_report.get("overlap_sec") or 0
    eff_end = pick_report.get("effective_end_sec")
    abs_time = pick_report.get("chosen_abs_time_sec")
    if eff_end is not None:
        source_line = ("A 镜成片抽出的稳定尾帧：成片出点 %s s、转场重叠 %s s → "
                       "有效出点 %s s，距有效出点约 %s s（原始素材约 %s s 处）"
                       % (out_point if out_point is not None else "物理末尾",
                          overlap, eff_end,
                          offset if offset is not None else "?",
                          abs_time if abs_time is not None else "?"))
    else:
        source_line = ("A 镜成片抽出的稳定尾帧（距物理末帧约 %s s）——"
                       "已声明 --final-cut：素材即成片、不做后期裁切；"
                       "若之后再裁切，本张尾帧作废、B 首帧必须重出"
                       % (offset if offset is not None else "?"))

    lines = [
        "# 首帧生成请求包：%s" % pair,
        "",
        "> 由 tail_to_head.py 生成。**图负责「长得一样」，文字负责「只改这一处」。**",
        "> 清单里的☐在发出请求前逐项确认；本请求包不是交付依据。",
        "",
        "## 1. 传给 AI 的图片（真实文件，不能用文字替代）",
        "",
        "- **图1 · 首帧主参考（必须）**：`%s`" % os.path.abspath(tail_png),
        "  - 来源：%s；素材 `%s`" % (source_line, os.path.abspath(args.clip)),
        "  - 作用：B 镜第一帧的构图 / 光色 / 姿态锚点。**原样传入，不裁切、不重绘、不裁 AI 标识。**",
        "- 图2 · 定妆参考（如有）：`%s`" % (args.character_ref or "（填路径；无则删除本行）"),
        "- 图3 · 场景参考（如有）：`%s`" % (args.scene_ref or "（填路径；无则删除本行）"),
        "- 多图必须在提示词里标角色：图1为主参考，图2为身份/服装参考，图3为场景参考。",
        "",
        "## 2. 后端传图方式（%s）" % args.backend,
        "",
        BACKEND_NOTE[args.backend],
        "",
        "## 3. 三段式首帧提示词（原样发送，[ ] 内按本镜填写）",
        "",
        "```text",
        "【承接】上一镜结束时：%s" % a_end,
        "【起始】这一镜第一帧就是上述状态的延续：主体位置、占画比例、朝向、光位与道具位置不变，"
        "不重新构图；第一帧处于延续姿态，绝不处于动作中段。",
        "【本镜】从这一帧开始，[只写本镜动作方向与终点；动作只发生这一次]。",
        "禁止：重新构图、改机位高度、改景别（除已声明的有意变化）、换服装道具、"
        "加「绝美/电影感」等临时形容词。",
        "```",
        "",
        "## 4. 衔接卡约束（来自 03_work/continuity-cards.md）",
        "",
        "- B 首帧目标：%s" % b_head,
        "- 共享锚点：%s" % shared,
        "- 有意变化项：%s（只允许这一项变，且必须写明理由）" % change,
        "",
        "## 5. 发出请求前逐项确认",
        "",
        "- ☐ **先定切点再抽尾帧**：A 镜成片出点已锁定（--out-point，叠转场加 --overlap），"
        "或已显式声明 --final-cut（素材即成片、不裁切）——两者都没有时脚本已阻断，不会走到这里",
        "- ☐ 若后面叠转场（淡入淡出/叠化/交叉溶解），已扣除重叠秒数，"
        "尾帧落在重叠区之外（有效出点 = 出点 − 重叠）",
        "- ☐ **改了上一镜视频 / 裁切点 / 转场 → 本张尾帧作废**：B 首帧必须重出并重新确认，"
        "不许带着基于旧尾帧生成的首帧继续往下做",
        "- ☐ 图1确实是按有效出点抽出的尾帧，且已肉眼看过的不是黑场/糊帧/漂移帧",
        "- ☐ 图1未被裁切，AI 标识完整",
        "- ☐ 相邻两镜参数冻结：同模型 / 同清晰度档位 / 同画幅 / 同帧率 / 同黑边处理",
        "- ☐ 三段式提示词已填完整，[ ] 占位符已替换",
        "- ☐ 首帧生成后：肉眼看两帧 + 跑 handoff_gate.sh 量化，PASS 才提交 B 视频",
        "",
        "> 脚本抽帧报告：`%s`" % os.path.abspath(args.json)
        if args.json else "> 脚本抽帧报告：未落盘（建议传 --json）",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description="A 镜尾帧 → B 镜首帧主参考：承接判断 + 抽帧 + 生成请求包")
    ap.add_argument("--clip", required=True, help="A 镜成片（mp4），必须是已确认的视频版本")
    ap.add_argument("--b-shot", required=True, help="B 镜号，如 s01_sh08")
    ap.add_argument("--continuity", default="03_work/continuity-cards.md",
                    help="衔接卡文件，默认 03_work/continuity-cards.md")
    ap.add_argument("--backend", choices=["miora", "libtv", "generic"], default="miora")
    ap.add_argument("--version", type=int, default=0,
                    help="尾帧版本号，默认从 A clip 文件名 _vN 推断")
    ap.add_argument("--out-point", type=float, default=None,
                    help="A 镜成片出点（秒）：后期把原始素材裁到几秒就填几秒。"
                         "尾帧按这个出点往前取，而不是按原始素材物理末尾；"
                         "与 --final-cut 二选一，都不给则退出码 5 阻断")
    ap.add_argument("--overlap", type=float, default=0.0,
                    help="转场重叠秒数（如 0.5s 淡入淡出）：有效出点 = 出点 − 重叠，"
                         "保证尾帧落在观众实际看到的画面里")
    ap.add_argument("--final-cut", action="store_true",
                    help="声明 --clip 就是最终成片、不做后期裁切，此时允许按物理末尾抽帧。"
                         "若之后再裁切，本张尾帧作废、B 首帧必须重出")
    ap.add_argument("--out", help="尾帧输出 PNG；默认按包规范 <a_shot>_end_vN.png 放在 clip 同目录")
    ap.add_argument("--json", help="抽帧报告 JSON；默认 03_work/handoff/<a>_to_<b>_pick.json")
    ap.add_argument("--request-out", help="首帧请求包 md；默认 03_work/handoff/<a>_to_<b>_request.md")
    ap.add_argument("--work-dir", default="03_work", help="工作目录，默认 03_work")
    ap.add_argument("--character-ref", help="定妆参考图路径（可选，写进请求包）")
    ap.add_argument("--scene-ref", help="场景参考图路径（可选，写进请求包）")
    ap.add_argument("--force", action="store_true",
                    help="跳过衔接卡承接判断（不推荐；会记录为强制交接）")
    ap.add_argument("--allow-cross", action="store_true",
                    help="衔接卡标记跨场景/跨时间层时仍强制执行（应走转场，慎用）")
    args = ap.parse_args()

    if not os.path.isfile(args.clip):
        return die("A 成片不存在：%s" % args.clip, 2)
    if not os.path.isfile(CHECKER):
        return die("找不到抽帧脚本：%s" % CHECKER, 2)

    a_shot = guess_shot(args.clip)
    if not a_shot:
        return die("无法从 A clip 文件名解析镜号（需形如 s01_sh07_clip_v1.mp4）：%s"
                   % args.clip, 2)

    # ---- 承接判断（这是「要不要接上一镜」的硬性关卡）
    card, read_err = read_continuity_card(args.continuity, args.b_shot)
    need, reason = judge_handoff(card)
    if args.force:
        need = True
        reason = "用户显式 --force 跳过承接判断（非正常路径，已记录）"
    elif not need and args.allow_cross and card is not None:
        need = True
        reason = "衔接卡标记不连续，但用户显式 --allow-cross 强制交接（应走转场，已记录）"
    print("[T2H] 承接判断：%s（%s）" % ("需要承接" if need else "不承接", reason))
    if not need:
        return die("不满足承接条件，禁止把 A 尾帧硬接到 B 首帧。%s" % reason, 3)

    version = args.version or guess_version(args.clip)
    tail_png = args.out or os.path.join(
        os.path.dirname(os.path.abspath(args.clip)), "%s_end_v%d.png" % (a_shot, version))

    handoff_dir = os.path.join(args.work_dir, "handoff")
    os.makedirs(handoff_dir, exist_ok=True)
    pair = "%s_to_%s" % (a_shot, args.b_shot)
    json_path = args.json or os.path.join(handoff_dir, "%s_pick.json" % pair)
    req_path = args.request_out or os.path.join(handoff_dir, "%s_request.md" % pair)
    if os.path.dirname(os.path.abspath(json_path)):
        os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)

    # ---- 出点硬门禁：不知道镜 1 裁到几秒，就不许抽尾帧给镜 2 当首帧
    if args.out_point is None and not args.final_cut:
        return die(
            "镜 1 的成片出点未锁定，禁止抽尾帧。必须二选一：\n"
            "  (a) 传 --out-point <秒>：原始素材后期裁到几秒（如 3.5）；叠转场加 --overlap <秒>\n"
            "  (b) 传 --final-cut：声明 --clip 就是最终成片、不再裁切\n"
            "先用 ffmpeg 剪出工作版再把工作版路径传给 --clip 也可以，但要配 --final-cut。\n"
            "原因：按原始素材物理末尾抽的尾帧若在成片里被裁掉，B 首帧就是照着一张不存在的画面生成的。",
            5)
    if args.final_cut and args.overlap:
        return die("--final-cut（素材即成片）与 --overlap（后面还要叠转场）矛盾，"
                   "请改用 --out-point 并给出实际出点", 5)

    # ---- 抽稳定尾帧（先定切点，再抽尾帧；避开有效出点处的漂移区）
    cmd = [sys.executable, CHECKER, "pick", "--clip", args.clip,
           "--out", tail_png, "--json", json_path, "--require-cut-point"]
    if args.out_point is not None:
        cmd += ["--out-point", "%g" % args.out_point]
    if args.overlap:
        cmd += ["--overlap", "%g" % args.overlap]
    if args.final_cut:
        cmd += ["--final-cut"]
    print("[T2H] 抽帧：%s" % " ".join(cmd))
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(proc.stdout.decode("utf-8", "replace"))
    if proc.returncode != 0:
        return die("抽帧脚本返回 %d，尾帧未生成" % proc.returncode, proc.returncode)
    if not os.path.isfile(tail_png):
        return die("抽帧脚本声称成功但文件不存在：%s" % tail_png, 4)

    report = {}
    try:
        report = json.load(open(json_path, encoding="utf-8"))
    except Exception:
        pass
    for w in report.get("warnings", []):
        print("[T2H] 抽帧警告：%s" % w)

    # ---- 生成首帧请求包
    req_text = build_request(args, tail_png, report, card, a_shot, version)
    os.makedirs(os.path.dirname(os.path.abspath(req_path)), exist_ok=True)
    with open(req_path, "w", encoding="utf-8") as fh:
        fh.write(req_text)

    # ---- 追加交接记录（A 尾帧那一行，B 首帧等生成后再补）
    log_path = os.path.join(args.work_dir, "frame-handoff.md")
    os.makedirs(os.path.dirname(os.path.abspath(log_path)) or ".", exist_ok=True)
    if not os.path.exists(log_path):
        with open(log_path, "w", encoding="utf-8") as fh:
            fh.write("# 尾帧→首帧交接记录\n\n"
                     "| 交接 | A 尾帧文件 | 抽帧位置 | 状态卡对齐 | B 首帧文件 | "
                     "尾帧作主参考传入 | 量化比对 | 参数冻结 | 有意变化项 | "
                     "首帧已确认 | 视频切点已看 | 结论 |\n"
                     "|---|---|---|---|---|---|---|---|---|---|---|---|\n")
    offset = report.get("chosen_tail_offset_sec")
    eff_end = report.get("effective_end_sec")
    change = field(card, "有意变化项") or "无"
    loc = "t−%ss" % (offset if offset is not None else "?")
    if eff_end is not None:
        loc += "（有效出点%ss）" % eff_end
    else:
        loc += "（物理末尾·已声明final-cut）"
    row = ("| %s→%s | %s | %s | ☐ 待填 | （待生成） | 请求包已生成：%s | 待跑门禁 | "
           "☐ 待确认 | %s | 否 | ☐ 未检查 | 待首帧确认 |\n"
           % (a_shot, args.b_shot, os.path.basename(tail_png),
              loc, os.path.basename(req_path), change))
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(row)

    print("[T2H] 完成 ✅")
    print("[T2H] A 尾帧（B 首帧主参考）：%s" % os.path.abspath(tail_png))
    print("[T2H] 首帧请求包：%s" % os.path.abspath(req_path))
    print("[T2H] 抽帧报告：%s" % os.path.abspath(json_path))
    print("[T2H] 交接记录：%s" % os.path.abspath(log_path))
    print("[T2H] 下一步：按请求包把图真实传给生图工具 → 肉眼比对 + handoff_gate.sh → 确认后才生成 B 视频")
    return 0


if __name__ == "__main__":
    sys.exit(main())
