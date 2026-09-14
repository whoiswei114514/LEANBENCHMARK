import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if not path.exists():
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as stream:
        stream.write(f"RUNNER_TOKEN={secrets.token_hex(32)}\nPORT=8765\nADMIN_TOKEN=\n")
    print("Created private .env without displaying secrets.")
else:
    print("Existing .env preserved.")

