#!/usr/bin/env bash
# Preview or install the project-local Memory Bank commands.
set -euo pipefail
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
exec python3 "$script_dir/install.py" "$@"
