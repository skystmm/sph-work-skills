#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s)" != Darwin ]]; then echo "This installer requires macOS."; exit 1; fi
if [[ $# -eq 0 && -t 0 ]]; then
  trap 'rc=$?; read -r -p "Press Return to close..." _ || :; exit "$rc"' EXIT
fi
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
check=0
needs_browser=1
for arg in "$@"; do
  case "$arg" in
    --check|--check-update|--check-updates|--help|-h) check=1 ;;
    --skip-chrome|--upgrade) needs_browser=0 ;;
  esac
done
python_bin=""
for candidate in python3 python3.12 /opt/homebrew/opt/python@3.12/bin/python3.12 /usr/local/opt/python@3.12/bin/python3.12; do
  path=$(command -v "$candidate" || :)
  [[ -n "$path" && "$path" != /usr/bin/python3 ]] || continue
  if "$path" -I -B -c 'import sys,venv,ensurepip; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
    python_bin="$path"
    break
  fi
done
if [[ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" || -x "$HOME/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]]; then
  needs_browser=0
fi
if [[ "$check" == 0 && ( -z "$python_bin" || "$needs_browser" == 1 ) ]] && ! command -v brew >/dev/null; then
  echo 'Python or Chrome is missing. Homebrew can install the missing tools.'
  echo 'Homebrew installer: https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh'
  if [[ -t 0 ]] && read -r -p "Install Homebrew first? [y/N] " answer && [[ "$answer" =~ ^[Yy]$ ]]; then
    installer=$(/usr/bin/curl -q -fsSL --proto '=https' https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)
    /bin/bash -c "$installer"
    hash -r
  fi
fi
if [[ -z "$python_bin" ]]; then
  if [[ "$check" == 1 ]]; then echo 'Missing Python 3.10+ with venv and pip.'; exit 1; fi
  if ! command -v brew >/dev/null; then
    echo 'Python 3.10+ is missing. Install Homebrew from https://brew.sh/ or Python from https://www.python.org/ and retry.'
    exit 1
  fi
  brew install python@3.12
  python_bin="$(brew --prefix python@3.12)/bin/python3.12"
fi
"$python_bin" -I -B -X utf8 scripts/install_drafts.py "$@"
