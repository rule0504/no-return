#!/bin/bash
# Playwright headless Chromium environment for this workspace
export LD_LIBRARY_PATH=/workspace/.local/syslibs/usr/lib/x86_64-linux-gnu:/workspace/.local/syslibs/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export TMPDIR=/workspace/.cache/tmppw
cd /workspace/work/no-return
python3 build.py || exit 1
exec python3 "$@"
