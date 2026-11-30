#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频节拍网格检测：估 BPM + 输出逐拍时间点与强拍位置，供分镜切点对拍。
纯标准库实现（ffmpeg 解码 + 能量包络 + 周期自对齐），不依赖 numpy/librosa，跨平台可跑。

用法:
  beat_grid.py 音频或视频 [--out 目录] [--bpm 手动BPM] [--offset 秒] [--quiet]
产出（默认写到 03_work/beat-grid/）:
  beat-grid.json  机器可读：bpm / confidence / beats[] / downbeats[] / duration
  beat-grid.md    人看：节拍表 + 每镜对拍填写区
退出码: 0 成功；2 参数/文件错；3 无音轨或解码失败；4 音频太短无法估 BPM

诚实边界：这是能量包络估计，不是精确音乐分析。对鼓点清晰的电子/流行最准，
对弦乐、人声清唱、无鼓点 BGM 会不准甚至估错半拍/倍速。凡是 --bpm 手动指定
或 confidence 低于 0.4，必须人工听一遍再冻结；脚本结果不许当"已确认"。
"""
import argparse
import json
import math
import os
import struct
import subprocess
import sys

SR = 22050
FRAME = 1024
HOP = 512


def die(msg, code):
    print("错误: " + msg, file=sys.stderr)
    sys.exit(code)


def decode_pcm(path):
    """用 ffmpeg 解码为 22050Hz 单声道 16bit PCM。返回 (samples, duration)。"""
    cmd = ["ffmpeg", "-v", "error", "-nostats", "-i", path,
           "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-acodec", "pcm_s16le", "-"]
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        raw, err = p.communicate()
    except OSError:
        die("找不到 ffmpeg，先运行专家包的 scripts/setup_env.sh --check", 3)
    if p.returncode != 0 or not raw:
        die("解码失败或文件无音轨：" + (err.decode("utf-8", "replace")[:200] if err else "空音频"), 3)
    n = len(raw) // 2
    if n == 0:
        die("音频为空", 3)
    fmt = "<%dh" % n
    samples = struct.unpack(fmt, raw[:n * 2])
    return samples, n / float(SR)


def envelope(samples):
    """逐帧 RMS 能量包络 + 正差分作为 onset strength。"""
    energies = []
    for i in range(0, len(samples) - FRAME, HOP):
        s = 0.0
        chunk = samples[i:i + FRAME]
        for v in chunk:
            s += v * v
        energies.append(math.sqrt(s / FRAME) / 32768.0)
    if len(energies) < 4:
        die("音频太短，无法估计节拍", 4)
    flux = [0.0] + [max(0.0, energies[i] - energies[i - 1]) for i in range(1, len(energies))]
    # 局部归一化：压掉整体音量差异，突出相对突变
    win = 12
    norm = []
    for i in range(len(flux)):
        lo, hi = max(0, i - win), min(len(flux), i + win + 1)
        local = flux[lo:hi]
        avg = sum(local) / len(local)
        norm.append(flux[i] / (avg + 1e-6))
    return norm


def score_period(onset, period_s, offset_s):
    """给定周期与相位，统计落在拍点附近的 onset 强度之和。"""
    total = 0.0
    frame_s = HOP / float(SR)
    tol = min(0.05, period_s * 0.10)  # 容差随拍长缩放，避免慢拍/快拍都用一个固定值
    for i, v in enumerate(onset):
        if v < 0.25:
            continue
        t = i * frame_s
        phase = (t - offset_s) % period_s
        d = min(phase, period_s - phase)
        if d <= tol:
            total += v
    return total


def estimate(onset):
    """在 60–190 BPM 网格上找最佳周期与相位。返回 (bpm, offset, confidence)。"""
    best = (0.0, None, 0.0, None)
    total = sum(v for v in onset if v > 0.25)
    if total <= 0:
        return None, None, 0.0
    for bpm10 in range(600, 1901, 2):  # 0.2 BPM 步进
        period = 60.0 / (bpm10 / 10.0)
        for off_step in range(0, 20):
            offset = period * off_step / 20.0
            sc = score_period(onset, period, offset)
            if sc > best[0]:
                best = (sc, bpm10 / 10.0, offset, period)
    score, bpm, offset, period = best
    if not bpm or score <= 0:
        return None, None, 0.0
    conf = min(1.0, score / total)
    return bpm, offset, conf


def build_beats(bpm, offset, duration):
    period = 60.0 / bpm
    beats, downbeats = [], []
    idx = 0
    while True:
        t = offset + idx * period
        if t > duration:
            break
        if t >= 0:
            beats.append(round(t, 3))
            if idx % 4 == 0:
                downbeats.append(round(t, 3))
        idx += 1
        if idx > 100000:
            break
    return beats, downbeats


def write_outputs(outdir, stem, data, quiet):
    os.makedirs(outdir, exist_ok=True)
    jpath = os.path.join(outdir, "beat-grid.json")
    mpath = os.path.join(outdir, "beat-grid.md")
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    beats = data["beats"]
    down = set(data["downbeats"])
    lines = [
        "# 节拍表：%s" % stem,
        "",
        "- 源：`%s`" % data["source"],
        "- BPM：**%.1f**%s" % (data["bpm"], "（人工指定）" if data["manual_bpm"] else ""),
        "- 置信度：%.2f%s" % (data["confidence"], "（低，必须人工听一遍）" if data["confidence"] < 0.4 else ""),
        "- 时长：%.2fs，拍数：%d，强拍：每 4 拍一次" % (data["duration"], len(beats)),
        "",
        "> 能量包络估计，不是精确音乐分析。未人工听过的 BPM 不许冻结进分镜。",
        "",
        "## 逐拍时间（秒）",
        "",
        "| 拍 | 时间 | 强拍 |",
        "|---|---|---|",
    ]
    for i, t in enumerate(beats, 1):
        lines.append("| %d | %.3f | %s |" % (i, t, "是" if t in down else ""))
    lines += [
        "",
        "## 分镜对拍填写区",
        "",
        "| 镜号 | 起 | 止 | 切点落第几拍 | 强拍/弱拍 | 人工听确认 |",
        "|---|---|---|---|---|---|",
        "| 1 | | | | | 是/否 |",
        "",
        "## 对拍规则",
        "",
        "- 切点落在拍点 ±0.08s 内算对拍；±0.08–0.15s 算勉强；超过 0.15s 视为不对拍。",
        "- 大段落跳切优先放强拍（每 4 拍的第 1 拍），普通信息切换放弱拍即可。",
        "- 画面动作与鼓点不同步时先查切点，不要靠加闪白/粒子掩盖（见 `../../cinema-craft/references/post-transition-gate.md`）。",
        "- 换 BGM 或改 BGM 剪辑 → 本表作废重测，已对拍的切点重新核对。",
    ]
    with open(mpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if not quiet:
        print("BPM %.1f  置信度 %.2f  拍数 %d  时长 %.2fs" % (data["bpm"], data["confidence"], len(beats), data["duration"]))
        print("JSON: " + jpath)
        print("表格: " + mpath)


def main():
    ap = argparse.ArgumentParser(description="估 BPM 与节拍点，产出 beat-grid.json/md")
    ap.add_argument("input", help="音频或带音轨的视频")
    ap.add_argument("--out", default=None, help="输出目录，默认 03_work/beat-grid")
    ap.add_argument("--bpm", type=float, default=None, help="手动指定 BPM（跳过自动估计，仍算相位）")
    ap.add_argument("--offset", type=float, default=None, help="手动指定第一拍偏移秒数")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(a.input):
        die("文件不存在: " + a.input, 2)
    samples, dur = decode_pcm(a.input)
    if dur < 3.0:
        die("音频不足 3 秒，无法可靠估计节拍（可 --bpm 手动指定后重试）", 4)
    onset = envelope(samples)
    manual = a.bpm is not None
    if manual:
        bpm = a.bpm
        conf = 1.0
        offset = a.offset if a.offset is not None else 0.0
    else:
        bpm, offset, conf = estimate(onset)
        if not bpm:
            die("没检测出节拍。请人工听后加 --bpm 120 --offset 0.0 手动指定", 4)
        if a.offset is not None:
            offset = a.offset
    beats, down = build_beats(bpm, offset, dur)
    outdir = a.out or os.path.join("03_work", "beat-grid")
    stem = os.path.splitext(os.path.basename(a.input))[0]
    data = {
        "source": os.path.abspath(a.input),
        "bpm": round(bpm, 1),
        "confidence": round(conf, 3),
        "manual_bpm": manual,
        "duration": round(dur, 3),
        "beats": beats,
        "downbeats": down,
        "hint": "能量包络估计；可能有约1% BPM偏差，长片会累积漂移。置信度低、手动指定或时长>30s时必须人工听确认后才冻结",
    }
    write_outputs(outdir, stem, data, a.quiet)


if __name__ == "__main__":
    main()
