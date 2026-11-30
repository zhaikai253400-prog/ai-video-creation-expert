# 音乐节拍表（Cue Sheet）标准

> 用途：把 `score-curve.md` 的听觉情绪曲线，落成**和分镜时间轴逐秒对齐**的可执行表。成片照这张表铺音乐、做卡点、写混音参数。
> **分工**：`../../video-studio/references/beat-grid.md` 回答「切点落在第几拍」；本文回答「哪一段放哪条音乐、什么时候变、变了算不算对拍」。**BPM 只有一个真值，写在 cue 表头**，`beat-grid.md` 引用它。

---

## 1. 两个产物，一份真值

| 文件 | 内容 | 谁看 |
|---|---|---|
| `03_work/music/music-cue-sheet.csv` | 机器可读的逐 cue 表，lint 的输入 | 脚本 / 剪辑 |
| `03_work/music/music-cue-sheet.md` | 给人看的说明：BPM 真值、来源授权摘要、转折点说明、卡点理由 | 用户 / 导演 |
| `03_work/music/score-curve.md` | 成片级情绪曲线（上游） | 用户 / 导演 |

表头元数据（写在 `.md`，`.csv` 用 `#` 注释行也行，但脚本只解析表体）：

```markdown
# 音乐节拍表 v1
- 成片总时长：60.00s
- 主 BPM：120（来源：beat_grid.py 自动估计 119.8 → 人工听确认锁定 120；offset 0.00s / 听确认日期 2026-11-30）
- 卡点片：是 / 否；节拍表：03_work/beat-grid/beat-grid.md
- 主来源：M01（授权 R0，见 02_assets/music/rights.md）
- 混音层级：见 03_work/music/mix-hierarchy.md
- 版本：v1（换 BGM、改 BGM 剪辑点、改镜头时长即作废，出 v2）
```

**不许写**：`BPM 约 120`、`大概 120`、`估计能用`。自动估计值未人工听确认就写「BPM 未测，待补」，并且**不许在分镜里写「卡点」**（引 `beat-grid.md` §1）。

---

## 2. CSV 字段（缺一列都不给确认）

| 列 | 写法 | 校验 |
|---|---|---|
| `cue` | `MU01`…递增 | 唯一、不跳号 |
| `in` / `out` | `00:00.000` 或秒数 `0.000` | `out > in`；`in` == 上一条 `out`（允许 ≤0.001 浮点误差） |
| `scene` | 剧本场号 `S03`，无剧本写 `—` | 与 `screenplay.md` 场头一致 |
| `shots` | `sh01-sh04` 或 `sh12` | 镜号必须在分镜里存在 |
| `emotion` | 中文主情绪（尽量用 `emotion-music-map.md` 的词） | 非空 |
| `intensity` | `0`–`5` 整数 | 越界 FAIL；相邻跳跃 ≥2 时 `dynamic` 必须写渐强/渐弱/撤件 |
| `source` | 音乐文件 ID 或 `—`（无 BGM 段） | `—` 时 `mark` 也必须为 `—` |
| `bpm_state` | `locked`（人工锁定）/ `unmeasured`（未测）/ `na`（本段无 BGM） | 卡点段为 `unmeasured` 即 FAIL |
| `mark` | 卡点代码，见 §3 | 非法代码 FAIL；`N` 必须带理由 |
| `reason` | `N` 的理由 / 转折点说明 / 其它备注 | `N` 时不可空 |
| `dynamic` | `渐强 2s` / `渐弱 1s` / `撤件留白` / `主题再现` / `平稳` | 非空 |
| `mix_layer` | `voice` / `sfx` / `bgm` 的优先级标记，或 `ducking` | 见 `mix-hierarchy.md`，只允许 `voice-first` / `sfx-first` / `bgm-first` / `ducking` / `silent` |
| `rights` | `R0` / `R1` / `R2` / `R3` / `na` | `R3` 或未授权一律 FAIL；须与 `rights.md` 一致 |

---

## 3. 卡点代码（对齐 `beat-grid.md`）

| 代码 | 含义 | 落点要求 |
|---|---|---|
| `H` | 强拍切（每 4 拍第 1 拍） | 大段落跳切、标题落点；切点在拍点 ±0.08s 内 |
| `W` | 弱拍切 | 普通信息切换；别每段都强拍，会没有起伏 |
| `S` | 情绪转折点（反转 / 揭示 / 翻面 / 高潮起） | 音乐必须在这一点变化；对应 `score-curve.md` 的转折点 |
| `F` | 淡入 | 淡入 ≥1s（`audio_mix.sh` 默认 `afade=t=in:d=1`） |
| `O` | 淡出 | 片尾淡出 ≥1–2s，不许突然断 |
| `N` | 刻意不对拍 | **必须写理由**（对白留气口 / 动作等相位 / 情绪留白）；没理由按漏填处理 |
| `—` | 本段无 BGM | `source` 也写 `—` |

**硬规则**（与 `beat-grid.md` 一致，不另立标准）：

