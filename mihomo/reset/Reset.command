#!/bin/sh
set -eu
export PYTHONUTF8=1
cd "$(dirname "$0")"
python=python3
if [ -x "$HOME/.or-reset-venv/bin/python" ]; then python="$HOME/.or-reset-venv/bin/python"; fi
if [ "$#" -gt 0 ]; then exec "$python" -B verge.py "$@"; fi
echo '请完全退出 Clash Verge Rev。只恢复当前订阅的策略选择。'
"$python" -B verge.py --apply || { echo '操作失败。请参考 README.md。'; read -r answer; exit 1; }
echo '按回车关闭'
read -r answer
