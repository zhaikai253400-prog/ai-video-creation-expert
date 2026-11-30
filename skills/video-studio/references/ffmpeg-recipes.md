# ffmpeg 常用配方

以下命令按 **bash** 写（建议都放进 `build.sh` 用 `bash build.sh` 执行）。macOS 默认 zsh 不会把 `$OUT` 拆成多个参数，直接在 zsh 里粘贴会报 `Unrecognized option`，需改成 `${=OUT}` 或用 bash。

通用导出参数（下文用 `$OUT` 代指）：

```bash
OUT="-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart"
```

样片：加 `-t 10` 只渲前 10 秒，或 `-vf scale=540:-2` 降分辨率。

## 1. 查看信息

```bash
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate -of json in.mp4
```

## 2. 裁切

```bash
# 精确裁切（重编码，切点准）
ffmpeg -ss 00:00:12.5 -to 00:00:18 -i in.mp4 $OUT clip.mp4
# 快速裁切（不重编码，只能切在关键帧，可能偏差）
ffmpeg -ss 12.5 -to 18 -i in.mp4 -c copy clip.mp4
```

## 3. 统一规格（拼接前必做）

```bash
ffmpeg -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30" $OUT norm.mp4
# 无音轨的素材补静音轨，避免拼接失败
ffmpeg -i in.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -shortest -map 0:v -map 1:a $OUT norm.mp4
```

## 4. 拼接

```bash
# 规格完全一致时：concat demuxer
printf "file '%s'\n" 03_work/c1.mp4 03_work/c2.mp4 03_work/c3.mp4 > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy joined.mp4

# 交叉淡化转场（0.5s），offset = 第一段时长 - 0.5
ffmpeg -i a.mp4 -i b.mp4 -filter_complex \
"[0:v][1:v]xfade=transition=fade:duration=0.5:offset=4.5[v];[0:a][1:a]acrossfade=d=0.5[a]" \
-map "[v]" -map "[a]" $OUT out.mp4
# transition 可选：fade wipeleft slideup circleopen dissolve smoothleft zoomin 等
```

## 5. 画幅转换

```bash
# 横转竖：模糊背景填充（画面完整）
ffmpeg -i in.mp4 -filter_complex \
"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5[bg];\
[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2" $OUT out.mp4

# 横转竖：居中裁切（满屏，两侧丢失）；主体不在中间时改 crop 的 x 偏移
ffmpeg -i in.mp4 -vf "crop=ih*9/16:ih,scale=1080:1920" $OUT out.mp4
```

## 6. 变速（含打击镜头速度斜坡）

```bash
# 恒定 2 倍速（atempo 单级范围 0.5~2，超出就串联 atempo=2,atempo=2）
ffmpeg -i in.mp4 -filter_complex "[0:v]setpts=PTS/2[v];[0:a]atempo=2[a]" -map "[v]" -map "[a]" $OUT out.mp4
# 恒定 0.5x 慢动作，插帧更顺滑（较慢）
ffmpeg -i in.mp4 -vf "minterpolate=fps=60,setpts=2*PTS" -an $OUT slow.mp4

# 分段速度斜坡「先慢后快」：0–1s 用 0.5x，1–2s 实速，2–4s 用 2x
ffmpeg -i in.mp4 -filter_complex "[0:v]split=3[v0][v1][v2];[v0]trim=0:1,setpts=2*(PTS-STARTPTS)[s0];[v1]trim=1:2,setpts=PTS-STARTPTS[s1];[v2]trim=2:4,setpts=0.5*(PTS-STARTPTS)[s2];[s0][s1][s2]concat=n=3:v=1:a=0,format=yuv420p[v]" -map "[v]" -an $OUT ramp_slow_fast.mp4

# 分段速度斜坡「快—慢—快」（TM4）：每段输入 1s，输出 0.5s / 2s / 0.5s
ffmpeg -i in.mp4 -filter_complex "[0:v]split=3[a][b][c];[a]trim=0:1,setpts=0.5*(PTS-STARTPTS)[s0];[b]trim=1:2,setpts=2*(PTS-STARTPTS)[s1];[c]trim=2:3,setpts=0.5*(PTS-STARTPTS)[s2];[s0][s1][s2]concat=n=3:v=1:a=0,format=yuv420p[v]" -map "[v]" -an $OUT ramp_fast_slow_fast.mp4

# 连续加速斜坡（指数变速，先慢后快）：v(t)=exp(0.8t)，系数越大加速越猛
ffmpeg -i in.mp4 -vf "setpts='((1-exp(-0.8*T))/0.8)/TB',fps=30,format=yuv420p" -an $OUT ramp_smooth.mp4

# 命中顿帧：在第 30 帧后复制 4 帧（约 0.13s @30fps），再统一时间戳
ffmpeg -i in.mp4 -vf "loop=loop=4:size=1:start=30,setpts=N/FRAME_RATE/TB,format=yuv420p" -an $OUT hitstop.mp4

# 短促震镜：0.15s 内顺受力方向轻抖，放大画布避免黑边
ffmpeg -i in.mp4 -vf "scale=iw*1.06:ih*1.06,crop=iw/1.06:ih/1.06:x='(iw-ow)/2+3*sin(2*PI*t*35)*exp(-8*t)':y='(ih-oh)/2',format=yuv420p" -an $OUT shake.mp4
```

