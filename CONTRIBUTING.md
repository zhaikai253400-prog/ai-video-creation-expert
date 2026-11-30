# 开发 / 分支 / 打包规范

本仓库根目录**就是专家包根目录**（`.codebuddy-plugin/`、`agents/`、`skills/`、`.mcp.json` 等）。
交付 zip 里统一带一层 `ai-video-creation-expert/` 前缀，由 `tools/package.py` 自动添加，仓库里不要手动建这层目录。

远端 `origin` 默认走 SSH：`git@github.com:zhaikai253400-prog/ai-video-creation-expert.git`。
若你的环境 HTTPS 更方便，可切回：`git remote set-url origin https://github.com/zhaikai253400-prog/ai-video-creation-expert.git`。
`.gitattributes` 里 `* -text` 禁止换行符自动转换，保证 Windows / Linux / CI 打出的包字节一致。

## 1. 分支模型（Git Flow）

| 分支 | 用途 | 从哪切 | 合到哪 |
| --- | --- | --- | --- |
| `main` | 已发布、可交付的稳定代码；每个发布点打 `vX.Y.Z` tag | — | 只接受 `release/*`、`hotfix/*` |
| `develop` | 日常集成主线，所有新改动先汇总到这里 | `main` | `release/*` |
| `feature/<短名>` | 单个能力/修复，例如 `feature/prompt-qa-tune` | `develop` | `develop` |
| `release/vX.Y.Z` | 发布准备：只改版本号、CHANGELOG、CAPABILITIES、README 统计 | `develop` | `main` + 回灌 `develop` |
| `hotfix/vX.Y.Z` | 线上紧急修复 | `main` | `main` + 回灌 `develop` |

初始状态：`main` 与 `develop` 都指向 v2.8.3，`main` 上有 tag `v2.8.3`。

## 2. 合并请求（强制）

GitHub 上对 `main`、`develop` 开启了**分支保护**：禁止直接 push（含仓库所有者），所有改动必须经 Pull Request 合并。
配套：`.github/PULL_REQUEST_TEMPLATE.md`（PR 检查清单）与 CI `Package Expert`（PR 时自动跑自检与打包）。

本机装一次钩子，直接 push 受保护分支时会被拦下并给出提示：

```bash
git config core.hooksPath tools/hooks
```

正确姿势：`git checkout -b feature/<短名> develop` -> 改代码 -> `git push -u origin feature/<短名>` -> GitHub 提 PR -> CI 通过 -> 合并。
钩子只是本地提醒，真正的强制力来自 GitHub 分支保护规则。

```bash
# 开始一项改动
git checkout develop && git pull
git checkout -b feature/<短名>
# ... 改代码 ...
git add -A && git commit -m "feat: ..." && git push -u origin feature/<短名>

# 在 GitHub 上提 PR 合回 develop；或本地合并
git checkout develop && git merge --no-ff feature/<短名> && git push

# 准备发版
git checkout -b release/v2.8.4 develop
# 改 .codebuddy-plugin/plugin.json 的 version（必须 > 市场当前版本）
# 同步 CHANGELOG.md / CAPABILITIES.md / README.md 的版本与统计
python tools/package.py --check
git add -A && git commit -m "chore: release v2.8.4"
git checkout main && git merge --no-ff release/v2.8.4
git tag -a v2.8.4 -m "v2.8.4"
git checkout develop && git merge --no-ff release/v2.8.4
git push origin main develop --tags
```

## 3. 打包

```bash
python tools/package.py                 # 自检 + 生成 dist/ai-video-creation-expert-vX.Y.Z.zip
python tools/package.py --check          # 只自检，不产出文件（CI / 提交前用）
python tools/package.py --install        # 打包 + 覆盖同步到本机 WorkBuddy 专家目录（会先自动备份）
python tools/package.py --out-dir D:/out # 指定输出目录
```

脚本会校验：版本号格式、`.mcp.json` 与 `dependencies` 授权声明、`agents`/`skills` 声明路径与 `SKILL.md` 齐全、
CHANGELOG 含当前版本、zip 与仓库逐文件哈希一致、无开发辅助文件混入。
版本号**只从** `.codebuddy-plugin/plugin.json` 读，别在别处硬编码。

`--install` 的默认目标是 `%USERPROFILE%\.workbuddy\plugins\marketplaces\my-experts`；
可用环境变量 `WB_EXPERT_HOME` 指向别的 marketplace 根目录。同步采用「只覆盖、不删目录」，
避免应用自动重写 `marketplace.json`；旧版残留文件会列出但不会自动删除。

GitHub Actions 会在 push 到 `main`/`develop`/`v*` tag 或提 PR 时自动跑一遍自检与打包，
产物在 workflow run 的 Artifacts 里，可直接下载上传市场。

## 4. 改动注意

- **版本号必须递增**：市场校验要求包内版本大于当前最新版本，降版本或复用版本会被拒。
- 新增/删除技能：同步改 `plugin.json` 的 `skills` 数组，以及 `CAPABILITIES.md` 的文档数、行数统计和 `README.md`。
- 授权相关：`.mcp.json` 里只能有 `${VAR}` 占位符与官方 `tokenSchema` 声明，**不要写真实密钥、不要在技能文档里写自然语言鉴权引导**（市场审核会判「未声明授权」）。
- 不要提交 `dist/`、`*.zip`、备份、`INSTALL-RECORD.md`、任何本地绝对路径或用户名；已在 `.gitignore` 里排除。
- 打包产物与仓库内容必须逐文件一致，`--check` 是发布前的固定动作。
