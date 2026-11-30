# 路线 → 依赖判定（环境自检前必做）

> **先判这单要不要在本地碰视频，再决定要不要装 ffmpeg。**
> 老版本两个环境脚本一律把 ffmpeg/ffprobe 标成「必需」，缺了就 `FAIL / exit 1`，不管用户只是写个方案还是真要剪辑成片——这是误伤。本文件是统一口径，两个 `setup_env` 脚本和主流程都按它执行。

## 1. 什么时候判

在 `video-studio/SKILL.md`「先分档」之后、环境自检之前判。判完把结果写在第一次回复里（如「这单按 L1 + local-video 处理，ffmpeg 必需」），写进 `plan.md`「执行路线」栏；后续用户改需求导致路线变化时**重新判、重新检测**。

## 2. 四条路线

| 路线值 | 典型需求 | ffmpeg / ffprobe | 说明 |
|---|---|---|---|
| `plan` | 只写剧本 / 分镜 / 提示词 / 方案与确认，不产出视频文件 | **不需要** | 分镜 lint 仍需 Python 3 + bash |
| `generate` | 只生成图片或视频片段，成片在平台侧完成，本地不合成 | **不需要** | 生成走所选后端工具；若之后要本地看片/抽帧，升为 `local-video` |
| `local-video` | 剪辑、转码、画幅裁切、字幕、音频、抽帧、尾帧交接、切点检查、成片自检 | **必需** | L0 快修、L1 剪辑合成默认就是这条 |
| `full` | 完整制作：生成 + 本地合成成片 + 全套验收 | **必需** | 脚本默认值，拿不准就走这条 |

判定顺序：先看用户这单是否产出本地视频文件 → 再看是否需要本地抽帧/合成/字幕/音频 → 都不需要才是 `plan` / `generate`。**拿不准就往高一档走**（和分档规则一致）。

## 3. 判定后怎么检测

- 调用环境脚本时带路线参数：
  - macOS / Linux / Git Bash / WSL：`bash "${CODEBUDDY_PLUGIN_ROOT}/scripts/setup_env.sh" --check --route <路线值>`
  - Windows PowerShell：`powershell -ExecutionPolicy Bypass -File "${CODEBUDDY_PLUGIN_ROOT}\scripts\setup_env.ps1" -Check -Route <路线值>`
- `plan` / `generate`：缺 ffmpeg 时脚本输出「[不需要] 当前路线不依赖本地视频处理」，**不提示安装、不 FAIL**，继续走路线内该做的事。
- `local-video` / `full`：缺 ffmpeg 时输出「[缺失]（必需：当前路线要做 X）」，先告知用户，确认后才用 `--yes` / `-Yes` 安装；**不静默安装**。
- 路线升级（如 `generate` 中途要合成成片）→ 重新跑检测，缺 ffmpeg 按必需处理，已出的提示词/分镜不因补装依赖而作废。

## 4. 其他依赖不变

- **Python 3**：分镜 lint、字幕检查、节拍脚本需要；缺失只给 `PASS-部分`，不阻断 `plan` / `generate`。
- **bash**：`.sh` 脚本（含分镜 lint）需要；Windows 上即使是 `plan` 路线也要 Git Bash / WSL。
- **whisper / edge-tts / 中文字体**：仍按可选处理，用到才装；字幕路线下中文字体变成必需。

## 5. 红线

- 不许因为「看起来只是生成」就跳过必需检测：只要这单要本地合成、抽帧、尾帧交接或交付自检，ffmpeg 就是必需。
- 不许因为环境脚本报 FAIL 就硬塞安装：`plan` / `generate` 路线下缺 ffmpeg 不算阻断，别让用户白装。
- 安装依赖必须先告知用户并取得同意，不自动静默安装。
