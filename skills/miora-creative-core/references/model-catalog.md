# LibTV 模型清单速查（快照）

> **这是快照，不是实时清单。** 快照时间：2026-11-30 11:13 GMT+8；来源：LibTV MCP `doctor` / `get_capabilities` / `search_models`（`action=search`，`nodeType=video|image|audio`）。
> 当时连接状态 `ready`、账号「个人空间 · 豪华版VIP 连续包年」、`canvasRun / agentStart / videoSelection` 全开，共 **51 个视频 + 34 个图片 + 10 个音频 = 95 个模型**。
> **硬约束：模型清单、连接状态、执行许可都是运行时事实，会变。** 每次生产前必须用 `search_models` 重新拉实时清单，并用 `get_model` 读 `inputContract` 校验；**绝不凭本表写死模型名直接下单**。本表只用于给用户做选择参考和快速对照。

---

## 1. 选完 LibTV 之后怎么让用户挑模型

选定 LibTV 后端 **≠** 选定模型。按 `libtv-route.md` §2.6，必须再发起一次模型选择：

1. `search_models`（`nodeType=video` / `image`）拉实时清单；带上本次 `needs`（`first-last-frame` / `image-reference` / `duration-control` 等）和 `qualityPriorities` 筛候选。
2. 对每个候选跑 `get_model` 读 `inputContract`，**剔掉不支持本次所需输入能力的**，别把不支持首尾帧的模型拿去跑双锚点。
3. 用选择卡片给用户 3–5 个候选（写明模型名 + `modelKey` + 为什么推荐 + 预计耗时），并保留两个兜底选项：**「看全量清单」**（读本表 + 实时 `search_models`）和 **「我自己指定 modelKey / 模型名」**。
4. 用户点名后，再用 `get_model` 校验一次；确认可用才写进 `brief.md` / `plan.md` 的 `- 生视频模型：` / `- 生图模型：`，并在生成确认（门禁二）里复述模型名。
5. **生图模型和生视频模型是两次独立选择**，不自动继承，和后端选择的口径一致；只有用户明说「整个项目都用 X」才一起锁定。

用户可以直接这样说：

```
用 wanxiang-plus（Wan 2.2）生成视频，生图用 doubao-seedream-5-5
给我看全量视频模型清单，我自己挑
用自动档就行（视频 lib-cinema / 图片 lib-prism）
```

**优先级**：用户本次点名 > `generation-config.json` 的模型偏好（只是倾向）> 按 `needs` 筛出的推荐候选 > 自动档。用户不作答时按自动档落项并写明「未作答，按自动档」，**但不许静默按工具默认模型提交**——仍要在门禁二把模型名摆出来让用户确认。

---

## 2. 按系列速查（用户问「有哪些模型」时先给这张）

| 系列 | 数量（快照） | 代表型号 / 说明 |
|---|---|---|
| 万相 / Wan（阿里） | 8 | Wan 2.2 = `wanxiang-plus`；另有 2.5 / 2.6 / 2.7 / 3.0 / 3.0 Prime、Happy Horse 1.x |
| Seedance（字节 / 即梦视频系） | 9 | 2.5 / 2.5 Flash / 2.5 样片模式 / 2.0 三档 / 1.5 Pro / 1.0 Pro·Lite |
| Seedream（即梦生图系） | 6 | 5.5 / 5.0 Pro / 5.0 Lite / 4.6 / 4.5 / 4.0；`jimeng-4.6` 是 Seedream 4.6 |
| Kling / 可灵（快手） | 11 | 4.0 / V4 Flash / O3 / 3.0 Turbo / 3.0 / O1 / 2.6 / 2.5 / 2.1 / 动作迁移 |
| Vidu（生数） | 5 | Q4 Preview / Q3 Pro / Q2 · Q2 Pro · Q2 Turbo |
| MiniMax / 海螺 | 11 | H3 / H3 Max / H3-Highspeed / Hailuo 2.3 双档 / Hailuo 02 |
| 风格 / 美学系 | 5 | Style Image V8.2 / V8.1 / V7 / Niji 7、MJ Video、Shock Image 2 |
| LibTV 自有 / 通用 | 14 | Lib Image 2.6/2.5、General image 系列、基础算法 F.1/F.2/F.3、图片编辑 |
| 自动档（免选模型） | 2 | `lib-cinema` AutoTake（视频）、`lib-prism` AutoPic（图片）——不想挑就选它们 |
| 其它 | 24 | MAGI-2、Shot V2 / V2 Pro、Video 3.1 系列、Veo3、Pixverse、OmniHuman、Vidu Q3、Qwen image、Z Image 等 |

