#!/usr/bin/env bash
# 分镜自查。用法: storyboard_lint.sh storyboard/ep01.md
# 分镜里每个镜头用「### 镜 N（...）起-止s ...」做标题，下面有「景别/机位」「对白字幕」行和一个 ``` 提示词块。
# 查：对白塞太多、提示词里的高风险写法（指向、人群、凑数画质词）、机位和提示词矛盾、同一提示词里自相矛盾，
#     以及所有镜头类型通用的「场景运动」字段（静态写明拍点、动态点名一处可见动态，不许空话）。
# 有「错误」以非 0 退出，先改分镜再给用户看。
set -euo pipefail
F="${1:?用法: storyboard_lint.sh 分镜.md}"
[ -f "$F" ] || { echo "文件不存在: $F"; exit 1; }
# 找可用的 Python 3（Windows 上 python3 可能是应用商店占位程序）
PYBIN=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1; then PYBIN="$c"; break; fi
done
export PYTHONIOENCODING=utf-8
[ -n "$PYBIN" ] || { echo "需要 Python 3（运行 scripts/setup_env.sh --check 查看安装方法）"; exit 1; }

"$PYBIN" - "$F" <<'PY'
import re, sys

text = open(sys.argv[1], encoding="utf-8").read()
parts = re.split(r"^###\s+", text, flags=re.M)[1:]

# 节拍检查：仅当分镜声明了 BPM（有 BGM 要对拍）时启用，无 BGM 片子不误伤
bpm_line = re.search(r"^\s*(?:BPM|节拍)[:：]\s*(\d+(?:\.\d+)?)\s*(?:人工|未)?\s*(确认|锁定|未测|待补)?", text, flags=re.M|re.I)
has_beats = bool(bpm_line)

MAX_CPS = 5.0
MAX_LINE = 14
RISKY = [
    (r"\bpoint(s|ing|ed)?\b", "指向：手指常出错，改成目光朝向目标 + 下一镜切到目标"),
    (r"raises? (his|her|their) (arm|hand)", "抬手：手会成为画面主体，改成手握道具或垂在身侧"),
    (r"\b(thousands|hundreds) of\b|\bmassed\b|\bflooding\b|\bcrowds?\b|\barmy\b.*\b(charg|rout|retreat|flood)", "大群人一起动：会整片平移，改成远处虚化人群 + 近景单个动作"),
    (r"\b(then|after that|and finally)\b", "一镜两件事：拆成两镜"),
]
FILLER = r"\b(8k|masterpiece|native 4k|ultra detailed|epic scale|best quality)\b"
MOVES = {
    "固定": [],
    "缓推": ["push in", "dolly in", "zoom in"],
    "缓拉": ["pull out", "pull back", "dolly out", "zoom out"],
    "跟随": ["tracking", "follow"],
    "横摇": ["pan"],
}
ANY_MOVE = r"push in|dolly|zoom|pull out|pull back|tracking|follow|\bpan\b|orbit|crane"

