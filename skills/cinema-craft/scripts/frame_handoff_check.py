#!/usr/bin/env python3
"""Frame-handoff helper: pick a stable tail frame and score a tail->head handoff.

Two subcommands:

  pick     Extract candidate frames from the tail of a clip, score sharpness /
           brightness / inter-frame motion, and save the most stable frame
           (preferring one slightly BEFORE the end, because generative video
           tends to drift or smear in its final frames). IMPORTANT: the end is
           the finished shot's cut point, NOT the raw file's physical end.
           Pass --out-point (trim point) and --overlap (transition overlap)
           whenever the raw clip will be trimmed; effective end = out-point
           minus overlap. Without them a warning is emitted and the physical
           file end is used.

  compare  Score a previous-shot tail frame against the next-shot head frame:
           SSIM, per-channel colour shift, brightness / contrast delta,
           sharpness ratio, and edge-energy centroid offset. Prints a
           pass / warn / fail verdict with the numbers behind it.

No scipy / OpenCV required: only numpy + Pillow + ffmpeg.

These numbers are decision support, NOT a substitute for looking at the frames.
Thresholds are heuristics for AI-generated footage; see
references/handoff-control.md for how to read them.
"""

import argparse
import io
import json
import os
import shutil
import subprocess
import sys

try:
    import numpy as np
except ImportError:
    sys.stderr.write("numpy is required: pip install numpy\n")
    sys.exit(2)

try:
    from PIL import Image
except ImportError:
    sys.stderr.write("Pillow is required: pip install pillow\n")
    sys.exit(2)

PNG_SIG = b"\x89PNG\r\n\x1a\n"


# ---------------------------------------------------------------- ffmpeg utils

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


