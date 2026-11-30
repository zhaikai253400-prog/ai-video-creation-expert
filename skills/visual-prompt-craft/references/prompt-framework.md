# 提示词逐槽写作框架

本文件是 `visual-prompt-craft` 的精细档参考资料。目标不是背词汇，而是让每个维度都**具体到能被生成模型执行、被用户验收**。

---

## 1. 主体与身份（Subject）

写什么：
- 主体类型（人 / 动物 / 产品 / 建筑 / 抽象物）、数量、相对位置。
- 人物：年龄段、性别、体型、发型、服装材质与颜色、标志性物件。
- 产品：品牌可见元素（有授权才写）、材质、颜色、磨损状态。

错误写法 → 修正：
- ❌「一个女人」→ ✅「一位 30 岁出头的短发女性，深灰色羊毛西装外套，左手腕一只银色机械表」
- ❌「几个人在打架」→ ✅「两名男性：一人穿深色夹克、一人穿米色衬衫，面对面，距离约一米」

规则：
- 身份特征只写一次并在需要跨条复用时**逐字复用同一段**，不要每次换同义词。
- 需要严格保真时用参考图，不要指望文字锁住身份；参考图角色声明见第 12 槽。
- 数量必须写数字，不写「一些」「几个」。

---

## 2. 动作与状态（Action）

写什么：身体姿态、动作阶段、发力方向、视线朝向、结束状态。

动作三阶段（尤其动作戏）：
| 阶段 | 关键词（中 / EN） | 画面表现 |
|---|---|---|
| 预备 | 蓄力、沉肩、后拉、侧身 / anticipation, wind-up, coil | 重心压低，关节微屈，观众知道要出招 |
| 峰值 | 出拳、踢击、格挡、接触瞬间 / contact frame, impact, strike | 手脚伸展到极限，身体线条成一条力线 |
| 收招 | 惯性、回身、踉跄、落地 / follow-through, recovery, stagger | 受击者后仰或侧移，攻击者重心复原 |

错误写法 → 修正：
- ❌「在打斗」→ ✅「他右拳击中对方下颌的瞬间，对方头向后甩、左脚跟离地，攻击者右肩继续前送」
- ❌「走着」→ ✅「她从画面左侧向右侧走过，走到窗前停住，侧脸看向窗外」

---

## 3. 场景与环境（Environment）

写什么：地点类型、时间（清晨/正午/黄昏/夜）、天气、空间结构、关键道具、物件相对位置。

- 室内写清：墙面材质、门窗位置、家具、光源来自哪里。
- 室外写清：地面材质、背景层次、是否有雨/雾/尘、远景是否虚化。
- 动作戏写清：地面是否打滑、可借力的桌椅栏杆、通道宽窄、有没有高低差。

英文常用：`rain-soaked alley`, `neon-lit corridor`, `dusty workshop`, `cramped stairwell`, `rooftop at dusk`, `fluorescent-lit subway car`。

---

## 4. 镜头与景别（Camera / Framing）

| 景别 | 中文写法 | EN | 用在哪 |
|---|---|---|---|
| 大远景 | 人物很小、环境为主 | extreme wide shot, establishing shot | 交代空间与人数 |
| 全景 | 全身入画、脚在画面内 | full shot, wide shot | 动作完整、摔投、走位 |
| 中景 | 腰部以上 | medium shot | 对话、半身动作、持械 |
| 近景 | 胸口以上 | medium close-up | 表情、出手前的预备 |
| 特写 | 局部（拳、脚、眼神、道具） | close-up, insert shot | 命中、物件细节、情绪 |
| 主观视角 | 角色眼睛看出去 | POV shot | 代入、对峙 |

机位高度：平视（`eye level`）、低机位（`low angle`，压迫/英雄感）、俯拍（`high angle`，弱势/全局）、过肩（`over-the-shoulder`，对峙纵深）。

焦段感：`wide-angle lens`（空间大、边缘拉伸）/ `telephoto lens`（压缩背景、主体突出）/ `shallow depth of field`（虚化背景）/ `deep focus`（前后都清晰，动作调度必用）。

---

## 5. 镜头运动（Camera Movement）

**一镜一种运动**。需要多种时拆成多个镜头。

| 中文 | EN | 语义 |
|---|---|---|
| 固定机位 | static / locked-off camera | 让观众看清动作本身（泰拳、硬桥硬马常用） |
| 推近 | dolly in / push in | 强调、逼近情绪 |
| 拉远 | dolly out / pull back | 揭示环境、结束段落 |
| 横摇 | pan | 扫过一排人或空间 |
| 跟随 | tracking shot / follow | 跟着移动主体 |
| 环绕 | orbit / arc shot | 展示主体与环境关系 |
| 手持 | handheld | 紧张、纪实（不要全程滥用） |
| 甩镜 | whip pan | 快速转场、节奏切换 |
| 冲击急推 | snap zoom / crash zoom / punch-in | 命中瞬间的突然逼近（真人小幅，动漫可夸张） |
| 急摇急停 | snap pan, hard stop | 突然转向后立刻停住 |
| 后退跟拍 | retreating tracking shot | 跟随受击者后退 |
| 随动横摇 | follow-through pan | 跟住飞出/落下的主体 |
| 子弹时间环绕 | bullet time orbit | 慢速绕主体，看清路径 |
| 冲击手持 | subtle handheld impact shake | 顺受力方向的短促轻抖 |
| 荷兰角 | slight dutch angle | 失衡、不安 |
| 顶拍 | top-down overhead shot | 群斗格局、坠落 |

