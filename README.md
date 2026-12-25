# proxy-configs

个人分流规则与 ACL4SSR NoAuto 自动合并仓库，仓库账号：`1962247851`。

## 目录

- [一键恢复 OR-Mihomo 默认策略](mihomo/reset/README.md) · Mac、Windows 和 OpenClash，支持预览、分组恢复、备份与回退。

- `rulesets/DIRECT/*.list`：普通 SubConverter 规则集，注入 `🎯 全球直连`。
- `rulesets/DIRECT/OrAiStatic.list`：AI 静态资源规则集，注入独立策略组 `🤖 Ai静态资源`。
- `rulesets/REJECT/*.list`：普通 SubConverter 规则集，注入 `🛑 全球拦截`。
- `rulesets/PROXY/*.list`：普通 SubConverter 规则集，注入 `🚀 节点选择`。
- `rules/DIRECT/*.yaml` / `rules/REJECT/*.yaml` / `rules/PROXY/*.yaml`：可选 Mihomo 远程 classical Rule Provider；保留支持，但默认没有启用，避免重复规则。
- `scripts/sync_acl4ssr.py`：下载最新 ACL4SSR_Online_Full_NoAuto.ini 并自动插入自定义规则。
- `.github/workflows/sync-acl4ssr.yml`：每 6 小时、手动或规则文件变动时运行。

## RustDesk 与 TUN

基础模板和 OpenClash DNS 后处理均将 `+.ordinaryroad.tech` 加入 Fake-IP 排除列表。订阅转换后，`RustDesk` 和 `rustdesk` 两条进程规则优先走 DIRECT。共享模板在 `tun.route-exclude-address` 中排除云主机 `43.142.66.116/32`，对采用该设置的所有客户端和该 IP 的所有端口生效。TUN 开关、协议栈和自动路由由客户端管理。

- Clash Verge Rev 更新完整订阅后重开 TUN。在 Mac 执行 `route -n get 43.142.66.116`，核实出口为实际网络接口。若仍走 Clash 的 utun，检查本机 TUN 排除列表是否覆盖订阅，保留原有条目并追加该 /32。
- OpenClash 常规 DNS 后处理保留输入 TUN 配置。便携导出只从 TUN 配置中继承上述云主机例外，不携带路由器私有网段。云主机换 IP 时同步修改模板和导出脚本，提交后更新生成脚本的 CLASH_BASE_REF 并重新生成 INI。

- FlClash 更新完整订阅后，在实际运行配置中检查上述列表与规则。若客户端覆写 DNS，请在覆写中保留该项。进程匹配需要本机内核能识别进程。DIRECT 流量仍可经过 TUN。
- OpenClash 无法识别局域网终端的进程，继续依赖 OrCustom 的域名规则。使用本地 DNS 覆写时同步更新 `scripts/native_dns.rb`。便携快照需要重新导出。
- 测试时保留 TUN，重新打开 RustDesk，用普通 ID 连接并检查会话类型。若仍失败，用 ID 加 `/r` 对照。真实 DNS 无法保证打洞成功。

## 使用步骤

1. 将压缩包内文件上传到公开仓库 `1962247851/proxy-configs` 的 `main` 分支（合并/覆盖相同路径）。
2. 在 **Actions → Sync ACL4SSR NoAuto → Run workflow** 手动触发一次。工作流会自动产生 `subconverter/ACL4SSR_Online_Full_NoAuto.ini`。
3. 把现有 SubConverter 请求中 `config=` 的值改为：

   `https://raw.githubusercontent.com/1962247851/proxy-configs/main/subconverter/ACL4SSR_Online_Full_NoAuto.ini`

   其他参数不变。OpenClash 重新更新配置订阅一次。
4. 后续编辑 `rulesets/DIRECT/OrCustom.list` 或 `rulesets/DIRECT/OrAiStatic.list`。当前 Mihomo 基础配置中的 `OrCustom` Provider 支持单独刷新。普通 `.list`（包括 `OrAiStatic.list`）在 **SubConverter 重新转换时** 拉取，OpenClash 需重新更新主订阅才会生效。

## Or 前缀自动重命名

可以上传 `rulesets/DIRECT/Custom.list`，脚本会将文件重命名为 `OrCustom.list`，并在一次 GitHub Actions 运行中提交重命名结果和生成的 INI。文件已是 `OrCustom.list` 则不会重复添加前缀。`steam.list` 会变成 `OrSteam.list`。若目标文件已存在会报错以防覆盖。

**注意**：脚本只为未以 `Or` 开头的文件添加前缀、将原首字母大写，并不会将 `my_custom.list` 等任意命名转换为标准大驼峰。推荐新建文件时直接使用 `OrMyCustom.list`。

