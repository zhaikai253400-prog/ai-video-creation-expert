# 成片评分卡（各关卡结论汇总，交付前必填）

> 目的：把散落在十几份文档里的关卡结论收成一张表，**让用户一眼看到哪里过了、哪里是将就、哪里没做**。
> 定位：只汇总结论与证据路径，**不复制正文**。正文在各关卡文档里，评分卡只写"结论 + 依据文件 + 未做项"。
> 落盘：`03_work/delivery-scorecard.md`，与 `03_work/delivery-check.md` 一起在交付前完成；有 FAIL 不交付。

## 1. 关卡结论表

每项填 **PASS / WARN / FAIL / 未做 / 不适用**，并写依据文件与一句话结论。写不出依据文件的项，一律填「未做」，不许写 PASS。

| 关卡 | 结论 | 依据文件 | 一句话结论 |
|---|---|---|---|
| 档位与规格 | | `brief.md` / `plan.md` | L__，__x__ / __fps / __ 秒 / 清晰度 __ 档 |
| 剧本质量（25 项自检） | | `screenplay.md` / 剧本自检记录 | |
| 分镜通用 lint | | `storyboard_lint.sh` 输出 | 错误 __ / 警告 __ |
| 分镜尾帧交接 lint | | `storyboard_handoff_lint.sh` 输出 | 错误 __ / 警告 __ |
| 节拍对拍（有 BGM 时） | | `03_work/beat-grid/beat-grid.md` | BPM __ 人工确认：是/否；不对拍镜号 __ |
| 生成授权与合规 | | `content-compliance.md` / `provenance.md` | 渠道档位 __，AI 标识处理 __ |
| 全镜确认门禁 | | `03_work/shot-acceptance.md` | 全部通过：是/否，确认时间 __ |
| 镜头衔接十维 / 十一维 | | `03_work/continuity-check.md` | 检查切点 __ 对，P0/P1 剩余 __ |
| 尾帧交接链 | | `03_work/frame-handoff.md` | 交接 __ 对，作废重出 __ 对 |
| 后期转场门禁（改过转场时） | | `../../cinema-craft/references/post-transition-gate.md` | 六类逐项：__ |
| 场景运动（全类型） | | `scene-motion-gate.md` / 分镜 | 写动态没动 __ 镜，意外冻结 __ 镜 |
| 提示词落地 | | `prompt-qa.md` / `03_work/prompts/` | 场景运动/运镜/特效编号漏写 __ 处 |
| 成片规格脚本检查 | | `check.sh` 输出 | 分辨率/时长/音轨/黑场/响度 |
| 逐帧肉眼检查 | | `03_work/delivery-check.md` | 字幕错字 __，脸/手问题 __，安全区 __ |
| 交付说明 | | `04_output/delivery-note.md` | 形态/合规声明/未做项是否写全 |

## 2. 交付许可

```markdown
## 交付结论
- FAIL 项数：__（>0 不许交付，先修）
- WARN 项数：__（逐条写明为什么可以带着交付 / 需要用户知情）
- 未做项：__（必须写进 delivery-note.md 交给用户，不许隐瞒）
- 需用户本人看的项：流畅度 / 情绪 / 配音观感（AI 无法通过抽帧判断）
- 结论：可交付 / 修后交付 / 不交付（原因 __）
```

**红线**：

- 任何一项 FAIL 或「未做」但没写进 `delivery-note.md`，都不许交付。
- WARN 超过 3 条，要在交付消息里逐条说出来，不许用"整体不错"糊过去。
- 评分卡是**给自己和用户看的验收证据**，不是给平台审核的伪装材料；不许为了好看把 FAIL 改成 PASS。

## 3. 与复盘闭环的衔接

交付后按 `retrospective-loop.md` 把用户修改意见分类回填到风格卡与规则；评分卡里 WARN 与未做项优先作为复盘输入——用户真正挑出来的毛病，往往就是当初被写成了 WARN 的那几项。
