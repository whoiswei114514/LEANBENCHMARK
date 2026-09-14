"""Real Docker/Lean smoke test. No provider call and no benchmark score."""
from __future__ import annotations

import argparse
import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from leanbenchmark.verifier import frame_source, make_source, parse_kernel


def check(image, statement, proof):
    source = make_source(statement, proof)
    name = "leanbenchmark-install-check-" + uuid.uuid4().hex
    args = [
        "docker", "run", "--rm", "--name", name, "-i", "--network", "none",
        "--memory", "2g", "--memory-swap", "2g", "--cpus", "1", "--pids-limit", "128",
        "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "10001:10001",
        "--env", "HOME=/tmp", image,
    ]
    try:
        result = subprocess.run(args, input=frame_source(source), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=130)
        output = result.stdout.decode(errors="replace")
        return {**parse_kernel(result.returncode, output), "output": output, "exit_code": result.returncode}
    except subprocess.TimeoutExpired:
        return {"passed": False, "output": "Docker verification exceeded 130 seconds", "exit_code": 124}
    finally:
        subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="leanbenchmark-lean:4.33.1")
    parser.add_argument("--report", type=Path, default=Path("work/installation-check.json"))
    args = parser.parse_args()
    results = []
    cases = [
        ("valid_arithmetic", "forall n : Nat, n <= n + 3", "by\n  intro n\n  omega", True),
        ("valid_algebra", "forall x y : Real, (x+y)^2 = x^2+2*x*y+y^2", "by\n  intro x y\n  ring", True),
        ("false_target", "1 = (2 : Nat)", "by\n  rfl", False),
        ("sorry_rejected", "False", "by\n  sorry", False),
        ("extra_axiom_rejected", "False", "by\n  axiom bad : False\n  exact bad", False),
        ("native_decide_rejected", "1 = (1 : Nat)", "by\n  native_decide", False),
    ]
    for name, statement, proof, expected in cases:
        try:
            result = check(args.image, statement, proof)
        except ValueError as exc:
            result = {"passed": False, "output": str(exc), "policy_rejected": True}
        result.update(name=name, expected=expected, correct=result["passed"] == expected)
        results.append(result)
        print(f"{'PASS' if result['correct'] else 'FAIL'} {name}: {result['output'][:500]}", flush=True)
    image_id = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", args.image],
                                       text=True).strip()
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "image": args.image,
              "image_id": image_id, "results": results, "all_passed": all(r["correct"] for r in results),
              "notice": "Infrastructure integration evidence, not an LLM benchmark result."}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf8")
    raise SystemExit(0 if report["all_passed"] else 1)


if __name__ == "__main__":
    main()