**使用约束**：

- 速度斜坡一律先出 **3 秒样片**确认不糊、不抖、不跳帧，再全量执行；慢镜段可加 `minterpolate` 插帧，但会显著变慢。
- 变速前后帧率统一（推荐 30fps 固定），避免音画错位；恒定倍速可用 `atempo` 跟声轨，斜坡段建议 `-an` 或只保留低频冲击声，别把口播拉长。
- 分段斜坡的 `trim` 时间点按实际素材秒数改；切点优先落在动作中间或速度最低处。
- 手法选择、帧数参考与三档强度分级见 `../../action-choreography/references/camera-impact-motion.md`；转场编号见 `../../cinema-craft/references/transition-masters.md` W7 / TM4。

## 7. 调色

```bash
# 亮度/对比度/饱和度
ffmpeg -i in.mp4 -vf "eq=brightness=0.03:contrast=1.1:saturation=1.2" $OUT out.mp4
# 暖色 / 冷色
ffmpeg -i in.mp4 -vf "colorbalance=rs=0.08:bs=-0.08" $OUT warm.mp4
ffmpeg -i in.mp4 -vf "colorbalance=rs=-0.06:bs=0.08" $OUT cool.mp4
# 套用 LUT
ffmpeg -i in.mp4 -vf "lut3d=look.cube" $OUT out.mp4
# 暗角
ffmpeg -i in.mp4 -vf "vignette=PI/5" $OUT out.mp4
```

## 8. 字幕与文字

```bash
FONT=/System/Library/Fonts/PingFang.ttc
# 烧录 SRT，自定义样式（Alignment=2 底部居中，MarginV 控制离底距离）
ffmpeg -i in.mp4 -vf "subtitles=sub.srt:force_style='FontName=PingFang SC,FontSize=14,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=60'" $OUT out.mp4
# 标题文字，0~3 秒显示
ffmpeg -i in.mp4 -vf "drawtext=fontfile=$FONT:text='新品上市':fontsize=96:fontcolor=white:borderw=4:bordercolor=black:x=(w-tw)/2:y=h*0.2:enable='between(t,0,3)'" $OUT out.mp4
# 外挂软字幕（不烧录）
ffmpeg -i in.mp4 -i sub.srt -c copy -c:s mov_text out.mp4
```

需要逐字出现、关键词变色等复杂样式时写 ASS 字幕文件，用 `subtitles=sub.ass`。

## 9. 叠加：Logo / 水印 / 画中画 / 图片

```bash
# 右上角 Logo，宽 180px，留边 40px
ffmpeg -i in.mp4 -i logo.png -filter_complex "[1:v]scale=180:-1[l];[0:v][l]overlay=W-w-40:40" $OUT out.mp4
# 画中画：右下角小窗
ffmpeg -i main.mp4 -i sub.mp4 -filter_complex "[1:v]scale=iw/3:-1[p];[0:v][p]overlay=W-w-30:H-h-30:shortest=1" $OUT out.mp4
# 图片变视频（Ken Burns 缓慢推近，5 秒）
ffmpeg -loop 1 -i pic.jpg -vf "scale=2160:-2,zoompan=z='min(zoom+0.0015,1.3)':d=150:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30" -t 5 -pix_fmt yuv420p pic.mp4
# 遮盖区域（用户自有素材的水印/敏感信息）
ffmpeg -i in.mp4 -vf "delogo=x=20:y=20:w=200:h=80" $OUT out.mp4
```

### 滚动文字水印（合成前送审样片专用）

交付形态选「样片 / 成品+样片」时才做送审样片（选「成品」直接跳过）；样片与成品同源，只多一层滚动水印，水印文字必须用户输入原文，规则见 `review-sample-gate.md`。**优先用脚本**：自动选字体、用 textfile 避开文字里的逗号/冒号/引号、自动按片长算速度并校验时长与音轨。

```bash
# 用法: 输入成片 水印文字 样片输出 方向(horizontal|vertical|diagonal) 速度(0=按片长自动) 字号 透明度
bash scripts/rolling_watermark.sh "成片.mp4" "样片·禁止外传" "03_work/review-sample/审片样片.mp4" horizontal 0 36 0.55
# 手写等价命令（固定速度示例；文字含特殊字符时不要直接用 text=，改用脚本）
FONT=/System/Library/Fonts/PingFang.ttc
ffmpeg -i 成片.mp4 -vf "drawtext=fontfile=$FONT:text='样片·禁止外传':fontsize=36:fontcolor=white@0.55:box=1:boxcolor=black@0.25:boxborderw=8:x='mod(t*160\,w+tw)-tw':y='h-th-40'" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy 样片.mp4
# 纵向滚动：x='(w-tw)/2':y='mod(t*160\,h+th)-th'；斜向：x 用横向式、y 用纵向式
```