errors = warns = 0
for p in parts:
    title = p.splitlines()[0].strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*[-–~]\s*(\d+(?:\.\d+)?)\s*s", title)
    if not m:
        continue
    dur = float(m.group(2)) - float(m.group(1))
    out = []

    dl = re.search(r"对白字幕[^：:]*[：:](.*)", p)
    if dl and dl.group(1).strip() not in ("", "无", "—", "-"):
        lines = [s.strip() for s in re.split(r"[／/]", dl.group(1)) if s.strip()]
        spoken = []
        for s in lines:
            body = re.sub(r"^[^：:]{1,8}[：:]", "", s)
            body = re.sub(r"[（(][^）)]*[）)]", "", body)
            spoken.append(body)
            n = len(re.sub(r"[，。！？、；：…—\s,.!?;:]", "", body))
            if n > MAX_LINE:
                out.append(("错误", f"一句 {n} 字超过 {MAX_LINE} 字，字幕放不下：{s}"))
        chars = sum(len(re.sub(r"[，。！？、；：…—\s,.!?;:]", "", s)) for s in spoken)
        need = chars / MAX_CPS + 0.3 * len(lines)
        if len(lines) > 2:
            out.append(("错误", f"{len(lines)} 句对白挤在 {dur:g} 秒里，一镜最多 2 句"))
        if need > dur:
            out.append(("错误", f"对白 {chars} 字至少要 {need:.1f} 秒才读得完，本镜只有 {dur:g} 秒。删句、拆镜或加长"))

    code = re.search(r"```(.*?)```", p, flags=re.S)
    prompt = code.group(1) if code else ""
    shot = re.search(r"【本镜】(.*)", prompt)
    shot_text = shot.group(1) if shot else prompt
    low = prompt.lower()

    for pat, why in RISKY:
        if re.search(pat, shot_text.lower()):
            out.append(("警告", why))

    sm = re.search(r"场景运动[^：:]*[：:](.*)", p)
    sm = sm.group(1).strip() if sm else ""
    VAGUE = {"", "无", "—", "-", "正常", "自然", "自然运动", "环境有反应", "看情况", "随意", "待定"}
    if not sm or sm in VAGUE:
        out.append(("错误", "缺「场景运动」或写成空话。所有镜头类型必填：静态（写停在哪一拍 / 全镜静态）或动态（点名至少一处可见动态 + 方向），见 scene-motion-gate.md"))
    elif sm.startswith("静态") or sm.startswith("有意静止"):
        if "全镜静态" not in sm and not re.search(r"\d+(\.\d+)?\s*(s|秒|拍)", sm):
            out.append(("错误", f"「场景运动」写静态却没写停在哪一拍/多久（{sm}）。静止必须是选择，补拍点或写「全镜静态」"))
    elif sm.startswith("动态"):
        body = re.sub(r"^动态[^（(]*[（(](.*)[）)]$", r"\1", sm).strip()
        if not body or len(body) < 4:
            out.append(("错误", f"「场景运动」写动态却没点名可见动态（{sm}）。写具体：道具/尘屑/衣摆/光斑 + 方向"))
    else:
        out.append(("错误", f"「场景运动」只能写「静态（...）」或「动态（...）」：{sm}"))

    cam = re.search(r"景别/机位[：:](.*)", p)
    cam = cam.group(1) if cam else ""
    moves_in_prompt = re.findall(ANY_MOVE, shot_text.lower())
    if "固定" in cam and moves_in_prompt:
        out.append(("错误", f"分镜写固定机位，提示词却有镜头运动：{', '.join(sorted(set(moves_in_prompt)))}"))
    for k, words in MOVES.items():
        if k != "固定" and k in cam and words and not any(w in shot_text.lower() for w in words):
            out.append(("警告", f"分镜写{k}，提示词里没写对应的运动"))
    kinds = {k for k, ws in MOVES.items() for mv in moves_in_prompt if any(w in mv or mv in w for w in ws)}
    if len(kinds) > 1:
        out.append(("错误", f"一镜里写了多种镜头运动：{', '.join(sorted(set(moves_in_prompt)))}"))

    if code:
        dynamic_cues = r"尘屑|灰尘|尘埃|尘土|衣摆|衣角|头发|发丝|窗帘|光斑|光束|光扫|体积光|粒子|花瓣|飘带|烟雾|水花|涟漪|晃动|摇曳|飘|落下|下落|扫过|抖动|颤|飞散|散落|开裂|翻倒|位移|流动|掠过|碎|溅|燃|发光|dust|particle|light|sway|flutter|fall|drift|shake|smoke|spark|glow|ripple|debris"
        move_cues = r"推近|推镜|急推|拉近|拉远|横摇|甩镜|摇镜|跟拍|跟随|环绕|手持|俯冲|焦点|定格|倾斜|荷兰角|慢镜|变速|quick push|push in|pull out|dolly|zoom|pan|tracking|orbit|handheld|freeze|rack focus|slow.mo|tilt|snap"
        vfx_cues = r"粒子|光晕|光束|光柱|能量|火焰|烟雾|爆炸|冲击波|碎裂|消散|残影|闪白|法阵|护盾|结界|尘埃扬起|glow|particle|burst|shockwave|energy|flame|smoke|flash|spark|beam|aura|shield|magic"
        if sm.startswith("动态") and not re.search(dynamic_cues, shot_text):
            out.append(("错误", "分镜「场景运动」写动态，提示词里没有任何对应的动态线索（尘屑/衣摆/光斑/粒子 + 方向）。分镜写了就得写进提示词，见 scene-motion-gate.md"))
        cue_ids = re.findall(r"\bC(\d{1,2})\b", p)
        if cue_ids and not re.search(move_cues, shot_text):
            out.append(("警告", "分镜写了运镜编号 C%s，提示词里没写出对应的运镜做法（推/拉/摇/跟/定格等）。运镜要写成做法，不能只留在分镜表里" % ", C".join(cue_ids)))
        p_no_beat = re.sub(r"节拍对齐[^\n]*", "", p)  # 拍号 B1 会被误认成特效 B1
        vfx_ids = re.findall(r"\b([ABDEFGHIJ]\d{1,2})\b", p_no_beat)
        if vfx_ids and not re.search(vfx_cues, shot_text):
            out.append(("警告", "分镜写了特效编号 %s，提示词里没有对应做法；若走后期叠加 B/C 路线可忽略，AI 生成 A 路线须按 vfx-implementation.md 写成起承止过程" % ", ".join(vfx_ids)))

    if has_beats:
        ba = re.search(r"节拍对齐[^：:]*[：:](.*)", p)
        ba = ba.group(1).strip() if ba else ""
        VAGUE_BEAT = {"", "无", "—", "-", "随意", "待定", "看情况"}
        if not ba or ba in VAGUE_BEAT:
            out.append(("错误", "声明了 BPM 要对拍，但本镜缺「节拍对齐」行。写法：强拍 B1 / 第7拍（弱）/ 不对拍（理由）/ 无BGM"))
        elif ba.startswith("不对拍"):
            if len(ba) < 8 or "理由" in ba and ba.endswith("理由"):
                out.append(("错误", f"「不对拍」必须带具体理由（对白留气口/动作等相位/情绪留白）：{ba}"))
        elif not re.search(r"(强拍|第\s*\d+\s*拍|B\d+|拍)", ba):
            out.append(("错误", f"「节拍对齐」没写清落在第几拍/强拍：{ba}"))

    words = set(re.findall(r"[a-z]+", low))
    for w in words:
        if w.startswith("un") and len(w) > 4 and w[2:] in words:
            out.append(("错误", f"提示词自相矛盾：同时出现 {w[2:]} 和 {w}"))

    people = re.search(r"【人物】(.*)", prompt)
    if people and ";" in people.group(1):
        out.append(("警告", "双人镜：确认只有一个人在做动作，另一个人站定或只做反应"))

    if "negative:" in low:
        out.append(("警告", "写了 Negative：先确认生成工具真的有负面词参数，没有就删掉，不要混进正文"))

    if out:
        print(f"\n== {title}")
        for lvl, msg in out:
            print(f"  [{lvl}] {msg}")
            errors += lvl == "错误"
            warns += lvl == "警告"

filler = sorted(set(m.group(0) for m in re.finditer(FILLER, text.lower())))
if filler:
    warns += 1
    print(f"\n== 全局\n  [警告] 风格卡里有凑数画质词 {', '.join(filler)}：对生成没帮助，会挤掉本镜描述，从风格卡删掉后重新冻结")

print(f"\n共 {len(parts)} 个镜头：错误 {errors}，警告 {warns}")
sys.exit(1 if errors else 0)
PY