def probe_info(ffmpeg, path):
    """Return {'duration': seconds|None, 'fps': float|None} from ffmpeg stderr."""
    import re
    cmd = [ffmpeg, "-hide_banner", "-i", path, "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    text = proc.stderr or ""
    duration = fps = None
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", text)
    if m:
        h, mnt, sec = m.groups()
        duration = int(h) * 3600 + int(mnt) * 60 + float(sec)
    m = re.search(r"([\d.]+)\s*fps", text)
    if m:
        try:
            fps = float(m.group(1))
        except ValueError:
            fps = None
    return {"duration": duration, "fps": fps}


def read_tail_frames(ffmpeg, clip, window=1.2, end_time=None, max_frames=64):
    """Decode PNG frames from the last `window` seconds before `end_time`.

    `end_time` is measured from the START of the raw clip. When it is None we
    fall back to the physical file end (legacy behaviour). When it is given we
    sample the window ending there — this is the "cut point first, tail frame
    second" rule: if a 4.04s raw clip will be trimmed to 3.5s, the tail frame
    must come from ~3.2s, not from ~3.74s of the raw file, otherwise the next
    shot's head frame is generated from a picture that never appears in the
    finished cut.

    Tries several ffmpeg argument shapes because `-vsync` was removed in
    ffmpeg 9 and older builds may not support `-fps_mode`.
    """
    if end_time is not None:
        start = max(0.0, end_time - window)
        span = max(0.0, end_time - start)
        if span <= 0:
            return []
        variants = [
            ["-ss", "%g" % start, "-i", clip, "-t", "%g" % span,
             "-fps_mode", "passthrough"],
            ["-ss", "%g" % start, "-i", clip, "-t", "%g" % span],
            ["-i", clip, "-ss", "%g" % start, "-t", "%g" % span],
        ]
    else:
        variants = [
            ["-sseof", "-%g" % window, "-i", clip, "-fps_mode", "passthrough"],
            ["-sseof", "-%g" % window, "-i", clip],
            ["-i", clip],
        ]
    raw = b""
    for head in variants:
        cmd = [ffmpeg, "-v", "error"] + head + [
            "-f", "image2pipe", "-vcodec", "png", "-",
        ]
        proc = subprocess.run(cmd, capture_output=True)
        if proc.stdout:
            raw = proc.stdout
            break
    if not raw:
        return []
    parts = raw.split(PNG_SIG)
    frames = []
    for part in parts[1:]:
        chunk = PNG_SIG + part
        try:
            img = Image.open(io.BytesIO(chunk)).convert("RGB")
            frames.append(img)
        except Exception:
            continue
    if len(frames) > max_frames:
        frames = frames[-max_frames:]
    return frames


# --------------------------------------------------------------- image metrics

def _integral(a):
    ii = np.zeros((a.shape[0] + 1, a.shape[1] + 1), dtype=np.float64)
    ii[1:, 1:] = a.cumsum(0).cumsum(1)
    return ii


def box_mean(a, r):
    k = 2 * r + 1
    pad = np.pad(a, ((r, r), (r, r)), mode="edge")
    ii = _integral(pad)
    h, w = a.shape
    s = ii[k:k + h, k:k + w] - ii[0:h, k:k + w] - ii[k:k + h, 0:w] + ii[0:h, 0:w]
    return s / float(k * k)


def to_gray(img, width=512):
    if img.width > width:
        h = max(1, int(round(img.height * width / float(img.width))))
        img = img.resize((width, h), Image.BILINEAR)
    return np.asarray(img.convert("L"), dtype=np.float64)


def to_rgb_small(img, width=512):
    if img.width > width:
        h = max(1, int(round(img.height * width / float(img.width))))
        img = img.resize((width, h), Image.BILINEAR)
    return np.asarray(img.convert("RGB"), dtype=np.float64)


def sharpness(gray):
    """Variance of a 4-neighbour Laplacian; higher = crisper."""
    lap = -4.0 * gray
    lap[1:, :] += gray[:-1, :]
    lap[:-1, :] += gray[1:, :]
    lap[:, 1:] += gray[:, :-1]
    lap[:, :-1] += gray[:, 1:]
    return float(lap.var())


def frame_stats(gray):
    return {
        "luma_mean": float(gray.mean()),
        "contrast": float(gray.std()),
        "sharpness": sharpness(gray.copy()),
    }


def motion_between(a, b):
    """Mean absolute difference on a coarse grid: cheap proxy for movement."""
    if a.shape != b.shape:
        return None
    small_a = a[::4, ::4]
    small_b = b[::4, ::4]
    return float(np.abs(small_a - small_b).mean())


def edge_centroid(rgb):
    """Centroid of gradient energy, in percent of width/height.

    A rough stand-in for "where the action / subject sits in frame".
    """
    gray = rgb.mean(axis=2)
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    mag = np.sqrt(gx * gx + gy * gy)
    thresh = mag.mean() + mag.std()
    weight = np.where(mag >= thresh, mag, 0.0)
    total = weight.sum()
    if total <= 0:
        return 50.0, 50.0, 0.0
    h, w = weight.shape
    ys, xs = np.mgrid[0:h, 0:w]
    cx = float((weight * xs).sum() / total) / max(1, w - 1) * 100.0
    cy = float((weight * ys).sum() / total) / max(1, h - 1) * 100.0
    coverage = float((weight > 0).sum()) / float(h * w) * 100.0
    return cx, cy, coverage


def ssim(a, b, r=4):
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    mu_a = box_mean(a, r)
    mu_b = box_mean(b, r)
    va = box_mean(a * a, r) - mu_a * mu_a
    vb = box_mean(b * b, r) - mu_b * mu_b
    cov = box_mean(a * b, r) - mu_a * mu_b
    num = (2 * mu_a * mu_b + c1) * (2 * cov + c2)
    den = (mu_a * mu_a + mu_b * mu_b + c1) * (va + vb + c2)
    return float((num / np.maximum(den, 1e-9)).mean())


def hist_corr(a, b, bins=16):
    ha, _ = np.histogram(a, bins=bins, range=(0, 255))
    hb, _ = np.histogram(b, bins=bins, range=(0, 255))
    ha = ha.astype(np.float64)
    hb = hb.astype(np.float64)
    ha /= max(1.0, ha.sum())
    hb /= max(1.0, hb.sum())
    va = ha - ha.mean()
    vb = hb - hb.mean()
    den = np.sqrt((va * va).sum() * (vb * vb).sum())
    if den <= 0:
        return 0.0
    return float((va * vb).sum() / den)


# ------------------------------------------------------------------ subcommands

def cmd_pick(args):
    ffmpeg = find_ffmpeg(args.ffmpeg)
    if not ffmpeg:
        sys.stderr.write("ffmpeg not found; pass --ffmpeg\n")
        return 2
    clip = args.clip
    if not os.path.exists(clip):
        sys.stderr.write("clip not found: %s\n" % clip)
        return 2

    info = probe_info(ffmpeg, clip)
    duration = info["duration"]
    fps = info["fps"]

    # ---- effective end: cut point first, tail frame second
    out_point = getattr(args, "out_point", None)
    overlap = getattr(args, "overlap", 0.0) or 0.0
    final_cut = getattr(args, "final_cut", False)
    require_cut = getattr(args, "require_cut_point", False)
    if require_cut and out_point is None and not final_cut:
        sys.stderr.write(
            "cut point not locked: pass --out-point <seconds> (finished "
            "shot's out point) or --final-cut (this clip IS the final cut, "
            "no post-trim). Refusing to pick a tail frame from the raw "
            "physical end — it would be trimmed away and the next shot's "
            "head frame would reference a picture that never appears in "
            "the finished video.\n")
        return 5
    if overlap < 0:
        sys.stderr.write("overlap must be >= 0\n")
        return 2
    if out_point is not None and out_point <= 0:
        sys.stderr.write("out-point must be > 0 seconds\n")
        return 2
    if out_point is not None and duration and out_point > duration + 0.01:
        sys.stderr.write("out-point %.3fs exceeds clip duration %.3fs\n"
                         % (out_point, duration))
        return 2
    effective_end = None
    if out_point is not None:
        effective_end = out_point - overlap
    elif overlap:
        effective_end = (duration - overlap) if duration else None
    if effective_end is not None and effective_end <= 0:
        sys.stderr.write("effective end (out-point minus overlap) must be > 0\n")
        return 2

    frames = read_tail_frames(ffmpeg, clip, window=args.window,
                              end_time=effective_end)
    if not frames:
        sys.stderr.write("no frames decoded from %s\n" % clip)
        return 3
    if not fps:
        fps = len(frames) / args.window if args.window > 0 else 24.0

    grays = [to_gray(f) for f in frames]
    stats = [frame_stats(g) for g in grays]
    motions = [None]
    for i in range(1, len(grays)):
        motions.append(motion_between(grays[i - 1], grays[i]))
    if len(motions) > 1:
        # the first frame has no predecessor; reuse its successor's motion so it
        # does not get an artificial "perfectly stable" bonus
        motions[0] = motions[1]

    sharp_vals = np.array([s["sharpness"] for s in stats])
    mot_vals = np.array([m if m is not None else 0.0 for m in motions])

    sharp_ref = float(np.median(sharp_vals)) or 1.0
    mot_ref = float(np.median(mot_vals)) or 1.0
    n = len(frames)

    candidates = []
    for i, s in enumerate(stats):
        rel_s = s["sharpness"] / sharp_ref
        rel_m = (motions[i] or 0.0) / mot_ref
        # frames near the very end are suspect: models drift / smear there
        tail_offset = (n - 1 - i) / fps if fps else 0.0
        black = s["luma_mean"] < 18
        stability = rel_s - rel_m * 0.8 - (0.6 if black else 0.0)
        candidates.append({
            "index": i,
            "tail_offset_sec": round(tail_offset, 3),
            "luma": round(s["luma_mean"], 1),
            "contrast": round(s["contrast"], 1),
            "sharpness": round(s["sharpness"], 1),
            "sharp_rel": round(rel_s, 2),
            "motion_rel": (round(rel_m, 2) if motions[i] is not None else None),
            "black": black,
            "stability": round(stability, 3),
        })

    usable = [c for c in candidates if not c["black"]] or candidates
    best_stab = max(c["stability"] for c in usable)
    # Among frames that are essentially equally stable, prefer the one closest
    # to the ideal tail offset: close enough to the shot's real ending state,
    # far enough from the last frames where generative models tend to drift.
    pool = [c for c in usable if c["stability"] >= best_stab - args.stability_tol]
    if not pool:
        pool = usable
    best = min(pool, key=lambda c: abs(c["tail_offset_sec"] - args.target_offset))
    if best["black"]:
        bigger = [c for c in pool if not c["black"]]
        if bigger:
            best = min(bigger, key=lambda c: abs(c["tail_offset_sec"] - args.target_offset))

    out_path = args.out or os.path.splitext(clip)[0] + "_end.png"
    chosen = frames[best["index"]]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    chosen.save(out_path, "PNG")

    warnings = []
    if best["black"]:
        warnings.append("选中的帧接近黑场，建议把切点往前挪 0.3-0.5 秒重抽")
    if best["sharp_rel"] < 0.8:
        warnings.append("选中帧清晰度低于本段中位数，肉眼确认是否糊帧")
    if best["tail_offset_sec"] < 0.10:
        warnings.append("可用帧都贴近片尾，模型尾部漂移风险高：优先把切点前移")
    if duration and duration < args.window:
        warnings.append("片段时长短于取样窗口，已退化为全片取样")
    if effective_end is None and duration and final_cut:
        warnings.append("已声明 --final-cut（素材即成片、不裁切）：按物理末尾抽帧。"
                        "若之后又改主意要裁切，本张尾帧作废，下一镜首帧必须重出")
    elif effective_end is None and duration:
        warnings.append("未指定 --out-point 也未声明 --final-cut：按物理末尾抽帧。"
                        "若这条素材后期还要裁切，尾帧会落在被剪掉的画面上，"
                        "下一镜首帧将参考成片里不存在的画面。请剪出工作版、"
                        "传 --out-point，或确认不裁切后传 --final-cut")
    if effective_end is not None and args.window > effective_end:
        warnings.append("取样窗口长于有效出点，已退化为从片头取样")

    chosen_abs = None
    if effective_end is not None:
        chosen_abs = effective_end - best["tail_offset_sec"]
    elif duration:
        chosen_abs = duration - best["tail_offset_sec"]

    result = {
        "clip": clip,
        "duration_sec": round(duration, 2) if duration else None,
        "out_point_sec": out_point,
        "overlap_sec": round(overlap, 3),
        "effective_end_sec": round(effective_end, 3) if effective_end is not None else None,
        "offset_basis": ("effective_end" if effective_end is not None
                         else "physical_end"),
        "chosen_abs_time_sec": round(chosen_abs, 3) if chosen_abs is not None else None,
        "sampled_frames": n,
        "approx_fps": round(fps, 1),
        "chosen_index": best["index"],
        "chosen_tail_offset_sec": best["tail_offset_sec"],
        "out": out_path,
        "candidates": candidates,
        "warnings": warnings,
    }
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)

    print("clip        : %s" % clip)
    print("duration    : %s s, sampled %d frames (~%.1f fps)"
          % (result["duration_sec"], n, fps))
    if effective_end is not None:
        print("cut point   : out-point %s s - overlap %.3f s = effective end %.3f s"
              % (out_point if out_point is not None else "physical end",
                 overlap, effective_end))
        print("chosen      : frame #%d (%.2fs before EFFECTIVE end; "
              "≈%.3fs in the raw clip)"
              % (best["index"], best["tail_offset_sec"], chosen_abs))
    else:
        print("cut point   : NOT SET — sampling from the physical file end")
        print("chosen      : frame #%d (%.2fs before the real last frame)"
              % (best["index"], best["tail_offset_sec"]))
    print("saved to    : %s" % out_path)
    print("")
    print("  idx  tail_s   luma  contrast  sharp  sharp_rel  motion_rel  stability")
    for c in candidates[-8:]:
        print("  %3d  %6.2f  %5.1f  %8.1f  %5.1f  %9.2f  %10s  %9.2f"
              % (c["index"], c["tail_offset_sec"], c["luma"], c["contrast"],
                 c["sharpness"], c["sharp_rel"],
                 ("%.2f" % c["motion_rel"]) if c["motion_rel"] is not None else "-",
                 c["stability"]))
    if warnings:
        print("")
        for w in warnings:
            print("! %s" % w)
    print("")
    print("下一步：把这张图当 B 镜首帧的主参考传入，而不是只用文字描述。")
    return 0