> 数量是快照统计，实时以 `search_models` 为准。

---

## 3. 完整快照清单

### 3.1 视频生成模型（51）

| 模型名 | modelKey / modelId | 说明 | 预计耗时 | 标签 |
|---|---|---|---|---|
| AutoTake | `lib-cinema` | 无需选择模型，智能优化效果，生成高质量视频 | 2min | 1.0 / 自动 |
| Seedance 2.5 | `star-video2.5` | 最强视频模型，全能参考，30s 音画同步 | 3min | — |
| Seedance 2.5（样片模式） | `star-video2.5-draft` | 480P 低成本试片，满意后直出高清版本 | 2min | 样片 |
| MAGI-2 | `magi-2` | 全新顶级模型，稳控多角色，精妙演绎创意分镜 | 5min | — |
| Seedance 2.5 Flash | `star-video2.5-flash` | 高性价比视频创作，支持多模态参考与音画同步生成 | 2min | 首发 |
| Seedance 2.0 | `star-video2` | 最强视频模型，全能参考，15s 音画同步 | 3min | — |
| Seedance 2.0 Fast | `star-video2-fast` | 最强视频模型快速版，全能参考，15s 音画同步 | 2min | — |
| Seedance 2.0 Mini | `star-video2-mini` | 最强视频模型 mini 版，高性价比生成，15s 音画同步 | 2min | — |
| Wan 3.0 Prime | `wanx3.0-prime` | 超快速生成，全模态参考，超写实高一致性 | 3min | — |
| Wan 3.0 | `wanx3.0` | 全模态参考，支持文档与网页输入，超写实高一致性生成 | 3min | — |
| Kling 4.0 | `kling-v4` | 高视听品质，叙事连贯，创意更控制 | 3min | — |
| Kling V4 Flash | `kling-v4-flash` | 兼顾生成速度与性价比，适合高频创作与快速尝试 | 3min | — |
| Vidu Q4 Preview | `vidu-q4` | 真实情绪表达，大师级镜头调度，2k/4k 分辨率直出 | 3min | — |
| Happy Horse 1.1 | `happy-horse-1.1` | 阿里最新视频模型，一致性与视听质量更可控 | 3min | — |
| Happy Horse 1.0 | `happy-horse-1` | 阿里视频模型，支持多参生成 | 3min | — |
| H3-Highspeed | `minimax-h3-hs` | 后训练极速视频生成，支持文生、图生及首尾帧控制 | 30s | 首发 |
| Minimax H3 Max | `MiniMax-Hailuo-H3-Max` | 后训练极速视频生成，支持文生、图生及首尾帧控制 | 30s | — |
| Minimax H3 | `MiniMax-Hailuo-H3` | 全模态输入，多参数控制，多场景商用级生成 | 2min | — |
| Kling O3 | `kling-v3-omni` | 视频编辑模型、参考一致性、音画同出、多镜头 | 3min | — |
| 可灵 3.0 Turbo | `kling-v3-turbo` | 视频生成模型，高质感、支持多镜头 | 3min | — |
| Kling 3.0 | `kling-video-o3` | 视频生成模型，高质感、支持多镜头 | 3min | — |
| Wan 2.7 | `wanx2.7-video` | 全能参考，支持修改视频画面、剧情、环境 | 3min | — |
| Kling O1 | `kling-video-o1` | 可灵一代编辑模型、支持多模态输入 | 3min | — |
| Shot V2 | `scene-2` | 直出 15s 有剧情多镜头视频 | 4min | — |
| Shot V2 Pro | `scene-2-ultra` | 直出 15s 有剧情多镜头视频加强版 | 4min | — |
| video 3.1 Fast | `motion-3.1-rapid` | 更强叙事理解与镜头控制，速度更快 | 3min | — |
| Video 3.1 Lite | `motion-3.1-lite` | 生成速度快、超高性价比 | 3min | — |
| Video 3.1 | `motion-3.1` | 更强叙事理解与镜头控制 | 3min | — |
| Wan 2.6 | `wanxiang-v2-6` | 音画同步，支持多机位镜头，最长可生 15 秒视频 | 3min | — |
| Hailuo 2.3 Fast | `MiniMax-Hailuo-2.3-Fast` | 善于表达动作、表情、镜头，更快速 | 1min | — |
| Hailuo 2.3 | `MiniMax-Hailuo-2.3` | 善于表达动作、表情、镜头，更高质感 | 2min | — |
| Seedance1.5 Pro | `seedance-1.5-pro` | 音画同步，支持多机位镜头，最长可生 12 秒视频 | 2min | — |
| Seedance 1.0 Pro | `doubao-seedance-pro` | 高精度提示词理解，40 秒生成 1080P 视频 | 2min | — |
| Seedance 1.0 Lite | `doubao-seedance-lite` | 轻量快速，一键进行日常视频生成 | 1min | — |
| Kling 2.6 | `kling-v2-6` | 视频生成模型、直出音画同步 | 2min | — |
| Kling3.0 动作迁移 | `kling-v3-motion-control` | 该模型需输入 1 张图片、1 条视频 | 8min | — |
| MJ Video | `midjourney-video` | 图生视频效果稳定，画面表现力强 | 2min | — |
| Hailuo 02 | `MiniMax-Hailuo-o2` | 画质稳定，适合打造运动特效场景 | 2min | — |
| Vidu Q2 | `viduq2` | 多图主体参考，精确控制效果佳 | 3min | — |
| Vidu Q2 Pro | `viduq2-pro` | Vidu Q2 Pro | — | — |
| Vidu Q2 Turbo | `viduq2-turbo` | Vidu Q2 Turbo | — | — |
| Vidu Q3 Pro | `viduq3-pro` | 支持主体参考，精确控制效果佳 | 2min | — |
| OmniHuman 1.5 | `omnihuman-1.5` | 多模态数字人视频生成 | 3min | — |
| Kling 2.5 | `kling-v2-5-turbo-pro` | 速度快、效果稳定、性价比高 | 2min | — |
| Kling 2.1 | `kling-2.1` | 支持首尾帧，图生视频效果更出色 | 3min | — |
| Wan 2.2 | `wanxiang-plus` | 支持特效、玩法千变万化 | 3min | 用户关注 |
| Wan 2.5 | `wanxiang-preview` | 支持特效、直出音画同步 | 3min | — |
| Pixverse V5.5 | `pixverse-v5.5` | 支持特效、玩法丰富 | 3min | — |
| Pixverse V5 | `pixverse-v5` | 支持特效、玩法丰富 | 3min | — |
| Veo3(Libveo 3) | `motion-3-prime` | 电影级真实动态表现、音画同出 | 3min | — |
| video 3 Fast | `motion-3-rapid` | 高速生成流畅动态、音画同出 | 3min | — |

