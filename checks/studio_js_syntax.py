"""Syntax-check the studio ES modules the way Node actually loads them (stdin, UTF-8, ES module)."""

import subprocess
import sys
from pathlib import Path

STUDIO = Path(r"C:\Users\rog\Projects\wandering-earth-550w\studio\js")
failed = []
for path in sorted(STUDIO.glob("*.js")):
    result = subprocess.run(
        ["node", "--input-type=module", "--check"], check=False, input=path.read_bytes(),
        capture_output=True, timeout=60,
    )
    tail = result.stderr.decode("utf-8", "replace").strip().splitlines()
    print(f"{path.name}: exit={result.returncode} {tail[-1] if tail and result.returncode else ''}", flush=True)
    if result.returncode:
        failed.append(path.name)
print("ESM_SYNTAX_FAILED:", failed, flush=True)
sys.exit(1 if failed else 0)
