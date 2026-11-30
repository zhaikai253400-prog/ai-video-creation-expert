# 东方神话 / 仙侠 / 玄幻 / 动漫：视觉提示词专项

本文件是 `visual-prompt-craft` 的类型专项参考。12 槽框架照常使用，这里只补齐这三类**专属的语汇、色板、媒介与法术镜头写法**。与类型判定冲突时，先按 `video-studio/references/video-genres.md` 定类型；**真人 AI 短剧不读本文件的动漫语汇**，只读「东方神话/仙侠写实向」那一节，且不套法阵、飘带、赛璐璐速度线。

---

## 1. 三个类型不是一回事

| 类型 | 视觉目标 | 常用媒介 | 与真人的边界 |
|---|---|---|---|
| 东方神话 / 国风 | 古朴、仪式感、山水与器物纹样 | 水墨、工笔、壁画感、写实电影感 | 可写实拍，也可动画化；不要随便加日系速度线 |
| 仙侠 / 玄幻 | 修行体系可视化：灵气、法宝、境界差异 | 国漫 3D、电影感写实、水墨+光效 | 真人短剧慎用飘带/法阵转场；仙侠动漫可自由使用 |
| 动漫 / 漫剧 | 风格化、线条与色块、夸张运动 | 赛璐璐、日系 2D、国漫 3D、漫画网点 | 只有判定为动漫时才启用动漫语汇 |

**判定顺序**：先定类型 → 再定写实/风格化 → 最后才从本文件取词。类型没定就取词，最容易把真人短剧写成动漫。

---

## 2. 东方视觉语汇词典（中英对照）

| 中文元素 | 英文写法 | 用在哪 |
|---|---|---|
| 云海、云阶、云海仙山 | `sea of clouds, cloud staircase, mountains above the clouds` | 仙境开场、腾云、场景转换 |
| 飞檐、斗拱、雕梁画栋 | `upturned eaves, dougong brackets, carved beams` | 仙宫、殿宇、门派建筑 |
| 符箓、符文、金色篆文 | `talisman paper, glowing seal script, golden runes` | 起手、结界、法宝激活 |
| 法阵、阵纹、八卦盘 | `magic circle, array formation, bagua trigram pattern` | 蓄能、释放、封印 |
| 法宝、法器、玉符 | `magical artifact, jade talisman, ritual implement` | 角色身份、出手、决胜 |
| 灵光、金光、紫气 | `spiritual glow, golden radiance, purple qi` | 境界差异、突破、开大 |
| 剑气、剑痕、剑意 | `sword qi, sword aura, residual blade trail` | 御剑、剑修、远程斩击 |
| 灵兽、瑞兽、神兽 | `spirit beast, auspicious beast, divine beast` | 坐骑、契约兽、战斗伙伴 |
| 水墨、留白、泼墨 | `ink wash painting, negative space, splashed ink` | 国风包装、片头、转场 |
| 青灯、古砚、竹简 | `oil lamp, inkstone, bamboo slips` | 静场、文戏、门派日常 |
| 香炉青烟、帷幕、宫灯 | `incense smoke, silk curtains, palace lanterns` | 氛围、仪式、慢镜 |
| 玉石、青铜、鎏金 | `jade, bronze, gilded gold` | 材质、器物质感 |

**规则**：元素选 2–3 个就够，堆满会变成元素展示。每个元素要**服务当前镜头的功能**（起手 / 蓄能 / 释放 / 余波），不做纯装饰。

---

## 3. 色板（直接写进提示词的固定段）

| 色板名 | 中文写法 | EN | 适合 |
|---|---|---|---|
| 仙侠青碧 | 青蓝冷底、金色点缀、低饱和雾气 | `cool teal-blue base with gold accents, desaturated mist` | 仙侠、门派、夜戏 |
| 水墨丹青 | 黑白灰为主、朱砂一点、大面积留白 | `ink black, white and grey with a single vermilion accent, generous negative space` | 国风、神话、片头 |
| 玄幻暗金 | 深紫黑底、暗金纹路、紫电高光 | `deep purple-black with dark gold patterns, violet lightning highlights` | 玄幻、魔道、突破 |
| 神话朱金 | 朱红、鎏金、暖烛光、高对比 | `vermilion and gilded gold, warm candlelight, high contrast` | 神话、庙宇、祭典 |
| 日系热血 | 高饱和纯色、黑碎片、纯白爆点 | `high-saturation primaries, black shards, pure white flash` | 日漫战斗、大招 |
| 国漫 3D 仙侠 | 冷青底、通透皮肤、柔金边缘光 | `cool cyan base, translucent skin shading, soft golden rim light` | 国漫 3D 漫剧 |

**系列一致性**：同一部片把选中的色板段**逐字复用**，不要每条改一个说法。色板与 `cinema-craft/references/genre-recipes.md` 的风格配方保持一致；那里已有「国风/仙侠/水墨 = 青蓝冷底 + 金橙点缀」「日系热血 = 高饱和纯色 + 黑碎片」，不要另起一套冲突色板。

---

## 4. 媒介与质感