### 3.2 图片生成模型（34）

| 模型名 | modelKey / modelId | 说明 | 预计耗时 | 标签 |
|---|---|---|---|---|
| Kling Image 4.0 | `kling-image-4.0` | Kling Image 4.0，最新的 | 20s | — |
| AutoPic | `lib-prism` | 无需选择模型，智能优化效果，生成高质量图片 | 30s | 1.0 / 自动 |
| Lib Image 2.6 Fast | `lib-image-2.6-a` | 高效生成与编辑，满足高频创作需求 | 20s | 上新 |
| Lib Image 2.6 Pro | `lib-image-2.6-s` | 注重画面细节与复杂指令理解，适合精细创作 | 20s | 上新 |
| Lib Image 2.5 Pro | `lib-image-2.5-s` | 精准生成与编辑，复杂指令稳定还原 | 30s | — |
| MiniMax H3 Image | `minimax-h3-image` | 精准理解创意，支持多图参考与图像编辑 | 20s | 上新 |
| MiniMax H3 Image Highspeed | `minimax-h3-image-hs` | 快速生成图像，高效呈现创意 | 10s | 上新 |
| Genesis F.3 | `flux-3-image` | 角色稳定一致，支持局部与图内文字编辑 | 30s | 上新 |
| Lib Image 2.5 Fast | `lib-image-2.5-f` | 极速高质量图像生成，兼顾效果与效率 | 20s | — |
| General image Pro | `nebula-ultra` | 最强图片模型，媲美 Nano pro 模型 | 50s | — |
| Lib Image | `lib-image-2` | 最新最强图片模型，媲美 image2 模型 | 60s | — |
| General image V2 | `nebula-2-flash` | 支持联网搜索、文字准确、速度更快 | 25s | — |
| General image V2.1 | `nebula-2.1` | 支持联网搜索、文字准确、速度更快 | 25s | — |
| Seedream 5.5 | `doubao-seedream-5-5` | 真实质感生图，支持稳定编辑、文生透明背景 | 20s | 即梦同系 |
| Seedream 5.0 Pro | `doubao-seedream-5-0-pro` | 精准交互式编辑，支持原生多语言排版 | 20s | 即梦同系 |
| Qwen image 3.0 | `qwen-image-3` | 擅长复杂版面与精准文字的高质量生图模型 | 60s | 上新 |
| Seedream 4.6 | `jimeng-4.6` | 提升人像一致性、平面设计效果 | 20s | 即梦同系 |
| Seedream 5.0 Lite | `seedream-5` | 支持联网搜索，擅长中式风格、审美提升 | 20s | 即梦同系 |
| Seedream 4.5 | `seedream-4.5` | 多角色一致性、擅长中式风格 | 15s | 即梦同系 |
| Style Image V8.2 | `mj-v8.2` | 最新版本、细节更丰富、美学水准大幅提升 | 50s | 风格上新 |
| Style Image V8.1 | `mj-v8.1` | 生图更连贯、细节更丰富、美学水准大幅提升 | 50s | 风格上新 |
| Style Image V7 | `mj-v7` | 最佳美学，电影质感，创意能力强 | 50s | 风格上新 |
| Style Image Niji 7 | `mj-niji7` | 动漫高审美模型，风格多样 | 50s | 风格上新 |
| Z Image Turbo | `z-image` | 极速生成，适合真实感图片 | 10s | — |
| General image | `nebula-core` | 语义理解强、媲美一代 Nano 模型 | 50s | — |
| QwenImage | `qwen` | Qwen 生图模型，文字排版能力强 | 60s | — |
| QwenImage Edit | `qwen-edit` | Qwen 系编辑模型，精细可控 | 60s | — |
| Shock Image 2 | `orbit-2-image` | 电影质感强，光影细腻 | 40s | — |
| Seedream 4.0 | `seedream-4` | 极速高质出图，支持中文文字与海报设计 | 15s | 即梦同系 |
| 基础算法F.2 Pro | `flux-2-pro` | 新一代图片生成与编辑 | 60s | — |
| 基础算法F.2 Flex | `flux-2-flex` | 新一代图片生成与编辑 | 60s | — |
| 基础算法F.1 | `flux-1` | 经典生图模型，风格多样范围广 | 60s | — |
| 图片编辑模型 | `image-editor` | 快速编辑，局部精准改图 | 60s | — |
| 图片编辑Pro | `image-editor-pro` | 快速编辑，局部精准改图 | 60s | — |