def cmd_compare(args):
    for path in (args.a, args.b):
        if not os.path.exists(path):
            sys.stderr.write("image not found: %s\n" % path)
            return 2

    img_a = Image.open(args.a).convert("RGB")
    img_b = Image.open(args.b).convert("RGB")

    size_note = None
    if img_a.size != img_b.size:
        size_note = ("尺寸不一致：A %dx%d / B %dx%d，B 已缩放后比较；"
                     "交付前应统一画幅与分辨率"
                     % (img_a.size[0], img_a.size[1], img_b.size[0], img_b.size[1]))
        img_b = img_b.resize(img_a.size, Image.BILINEAR)

    gray_a = to_gray(img_a)
    gray_b = to_gray(img_b)
    if gray_a.shape != gray_b.shape:
        img_b = img_b.resize(img_a.size, Image.BILINEAR)
        gray_b = to_gray(img_b)

    rgb_a = to_rgb_small(img_a)
    rgb_b = to_rgb_small(img_b)

    ssim_val = ssim(gray_a, gray_b)
    color_delta = [float(abs(rgb_a[:, :, c].mean() - rgb_b[:, :, c].mean()))
                   for c in range(3)]
    color_max = max(color_delta)
    luma_delta = abs(float(gray_a.mean()) - float(gray_b.mean()))
    luma_pct = luma_delta / 255.0 * 100.0
    contrast_a = float(gray_a.std())
    contrast_b = float(gray_b.std())
    sharp_a = sharpness(gray_a.copy())
    sharp_b = sharpness(gray_b.copy())
    sharp_ratio = sharp_b / sharp_a if sharp_a > 0 else 0.0
    hist = hist_corr(gray_a, gray_b)
    ax, ay, acov = edge_centroid(rgb_a)
    bx, by, bcov = edge_centroid(rgb_b)
    centroid_offset = float(np.hypot(bx - ax, by - ay))

    mode = args.mode
    if mode == "auto":
        # sustained movement legitimately lowers SSIM; judge by centroid drift
        mode = "motion" if centroid_offset > 12.0 else "static"

    if mode == "static":
        pass_ssim = 0.80
        warn_ssim = 0.66
        max_color = 12.0
        max_luma_pct = 8.0
        max_centroid = 10.0
    else:
        pass_ssim = 0.62
        warn_ssim = 0.48
        max_color = 16.0
        max_luma_pct = 12.0
        max_centroid = 14.0

    problems = []
    if ssim_val < warn_ssim:
        problems.append("结构相似度 %.2f 低于 %.2f" % (ssim_val, warn_ssim))
    if color_max > max_color:
        problems.append("单通道色差 %.1f 超过 %.0f（色温/影调跳）"
                        % (color_max, max_color))
    if luma_pct > max_luma_pct:
        problems.append("亮度差 %.1f%% 超过 %.0f%%" % (luma_pct, max_luma_pct))
    if sharp_ratio and (sharp_ratio < 0.55 or sharp_ratio > 1.8):
        problems.append("清晰度比 %.2f 异常（可能一边是糊帧或过锐）" % sharp_ratio)
    if centroid_offset > max_centroid:
        problems.append("主体重心偏移 %.1f%% 超过 %.0f%%（人物/动作位置跳）"
                        % (centroid_offset, max_centroid))
    if hist < 0.55:
        problems.append("灰度分布相关性 %.2f 偏低（明暗结构变了）" % hist)

    # Verdict logic: structure and subject position are hard; colour alone is
    # usually fixable by grading, so it only downgrades to WARN.
    hard_fail = (
        ssim_val < warn_ssim
        or centroid_offset > max_centroid
        or (ssim_val < pass_ssim and color_max > max_color)
        or len(problems) >= 3
    )
    if not problems:
        verdict = "PASS"
        verdict_cn = "通过：可以作为接续帧，仍要看一眼确认"
    elif hard_fail:
        verdict = "FAIL"
        verdict_cn = "不通过：重出 B 镜首帧（带 A 尾帧作主参考），别用转场/模糊盖"
    else:
        verdict = "WARN"
        verdict_cn = "警告：可修。先按最小改动调（重出首帧 / 统一调色），不要直接重生成整镜"

    result = {
        "a": args.a, "b": args.b, "mode": mode,
        "ssim": round(ssim_val, 4),
        "color_delta_rgb": [round(v, 2) for v in color_delta],
        "luma_delta": round(luma_delta, 2),
        "luma_pct": round(luma_pct, 2),
        "contrast": [round(contrast_a, 2), round(contrast_b, 2)],
        "sharpness": [round(sharp_a, 1), round(sharp_b, 1)],
        "sharp_ratio": round(sharp_ratio, 3),
        "hist_corr": round(hist, 3),
        "centroid_a": [round(ax, 1), round(ay, 1)],
        "centroid_b": [round(bx, 1), round(by, 1)],
        "centroid_offset": round(centroid_offset, 2),
        "coverage": [round(acov, 1), round(bcov, 1)],
        "size_note": size_note,
        "thresholds": {
            "pass_ssim": pass_ssim, "warn_ssim": warn_ssim,
            "max_color": max_color, "max_luma_pct": max_luma_pct,
            "max_centroid": max_centroid,
        },
        "problems": problems,
        "verdict": verdict,
        "verdict_cn": verdict_cn,
    }
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)

    print("A (上一镜尾帧) : %s" % args.a)
    print("B (本镜首帧)   : %s" % args.b)
    print("判定模式       : %s（auto 依据主体偏移推断）" % mode)
    print("")
    print("  SSIM            : %.4f   (pass>=%.2f / warn>=%.2f)"
          % (ssim_val, pass_ssim, warn_ssim))
    print("  色差 RGB        : %.1f / %.1f / %.1f   (上限 %.0f)"
          % (color_delta[0], color_delta[1], color_delta[2], max_color))
    print("  亮度差          : %.1f%%   (上限 %.0f%%)" % (luma_pct, max_luma_pct))
    print("  对比度 A/B      : %.1f / %.1f" % (contrast_a, contrast_b))
    print("  清晰度比 B/A    : %.2f" % sharp_ratio)
    print("  灰度分布相关    : %.2f" % hist)
    print("  主体重心 A      : (%.1f%%, %.1f%%)" % (ax, ay))
    print("  主体重心 B      : (%.1f%%, %.1f%%)" % (bx, by))
    print("  重心偏移        : %.1f%%   (上限 %.0f%%)"
          % (centroid_offset, max_centroid))
    if size_note:
        print("")
        print("! %s" % size_note)
    if problems:
        print("")
        for p in problems:
            print("x %s" % p)
    print("")
    print("结论：%s（%s）" % (verdict, verdict_cn))
    print("")
    print("把这一行抄进 03_work/frame-handoff.md 的「量化比对」栏。")
    return 0 if verdict == "PASS" else (1 if verdict == "WARN" else 4)


