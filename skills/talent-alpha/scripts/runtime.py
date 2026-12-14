"""Check local resources and storage using capabilities observed by the host.

The JSON capability record is supplied by the orchestrator after inspecting its
actual tools. Python verifies the local requirements, not remote tool availability.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REQUIRED = (
    "PROFILE-SPEC.md",
    "skills/talent-alpha/SKILL.md",
    "skills/talent-alpha/scripts/render.py",
    "skills/talent-alpha/scripts/state.py",
    "skills/talent-alpha/scripts/targets.py",
    "skills/talent-alpha/scripts/research.py",
    "skills/talent-alpha/references/PUBLIC_SOURCE_RESEARCH.md",
    "skills/talent-alpha/references/EVENT_PIPELINE_SCHEMA.md",
    "skills/talent-alpha/references/OPENAI_RUNTIME.md",
    "skills/talent-alpha/references/00_SHARED_CORE.md",
    "skills/talent-alpha/references/03_TARGETING_PLAYBOOK.md",
    "skills/talent-alpha/scripts/continuity.py",
    "skills/talent-alpha/scripts/delivery.py",
    "skills/talent-alpha/references/DELIVERY.md",
    "skills/talent-alpha/references/GROUNDING_EXAMPLES.md",
    "skills/talent-alpha/scripts/runlog.py",
    "skills/talent-alpha/scripts/validate_card.py",
    "skills/talent-alpha/references/content-schemas/n8n-config.schema.json",
    "skills/talent-alpha/references/02_SOURCING_MATRIX.md",
    "skills/talent-alpha/references/content-schemas/card.content-schema.json",
    "skills/talent-alpha/references/templates/overnight_card.template.html",
    "agents/scanner.md",
    "agents/advocate.md",
    "agents/skeptic.md",
    "agents/critic.md",
)


def working_path(path):
    result = Path(path).resolve()
    if result == ROOT or ROOT in result.parents:
        raise ValueError("working data must be outside the installed plugin")
    return result


def check(work_dir, capabilities, mode):
    blockers = []
    for key in ("web_search", "independent_agents"):
        if type(capabilities.get(key)) is not bool:
            blockers.append(f"{key} must be an observed boolean")
    if (
        not isinstance(capabilities.get("host"), str)
        or not capabilities["host"].strip()
    ):
        blockers.append("host must identify the current execution environment")
    if capabilities.get("persistence") not in ("durable", "session"):
        blockers.append("persistence must be durable or session")
    models = capabilities.get("model_ids", [])
    if not isinstance(models, list) or any(not isinstance(x, str) for x in models):
        blockers.append("model_ids must be a list of exposed model identifiers")
    if mode == "live" and capabilities.get("web_search") is not True:
        blockers.append("web_search is required for a live scan")
    if mode != "setup" and capabilities.get("independent_agents") is not True:
        blockers.append("independent_agents is required; do not simulate both judges")
    if sys.version_info < (3, 10):  # noqa: UP036 - executable compatibility gate
        blockers.append("Python 3.10 or newer is required")
    blockers.extend(
        f"missing packaged resource: {p}" for p in REQUIRED if not (ROOT / p).is_file()
    )
    work = Path(work_dir).absolute()
    try:
        work = working_path(work)
        if not blockers:
            work.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryFile(dir=work) as probe:
                probe.write(b"Talent Alpha storage check")
    except (OSError, ValueError) as exc:
        blockers.append(str(exc))
    return {
        "status": "BLOCKED" if blockers else "READY",
        "blockers": blockers,
        "host": capabilities.get("host"),
        "live_scan_ready": not blockers
        and capabilities.get("web_search") is True
        and capabilities.get("independent_agents") is True,
        "mode": mode,
        "plugin_root": str(ROOT),
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "work_dir": str(work),
        "model_ids": models,
        "continuity": "working_folder"
        if capabilities.get("persistence") == "durable"
        else "export_restore",
        "capability_source": "orchestrator observation; not independently verified by this script",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check"])
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--capabilities", type=Path, required=True)
    parser.add_argument("--mode", choices=["setup", "live", "fixture"], default="live")
    args = parser.parse_args()
    try:
        capabilities = json.loads(args.capabilities.read_text(encoding="utf-8"))
        if not isinstance(capabilities, dict):
            raise TypeError("capabilities must be a JSON object")
        report = check(args.work_dir, capabilities, args.mode)
    except (OSError, ValueError, TypeError) as exc:
        report = {"status": "BLOCKED", "blockers": [str(exc)]}
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
