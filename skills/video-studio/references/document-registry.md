# 项目文档登记规范（每类一份，互不混写）

> 本文件是视频项目**目录与文档的唯一登记处**。凡开工建目录、写方案、写分镜、写提示词、写验收记录，先读本文件；其它文档只讲各自做法，不另立目录规范。
> 原则一句话：**一个关注点一份文档，正文只写一份，别处只写引用。** 需求没用到的文档不要预建空文件，但一旦产生该产物，就必须落在下面规定的路径里。

---

## 1. 两条硬规矩

1. **不混写**：需求、剧本、故事圣经、资产圣经、方案、场景脚本、分镜、提示词、衔接卡、场景对齐、尾帧交接、生成留痕、确认记录、验收结论、交付说明，各自独立成文。`plan.md` 只写决策与引用（例：「衔接卡见 `03_work/continuity-cards.md` C07」「提示词见 `03_work/prompts/sh07_prompt_v1.md`」），不复制别处正文。
2. **不覆盖已确认版本**：用户已点头的文档要改，先复制成 `v2`（或文件名带 `_v2`），在文件头写「改了什么 / 依据谁的意见 / 日期」，**流程文档旧版永久留档**。四类生成产物同样不覆盖：图片 / 视频片段 / 成片 / 提示词单改稿后出新版本（`_v2` / 「第 2 版」），不许同名重写；但**生成产物旧版不是永久留着**——新版本经用户明确确认、依赖检查通过后按 `generated-file-cleanup.md` 删除旧版文件与画布旧节点，登记行保留旧版记录并写清理结论（图片细则见分册 `image-version-cleanup.md`）。

---

## 2. 标准目录树

```text
<订单名>_<日期>/
├── 目录说明.md                 中文导览（英文路径↔中文含义、红线提示），开工即建，按本单实际填写；每项带可点开的 ./ 相对链接
├── 00_source/                 原始素材（只读，复制或软链进来，永不改写）
├── 01_reference/              参考片与反推证据
│   ├── keyframes/             抽帧图（切点五帧、每镜代表帧、长镜首中尾）
│   ├── shots.csv              切镜/时长/镜号索引
│   ├── deconstruction.md      参考片七维拆解（画面/动作/道具/服装/运镜速度/特效/提示词）
│   └── reverse-prompt.md      图片/视频反推提示词结果（证据帧 + 12 槽 + 中英双版本 + 置信度）
├── 02_assets/                 可复用素材
│   ├── music/                 音乐素材与授权证据（bgm_*.wav/mp3、rights.md、evidence/）
│   ├── logo/  fonts/         标识、字体
│   └── generated/             AI 生成的静帧与视频片段
│       ├── character-look.md  定妆图登记表（角色/文件/版本/确认/用途）
│       ├── scene-plates.md    场景图登记表（场号/场景ID/容器分区/文件/版本/确认）
│       ├── prop-plates.md     道具图登记表（道具ID/文件/版本/确认/出现镜头）
│       └── provenance.md      每个产物的渠道、档位、授权状态、生成时间
├── 03_work/                   过程文档与中间文件
│   ├── prompts/               每镜提示词单：shNN_prompt_vN.md
│   ├── build.sh               实际执行的成片命令（改稿改参数重跑）
│   ├── review-sample/         合成前送审样片（带滚动水印，中文名含「样片」，不进交付包）
│   ├── confirmations.md       每次门禁的提问、选项、用户答复与版本（含水印文字原文、交付确认 A/B/C）
│   ├── continuity-cards.md    每对相邻镜头的衔接卡 Cxx（生成前）
│   ├── continuity-check.md    成片后切点十维验收结论
│   ├── frame-handoff.md       尾帧→下一镜首帧链式交接记录
│   ├── scene-align.md         剧本场头 ↔ 场景卡/图 ↔ 分镜镜号三方对齐
│   ├── dialogue-plan.md       逐镜对白口径、口型策略代码、配音与字幕来源
│   ├── music/                 配乐一套：score-curve.md / music-cue-sheet.csv+.md / mix-hierarchy.md / cue-check.md / mix-check.md
│   ├── progress.md            每镜生成任务编号/版本/状态（续跑用，编号不展示给用户）
│   ├── libtv-audit.md         已有 LibTV 项目/产出的只读六层检查报告（仅检查类请求）
│   ├── epNN.srt               从分镜生成的字幕（不手写时间轴）
│   ├── delivery-check.md      交付前自检清单与结论
│   ├── delivery-scorecard.md  成片评分卡（各关卡结论汇总 + 交付许可，见 delivery-scorecard.md）
│   ├── retrospective.md       交付后复盘（用户意见原文 + 分类定因 + 回流去向，见 retrospective-loop.md）
├── 04_output/                 交付物
│   ├── <订单名>_v<版本>_<画幅>.mp4         技术名版本（脚本续跑用）
│   ├── <中文订单名>_第<版本>版_<画幅>.mp4  中文名副本（给客户，内容相同）
│   ├── <中文订单名>_第<版本>版_<画幅>_封面.jpg
│   └── delivery-note.md       交付说明（通篇中文：成片规格、分段/伪一镜等形态、合规声明、未做项）
├── brief.md                   需求单（L1 起）
├── screenplay.md              剧本（L3 有故事时）
├── story-bible.md             故事圣经：人物弧、伏笔、SF→N 映射（L3）
├── plan.md                    制作方案：决策与引用（L1 起，L1 精简版）
├── asset-bible.md             资产圣经：人物卡/场景卡/道具卡/风格卡（L2/L3）
├── script.md                  场景脚本（L2/L3，生成前确认）
└── storyboard/                分镜脚本 epNN.md（剧情按集、单条片按 main.md）
```

