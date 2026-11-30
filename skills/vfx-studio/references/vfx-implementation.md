# 特效落地实现（VFX Implementation）

> 从「选了 A3 蓄力光球」到「真的出现在成片里」的全部做法。
> 配 `vfx-catalog.md` 的路线标记使用；命令里的 `in.mp4` / `out.mp4` 换成订单目录里的实际路径。
> 所有命令写进 `03_work/build.sh`，改稿时改参数重跑，不要每次临场拼。

---

## 1. 三条路线决策表

| 判断条件 | 选 | 理由 |
|---|---|---|
| 特效必须长在主体身上（光从手里发出、身体碎成粒子、变身） | **A** AI 生成 | 图层叠加做不出与形体的真实交互 |
| 特效在主体之外（光晕、粒子、速度线、胶片质感、扫描线） | **B** 后期叠加 | 免费、参数可控、零漂移 |
| 造型/几何关系要精确（法阵、冲击波、缩放冲击、同机位换装） | **C** 静帧动效 | 先出锚点图定死造型，再只让一层动 |
| 时间/空间类（冻结、子弹时间、空间折叠） | **C 优先，A 备选** | AI 生成环绕/冻结极易变形，方案里写明近似 |
| 任何文字、Logo、HUD | **B，且只能 B** | AI 生成文字必出乱码 |

**组合最稳的套路**：A 生成主体效果 → B 叠 C4 辉光 / B6 光尘 → C 补一次 E5 缩放冲击。这三层分别对应「发生了什么」「看起来多亮」「节奏重音」，互不干扰。

---

## 2. A 路线：生成提示词公式

```
[景别 / 机位] + [主体姿势与起始状态]
+ [特效起始] → [过程：方向、速度、与主体的交互、形状逻辑] → [结束状态]
+ [光源方向与颜色] + [主色 / 点缀色] + [背景与层次]
+ [必须保持不变的东西：脸、服装、构图、画幅]
```

**首帧锚定规则（魔法类必做）**：首帧里角色必须**已经是施法姿势，且已有微弱能量**，模型才会从这里向外构建。若首帧是「角色垂手站着」，模型得凭空发明手势和特效，手指与效果都会崩。

**三条完整示例**

1. 蓄力光球（A3 + C4）
`中近景，角色双手抬至胸前、掌心已有微弱青金色光点，细小光粒从四周缓慢向掌心汇聚，光球半径逐渐增大、内部有流动纹路，亮度持续升高但在过曝前一帧停止，侧后方冷光勾出发梢边缘，青蓝主调 + 金橙点缀，背景虚化的殿门，脸部造型与服装保持不变`

2. 粒子消散（B1，首尾帧生视频）
`首帧：角色正面站立的完整实体；尾帧：黑背景上稀疏发光粒子点。过程：主体自边缘开始碎成细小发光粒子，靠近镜头的粒子大而亮、远处细而暗，缓慢向画面右上方飘散，粒子层与背景运动速度不同，青金光，结束时只剩稀疏光点`

3. 冲击波（E1，短镜头）
`全景，命中点先出现一圈极细的亮环，亮环在 0.3 秒内快速向外扩张并变淡，同时碎块沿冲击方向飞散、大小不一且带旋转，随后尘土自地面扬起，侧逆光，暖橙主色，背景建筑保持不动`

**A 路线红线**：一镜一种主效果；不写工作室/流派/片名；不堆 `epic VFX / 8k / masterpiece`；不确定就先出首帧锚点图给用户确认，再生成视频。

---

## 3. B 路线：混合模式对照（选错就发灰）

| 模式 | 数学行为 | 适合 | 典型误用 |
|---|---|---|---|
| `screen` | 只加不减，永远变亮 | **光效默认**：辉光、漏光、粒子、光柱、闪电 | 用在 Normal 上会整体蒙灰 |
| `addition` | 直接相加 | 极亮的爆点、能量束核心 | 容易过曝，先降 `all_opacity` |
| `overlay` / `softlight` | 中间调影响最大，高光暗部衰减 | 颗粒、质感、网点 | 拿去叠光会太弱 |
| `multiply` | 只减不加 | 阴影、暗角、遮罩 | 叠光效会变黑 |
| `lighten` | 取较亮者 | 只提亮局部 | 全屏用会丢层次 |
| `difference` | 差值 | 负片闪帧 G 类 | 常态使用会毁画面 |

**铁律**：光只做加法。所有 C 类（光与氛围）优先 `screen`，opacity 从 0.3 起调，别一次给满。

---

## 4. B/C 路线：ffmpeg 配方

