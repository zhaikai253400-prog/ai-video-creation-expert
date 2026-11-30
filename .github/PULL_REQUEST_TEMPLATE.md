## 改动内容
<!-- 一句话说明改了什么、为什么 -->

## 影响范围
- [ ] 技能 / 提示词文档
- [ ] 脚本 / 构建工具
- [ ] 版本号与统计（`plugin.json` / `CHANGELOG.md` / `CAPABILITIES.md` / `README.md`）
- [ ] 授权声明（`.mcp.json` / `plugin.json` 的 `dependencies`）

## 发布前自检
- [ ] `python tools/package.py --check` 通过
- [ ] 版本号已递增，且大于市场当前版本
- [ ] 未提交密钥、本地绝对路径、`dist/` 或 zip 产物
- [ ] 如新增/删除技能，已同步 `plugin.json` 的 `skills` 与 `CAPABILITIES.md` 统计

## 验证方式
<!-- 怎么确认改动生效；涉及生成链路时写明验证过的样例 -->