| 媒介 | 提示词写法 | 用途 |
|---|---|---|
| 水墨 / 工笔 | `ink wash texture, xuan paper grain, fine brushwork` | 国风、神话、片头转场 |
| 壁画 / 岩彩 | `mural texture, mineral pigment, weathered plaster` | 古刹、神话场景 |
| 国漫 3D | `stylized 3D animation, smooth shading, clean edge light` | 仙侠漫剧、玄幻漫剧 |
| 日系赛璐璐 | `cel shading, flat color blocks, crisp line art` | 日漫、漫剧 |
| 漫画网点 | `manga screentone dots, high contrast ink` | 漫画分格化、定格 |
| 电影感写实 | `photorealistic, volumetric fog, practical light` | 东方神话写实向 |

**互斥提醒**：`cel shading` 与 `photorealistic` 不要同镜出现；`ink wash` 与 `crisp digital` 同镜要写明主次（例如「水墨背景 + 写实人物」）。

---

## 5. 法术 / 斗法镜头提示词模板

法术镜头用「起手 → 蓄能 → 释放 → 余波」四段（节拍设计见 `action-choreography/references/eastern-fantasy-anime.md`），**一个镜头只写其中一段**。

```
【段位：起手 / 蓄能 / 释放 / 余波】，[角色身份与修行特征]，
[手印/剑诀/唤器/符箓的具体动作]，[灵气/能量从哪里来、往哪里去]，
[场景 + 色板 + 光色 + 媒介质感]，
[景别 + 机位 + 镜头运动]，[该段的视觉反馈：光/粒子/阵纹/冲击波/尘雾]，
[结束状态，供下一镜接]。
一镜一事。不要：[与类型冲突的语汇 + 干扰项]。
```

### 示例 5.1 仙侠·蓄能段（国漫 3D）

> 蓄能段：一名青白衣衫的剑修站在云海之上的石阶，右手两指并拢结剑诀，左手托一枚悬浮的玉符；玉符表面浮现金色篆文，灵气从他脚下的云层呈螺旋状汇入指尖，衣袍与发梢被气流吹起；青蓝冷底、金色点缀、低饱和雾气，国漫 3D 风格化渲染、柔金边缘光；中景略低机位，镜头缓慢推近，阵纹在人物脚下逐圈亮起；镜头结束时玉符金光收拢成一点、剑修眼神抬起的特写。一镜只写蓄能。不要：真人写实皮肤质感、日系速度线、额外人物。

### 示例 5.2 神话·释放段（水墨 + 写实）

> 释放段：一位披朱红袍的司祭在高台前扬手抛出符箓，符箓在半空化为一道朱金光柱向下劈落，光柱接触地面处石阶裂开、烟尘沿裂纹扩散；朱红与鎏金高对比、暖烛光、水墨云气在光柱边缘晕开；大远景展示高台与光柱全貌，固定机位，主体居中；反馈为短促震镜与体积光扩散；镜头结束时烟尘遮住下半画面，只余光柱顶端。一镜只写这一击。不要：赛璐璐平涂、漫画网点、多余符箓。

### 示例 5.3 日漫·命中余波段

> 余波段：蓝发少年一拳命中对手后收拳，冲击波以接触点为中心向四周扩散，地面被掀起的碎石悬在半空；高饱和纯蓝与纯白爆点、黑色碎片飞散，赛璐璐平涂、清晰线稿、漫画网点阴影；近景低机位，镜头轻微推近，爆点做一帧纯白闪光；冲击波边缘有速度线但主体本身不拉变形；镜头结束时碎石开始下落、对手倒退的身影仍在画面内。一镜只写余波。不要：写实物理光、胶片颗粒、真人皮肤质感。

---

## 6. 动漫化提示词专用参数

只有判定为动漫时启用：

| 参数 | 中文 | EN |
|---|---|---|
| 赛璐璐 | 平涂色块、清晰线稿、无渐变 | `cel shading, flat colors, clean line art, no gradients` |
| 网点 | 漫画网点阴影 | `manga screentone dots` |
| 速度线 | 集中线、放射速度线 | `speed lines, radial focus lines` |
| 夸张透视 | 强透视、鱼眼变形、拉伸 | `extreme perspective, fisheye distortion, smear frame` |
| 冲击帧 | 一帧纯白/纯黑、黑白高对比 | `impact frame, one-frame white flash, high-contrast black and white` |
| 能量拖尾 | 光带拖尾、轨迹残像 | `energy trail, afterimage, motion smear` |
| 变形 | 非写实人体拉伸与挤压 | `squash and stretch, stylized deformation` |

**与真人片的隔离**：这些词在真人 AI 短剧里一律不用（`cinema-craft/references/genre-recipes.md` 已把「任何法阵/飘带/速度线转场」列为真人短剧禁用）。写实东方神话只用「体积光、雾、粒子、震镜」，不用平涂、网点、速度线、变形。

---

## 7. 本类型自检（在通用 13 项之外加查）

- [ ] 类型已判定：东方神话 / 仙侠玄幻 / 动漫，三者没有混用。
- [ ] 真人片没有出现赛璐璐、网点、速度线、变形、法阵转场。
- [ ] 动漫片没有混入 `photorealistic` 或胶片颗粒（除非明确是写实混搭）。
- [ ] 色板段与 `genre-recipes.md` 对应风格一致，并在系列镜头中逐字复用。
- [ ] 法术镜头只写了四段中的一段，起止状态清楚，下一镜接得上。
- [ ] 东方元素用了 2–3 个且各有功能，没有堆成元素展示。
- [ ] 能量方向（从哪来、往哪去）写明，观众能看出因果。
- [ ] 特效 ID 与 `vfx-studio` 编号一致（A1 法阵、E3 速度线、C2 体积光等），没有另造一套。