### 3.3 音频生成模型（10）

| 模型名 | modelKey / modelId | 说明 | 预计耗时 | 标签 |
|---|---|---|---|---|
| Seed Audio 1.0 | `seed-audio-1.0` | 多模态音频生成，支持人声、音效、音乐一体化创作 | — | — |
| Seed Audio 1.5 | `seed-audio-1.5` | 人声、音效、音乐一体化生成 | — | — |
| MiniMax voice design | `minimax-voice-design` | 使用文字描述设计属于你的全新音色 | — | — |
| Minimax-speech-2.8-hd | `speech-2.8-hd` | 文字转语音，多元的情绪渲染 | — | — |
| Minimax-speech-2.8-turbo | `speech-2.8-turbo` | 文字转语音，快速生成自然的音频效果 | — | — |
| Eleven V3 | `vocal-v3` | 文字转语音，提供高质量、可定制的语音 | — | — |
| ElevenMusic V3 | `vocal-music` | 智能音乐生成，高质量音乐生成 | — | — |
| Mureka V9 | `mureka-9` | 智能音乐生成，兼具多元风格与自然人声 | — | — |
| Mureka V8 | `mureka-8` | 智能音乐生成，兼具多元风格与自然人声 | — | — |
| Mureka V9.5 | `mureka-9.5` | 生成供 Mureka 创作歌曲时参考的人声音色，帮助控制歌曲的演唱声音 | — | — |

---

## 4. 红线

- **不凭本表下单**：本表是某次连接的快照，不是授权、不是可用性证明；实时查不到 / 能力不满足就按 `libtv-route.md` §4 换候选并如实告诉用户。
- **不承诺质量最优**：推荐接口曾返回 `no-eligible-model` / `qualityWinnerConfirmed=false`，必须先出样片验证，再定生产模型。
- **不承诺参数级运镜控制**：51 个视频模型当时均无 `camera-control` 的 live schema 证据，运镜靠提示词写。
- **清单外模型不能塞**：用户点名的模型不在实时 `search_models` 结果里就是不可用；想用外部模型（如自建 wan2.2 API）走 `custom-api-route.md`，不能在 LibTV 里硬填名字。
- **换模型重做算改稿**：样片确认后再换模型，先报成本并按 `../../video-studio/references/revision-loop.md` 走返工回路，不追溯已确认版本。
- **导出不带字幕**：`captionExport.enabled=false`，字幕回本地 `subtitle.sh burn` / ffmpeg 烧。

相关：`libtv-route.md` §2.6（模型选择门禁）、§4（生成前核对）、§6（执行顺序与两道门禁）；`generation-config.md`（模型偏好口径）。