- 切点落在拍点 ±0.08s 内算对拍；±0.08–0.15s 勉强；> 0.15s 视为不对拍，不许写「卡点」。
- 换 BGM / 改 BGM 剪辑点 → **节拍表与 cue 表一起作废重测**，所有写了拍号的镜头重新核对，不许沿用旧拍号。
- 对拍切点就是成片出点；「成片出点 / 转场重叠 / 有效出点 / 尾帧抽取点」仍按 `../../cinema-craft/references/frame-handoff.md` 的公式算，节拍只决定切点放在哪一拍，**不替代公式**，也不许成片后再挪。
- 不许用闪白、粒子、故障风掩盖没对上的切点；对不上就改切点或换 BGM 剪辑。

---

## 4. 时间轴对齐公式

```text
镜头 N 的成片起点 = Σ(镜头 1..N-1 的成片时长)
镜头 N 的成片终点 = 起点 + 本镜成片时长
叠化段：有效出点 = 成片出点 − 转场重叠秒数（见 scene-script-template.md）
cue 边界必须落在「镜头边界」或「明确标注的转折点」上
```

- 时间码**只用成片时间轴**，不用原始素材物理时长，也不用生成片段的 5s/10s 原始长度。
- cue 可以跨多个镜头（一段音乐铺 4 镜），但 `shots` 要写全范围，且 **cue 的边界不能切在镜头中间**，除非该点就是 `S` 转折点并写明理由。
- `--storyboard 01_reference/shots.csv`（列：`shot,start,end`）时，lint 会核对 cue 边界是否落在镜头边界 ±0.08s 内；不落在该容差内的必须改成 `N` 并写理由，或调整 cue 边界。
- 片尾：最后一条 cue 的 `out` 必须 == 成片总时长（`--duration`），不许留一段没人管的黑尾，也不许超出成片。

---

## 5. 示例（60 秒品牌片片段）

```csv
cue,in,out,scene,shots,emotion,intensity,source,bpm_state,mark,reason,dynamic,mix_layer,rights
MU01,0.000,3.000,S01,sh01-sh02,悬念,2,M01,locked,F,开场淡入,渐强 2s,voice-first,R0
MU02,3.000,12.000,S01,sh03-sh06,铺陈,2,M01,locked,W,,平稳,ducking,R0
MU03,12.000,12.600,S02,sh07,留白,0,—,na,S,反转前抽空 0.6s,撤件留白,silent,na
MU04,12.600,28.000,S02,sh07-sh12,揭示,3,M01,locked,S,转调一击,渐强 2s,voice-first,R0
MU05,28.000,46.000,S03,sh13-sh18,推进,4,M02,locked,H,主标题落强拍,主题再现,ducking,R1
MU06,46.000,60.000,S03,sh19-sh22,余韵,1,M01,locked,O,收尾淡出 2s,渐弱 3s,bgm-first,R0
```

> 说明：`MU03` 是留白段（强度 0、`source=—`），也是转折点 `S`；`MU05` 用了第二条来源，必须在 `rights.md` 有 M02 那一行且风险等级一致。

---

## 6. lint 与门禁

```bash
python3 "$SKILL_DIR/scripts/score_cue_lint.py" \
  03_work/music/music-cue-sheet.csv --duration 60 \
  --storyboard 01_reference/shots.csv \
  --out 03_work/music/cue-check.md
```

检查项：字段齐全 / 时间连续无重叠 / 覆盖到总时长 / 强度合法 / 相邻跳跃有动态说明 / 卡点代码合法且 `N` 带理由 / 卡点段 BPM 已锁 / 授权非 R3 / 与分镜边界对齐。

**退出码**：`0` PASS（可进混音）/ `2` FAIL（禁止进混音、禁止在分镜写「卡点」）/ `1` 参数或文件错误。

结果落 `03_work/music/cue-check.md`，并在 `03_work/delivery-check.md` 里留一行「cue lint PASS / 版本 __」。**lint 通过不等于授权通过**：来源仍要过 `source-rights-decision.md` 的门禁 B，混音仍要过全镜确认门禁。

---

## 7. 变更与版本

- 改 BGM、改 BGM 剪辑点、改 BPM、改镜头时长或镜序、改转折点秒数 → cue 表出 `v2`，旧版留档不覆盖，节拍表重测，写了 `H/W` 的镜头重新核对。
- 只改来源授权状态（如补到许可证）→ 更新 `rights.md` 与 `rights` 列，在 `.md` 表头写「改了什么 / 依据 / 日期」，可以不重测节拍。
- 用户确认过的 cue 表要改，先复制新版本，在文件头写清改了什么、依据谁的意见、日期；确认记录进 `03_work/confirmations.md`。

---

## 8. 红线

- 不写约数 BPM，不拿自动估计值当结论；卡点片必须人工听确认。
- 不在 cue 表里写「后期再说」「到时候看着办」；`dynamic` / `mark` / `mix_layer` 三列都必须有值。
- 不让 cue 边界落在镜头中间还标 `H`；对不上就改边界或标 `N` 写理由。
- 不把 BGM、卡点、歌词写进 AI 画面生成提示词（后期添加）。
- 换 BGM 不重测节拍、仍沿用旧拍号 = 编造数据。
- R3 或未授权素材不进 cue 表；lint 拦不住的，人来拦。
