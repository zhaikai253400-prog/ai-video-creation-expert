# LibTV 声音路线实测契约

> 事实来源：LibTV `get_capabilities("audio-creation", detail="full")`、`search_models(nodeType="audio")`、`get_model`、`list_voices`、工具参数定义。**运行时必须重查，不拿本文当实时目录。**

## 1. 能力事实（写进方案，别夸大）

| 事实 | 含义 |
|---|---|
| 「声音复刻未开放」 | **不能把某个人从音频里复制成可合成音色**；不要说“已克隆/同款声音” |
| `design_voice(prompt, idempotencyKey, ...)` | 生成声音设计**试听样本**，返回 task_id；`task_status` 查结果；不建立可复用音色 |
| `register_voice(sourceNodeId, name, idempotencyKey, ...)` | 把已完成的音频登记进个人声音库，只存元数据，不合成、不计费；**不克隆人** |
| `list_voices` / `get_voice` | 查可见音色与元数据；系统音色示例：青涩青年、精英青年、霸道青年、少女、御姐、成熟女性、甜美女性等；本次查到 160 条 |
| `synthesize_speech(voiceId, model, text, idempotencyKey)` | 用**可见且声明支持所选模型**的音色合成；普通库元数据 ID 会被拒绝；返回 task_id 而非成品 |
| `edit_audio(project_id, tracks, ...)` | 剪切/拼接/混音既有音频；**不做人声分离或歌词切分**；无 sample-accurate 保证 |
| `captionExport.enabled = false` | 导出不带字幕，字幕回本地烧录 |

## 2. 模型与参数（运行时重查）

2026-11-28 查得音频模型：`speech-2.8-hd`（Minimax-speech-2.8-hd）、`speech-2.8-turbo`。`get_model("speech-2.8-hd")` 的 `inputContract.parameterSchemas.generate`：

| 参数 | 范围 / 枚举 | 默认值 |
|---|---|---|
| `voiceCard` | 字符串/数字/布尔，须为可见合成音色 | 由执行上下文决定 |
| `speed` | 0.5–2 | 1 |
| `voicePitch` | -12–12（半音） | 0 |
| `vol` | 0.01–10 | 1 |
| `language` | auto / zh / en / ja / ko / es-MX / de / fr / pt-BR / th / id / vi / ms / ar / es-ES / pt-PT / fil / it / ru / nl / pl / tr / zh-HK | auto |
| `modifyPitch` | -100–100 | 0 |
| `modifyIntensity` | -100–100 | 0 |
| `modifyTimbre` | -100–100 | 0 |
| `soundEffects` | "" / spacious_echo / auditorium_echo / lofi_telephone / robotic | "" |
| `count` | 1 | 1 |

**参数不准凭感觉给最大值**。用声音画像作起点：音区偏高就先把 `voicePitch` 往负值小步试；语速快就降低 `speed`；音色偏亮优先选偏亮的系统音色而不是把 `modifyTimbre` 拉满。所有关键参数都要在样片确认里展示。

**选哪个音色**：用户给了风格诉求（“纪录片那种稳”“带货那种利落”）时，先按 `voice-masters.md` §10《按用途的推荐坐标》定声线类型，再去 `list_voices` 按描述匹配系统音色（青涩青年 / 精英青年 / 霸道青年 / 少女 / 御姐 / 成熟女性 / 甜美女性等），**用音色描述对齐，不要用真人姓名搜索**。

## 3. 执行顺序

1. `search_models(action="search", nodeType="audio", query="speech")` → `get_model(model=...)` 读实时 schema。
2. `list_voices(query=..., language="中文")` / `get_voice(voiceId=...)`，确认 `supportedModels` 含所选模型，且音色描述与画像一致。
3. `design_voice` 出试听样本（可选，用户要“更接近原风格”时用）；`task_status` 查结果 → `show_generation_result` / `inspect_media` 听样片。
4. 需要登记库时 `register_voice`；**不要把返回的库 ID 直接当合成音色 ID**。
5. 用户确认样片与参数后 `synthesize_speech`；`task_status` 查结果 → 保存本地 `02_assets/audio/dub_vN.wav`。
6. 本地 `audio_mix.sh` 混音、字幕从新文案生成并烧录；成片前仍过全镜门禁与合成门禁。

## 4. 失败处理

| 症状 | 处理 |
|---|---|
| `voiceId` 被拒 | `get_voice` 看 `supportedModels`，换声明支持该模型的音色；不要换幂等键硬重试 |
| 声音库里没有相近音色 | 用 `design_voice` 生成试听，或改走用户本人重录；不假称已有同款 |
| 生成任务超时 | `task_status` 查；不重复提交；写入未知回读原 operationId |
| 样片不像 | 小步调 `voicePitch` / `speed` / `modifyTimbre`，一次只改一个维度，重新给用户听 |
| 用户要“完全一样” | 说明复刻未开放；改走授权本人重录或授权配音员，不承诺同人 |
| 导出没字幕 | 预期行为，回本地 `subtitle.sh burn` |

## 5. 红线

- 不把 `design_voice` 样本说成“已复刻”；不把 `register_voice` 元数据 ID 当合成音色。
- 不绕过声音授权；第三方不确定授权就只出报告。
- 不承诺口型同步、情绪完全一致或音高逐字精确。
