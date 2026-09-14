"""Freeze installed package paths without running Lake in the verification image."""
import json
import os
from pathlib import Path

root = Path("/opt/mathlib")
manifest = json.loads((root / "lake-manifest.json").read_text())
paths = [
    root / ".lake" / "packages" / item["name"] / ".lake" / "build" / "lib" / "lean"
    for item in manifest["packages"]
]
paths.append(root / ".lake" / "build" / "lib" / "lean")
Path("/opt/lean-path").write_text(os.pathsep.join(str(path) for path in paths if path.is_dir()) + "\n")