## 自定义和更新说明

- 修改现有 `.list` 内容：工作流可运行并检查 NoAuto 模板，但生成的 INI 引用 URL 不变；OpenClash 下次更新完整订阅时通过转换服务加载最新 `.list`（转换服务可能存在缓存）。
- 新增/删除 `.list`：工作流自动更新生成的 INI；OpenClash 下次更新完整订阅获得新规则集。
- 修改 `.yaml`：Mihomo 使用 `clash-classic:` Provider 时可按 3600 秒独立更新；若新增/删除 Provider 仍需要主订阅更新。
- ACL4SSR 上游更新：Actions 每六小时检查；OpenClash 仍需更新主订阅。
- 工作流需要 `contents: write` 权限；若 GitHub 禁止 Actions 写入，需在仓库 Actions 设置中授权。

**优先级**：个人规则插入原版 ACL4SSR 第一条规则之前。不要在 `.list` 和 `.yaml` 中同时维护相同域名，避免重复。

## AI 静态资源策略组

- `rulesets/DIRECT/OrAiStatic.list` 使用独立策略组 `🤖 Ai静态资源`，默认选项为 `DIRECT`。
- 可切换到 `🚀 节点选择`、`🚀 手动切换`（含 1、2、3）、`🔗 住宅中转专用`或日本、法国、美国的无限流量组。
- AI 静态资源规则位于个人规则最前面，优先于后续的 AI 平台和漏网之鱼规则。
- 编辑 `OrAiStatic.list` 后，需要重新更新主订阅。
- `oaistatic.com` 统一在 `OrAiStatic.list` 中维护，避免在 `OrCustom.list` 中重复添加。

## 住宅节点分组

- `🏠 住宅节点1/2/3` 按名称收录相应编号的住宅节点，例如 `东京-住宅节点1`。
- 在住宅节点的配置中设置 `dialer-proxy`，分别指向 `🔗 住宅中转专用1`、`🔗 住宅中转专用2` 或 `🔗 住宅中转专用3`。
- 中转候选排除住宅和高倍率节点。相应组无匹配节点时使用 `REJECT`。

## Mihomo 原生 DNS（可选后处理）

现有 INI 保持兼容。转换器会重建策略组，需要在转换完成后运行 [native_dns.rb](scripts/native_dns.rb)。仅下载原 INI 不会启用此功能。目标为使用单个订阅 provider、Fake-IP blacklist、已缓存规则和节点的 OpenClash。依赖 Ruby 和 Psych，默认配置名为 `OR-SUB.yaml`。

- 路由模式在 OpenClash 的最后一个配置覆写步骤调用 `ruby /etc/openclash/custom/or-native-dns.rb "$1"`。先把脚本安装到该路径，保留原文件备份。要求已存在 oc-cn-domain 和 rule_provider/or-dns-ads.mrs。首次启用前用副本和对应内核的 -t 验证。脚本不管理防火墙、dnsmasq 或客户端的系统 DNS。
- 便携模式在路由上执行下列命令。输入为转换后的原始配置，输出为私有快照。使用受信任的 SSH/SFTP 连接下载到本人设备，导入支持 inline provider 的 Mihomo 客户端。切勿上传输出文件至公开仓库、在线转换服务或工单。

```sh
cd /etc/openclash
umask 077
ruby custom/or-native-dns.rb --portable config/OR-SUB.yaml /root/mihomo-private.yaml
```

便携快照内含节点凭据与业务规则，订阅变动后需重新生成。关闭 LAN 共享，移除控制端及 BT 监听，DNS 只监听回环 1053。客户端需要自行接管系统 DNS，并具备 Country.mmdb。首次启动需有可用的不限流量节点，以便下载国内与轻量广告 MRS。保留客户端规则缓存。路由本地广告库与便携版 category-ads-all 的覆盖不同。

DNS-PROXY 默认选择 DNS-AUTO。DNS-NODES 复用节点文件，仅检查匹配的不限流量节点，周期 60 秒，超时 8 秒。探针是 Cloudflare DoH GET 的 HTTP 状态，无法证明其他解析商健康。DNS-FAST、DNS-UNLIMITED 分别用于测速与手动选择。地区、住宅和全量手选可能计费。已有 DoH 连接可能沿用之前的节点。空集拒绝，国外上游不设明文 fallback。国内及节点域名走直连加密 DNS。独立应用的 DoH、IPv6 和系统 DNS 仍需在客户端检查。

回退时恢复原覆写脚本及运行配置，重新加载内核。便携客户端切回原配置即可。
