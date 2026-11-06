from __future__ import annotations

import os
import re

import httpx

POLICY_VERSION = "lean-term-v3-imports"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
IMPORT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.]*$")
FORBIDDEN = re.compile(
    r"\b(sorry|admit|axiom|opaque|unsafe|partial|native_decide|run_tac|run_elab|"
    r"elab|macro|syntax|initialize|builtin_initialize|implemented_by|extern|"
    r"set_option|import|namespace|section|end|theorem|lemma|def|example|"
    r"attribute|instance|deriving|export|open|command|IO|ofReduceBool|"
    r"ofReduceNat|trustCompiler|debug|addDecl|mkAxiom|sorryAx|Lean|Lake|System|"
    r"unsafeCast|evalExpr|mkConst|getEnv|modifyEnv|run_[A-Za-z0-9_]+)\b"
)


def remove_comments(text: str) -> str:
    output = []
    depth, i = 0, 0
    while i < len(text):
        pair = text[i:i+2]
        if pair == "/-":
            depth += 1
            i += 2
        elif pair == "-/" and depth:
            depth -= 1
            i += 2
            if not depth:
                output.append(" ")
        elif not depth and pair == "--":
            end = text.find("\n", i)
            if end == -1:
                break
            output.append("\n")
            i = end + 1
        elif depth:
            i += 1
        else:
            output.append(text[i])
            i += 1
    if depth:
        raise ValueError("Unclosed Lean comment")
    return "".join(output)


def validate_fragment(text: str, *, proof: bool = False):
    if not text.strip() or len(text) > 50_000:
        raise ValueError("Empty or oversized Lean fragment")
    clean = remove_comments(text)
    if any(c in clean for c in ('#', '`', '"', "\u00ab", "\u00bb", "\x00", "\u202e", "\u202d")):
        raise ValueError("Commands, quoted identifiers, strings, and control escapes are prohibited")
    for char in clean:
        import unicodedata
        if unicodedata.category(char) in ("Cc", "Cf") and char not in "\t\n\r":
            raise ValueError("Invisible controls are prohibited")
    match = FORBIDDEN.search(clean)
    if match:
        raise ValueError(f"Prohibited Lean construct: {match.group(0)}")
    if proof and not clean.lstrip().startswith("by"):
        raise ValueError("Return a tactic proof beginning with 'by'")


def validate_imports(imports: list[str] | tuple[str, ...] | None) -> list[str]:
    values = ["Mathlib"] if imports is None else list(imports)
    if not values or len(values) > 32 or len(set(values)) != len(values):
        raise ValueError("Imports must contain 1-32 distinct pinned modules")
    for module in values:
        if not isinstance(module, str) or len(module) > 180 or not IMPORT_RE.fullmatch(module):
            raise ValueError("Invalid pinned import name")
        if module != "Mathlib" and not module.startswith(("Mathlib.", "Batteries.", "Std.", "Init.")):
            raise ValueError("Only pinned Mathlib/Lean support imports are allowed")
    return values


def make_source(statement: str, proof: str, imports: list[str] | None = None) -> str:
    validate_fragment(statement)
    validate_fragment(proof, proof=True)
    import_lines = "\n".join(f"import {module}" for module in validate_imports(imports))
    target = "\n".join("  " + line for line in statement.splitlines())
    body = "\n".join("  " + line for line in proof.splitlines())
    return (
        f"{import_lines}\n"
        "set_option autoImplicit false\n"
        "set_option maxHeartbeats 800000\n"
        "theorem benchmark_target :\n"
        f"{target}\n:=\n{body}\n"
        "#print axioms benchmark_target\n"
    )


def frame_source(source: str) -> bytes:
    payload = source.encode("utf-8")
    return str(len(payload)).encode("ascii") + b"\n" + payload


def parse_kernel(exit_code: int, output: str) -> dict:
    if exit_code != 0:
        return {"passed": False, "axioms": [], "reason": "Lean compilation failed"}
    match = re.search(
        r"'?benchmark_target'?\s+depends on axioms:\s*\[([^\]]*)\]", output, re.DOTALL
    )
    if match:
        axioms = [part.strip() for part in match.group(1).split(",") if part.strip()]
    elif re.search(r"'?benchmark_target'?\s+does not depend on any axioms", output):
        axioms = []
    else:
        return {"passed": False, "axioms": [], "reason": "Trusted axiom audit is missing"}
    forbidden = set(axioms) - ALLOWED_AXIOMS
    if forbidden:
        return {"passed": False, "axioms": axioms, "reason": "Non-allowlisted axioms: " + ", ".join(sorted(forbidden))}
    if re.search(r"\b(sorryAx|declaration uses .sorry.|error:)\b", output):
        return {"passed": False, "axioms": axioms, "reason": "Untrusted or erroneous declaration"}
    return {"passed": True, "axioms": axioms, "reason": "Kernel elaboration and axiom audit passed"}


class Verifier:
    def __init__(self):
        self.url = os.getenv("LEAN_RUNNER_URL", "http://127.0.0.1:18081").rstrip("/")
        self.token = os.getenv("RUNNER_TOKEN", "")

    async def health(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(self.url + "/health",
                                            headers={"X-Runner-Token": self.token})
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError):
            return {"available": False, "reason": "Lean runner unavailable"}

    async def check(self, statement: str, proof: str, imports: list[str] | None = None) -> dict:
        try:
            source = make_source(statement, proof, imports)
        except ValueError as exc:
            return {"passed": False, "output": str(exc), "axioms": [], "policy": POLICY_VERSION}
        async with httpx.AsyncClient(timeout=150) as client:
            response = await client.post(
                self.url + "/verify", headers={"X-Runner-Token": self.token},
                json={"statement": statement, "proof": proof, "imports": imports or ["Mathlib"]},
            )
            response.raise_for_status()
            result = response.json()
        if not isinstance(result, dict) or not isinstance(result.get("passed"), bool):
            raise ValueError("Lean runner returned an invalid verification result")
        result["policy"] = POLICY_VERSION
        from .domain import digest
        result["source_sha256"] = digest(source)
        return result