> 本机 `ffmpeg` 不在 PATH 时，先取内置可执行文件路径（见 §6），把命令里的 `ffmpeg` 换成该路径，或先 `export PATH`。

### 4.1 辉光 / Bloom（C4）

```bash
# 原理：复制一层 → 提对比压暗部 → 高斯模糊 → screen 叠回；暗部接近 0，叠加后不受影响
ffmpeg -i in.mp4 -filter_complex \
"[0:v]split=2[base][g];[g]eq=contrast=1.6:brightness=-0.25,gblur=sigma=12[blur];\
[base][blur]blend=all_mode=screen:all_opacity=0.35[out]" \
-map "[out]" -c:v libx264 -crf 18 out.mp4
```

### 4.2 漏光 / 光效素材层（C6、H2、B3–B6）

```bash
# 素材需与主体同尺寸；黑底素材用 screen，带 alpha 的用 overlay
ffmpeg -i in.mp4 -i leak.mp4 -filter_complex \
"[1:v]scale=1080:1920,setsar=1[p];[0:v][p]blend=all_mode=screen:all_opacity=0.5:shortest=1[out]" \
-map "[out]" -c:v libx264 -crf 18 out.mp4
```

```bash
# 带 alpha 的粒子/花瓣素材，用 overlay 并可整体降透明度
ffmpeg -i in.mp4 -i particles.mov -filter_complex \
"[1:v]scale=1080:1920,format=rgba,colorchannelmixer=aa=0.7[p];\
[0:v][p]overlay=0:0:shortest=1[out]" \
-map "[out]" -c:v libx264 -crf 18 out.mp4
```

### 4.3 闪白 / 色块 Flash（C3、G8）

```bash
# 在 t=5.00~5.13 插入半透明白层；改 between 的区间对准切点或重拍
ffmpeg -i in.mp4 -f lavfi -i "color=c=white@0.85:s=1080x1920:r=30" -filter_complex \
"[0:v][1:v]overlay=enable='between(t,5,5.13)'[out]" \
-map "[out]" -shortest -c:v libx264 -crf 18 out.mp4
```

若 lavfi 颜色不支持 `@0.85`，改成 `color=c=white:s=...:r=30,format=rgba,colorchannelmixer=aa=0.85`。

### 4.4 色差 / Glitch（G1、G2）

```bash
# 静态色差
ffmpeg -i in.mp4 -vf "rgbashift=rh=3:bh=-3" -c:v libx264 -crf 18 out.mp4
# 周期性脉动（每 0.4s 出现 0.12s 强色差）
ffmpeg -i in.mp4 -vf "rgbashift=rh=5:bh=-5:enable='lt(mod(t,0.4),0.12)'" -c:v libx264 -crf 18 out.mp4
# 每 3 秒出现 0.15 秒的数据损坏（只在短暂窗口启用，别全片开）
ffmpeg -i in.mp4 -vf \
"noise=c0s=20:c0f=t:enable='lt(mod(t,3),0.15)',rgbashift=rh=4:bh=-4:enable='lt(mod(t,3),0.15)'" \
-c:v libx264 -crf 18 out.mp4
```

⚠️ **实测坑（ffmpeg 9.0.2）**：`rgbashift` / `chromashift` 的位移参数只接受**整数**，写 `rh='5*sin(t*8)'` 会报 `Undefined constant or missing '('`。只有 `enable` 支持 `t` 时间表达式。想要连续渐变，就用几档不同静态位移 + 不同的 `enable` 窗口分段启用，别写数学表达式。

### 4.5 VHS / CRT / 颗粒（G3、G4、G5）

```bash
ffmpeg -i in.mp4 -vf \
"eq=saturation=1.3:contrast=1.08:brightness=-0.02,chromashift=cbh=3:crh=-3,\
rgbashift=rh=2:bh=-2,drawgrid=w=iw:h=2:t=1:c=black@0.25,\
noise=c0s=8:c0f=t,curves=preset=vintage,vignette=PI/5" \
-c:v libx264 -crf 18 out.mp4
```

颗粒要「暗部明显、亮部干净」：把噪点层用 `overlay`/`softlight` 混合而不是直接铺满，并按亮度调不透明度。G 类是整段风格，别在单镜里忽有忽无。

### 4.6 拖影 / 残像（A8、F7）