**速度词（写在镜头运动之后，一镜一条曲线）**：`slow-motion build then acceleration`（先慢后快）、`speed ramp, fast-slow-fast`（快—慢—快）、`freeze frame on impact`（命中定格）、`hit stop, 4-frame freeze`（顿帧）、`constant real-time speed`（匀速）、`step printing / shutter drag`（抽帧拖影）。

记法：`0.6x 蓄力 0.5s → 1.0x → 1.8x 命中 → 顿 4 帧 → 实速收招`。真人片只用顿帧、短慢镜、小幅震镜；速度线、变形、赛璐璐属于动漫语汇，不能写进真人 AI 短剧。完整手法与三档强度见 `../../action-choreography/references/camera-impact-motion.md`。

视频提示词必须写「结束状态」：`the shot ends with ...` / 「镜头结束时……」，否则结尾容易飘。

---

## 6. 光线（Lighting）

写清：主光方向、软硬、色温、轮廓光、环境光、阴影形状。

| 中文 | EN | 效果 |
|---|---|---|
| 侧逆光、硬光 | hard rim light, backlight | 轮廓分明、对抗感 |
| 柔光、散射 | soft diffused light | 温和、人物采访、产品 |
| 顶光、窄窗光 | top light, window slat light | 压迫、审讯感 |
| 霓虹、混合色温 | neon practicals, mixed color temperature | 赛博/夜景 |
| 烛光、暖色 | candlelight, warm tungsten | 亲密、怀旧 |

反面例子：`光线很好`、`cinematic lighting` 单独出现几乎不提供信息；要写「主光来自画面左前方 45°，硬光，色温约 3200K，人物右后方一道冷色轮廓光」。

---

## 7. 色彩与调性（Color / Grade）

- 写主色 + 对比色 + 饱和度 + 色温倾向：`muted teal and amber`, `desaturated palette`, `high-saturation neon magenta and cyan`。
- 系列镜头复用同一段色板文字，避免逐条漂移。
- 类型差异：真人短剧不要默认赛博霓虹；纪录片倾向低饱和自然色；广告按品牌色走。

---

## 8. 构图（Composition）

- `rule of thirds`（三分法）、`centered composition`（居中，产品/仪式感）、`diagonal composition`（对角，动感）、`frame within a frame`（框中框）、`negative space`（留白）。
- 动作戏用「十字景框」思路：让关键动作点始终在画面中心附近，快切时也看得清。
- 写视线方向：`subject looks toward screen right`，让上下镜头的视线接得上（见 `cinema-craft` 衔接契约）。
- 竖屏要写安全区：主体在画面中间约 70% 区域，顶部和底部留出字幕与平台 UI 空间。

---

## 9. 质感与媒介（Texture / Medium）

`35mm film grain`（胶片颗粒）、`crisp digital, high detail`（数字锐利）、`matte painting`（绘景感）、`watercolor`（水彩）、`claymation`（定格黏土）、`cel shading / anime style`（赛璐璐/动漫）、`photorealistic`（照片写实）、`volumetric fog`（体积雾）。

**类型优先级**：真人 AI 短剧默认写实质感；动漫只在用户要求或类型判定为动漫时使用。

---

## 10. 风格与时代（Style / Period）

写清年代（1990s / contemporary / ancient China）、地域美学（香港武侠、日本黑帮、意大利西部、北欧冷峻）、类型片语汇（noir, wuxia, martial arts comedy, gangster, documentary）。

只借**视觉语法**，不写「复刻某导演某片的具体镜头」，版权红线见 Agent MD。

---

## 11. 情绪与氛围（Mood / Atmosphere）

`tense and restrained`, `melancholic`, `triumphant`, `absurd comedy`, `oppressive silence`。人物表演状态与情绪一致：压抑场景不要咧嘴笑，喜剧动作戏保留痛感反应。

---

## 12. 约束与排除（Constraints / Negatives）

- **先写必须保留项**：`keep the red scarf and the scar above the eyebrow unchanged`。
- **再写排除项**，只排除确实会干扰的元素：`no extra fingers, no extra limbs, no duplicated faces, no text overlay`。
- 参考图角色必须声明：`image 1 = subject identity reference; image 2 = style reference; image 3 = composition reference`。
- **禁止**：`no watermark`, `remove AI label`, `without logo` 等去标识/去版权水印要求。画面干净靠渠道选择，不靠提示词擦除。
- 负向词过多会稀释正向描述；一般控制在 3–8 项。

---

## 参数与提示词一起交付

| 参数 | 怎么定 |
|---|---|
| 画幅 | 人像/竖屏短视频 → 9:16；横屏叙事 → 16:9；方图 → 1:1；宽银幕 → 2.39:1 |
| 尺寸 | 场景锁定确切尺寸时写进提示词，并在生成参数里同步设置 |
| 时长 | 视频未指定用较短默认；动作镜头宁短勿长（一个镜头一件事） |
| 参考图 | 全部带入，说明每张角色；超过工具上限时告知用户，不静默丢弃 |
| 种子/锚点 | 系列一致性靠参考图锚点；没有锚点时文字复用只是弱手段，要如实说明 |

---

## 中英双版本规则

- 用户用中文沟通 → 先写中文版供用户核对，再给英文生成版。
- 英文版保持与中文版**信息等价**：不新增设定、不删掉用户点名的元素。
- 同一段主体描述在多条提示词间逐字复用；风格 token 也要复用。
- 图上文字按用户原文照抄，语言、标点、大小写不改。
