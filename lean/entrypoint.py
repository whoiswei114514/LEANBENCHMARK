import os
import pathlib
import subprocess
import sys

header = sys.stdin.buffer.readline(20)
try:
    size = int(header.strip())
except ValueError:
    print("error: invalid submission frame")
    raise SystemExit(2)
if not header.endswith(b"\n") or not 0 < size <= 120_000:
    print("error: submission size exceeded or invalid frame")
    raise SystemExit(2)
source = sys.stdin.buffer.read(size)
if len(source) != size:
    print("error: truncated submission frame")
    raise SystemExit(2)
path = pathlib.Path("/tmp/Benchmark.lean")
path.write_bytes(source)
try:
    env = os.environ.copy()
    env["LEAN_PATH"] = pathlib.Path("/opt/lean-path").read_text().strip()
    result = subprocess.run(
        [os.getenv("LEAN_BINARY", "/opt/elan/bin/lean"), "-j4", str(path)], cwd="/opt/mathlib", env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100,
    )
    sys.stdout.buffer.write(result.stdout[:64_000])
    raise SystemExit(result.returncode)
except subprocess.TimeoutExpired:
    print("error: Lean execution timed out")
    raise SystemExit(124)