def main():
    ap = argparse.ArgumentParser(
        description="Tail-frame picker and head/tail handoff scorer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("pick", help="pick a stable tail frame from a clip")
    p1.add_argument("--clip", required=True)
    p1.add_argument("--out", help="output PNG (default <clip>_end.png)")
    p1.add_argument("--window", type=float, default=1.2,
                    help="seconds to sample before the end (default 1.2)")
    p1.add_argument("--target-offset", type=float, default=0.30,
                    help="ideal distance from the effective end, in seconds "
                         "(default 0.30: close to the ending state, clear of "
                         "the drifting final frames)")
    p1.add_argument("--out-point", type=float, default=None,
                    help="cut point in seconds: the finished shot's out point. "
                         "Sample the tail window ending HERE, not at the raw "
                         "file's physical end. Required when the raw clip will "
                         "be trimmed before delivery")
    p1.add_argument("--overlap", type=float, default=0.0,
                    help="transition overlap in seconds (default 0). Effective "
                         "end = out-point minus overlap; the tail frame must "
                         "land OUTSIDE the fade/dissolve overlap region")
    p1.add_argument("--final-cut", action="store_true",
                    help="declare that --clip IS the final cut (no post-trim); "
                         "allows picking from the physical end. If you later "
                         "trim it, the tail frame is invalidated")
    p1.add_argument("--require-cut-point", action="store_true",
                    help="hard gate: refuse to pick unless --out-point or "
                         "--final-cut is given (exit 5). Used by tail_to_head.py")
    p1.add_argument("--stability-tol", type=float, default=0.15,
                    help="stability tolerance when choosing among frames "
                         "(default 0.15)")
    p1.add_argument("--json", help="write a JSON report here")
    p1.add_argument("--ffmpeg", help="explicit ffmpeg path")
    p1.set_defaults(func=cmd_pick)

    p2 = sub.add_parser("compare", help="score a tail frame against a head frame")
    p2.add_argument("--a", required=True, help="previous shot tail frame")
    p2.add_argument("--b", required=True, help="next shot head frame")
    p2.add_argument("--mode", choices=["auto", "static", "motion"], default="auto")
    p2.add_argument("--json", help="write a JSON report here")
    p2.set_defaults(func=cmd_compare)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
