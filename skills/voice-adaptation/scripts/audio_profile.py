#!/usr/bin/env python3
"""Extract a lightweight acoustic profile from a video or audio file.

No scipy/librosa required. Uses ffmpeg for PCM decoding and numpy for analysis.
The result is a rough statistical profile, NOT a voiceprint and NOT voice cloning.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys

try:
    import numpy as np
except ImportError:
    sys.stderr.write("numpy is required: pip install numpy\n")
    sys.exit(2)


def find_ffmpeg(explicit=None):
    if explicit and os.path.exists(explicit):
        return explicit
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def decode_pcm(ffmpeg, source, sample_rate=16000):
    cmd = [
        ffmpeg, "-v", "error", "-i", source,
        "-vn", "-ac", "1", "-ar", str(sample_rate),
        "-f", "s16le", "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    chunks = []
    while True:
        block = proc.stdout.read(sample_rate * 2 * 20)
        if not block:
            break
        chunks.append(block)
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + err.strip())
    pcm = np.frombuffer(b"".join(chunks), dtype="<i2").astype(np.float32) / 32768.0
    return pcm, err


def note_name(freq_hz):
    if not freq_hz or freq_hz <= 0:
        return "unknown"
    midi = 69.0 + 12.0 * math.log2(freq_hz / 440.0)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return names[int(round(midi)) % 12] + str(int(round(midi)) // 12 - 1)


def analyze(pcm, sample_rate=16000, max_frames=6000, f0_min=75.0, f0_max=330.0,
            min_harmonicity=0.55):
    duration = len(pcm) / float(sample_rate)
    win = int(sample_rate * 0.05)
    hop = int(sample_rate * 0.01)
    if len(pcm) < win:
        raise ValueError("audio too short for analysis")

    total_frames = max(1, (len(pcm) - win) // hop)
    if total_frames > max_frames:
        idx = np.linspace(0, total_frames - 1, max_frames).astype(int)
    else:
        idx = np.arange(total_frames)

    f0_values = []
    harmonicities = []
    centroids = []
    rms_values = []
    peak = 0.0
    window = np.hanning(win)
    freqs = np.fft.rfftfreq(win, 1.0 / sample_rate)
    lag_min = int(sample_rate / f0_max)
    lag_max = int(sample_rate / f0_min)

    for frame_index in idx:
        start = int(frame_index) * hop
        frame = pcm[start:start + win].copy()
        if len(frame) < win:
            break
        peak = max(peak, float(np.max(np.abs(frame))))
        weighted = frame * window
        rms = float(np.sqrt(np.mean(weighted ** 2)))
        rms_values.append(rms)
        if rms < 0.004:
            continue

        # Spectral brightness (spectral centroid).
        mag = np.abs(np.fft.rfft(weighted))
        mag[0] = 0.0
        total_mag = float(np.sum(mag))
        if total_mag > 0:
            centroids.append(float(np.sum(freqs * mag) / total_mag))

        # Pitch by normalised autocorrelation with parabolic interpolation.
        centered = weighted - np.mean(weighted)
        ac = np.correlate(centered, centered, mode="full")[win - 1:]
        if len(ac) <= lag_max or ac[0] <= 0:
            continue
        lag = lag_min + int(np.argmax(ac[lag_min:lag_max + 1]))
        harmonicity = float(ac[lag] / ac[0])
        if harmonicity < min_harmonicity:
            continue
        left, mid, right = ac[lag - 1], ac[lag], ac[lag + 1]
        denominator = left - 2.0 * mid + right
        delta = 0.0 if abs(denominator) < 1e-12 else 0.5 * (left - right) / denominator
        f0 = sample_rate / float(lag + delta)
        if f0_min < f0 < f0_max:
            f0_values.append(f0)
            harmonicities.append(harmonicity)

    rms_array = np.array(rms_values, dtype=np.float64)
    f0_array = np.array(f0_values, dtype=np.float64)
    centroid_array = np.array(centroids, dtype=np.float64)
    positive_rms = rms_array[rms_array > 1e-8]

    def db(value):
        return float(20.0 * math.log10(max(value, 1e-12)))

    metrics = {
        "duration_sec": round(duration, 3),
        "sample_rate": sample_rate,
        "analyzed_frames": int(len(idx)),
        "voiced_frames": int(len(f0_array)),
        "voiced_ratio": round(len(f0_array) / float(max(1, len(idx))), 3),
        "f0_median_hz": round(float(np.median(f0_array)), 1) if len(f0_array) else None,
        "f0_p10_hz": round(float(np.percentile(f0_array, 10)), 1) if len(f0_array) else None,
        "f0_p90_hz": round(float(np.percentile(f0_array, 90)), 1) if len(f0_array) else None,
        "f0_semitone_std": (
            round(float(np.std(12.0 * np.log2(f0_array / np.median(f0_array)))), 2)
            if len(f0_array) else None
        ),
        "harmonicity_median": round(float(np.median(harmonicities)), 3) if harmonicities else None,
        "spectral_centroid_median_hz": round(float(np.median(centroid_array)), 1) if len(centroid_array) else None,
        "rms_db_median": round(db(float(np.median(positive_rms))), 1) if len(positive_rms) else None,
        "rms_db_p10": round(db(float(np.percentile(positive_rms, 10))), 1) if len(positive_rms) else None,
        "rms_db_p90": round(db(float(np.percentile(positive_rms, 90))), 1) if len(positive_rms) else None,
        "peak_db": round(db(peak), 1),
        "silence_ratio_below_minus45db": round(float(np.mean(rms_array < 10 ** (-45 / 20.0))), 3),
    }
    if metrics["f0_median_hz"]:
        metrics["approx_note"] = note_name(metrics["f0_median_hz"])
    return metrics


def interpret(metrics, transcript_chars=None):
    notes = []
    f0 = metrics.get("f0_median_hz")
    if f0 is None:
        notes.append("未稳定检测到基频：可能有强伴奏、噪音或人声占比太低，不能据此判断音调。")
    else:
        if f0 < 165:
            notes.append("基频偏低（约 %s Hz，接近 %s），听感偏中低音。" % (f0, metrics.get("approx_note")))
        elif f0 <= 230:
            notes.append("基频处于中音区（约 %s Hz，接近 %s），常见于自然叙述/口播。" % (f0, metrics.get("approx_note")))
        else:
            notes.append("基频偏高（约 %s Hz，接近 %s），听感偏明亮或高音区。" % (f0, metrics.get("approx_note")))
        semitone_std = metrics.get("f0_semitone_std")
        if semitone_std is not None:
            if semitone_std < 3:
                notes.append("音高起伏较小，语调较平。")
            elif semitone_std < 7:
                notes.append("音高起伏中等，有自然语调变化。")
            else:
                notes.append("音高起伏较大，情绪或重音变化明显。")
    centroid = metrics.get("spectral_centroid_median_hz")
    if centroid is not None:
        if centroid < 1200:
            notes.append("频谱重心偏低，音色偏厚/暗。")
        elif centroid <= 2500:
            notes.append("频谱重心中等，音色较中性。")
        else:
            notes.append("频谱重心偏高，音色偏亮/清晰。")
    if metrics.get("silence_ratio_below_minus45db", 0) < 0.01:
        notes.append("低能量静音段很少，可能有一直存在的伴奏或底噪。")
    if transcript_chars:
        minutes = metrics["duration_sec"] / 60.0
        rate = transcript_chars / max(minutes, 0.01)
        notes.append("转写约 %d 个汉字，折合每分钟约 %d 字；正式配音应按新文案重新计时。" %
                     (transcript_chars, round(rate)))
    notes.append("以上为统计估计，不是声纹鉴定；存在伴奏时基频会被干扰，不能当作精确逐字音高。")
    return notes


def count_chars(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text or ""))


def render_markdown(source, metrics, notes, transcript_chars):
    lines = ["# 声音画像报告", "", "- 源文件：`%s`" % source,
             "- 用途：音色/语调统计估计，非声纹鉴定、非声音复刻", ""]
    lines.append("## 声学指标")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    for key, value in metrics.items():
        lines.append("| %s | %s |" % (key, value))
    lines.append("")
    lines.append("## 解读")
    for note in notes:
        lines.append("- " + note)
    if transcript_chars:
        lines.append("- 转写汉字数：%d" % transcript_chars)
    lines.append("")
    lines.append("## 使用边界")
    lines.append("- 若原片带 BGM/音效，基频与频谱重心会被干扰，不能据此承诺“同一个人”。")
    lines.append("- 替换文案需要重新合成或用户重录；不能把原音频的文件名改掉当作新文案。")
    lines.append("- 任何声音复用都必须先取得声音权利人授权。")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Acoustic profile for voice adaptation")
    parser.add_argument("source", help="video or audio file")
    parser.add_argument("--out", default="", help="output JSON path")
    parser.add_argument("--md", default="", help="output Markdown report path")
    parser.add_argument("--ffmpeg", default="", help="ffmpeg executable path")
    parser.add_argument("--sr", type=int, default=16000, help="analysis sample rate")
    parser.add_argument("--max-frames", type=int, default=6000, help="max sampled frames")
    parser.add_argument("--transcript", default="", help="text file of transcribed speech")
    args = parser.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg or None)
    if not ffmpeg:
        sys.stderr.write("ffmpeg not found. Install ffmpeg or pip install imageio_ffmpeg.\n")
        sys.exit(2)
    if not os.path.exists(args.source):
        sys.stderr.write("source file not found: %s\n" % args.source)
        sys.exit(2)

    pcm, _ = decode_pcm(ffmpeg, args.source, args.sr)
    metrics = analyze(pcm, args.sr, args.max_frames)
    transcript_text = ""
    if args.transcript and os.path.exists(args.transcript):
        transcript_text = open(args.transcript, encoding="utf-8").read()
    transcript_chars = count_chars(transcript_text) if transcript_text else None
    notes = interpret(metrics, transcript_chars)
    result = {
        "source": os.path.abspath(args.source),
        "metrics": metrics,
        "interpretation": notes,
        "transcript_chars": transcript_chars,
        "disclaimer": "Statistical estimate only; no voice cloning, no voiceprint identification.",
    }

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    report = render_markdown(args.source, metrics, notes, transcript_chars)
    if args.md:
        os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as handle:
            handle.write(report)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not args.out and not args.md:
        print("\n" + report)


if __name__ == "__main__":
    main()
