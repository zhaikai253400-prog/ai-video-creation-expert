#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""音乐节拍表（cue sheet）校验 + 空白模板生成，纯标准库。

用法：
    python score_cue_lint.py 03_work/music/music-cue-sheet.csv \
        --duration 60 --storyboard 01_reference/shots.csv \
        --out 03_work/music/cue-check.md

    python score_cue_lint.py --template 03_work/music

退出码：0 PASS / 2 FAIL（禁止进混音）/ 1 参数或文件错误。
规则见 ../references/cue-sheet-standard.md；BPM 与对拍容差以
../../video-studio/references/beat-grid.md 为准。
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

FIELDS = ["cue", "in", "out", "scene", "shots", "emotion", "intensity",
          "source", "bpm_state", "mark", "reason", "dynamic", "mix_layer", "rights"]

MARKS = {"H", "W", "S", "F", "O", "N", "—", "-"}
BPM_STATES = {"locked", "unmeasured", "na"}
MIX_LAYERS = {"voice-first", "sfx-first", "bgm-first", "ducking", "silent"}
RIGHTS = {"R0", "R1", "R2", "R3", "na"}
EDGE_TOL = 0.08          # 对拍容差，来自 beat-grid.md
TIME_TOL = 0.001         # 浮点误差

TEMPLATE_CSV = """cue,in,out,scene,shots,emotion,intensity,source,bpm_state,mark,reason,dynamic,mix_layer,rights
MU01,0.000,3.000,S01,sh01-sh02,悬念,2,M01,locked,F,开场淡入,渐强 2s,voice-first,R0
"""

TEMPLATE_CURVE = """# 听觉情绪曲线：<订单名> v1

- 成片时长：__ 秒 ｜ 画幅/平台：__ ｜ 主类型：__
- 上游：`screenplay.md` v__（钩子第 __ 秒 / 反转第 __ 秒 / 情绪曲线 __）；`plan.md` v__
- 主情绪：__ → __ → __
- 主动机：__
- 主 BPM 区间（起点，非结论）：__ ｜ 是否卡点片：是 / 否
- 主峰数量：1 个（位置 __ 秒）｜ 全片留白段：__ 处
- 用户确认：__

## 段落表

| 段 | 起止 | 画面事件 | 场号 / 镜号 | 主情绪 | 强度 0–5 | 转折点类型 | 音乐动作 | 对应 cue |
|---|---|---|---|---|---|---|---|---|
| A | 0–3s | 开场钩子 | S01 / sh01-sh02 | 悬念 | 2 | 钩子 | 主题碎片先入，1s 淡入 | MU01 |

## 转折点清单

| 秒数 | 类型 | 画面上发生什么 | 音乐怎么变 | 落点容差 |
|---|---|---|---|---|

## 人声 / 音效占位

| 段 | 人声 | 关键音效 | BGM 让位方式 |
|---|---|---|---|

完整模板见 ../references/score-curve-template.md；本技能 SKILL.md 的门禁 A 要求曲线经用户确认。
"""


def parse_time(s):
    """接受 12.600 / 00:12.600 / 00:00:12.600。"""
    s = (s or "").strip()
    if not s:
        raise ValueError("空时间码")
    if ":" in s:
        p = s.split(":")
        if len(p) == 2:
            return float(p[0]) * 60 + float(p[1])
        if len(p) == 3:
            return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2])
        raise ValueError("时间码格式不对: %s" % s)
    return float(s)


