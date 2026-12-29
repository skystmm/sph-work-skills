#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s)" != Darwin ]]; then echo "This installer requires macOS."; exit 1; fi
if [[ $# -eq 0 && -t 0 ]]; then
  trap 'rc=$?; read -r -p "Press Return to close..." _ || :; exit "$rc"' EXIT
fi
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
check=0
for arg in "$@"; do
  case "$arg" in --check|--help|-h) check=1 ;; esac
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