> `story-bible.md`（故事层：讲什么）与 `asset-bible.md`（画面层：长什么样）必须分开；`script.md`（一条片拍什么）与 `storyboard/`（逐镜怎么拍）必须分开；`continuity-cards.md`（生成前约定）与 `continuity-check.md`（成片后验收）必须分开。

---

## 3. 文档登记表

「必要档位」里的「条件」表示命中该情形才需要，没命中就不要建空文件。

| 文档 | 写什么 | 必要档位 | 模板 / 规则来源 | 确认门禁 |
|---|---|---|---|---|
| `brief.md` | 需求 11 项、类型、画幅、生成清晰度档位与用户答复、成片分辨率、时长、参考素材、禁止项 | L1/L2/L3 | `video-studio/SKILL.md` 第 1 步 / `brief-template.md` / `../../miora-video-generation/references/resolution-selection.md` | 关键项缺失时一次集中问；生成清晰度未指定必须三选一，不默认 480P |
| `screenplay.md` | 分场剧本 + 手法选择说明 | L3（有故事） | `screenplay-studio/references/script-format-quality.md` | **剧本确认**，未过不写方案 |
| `story-bible.md` | 人物弧、伏笔登记、结构 SF→N 映射 | L3（有故事） | `screenplay-studio/` 六步法 | 随剧本确认 |
| `plan.md` | 类型/风格/结构/转场配比/长镜/特效/合规/替代方案决策；**只写决策与引用** | L1/L2/L3 | `video-studio/SKILL.md` 第 2 步 / `references/video-genres.md` | **方案确认** |
| `asset-bible.md` | 人物卡/场景卡/道具卡/风格卡，**只写设定与引用**，不复制图片清单 | L2/L3（有可复用资产） | `references/ai-drama.md` / `scene-generation.md` | **资产圣经与定妆确认** |
| `02_assets/generated/character-look.md` | 定妆图登记：角色 ID、文件 `char_<角色>_vN.png`、对应人物卡、提示词单引用、参考图来源、确认版本与答复、可用镜号 | 条件：出定妆图 | `references/ai-drama.md` §六 / `miora-image-generation` | **定妆确认**，未过不生成场景图 |
| `02_assets/generated/scene-plates.md` | 场景图登记：场号、场景 ID、容器/分区 ID、文件 `loc_<ID>_vN.png` 或 `CTnn_master_vN.png`、对应场景卡、确认版本与答复、引用镜号 | 条件：出场景图 | `references/scene-generation.md` / `scene-container.md` | **场景图单独确认**，未对齐不写分镜 |
| `02_assets/generated/prop-plates.md` | 道具图登记：道具 ID、文件 `prop_<ID>_vN.png`、对应道具卡、出现镜号、确认版本与答复 | 条件：出道具图 | `references/ai-drama.md` 道具卡 | 随资产圣经确认；跨镜道具变形按 P1 重出 |
| `script.md` | 场景脚本：场次、画面、动作、对白、提示词锚点 | L2/L3（含生成） | `references/scene-script-template.md` | **场景脚本确认** |
| `storyboard/epNN.md` | 逐镜：镜号、场号/场景图、景别机位、动作、对白、时长、转场编号、首帧/尾帧、提示词引用 | L2/L3（含生成）；L1 剪辑表可放 `main.md` | `cinema-craft/` 衔接卡 + `storyboard_lint.sh` | **分镜确认**，lint 有错不给确认 |
| `01_reference/deconstruction.md` | 参考片七维拆解，证据帧编号 | 条件：有参考片 | `references/deconstruction-dimensions.md` | 只借手法，不搬原片内容 |
| `01_reference/reverse-prompt.md` | 图片/视频反推：证据 → 12 槽 → 中英提示词 + 置信度 | 条件：用户要反推 | `prompt-reverse/SKILL.md` | 反推不自动触发生成 |
| `03_work/prompts/shNN_prompt_vN.md` | 单镜 12 槽提示词、中英版本、置信度、偏差诊断、对应证据帧 | L2/L3（含生成） | `visual-prompt-craft/SKILL.md` | 写进首帧锚点图确认一并展示 |
| `03_work/continuity-cards.md` | 每对相邻镜头一张 Cxx：六项锚点、转场编号、A 尾/B 首、声音、有意变化项 | L1（有匹配/叠化时）/L2/L3 | `cinema-craft/references/continuity-contract.md` §2 | 没卡不给确认、不生成 |
| `03_work/scene-align.md` | 剧本场头 ↔ 场景卡/图 ↔ 分镜镜号三方对齐，证据 A/B/C，P0–P4 | L2/L3（有场景图） | `references/scene-generation.md` | 无 P0/P1 才写分镜 |
| `03_work/frame-handoff.md` | 每对相邻镜头一行：A 尾帧 + **抽帧位置（t−0.3s）**、**状态卡 11 项数值**、B 首帧、参考传入方式、**量化比对（PASS/WARN/FAIL + SSIM/色差/重心）**、**参数冻结**、有意变化项、首帧确认 | L2/L3（多镜连续生成） | `cinema-craft/references/frame-handoff.md` + `handoff-control.md` | 尾帧没看过、量化比对非 PASS 不生成下一镜首帧 |
| `03_work/handoff/*.json` | `frame_handoff_check.py` 的 `pick` / `compare` 原始输出（选帧候选表、比对全部指标） | L2/L3（多镜连续生成） | `cinema-craft/scripts/frame_handoff_check.py` | 出问题时追溯是选帧错还是生成错 |
| `03_work/shot-acceptance.md` | **全镜确认记录**：本轮全部镜号、文件/版本/来源、抽帧自检结论、用户逐镜结论与答复原文、时间 | L0/L1/L2/L3（凡有转场 / 合成） | `references/shot-acceptance-gate.md` | **全镜逐镜通过才允许写 `build.sh` / 时间线编辑 / 拼接 / 烧字幕 / 混音 / 导出**；镜头变化即作废重跑 |
| `03_work/dialogue-plan.md` | 逐镜对白口径、口型策略代码（改镜/侧脸/背影/远景）、配音来源、字幕来源 | 条件：有对白/口播/旁白 | `references/dialogue-lip-subtitle.md` | 露嘴正脸镜未改不进生成 |
| `03_work/music/score-curve.md` | 成片级听觉情绪曲线：段落/时间码/场号镜号/主情绪/强度 0–5/转折点/音乐动作/对应 cue | 条件：有 BGM（L1–L3） | `../../music-score/references/score-curve-template.md` | **曲线确认（门禁 A）**，未确认不选曲、不生成配乐 |
| `03_work/music/music-cue-sheet.csv` + `.md` | 逐 cue 音乐节拍表：起止、场号镜号、情绪强度、来源、BPM 状态、卡点代码、动态、混音层级、授权等级；表头锁主 BPM | 条件：有 BGM | `../../music-score/references/cue-sheet-standard.md` | `score_cue_lint.py` PASS 才进混音；换 BGM 出 v2 重测 |
| `02_assets/music/rights.md` | 每条音乐的来源、许可证/授权范围、署名、证据路径、风险等级 R0–R3、确认人与日期 | 条件：有 BGM | `../../music-score/references/source-rights-decision.md` | **来源与版权确认（门禁 B）**，R3 停用 |
| `03_work/music/mix-hierarchy.md` / `cue-check.md` / `mix-check.md` | 三层音量目标与 ducking 参数 / cue lint 报告 / 成片抽听三段结论 | 条件：有 BGM 且进入混音 | `../../music-score/references/mix-hierarchy.md` | **混音前确认（门禁 C）**：lint PASS + 全镜确认门禁 |
| `03_work/progress.md` | 镜号、类型、版本、任务编号、状态、本地文件名 | L3（长任务必填） | `video-studio/SKILL.md`「长任务与续跑」 | 提交/拿回产物立刻记一行 |
| `03_work/confirmations.md` | 每次门禁：问了什么、给了哪些选项、用户何时选了哪个、对应版本；**交付形态（成品 / 样片 / 成品+样片）**；选含样片再记**水印文字原文 / 方向 / 速度 / 字号 / 透明度 / 答复原文**；**交付确认 A 通过 / B 要改 / C 先留存（答复原文、对应交付状态）** | L2/L3（多门禁） | `video-studio/SKILL.md` 四类动作门禁 / `references/review-sample-gate.md` / `references/delivery-confirmation-gate.md` | 对话口头确认也算，但要落一行；形态必须落盘，选含样片却没水印原文不生成样片；交付确认不主动问不算交付完成，状态由专家按答复写 |
| `03_work/review-sample/<中文订单名>_第N版_样片.mp4` | 与成品同源同规格、只多滚动水印的送审样片；文件名必须含「样片」 | 交付形态选「样片 / 成品+样片」（选「成品」不生成） | `references/review-sample-gate.md` / `scripts/rolling_watermark.sh` | 主文件留此目录；按形态复制中文名副本进 `04_output/` 并注明送审版；成品永不叠水印 |
| `03_work/libtv-audit.md` | 已有 LibTV 项目/样片/成片的六层只读检查报告 | 条件：检查类请求 | `miora-creative-core/references/libtv-output-audit.md` | 只读，不重生成 |
| `02_assets/generated/provenance.md` | 每个生成产物的渠道、档位、授权、时间；**四类生成文件改稿后的旧版清理行**（旧版文件 / 新版文件 / 依赖检查 / 用户答复 / 方式） | L2/L3（含生成） | `references/content-compliance.md` / `references/generated-file-cleanup.md` | 不写去标识操作；旧版未确认不删 |
| `03_work/epNN.srt` | 从分镜生成的字幕稿与 lint 结论 | 条件：有字幕 | `references/dialogue-lip-subtitle.md` / `subtitle.sh` | 不手排时间轴 |
| `03_work/continuity-check.md` | 成片切点十维验收（统一空间加第 11 维）、P0–P4 派单 | L2/L3（有切点） | `cinema-craft/references/continuity-contract.md` §3 | 未检查项写「未检查」 |
| `03_work/delivery-check.md` | 交付前自检清单与结论（形态、编号、合规、未做项） | 全档 | `video-studio/SKILL.md` 第 6 步 / `miora-creative-core/references/quality-gates.md` | 不通过不交付 |
| `04_output/delivery-note.md` | 给用户的成片规格、分段/伪一镜说明、AI 声明提醒、未做项 | 全档 | `video-studio/SKILL.md` 第 6 步 | 与成片一起交付 |
| `03_work/build.sh` | 实际执行的 ffmpeg/字幕/混音命令 | L1/L2/L3 | `references/ffmpeg-recipes.md` | 改稿只改参数并重跑 |

