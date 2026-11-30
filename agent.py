"""Release readiness report powered by the OpenMinion 0.1 Python SDK."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

from openminion import Agent, ProviderError, tool

REPO_ROOT: Path | None = None
TOOL_CALLS = 0
TOOL_EVIDENCE: dict[str, object] | None = None


def inspect_repository(root: Path) -> dict[str, object]:
    """Collect bounded, deterministic evidence without reading file contents."""
    if not root.is_dir():
        raise ValueError(f"repository directory does not exist: {root}")

    def files(patterns: tuple[str, ...], directory: Path | None = None) -> list[str]:
        base = directory or root
        if not base.is_dir() or base.is_symlink():
            return []
        matches: set[str] = set()
        for pattern in patterns:
            for path in base.glob(pattern):
                if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
                    matches.add(path.relative_to(root).as_posix())
        return sorted(matches)[:10]

    evidence: dict[str, object] = {
        "repository": root.name,
        "readme": files(("README", "README.*", "readme.*")),
        "license": files(("LICENSE", "LICENSE.*", "COPYING", "COPYING.*")),
        "tests": files(("test_*.py", "*_test.py", "test_*.js", "*.test.js", "*.test.ts"), root / "tests"),
        "ci": files(("*.yml", "*.yaml"), root / ".github" / "workflows"),
    }
    evidence["checks"] = {key: bool(evidence[key]) for key in ("readme", "license", "tests", "ci")}
    evidence["verdict"] = "READY" if all(evidence["checks"].values()) else "NOT READY"
    return evidence


@tool(min_scope="READ_ONLY", idempotent=True)
def check_repository() -> str:
    """Inspect the configured repository for README, license, tests, and CI."""
    global TOOL_CALLS, TOOL_EVIDENCE
    if REPO_ROOT is None:
        raise RuntimeError("repository root has not been configured")
    TOOL_EVIDENCE = inspect_repository(REPO_ROOT)
    TOOL_CALLS += 1
    return json.dumps(TOOL_EVIDENCE, sort_keys=True)


INSTRUCTIONS = (
    "You are a release assistant. Call check_repository, then explain its factual "
    "evidence in a concise report. Use its verdict exactly. List missing checks "
    "and specific next actions. Do not claim that tests or CI passed: only their "
    "presence was checked. Do not invent files, results, or vulnerabilities."
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="repository directory to inspect")
    parser.add_argument("--config", type=Path, default=None, help="OpenMinion provider config")
    args = parser.parse_args()

    global REPO_ROOT, TOOL_CALLS, TOOL_EVIDENCE
    REPO_ROOT = args.repository.expanduser().resolve(strict=True)
    TOOL_CALLS = 0
    TOOL_EVIDENCE = None
    config_path = args.config or os.environ.get("OPENMINION_CONFIG")
    kwargs: dict[str, object] = {"config_path": str(config_path)} if config_path else {}
    try:
        with Agent(
            instructions=INSTRUCTIONS,
            tools=[check_repository],
            forced_tools=["check_repository"],
            session_id=f"repo-readiness-{uuid4().hex}",
            **kwargs,
        ) as agent:
            result = agent.run("Inspect the configured repository and report its release readiness.")
    except ProviderError as exc:
        parser.exit(1, f"provider failed: {exc.code}: {exc.message}\n")

    if TOOL_CALLS < 1 or TOOL_EVIDENCE is None:
        parser.exit(2, "OpenMinion did not execute the repository inspection tool\n")
    if not result.text.strip():
        parser.exit(3, "OpenMinion returned an empty analysis\n")
    print(json.dumps(TOOL_EVIDENCE, indent=2, sort_keys=True))
    print("\nModel analysis:\n" + result.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
