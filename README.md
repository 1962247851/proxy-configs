1. 将压缩包内文件上传到公开仓库 `1962247851/proxy-configs` 的 `main` 分支（合并/覆盖相同路径）。
2. 在 **Actions → Sync ACL4SSR NoAuto → Run workflow** 手动触发一次。工作流会自动产生 `subconverter/ACL4SSR_Online_Full_NoAuto.ini`。
3. 把现有 SubConverter 请求中 `config=` 的值改为：

   `https://raw.githubusercontent.com/1962247851/proxy-configs/main/subconverter/ACL4SSR_Online_Full_NoAuto.ini`

   其他参数不变。OpenClash 重新更新配置订阅一次。
4. 后续编辑 `rulesets/DIRECT/OrCustom.list` 和 `rulesets/DIRECT/OrAiStatic.list`。普通 `.list` 在 **SubConverter 重新转换时** 拉取，OpenClash 需重新更新主订阅才会生效。

## AI 静态资源策略组

- `rulesets/DIRECT/OrAiStatic.list` 使用独立策略组 `🤖 AI静态资源`。
- 默认选项为 `DIRECT`，可切换到节点选择、手动切换或中转专用。
- 规则集优先于后续的 AI 平台和漏网之鱼规则。
- 不要在 `OrCustom.list` 和 `OrAiStatic.list` 中重复维护 `oaistatic.com`。