---

## 4. 各档位最小文档集

| 档位 | 开工就要有 | 命中条件才加 |
|---|---|---|
| L0 快修 | `03_work/build.sh`、`delivery-check.md`、`delivery-note.md` | 涉及四类动作时补对应确认记录 |
| L1 剪辑 | `brief.md`、`plan.md`（精简）、`storyboard/main.md`（剪辑表）、`03_work/build.sh`、交付两件 | 有匹配/叠化切点 → `continuity-cards.md`、`continuity-check.md`；有字幕 → `epNN.srt`；**有 BGM → `03_work/music/` 配乐文档组 + `02_assets/music/rights.md`** |
| L2 生成 | 在 L1 基础上加 `script.md`、`asset-bible.md`（有资产时）、`03_work/prompts/`、`provenance.md`、`confirmations.md` | 有场景图 → `scene-plates.md`、`scene-align.md`；有定妆图 → `character-look.md`；有道具图 → `prop-plates.md`；有参考片 → `deconstruction.md`；要反推 → `reverse-prompt.md`；有对白 → `dialogue-plan.md`；有 BGM → `03_work/music/` 配乐文档组 + `rights.md` |
| L3 剧情 | 全套：`brief.md`、`screenplay.md`、`story-bible.md`、`plan.md`、`asset-bible.md`、`character-look.md`、`scene-plates.md`、`script.md`、`storyboard/`、`03_work/prompts/`、`confirmations.md`、`progress.md`、`frame-handoff.md`、`continuity-cards.md`、`continuity-check.md`、`scene-align.md`、`provenance.md`、交付两件 | 同 L2 的条件项（含 `prop-plates.md`、配乐配乐文档组 + `rights.md`）；LibTV 检查请求另建 `libtv-audit.md` 且不进制作流水线 |