def read_csv(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = [ln for ln in text.splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")]
    return list(csv.DictReader(io.StringIO("\n".join(lines))))


def read_storyboard(path):
    """分镜时间表 CSV：shot,start,end -> 返回所有边界秒数。"""
    rows = read_csv(path)
    edges = set()
    for r in rows:
        for key in ("start", "end", "in", "out"):
            v = (r.get(key) or "").strip()
            if v:
                edges.add(parse_time(v))
    return sorted(edges)


def aligned(t, edges, tol=EDGE_TOL):
    return any(abs(t - e) <= tol for e in edges)


def fmt(t):
    return "%.3fs" % t


def main():
    ap = argparse.ArgumentParser(description="音乐节拍表校验 / 模板生成")
    ap.add_argument("cue", nargs="?", help="music-cue-sheet.csv 路径")
    ap.add_argument("--duration", type=float, default=None, help="成片总时长（秒）")
    ap.add_argument("--storyboard", default="", help="分镜时间表 CSV（shot,start,end）")
    ap.add_argument("--out", default="", help="校验报告输出路径（markdown）")
    ap.add_argument("--template", nargs="?", const=".", metavar="DIR",
                    help="生成空白 cue 表与曲线模板到指定目录（默认当前目录）")
    args = ap.parse_args()

    if args.template is not None:
        d = Path(args.template)
        d.mkdir(parents=True, exist_ok=True)
        f1 = d / "music-cue-sheet.csv"
        f2 = d / "score-curve.md"
        # 不覆盖已有文件，避免毁掉用户已确认版本
        for p, content in ((f1, TEMPLATE_CSV), (f2, TEMPLATE_CURVE)):
            if p.exists():
                print("SKIP 已存在，不覆盖: %s" % p)
            else:
                p.write_text(content, encoding="utf-8", newline="\n")
                print("已生成: %s" % p)
        return 0

    if not args.cue:
        print("FAIL 需要 cue CSV 路径，或用 --template 生成模板")
        return 1
    p = Path(args.cue)
    if not p.is_file():
        print("FAIL 找不到 cue 表: %s" % p)
        return 1
    try:
        rows = read_csv(p)
    except Exception as e:
        print("FAIL cue 表解析失败: %s" % e)
        return 1
    if not rows:
        print("FAIL cue 表没有数据行")
        return 1

    errors, warns, notes = [], [], []
    header_missing = [f for f in FIELDS if f not in (rows[0].keys() or {})]
    if header_missing:
        print("FAIL 缺少字段: %s" % header_missing)
        return 1

    cues, prev_end, prev_intensity = [], 0.0, None
    for i, r in enumerate(rows, 1):
        tag = "第 %d 行 (%s)" % (i, (r.get("cue") or "").strip() or "无编号")
        g = lambda k: (r.get(k) or "").strip()

        cue_id = g("cue")
        if not re.fullmatch(r"MU\d{2,}", cue_id):
            errors.append("%s cue 编号不合法: %r（应为 MU01…）" % (tag, cue_id))
        if cue_id in cues:
            errors.append("%s cue 编号重复: %s" % (tag, cue_id))
        cues.append(cue_id)

        try:
            tin, tout = parse_time(g("in")), parse_time(g("out"))
        except Exception as e:
            errors.append("%s 时间码错误: %s" % (tag, e))
            continue
        if tout <= tin:
            errors.append("%s out 必须大于 in (%s ~ %s)" % (tag, fmt(tin), fmt(tout)))
        if abs(tin - prev_end) > TIME_TOL:
            errors.append("%s 起点 %s 与上一条终点 %s 不连续（有空隙或重叠）"
                          % (tag, fmt(tin), fmt(prev_end)))
        prev_end = tout

        if not g("scene") or not g("shots") or not g("emotion"):
            errors.append("%s scene / shots / emotion 不可空" % tag)
        if g("shots") != "—" and not re.search(r"sh\d{2}", g("shots")):
            errors.append("%s shots 写法不对: %r（应含 shNN）" % (tag, g("shots")))

        try:
            inten = int(g("intensity"))
            if inten < 0 or inten > 5:
                errors.append("%s 强度 %d 越界（0–5）" % (tag, inten))
        except Exception:
            errors.append("%s 强度不是整数: %r" % (tag, g("intensity")))
            inten = None

        dyn = g("dynamic")
        if not dyn:
            errors.append("%s dynamic 不可空（写渐强/渐弱/撤件留白/主题再现/平稳）" % tag)
        if (inten is not None and prev_intensity is not None
                and abs(inten - prev_intensity) >= 2
                and not re.search(r"渐强|渐弱|撤件|渐|留白", dyn)):
            errors.append("%s 强度从 %d 跳到 %d，dynamic 必须写清渐强/渐弱/撤件秒数"
                          % (tag, prev_intensity, inten))
        prev_intensity = inten

        src, bpm, mark, reason = g("source"), g("bpm_state"), g("mark"), g("reason")
        if bpm not in BPM_STATES:
            errors.append("%s bpm_state 不合法: %r（locked/unmeasured/na）" % (tag, bpm))
        if mark not in MARKS:
            errors.append("%s 卡点代码不合法: %r" % (tag, mark))
        silent_mark = mark in {"—", "-"}
        silent_src = src in {"—", "-"}
        silent_exempt = silent_src and bpm == "na"
        if mark in {"H", "W", "S"} and bpm != "locked" and not silent_exempt:
            errors.append("%s 卡点/转折点段必须人工锁定 BPM（当前 %s），未测不许写卡点"
                          % (tag, bpm or "空"))
        if mark == "N" and not reason:
            errors.append("%s 标 N（刻意不对拍）必须写理由" % tag)
        if mark == "S" and not reason:
            warns.append("%s 情绪转折点建议在 reason 写清画面上发生了什么" % tag)
        if silent_src:
            # 留白段允许标 S（转折点抽空），但不许出现卡点 / 淡变代码
            if mark not in {"—", "-", "S"}:
                errors.append("%s 无 BGM 段 mark 只能是 — 或 S（转折点留白）" % tag)
            if bpm != "na":
                errors.append("%s 无 BGM 段 bpm_state 必须为 na" % tag)
            if g("mix_layer") != "silent":
                warns.append("%s 无 BGM 段 mix_layer 建议写 silent" % tag)
        else:
            if silent_mark:
                errors.append("%s 有音乐素材却标了无 BGM（mark=—）" % tag)
            if bpm == "na":
                errors.append("%s 有音乐段的 bpm_state 不能是 na" % tag)
            if bpm == "unmeasured":
                warns.append("%s BPM 未测；该段不许在分镜里写「卡点」" % tag)

        mix = g("mix_layer")
        if mix not in MIX_LAYERS:
            errors.append("%s mix_layer 不合法: %r" % (tag, mix))

        rights = g("rights")
        if rights not in RIGHTS:
            errors.append("%s rights 不合法: %r（R0/R1/R2/R3/na）" % (tag, rights))
        if rights == "R3":
            errors.append("%s R3 素材禁止进成片，改走 AI 生成 / 不用音乐" % tag)
        if src not in {"—", "-"} and rights == "na":
            errors.append("%s 有音乐素材却未登记授权等级（rights=na）" % tag)
        if rights in {"R1", "R2"}:
            notes.append("%s 授权 %s：交付说明需写明限制 / 未决项" % (tag, rights))

    if args.duration is not None:
        if abs(prev_end - args.duration) > TIME_TOL:
            errors.append("最后一条 cue 终点 %s 与成片总时长 %s 不一致"
                           % (fmt(prev_end), fmt(args.duration)))
    else:
        warns.append("未提供 --duration，跳过「cue 覆盖到片尾」检查")

    if args.storyboard:
        sp = Path(args.storyboard)
        if not sp.is_file():
            errors.append("找不到分镜时间表: %s" % sp)
        else:
            try:
                edges = read_storyboard(sp)
            except Exception as e:
                errors.append("分镜时间表解析失败: %s" % e)
                edges = []
            if edges:
                for r in rows:
                    try:
                        tin, tout = parse_time(r["in"]), parse_time(r["out"])
                    except Exception:
                        continue
                    mark, reason = (r.get("mark") or "").strip(), (r.get("reason") or "").strip()
                    exempt = mark in {"N", "S"} and bool(reason)
                    for t in (tin, tout):
                        if abs(t) < TIME_TOL or (args.duration and abs(t - args.duration) < TIME_TOL):
                            continue
                        if not aligned(t, edges) and not exempt:
                            errors.append("%s 边界 %s 不在镜头边界 ±%ss 内；改边界或标 N 并写理由"
                                          % (r.get("cue"), fmt(t), EDGE_TOL))
                notes.append("分镜边界对齐检查：%d 个镜头边界" % len(edges))
    else:
        warns.append("未提供 --storyboard，跳过镜头边界对齐检查")

    ok = not errors
    lines = ["# 音乐节拍表校验报告", "",
             "- 输入：`%s`" % args.cue,
             "- cue 行数：%d" % len(rows),
             "- 结论：**%s**（错误 %d / 提示 %d）" % ("PASS" if ok else "FAIL", len(errors), len(warns)),
             "", "## 错误（必须修，否则禁止进混音）", ""]
    lines += ["- %s" % e for e in errors] or ["- 无"]
    lines += ["", "## 提示", ""] + (["- %s" % w for w in warns] or ["- 无"])
    lines += ["", "## 备注", ""] + (["- %s" % n for n in notes] or ["- 无"])
    report = "\n".join(lines) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8", newline="\n")
        print("报告: %s" % out)
    print(report)
    print("结果: %s（错误 %d / 提示 %d）" % ("PASS" if ok else "FAIL", len(errors), len(warns)))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
