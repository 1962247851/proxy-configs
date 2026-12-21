# 恢复 OR-Mihomo 策略

先在 Clash Verge Rev 更新并选中自己的 OR-Mihomo 订阅。工具从 GitHub 读取 [defaults.yaml](../defaults.yaml)，操作当前配置的 27 个手选组，不碰 DNS、订阅地址、全局模式和自动测速历史。手选组有缓存时，更新订阅本身不会保证重置。请先停止其他自动切换工具，执行期间不要切订阅。已有连接可能继续使用旧出口。

## Mac 和 Windows

下载 [仓库 ZIP](https://github.com/1962247851/proxy-configs/archive/refs/heads/main.zip)，解压后保留整个 mihomo 目录。在 mihomo/reset 打开终端。需要 Python 3.9+ 和 PyYAML 6。若当前 Python 已有 PyYAML，可跳过安装。

Mac 首次准备（终端）：

```sh
python3 -m venv "$HOME/.or-reset-venv"
"$HOME/.or-reset-venv/bin/python" -m pip install "PyYAML>=6,<7"
chmod +x Reset.command
```

Windows 首次准备（PowerShell，已安装 Python 并加入 PATH）：

```powershell
python -m venv "$HOME\.or-reset-venv"
& "$HOME\.or-reset-venv\Scripts\python.exe" -m pip install "PyYAML>=6,<7"
```

**日常使用**：从菜单栏或系统托盘完全退出 Clash Verge Rev，双击 Mac 的 `Reset.command` 或 Windows 的 `Reset.cmd`，成功后重新打开客户端。双击会直接应用。Mac 如不能双击，在终端执行 `sh Reset.command --apply`。

[Clash Verge Rev 会重新应用订阅里的 selected 记录](https://github.com/clash-verge-rev/clash-verge-rev/blob/0617d5e8fec7277cd421a82e83cec94239ae8d7b/src-tauri/src/config/profiles.rs)。工具只替换 profiles.yaml 中当前订阅的 selected 字段，检查其他字段不变后原子写入。预览比较的是保存记录，无记录时即使内核当前恰好是默认值，也会写入明确选择。若原来没有记录，回退时移除新增记录，不清理内核缓存。

| 操作 | Mac 终端 | Windows PowerShell |
|---|---|---|
| 仅预览 | `sh Reset.command --preview` | `.\Reset.cmd --preview` |
| 恢复全部 | `sh Reset.command --apply` | `.\Reset.cmd --apply` |
| 只恢复 4 个住宅中转 | `sh Reset.command --scope relay --apply` | `.\Reset.cmd --scope relay --apply` |
| 只恢复 19 个业务组 | `sh Reset.command --scope apps --apply` | `.\Reset.cmd --scope apps --apply` |
| 回退一次变更 | `sh Reset.command --restore "备份路径" --apply` | `.\Reset.cmd --restore "备份路径" --apply` |

业务组不包括节点选择、手动切换、稳定出口和下载出口。去掉表中带范围或回退命令的 --apply 可预览。网络不可用时加 --local 使用随附版本。策略组名称增删时请更新完整工具。便携版或自定义配置目录可追加 --directory "包含 profiles.yaml 的目录"。

**运行中临时切换**：在上面的命令追加 --live，只调用 [Mihomo API](https://wiki.metacubex.one/api/)。从 clash-verge.yaml 获取控制端口和密钥，仅访问 127.0.0.1。也可追加 --port 端口号并在终端隐式输入密钥。需要已启用本机 HTTP 控制器，无需开放局域网访问。重启或切订阅可能恢复旧记录。在线回退也要加 --live，并保持相同端口和订阅。

## OpenClash

需要 Ruby、YAML 和 curl。将 defaults.yaml 与 reset/openclash.rb 保持相同相对位置，例如放在 /root/or-policy-reset。默认读取 /etc/openclash/OR-SUB.yaml，可用 --config 指定实际运行配置。仅连接本机控制器。无需重启内核。

```sh
cd /root/or-policy-reset
ruby reset/openclash.rb
ruby reset/openclash.rb --apply
ruby reset/openclash.rb --scope relay --apply
ruby reset/openclash.rb --scope apps --apply
ruby reset/openclash.rb --restore /root/or-reset-backups/实际文件名.yaml --apply
```

默认预览。支持 --local。检查输出中检查组数和差异组数，应用后重复预览应显示零差异。

## 备份和验证

只有存在差异且应用时才保存备份，路径会显示在终端。桌面保存在配置目录的 or-reset-backups，路由保存在当前用户家目录的 or-reset-backups。每份备份只记录当次修改的组及其原选择和必要的标识，不含控制密钥或订阅 URL。回退仅使用自己生成的同模式备份。如原节点已下线，先更新订阅再检查。在线切换逐组写入并回读，失败时尝试撤回，断电或控制器失联时需按备份核对。不会取消 URL-test 组的人工固定，也不能保证上游节点可用。

在本目录运行 `python -B -m unittest -v` 可用模拟配置和回环 HTTP 服务测试桌面工具。测试不读取个人订阅。