**不建空文件**：没对白就别建 `dialogue-plan.md`，没参考片就别建 `deconstruction.md`，没出定妆/场景/道具图就别建对应登记表；但清单里写了「L2/L3 必有」的文档缺失，视为流程没走完，不许进入下一步。图片文件本身不是文档，**每张图必须在对应登记表里有一行**（文件名、版本、对应卡、确认答复）；`asset-bible.md` 只写设定与指向，不重复登记图片。

---

## 5. 命名与编号

- 镜头统一 `shNN`（`sh07`），场景容器 `CTnn`、分区 `CTnn-Znn`，容器全景 `CTnn_master_vN.png`，衔接卡 `Cxx`。同一编号在 `plan.md`、分镜、提示词单、衔接卡、交接记录里写法一致。
- 资产图（文件名与 `ai-drama.md` / `scene-generation.md` / `scene-container.md` 一致）：定妆 `char_<角色ID>_vN.png`；场景空镜 `loc_<场景ID>_vN.png`；分区场景图 `loc_ctnn_z0n_vN.png`；道具 `prop_<道具ID>_vN.png`。这些文件分别登记在 `character-look.md` / `scene-plates.md` / `prop-plates.md`，`asset-bible.md` 只写卡与引用。
- 生成静帧：`shotNN_frame_vN.png`；生成片段：`shotNN_clip_vN.mp4`；从成片抽的尾帧：`sNN_end_vN.png`。
- 改稿一律升 `_vN`，不覆盖旧版；确认记录写清被确认的是哪个版本，用户改了哪条就出哪个新版本。**四类生成产物（图 / 片段 / 成片 / 提示词单）旧版在新版本明确确认 + 依赖检查通过后按 `generated-file-cleanup.md` 删除（图片细则见分册），登记行留旧版记录；原始素材与流程文档旧版永不删。**
- 用户可见的交付目录只放 `04_output/` 里的成片与说明；`03_work/` 的任务编号只用于续跑，不在对话里展示。
- **中文可读层**（见 `chinese-naming-guide.md`）：开工即建根目录 `目录说明.md`（一句话说明 / 目录导览 / 关键文件对照 / 红线提示四块，按本单实际填写，不留空模板）；**导览表与对照表每一项都写成可点开的 `./` 相对链接**（文件夹带尾 `/`，链接文字用中文名，英文路径单列；未生成的标「待生成」、落盘后补链接，交付前无死链与本机绝对路径）；`delivery-note.md` 通篇中文，不出现英文路径、镜号、任务编号与技术黑话，指向成片时用中文名相对链接；给客户的成片 / 封面 / 字幕在 `04_output/` 里留中文名副本，技术名版本保留供脚本续跑，两者内容相同；对白把 `sh07` / `C07` 翻成「第 7 镜 / 第 7 张衔接卡」。