水印不得遮挡或替代画面里的 AI 标识；成品永远不叠水印。

## 10. 音频

```bash
# 去掉原声 / 只提取音频
ffmpeg -i in.mp4 -an -c:v copy mute.mp4
ffmpeg -i in.mp4 -vn -c:a libmp3lame -q:a 2 audio.mp3

# 加 BGM（原声保留，BGM 音量 0.25，循环铺满，结尾 2 秒淡出）；D=视频时长
ffmpeg -i in.mp4 -stream_loop -1 -i bgm.mp3 -filter_complex \
"[1:a]volume=0.25,afade=t=out:st=$((D-2)):d=2[b];[0:a][b]amix=inputs=2:duration=first:dropout_transition=0[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac out.mp4

# 人声出现时 BGM 自动压低（ducking）
ffmpeg -i voice.mp4 -i bgm.mp3 -filter_complex \
"[1:a]volume=0.5[b];[b][0:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=300[bd];[0:a][bd]amix=inputs=2:duration=first[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac out.mp4

# 响度标准化到 -14 LUFS
ffmpeg -i in.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:v copy -c:a aac out.mp4
# 降噪
ffmpeg -i in.mp4 -af "afftdn=nf=-25,highpass=f=80" -c:v copy -c:a aac out.mp4
```

## 11. 删除中间某段（保留 0-10s 和 15s-结尾）

```bash
ffmpeg -i in.mp4 -filter_complex \
"[0:v]trim=0:10,setpts=PTS-STARTPTS[v1];[0:a]atrim=0:10,asetpts=PTS-STARTPTS[a1];\
[0:v]trim=start=15,setpts=PTS-STARTPTS[v2];[0:a]atrim=start=15,asetpts=PTS-STARTPTS[a2];\
[v1][a1][v2][a2]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" $OUT out.mp4
```

## 12. 自动去静音/停顿（口播精剪辅助）

```bash
# 先找出静音区间，再按区间用第 11 条删除
ffmpeg -i in.mp4 -af silencedetect=noise=-35dB:d=0.6 -f null - 2>&1 | grep silence_
```

## 13. 压缩与平台导出

```bash
# 控制体积（如微信 < 25MB）：降 crf 或用两遍码率
ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset slow -c:a aac -b:a 128k -movflags +faststart small.mp4
# GIF 预览
ffmpeg -i in.mp4 -t 5 -vf "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" preview.gif
# 封面图
ffmpeg -ss 3 -i in.mp4 -frames:v 1 -q:v 2 cover.jpg
```

| 平台 | 推荐规格 |
|---|---|
| 抖音/快手/视频号 | 1080×1920，9:16，30fps |
| 小红书 | 1080×1440（3:4）或 1080×1920 |
| B站/YouTube | 1920×1080，16:9，30/60fps |
| 朋友圈 | ≤ 30s 体验最佳 |

## 14. 抽帧给 AI 生成用 / 生成片段对齐

```bash
# 指定时间点抽一帧（作为 frame_to_video 的首帧或 edit_image 的参考）
ffmpeg -ss 00:00:05 -i in.mp4 -frames:v 1 -q:v 2 frame_5s.jpg
# 最后一帧（用于"接着原视频往下生成"）
ffmpeg -sseof -0.5 -i in.mp4 -update 1 -q:v 2 last.jpg
# 第一帧
ffmpeg -i in.mp4 -frames:v 1 -q:v 2 first.jpg
# 图片裁成目标画幅再送去生成（9:16，居中裁切）
ffmpeg -i pic.jpg -vf "crop='trunc(min(iw,ih*9/16)/2)*2':'trunc(min(ih,iw*16/9)/2)*2',scale=1080:1920,setsar=1" pic_9x16.jpg

# 生成片段太短：定格最后一帧补 1.5 秒
ffmpeg -i clip.mp4 -vf "tpad=stop_mode=clone:stop_duration=1.5" -an $OUT clip_pad.mp4
# 生成片段太短：慢放到 1.25 倍时长
ffmpeg -i clip.mp4 -vf "setpts=1.25*PTS" -an $OUT clip_slow.mp4
# 生成片段无音轨：补静音轨（拼接前必做）
ffmpeg -i clip.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -shortest -map 0:v -map 1:a $OUT clip_a.mp4
```

## 15. 常见坑

- 拼接后音画不同步或报错 → 片段规格不统一，先做第 3 条。
- 中文显示方块 → 没指定中文字体。
- `-c copy` 裁切开头黑屏 → 改用重编码裁切。
- 手机竖拍视频方向不对 → 检查 rotation 元数据，新版 ffmpeg 会自动旋转。
- 文件名有空格/中文 → 命令中加引号。
- 滤镜复杂时把 filter_complex 写到文件里用 `-filter_complex_script f.txt`。