```bash
# 3 帧加权拖影
ffmpeg -i in.mp4 -vf "tmix=frames=3:weights='1 0.5 0.25'" -c:v libx264 -crf 18 out.mp4
# 慢镜（setpts 2 倍时长，音频另按 atempo 处理）
ffmpeg -i in.mp4 -vf "setpts=2*PTS" -c:v libx264 -crf 18 out.mp4
# 倒放（F3，碎片回聚/雨滴上升）
ffmpeg -i in.mp4 -vf "reverse" -c:v libx264 -crf 18 out.mp4
```

### 4.7 缩放冲击 / 静帧动效（E5、H7、C8）

```bash
# 单张高质量静帧做 0.4s 急推（12 帧 @30fps）
ffmpeg -loop 1 -i frame.png -vf \
"zoompan=z='min(zoom+0.05,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=12:s=1080x1920:fps=30" \
-t 0.4 -c:v libx264 -crf 18 out.mp4
```

视频段要做冲击，先 `trim` 裁出该段单独处理，再用 `concat` 拼回；不要对整段视频直接套 `zoompan`。

### 4.8 转场（H 类，配合 `transition-playbook.md`）

```bash
# offset = 前一片段时长 - duration
ffmpeg -i a.mp4 -i b.mp4 -filter_complex \
"[0:v][1:v]xfade=transition=fadewhite:duration=0.3:offset=2.7[out]" \
-map "[out]" -c:v libx264 -crf 18 out.mp4
```

常用 `xfade` 值：`fade` 叠化、`fadewhite` 闪白、`fadeblack` 闪黑、`wipeleft` / `wiperight` 划像、`slideup` 推移、`circleopen` 圆形展开、`dissolve` 溶解。要求两路输入分辨率、帧率、像素格式一致，先统一规格再转场。

### 4.9 屏幕震动（E4，幅度 2–5px，≤6 帧）

```bash
# 先留边再裁，避免位移越界
ffmpeg -i in.mp4 -vf \
"pad=iw+10:ih+10:5:5:color=black,crop=iw-10:ih-10:x='5+3*sin(t*80)':y='5+2*cos(t*80)'" \
-c:v libx264 -crf 18 out.mp4
```

震动要只在命中瞬间生效：把该段 `trim` 出来处理再拼回，别让整条片子一直抖。

---

## 5. 强度与时长纪律

| 类型 | 单次时长 | 全片次数 |
|---|---|---|
| 冲击类（E、H 转场爆点、C3 闪白） | 0.1–1.5s | ≤3 次主爆点 |
| 主体能力类（A） | 1–3s | 每个大招 1 次 |
| 氛围层（B3–B6、C2、C7） | 可跨镜常驻 | 1 层为主，最多 2 层 |
| 质感类（G） | 整段或整个段落 | 段落级统一 |

- 特效峰值对齐**音乐重拍或动作顶点**，先定切点再定时长。
- 竖屏底部 15% 是平台 UI 区，特效与花字都不进；文字避开脸。
- 同一片主特效 ≤3 类；调色统一之后再叠特效，避免各片段亮度不一致。

---

## 6. 本机环境（Windows 实测）

```bash
# ffmpeg 不在 PATH 时，取 Python 内置的 ffmpeg 可执行文件
python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
# 例：C:\Users\...\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe
```

- 把它赋给变量：`FF=$(python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")`，后续用 `"$FF" -i ...`。
- 该包通常**不带 ffprobe**；要读元数据可用 `ffmpeg -i in.mp4`（信息打在 stderr）或 OpenCV：`cv2.VideoCapture(path).get(...)`。
- 拆片、抽帧、帧差与光流在无 ffmpeg 时的完整 OpenCV 备选方案见 `../../video-studio/references/reference-deconstruction.md`。
- `.sh` 脚本在 Windows 用 Git Bash 执行；滤镜里的 Windows 路径用正斜杠并转义盘符冒号（`C\\:/...`），字体优先用 `fontname=`。

---

## 7. 自检清单（交付前逐项过）

- [ ] 抽 5–10 帧看：特效有没有盖住脸、字幕、底部安全区。
- [ ] 逐帧看峰值帧：有没有闪烁、跳帧、边缘黑边、粒子密度突变。
- [ ] 检查强度一致性：同一效果在不同镜头里的亮度/颜色是否统一。
- [ ] 检查时长：冲击类是否 ≤1.5s、是否对齐重拍。
- [ ] 检查风格：G 类质感是否整段统一，有没有单镜忽有忽无。
- [ ] 检查文字：有没有 AI 生成的乱码字，文字是否都是后期烧录。
- [ ] 规格复核：画幅、帧率、音轨、响度（`video-studio/scripts/check.sh`）。
- [ ] 与 `plan.md` 的特效栏逐项对照，列出哪些效果改了路线或没做到——**不编造自检结果**。