---

## 6. 开工/收工自检

- [ ] 本档位「最小文档集」里的文档都有实际内容，没有空模板冒充完成
- [ ] 没有把两类产物写进同一份文件（剧本/故事圣经/资产圣经/方案/场景脚本/分镜/提示词/衔接卡/定妆登记/场景图登记各自独立）
- [ ] 每张定妆图 / 场景图 / 道具图在对应登记表里都有一行，文件名和版本号与 `asset-bible.md` 的引用一致
- [ ] `plan.md` 只写决策和引用，正文在各自文档里；引用路径确实存在
- [ ] 每份已确认文档的版本号与 `confirmations.md` 里记的一致
- [ ] 全部生成产物在 `provenance.md` 有对应行，文件命名带版本
- [ ] 根目录有中文 `目录说明.md`，四块填写完整、无空模板；导览表与对照表每项都可点开、无死链与「待生成」；`04_output/delivery-note.md` 通篇中文
- [ ] `04_output/` 下给客户的成片 / 封面 / 字幕有中文名副本，与技术名版本内容一致；成片中文名含中文订单名、第 N 版、画幅中文词
- [ ] 四类生成文件（静态图 / 视频片段 / 成片 / 提示词单）改稿若已确认新版：旧版文件与画布旧节点已按 `generated-file-cleanup.md` 清理（或用户明确要求保留且有记录）；`provenance.md` / `confirmations.md` 有清理留痕；流程文档旧版仍留档
- [ ] 合成单的交付形态（成品 / 样片 / 成品+样片）已落 `03_work/confirmations.md`；选含样片的才有水印文字原文且逐字落盘，选「成品」的无样片与水印字段
- [ ] 交付确认已主动问 A 通过 / B 要改 / C 先留存，答复逐字落盘且交付状态一致；选要改已转返工、选先留存标「待确认」，无「不问就交付完成」
- [ ] 送审样片在 `03_work/review-sample/` 且文件名含「样片」，与成品时长 / 规格一致；按形态复制中文名副本交付，交付说明注明送审版
- [ ] `delivery-check.md` 全勾选后，`delivery-note.md` 按所选形态与成片 / 样片一起交付

---

## 7. 与其它文档的分工

- 目录结构以本文件为准；各技能只负责自己那份文档的**内容做法**。
- 流程顺序、分档与确认门禁见 `../SKILL.md`；衔接卡模板见 `../../cinema-craft/references/continuity-contract.md`；尾帧交接见 `../../cinema-craft/references/frame-handoff.md`。
- 交付确认见 `delivery-confirmation-gate.md`（主动问 A/B/C 才算交付完成）；确认后选「要改」或交付后给意见走 `revision-loop.md`（返工分流与门禁重跑）。
- 场景相关顺序见 `scene-generation.md`（一般场景）与 `scene-container.md`（统一空间容器）；对白口型字幕见 `dialogue-lip-subtitle.md`；提示词写法见 `../../visual-prompt-craft/`；反推见 `../../prompt-reverse/`；**改稿后的旧版文件清理以 `generated-file-cleanup.md` 为唯一总入口**（图片细则见分册 `image-version-cleanup.md`），旧版引用迁到新版见 `../../miora-creative-core/references/output-contract.md` §5。
