"""Validate and build the portable Talent Alpha plugin, excluding runtime data."""

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
FILES = (
    "plugin.json",
    "MODULE.yaml",
    "AGENTS.md",
    "LICENSE",
    "README.md",
    "GLOSSARY.md",
    "PROFILE-SPEC.md",
    "CONNECTORS.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
)
TOOLS = ("tools/demo.py", "tools/package_plugin.py", "tools/check_acceptance.py")
# Explicit distribution inventory: unrelated workspace files never enter a ZIP.
PACKAGE_FILES = (
    FILES
    + TOOLS
    + (
        "agents/advocate.md",
        "agents/critic.md",
        "agents/scanner.md",
        "agents/skeptic.md",
        "assets/quick-start.svg",
        "assets/sample-card.png",
        "assets/setup-chat.svg",
        "docs/ACCEPTANCE.md",
        "docs/INSTALL.md",
        "docs/GOVERNANCE.md",
        "docs/adr/0001-preserve-installed-identity.md",
        "docs/agents/domain.md",
        "docs/agents/issue-tracker.md",
        "docs/agents/openai-runtime.md",
        "docs/architecture.md",
        "docs/how-it-works.md",
        "docs/verification/2026-12-02-openai.md",
        "docs/verification/2026-12-02-chatgpt.md",
        "evals/card-accuracy/prompt.md",
        "evals/grounding/prompt.md",
        "evals/fixtures/onepromptman-profile.md",
        "evals/fixtures/raw_events.json",
        "evals/fixtures/talent-alpha-state.json",
        "samples/01_Overnight_Card_SAMPLE.html",
        "skills/talent-alpha-setup/SKILL.md",
        "skills/talent-alpha/SKILL.md",
        "skills/talent-alpha/references/00_SHARED_CORE.md",
        "skills/talent-alpha/references/02_SOURCING_MATRIX.md",
        "skills/talent-alpha/references/03_TARGETING_PLAYBOOK.md",
        "skills/talent-alpha/references/EVENT_PIPELINE_SCHEMA.md",
        "skills/talent-alpha/references/OPENAI_RUNTIME.md",
        "skills/talent-alpha/references/PUBLIC_SOURCE_RESEARCH.md",
        "skills/talent-alpha/references/DELIVERY.md",
        "skills/talent-alpha/references/GROUNDING_EXAMPLES.md",
        "skills/talent-alpha/references/content-schemas/card.content-schema.json",
        "skills/talent-alpha/references/content-schemas/card.example-content.json",
        "skills/talent-alpha/references/content-schemas/n8n-config.schema.json",
        "skills/talent-alpha/references/templates/overnight_card.template.html",
        "skills/talent-alpha/scripts/continuity.py",
        "skills/talent-alpha/scripts/delivery.py",
        "skills/talent-alpha/scripts/render.py",
        "skills/talent-alpha/scripts/research.py",
        "skills/talent-alpha/scripts/runlog.py",
        "skills/talent-alpha/scripts/runtime.py",
        "skills/talent-alpha/scripts/state.py",
        "skills/talent-alpha/scripts/targets.py",
        "skills/talent-alpha/scripts/validate_card.py",
        "tests/fixtures/card-accuracy/advocate_verdicts.json",
        "tests/fixtures/card-accuracy/shortlist.json",
        "tests/fixtures/card-accuracy/skeptic_verdicts.json",
    )
)


def inside(root, name):
    if not isinstance(name, str) or not name.startswith("./") or "\\" in name:
        raise ValueError("manifest paths must start with ./")
    parts = name[2:].split("/")
    if any(p in ("", ".", "..") or ":" in p for p in parts):
        raise ValueError("manifest paths must stay inside the package")
    path = root.joinpath(*parts)
    if root not in path.resolve().parents or not path.is_file():
        raise ValueError(f"missing or escaping packaged resource: {name}")
    return path


def validate(root):
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    if manifest.get("$schema") != SCHEMA:
        raise ValueError("plugin.json needs the supported Agent Plugins schema")
    if manifest.get("name") != "talent-alpha":
        raise ValueError("preserve the talent-alpha plugin identity")
    if not re.fullmatch(r"\d+\.\d+\.\d+", manifest.get("version", "")):
        raise ValueError("version must use major.minor.patch")
    extension = manifest["extensions"]["com.openai"]
    inside(root, extension["onboardingSkill"])
    interface = extension["interface"]
    if not 1 <= len(interface["shortDescription"]) <= 30:
        raise ValueError("shortDescription must contain 1-30 characters")
    if not all(
        isinstance(interface.get(k), str) and interface[k].strip()
        for k in ("displayName", "developerName", "category")
    ):
        raise ValueError("required OpenAI presentation metadata is missing")
    for key in ("logo", "composerIcon", "logoDark", "composerIconDark"):
        if key in interface:
            inside(root, interface[key])
    if any(k in manifest for k in ("skills", "interface", "mcpServers", "apps")):
        raise ValueError("portable components use fixed paths and OpenAI extensions")
    for skill in ("talent-alpha", "talent-alpha-setup"):
        path = root / "skills" / skill / "SKILL.md"
        body = path.read_text(encoding="utf-8")
        if not body.startswith("---\n") or "\n---\n" not in body[4:]:
            raise ValueError(f"{skill} needs YAML frontmatter")
        header = body.split("---", 2)[1]
        name = re.search(r"^name:\s*(\S+)\s*$", header, re.MULTILINE)
        description = re.search(r"^description:\s*(\S.*)$", header, re.MULTILINE)
        if not name or name[1].strip("\"'") != skill or not description:
            raise ValueError(f"{skill} needs matching name and description")
    required = [
        "PROFILE-SPEC.md",
        "tools/demo.py",
        "tools/check_acceptance.py",
        *[
            f"skills/talent-alpha/references/{name}.md"
            for name in (
                "OPENAI_RUNTIME",
                "PUBLIC_SOURCE_RESEARCH",
                "DELIVERY",
                "GROUNDING_EXAMPLES",
                "00_SHARED_CORE",
                "02_SOURCING_MATRIX",
                "03_TARGETING_PLAYBOOK",
                "EVENT_PIPELINE_SCHEMA",
            )
        ],
        *[f"agents/{role}.md" for role in ("scanner", "advocate", "skeptic", "critic")],
        *[
            f"skills/talent-alpha/scripts/{script}.py"
            for script in (
                "render",
                "research",
                "state",
                "targets",
                "runtime",
                "continuity",
                "delivery",
                "validate_card",
                "runlog",
            )
        ],
        "skills/talent-alpha/references/content-schemas/card.content-schema.json",
        "skills/talent-alpha/references/content-schemas/n8n-config.schema.json",
        "skills/talent-alpha/references/templates/overnight_card.template.html",
    ]
    for name in required:
        inside(root, "./" + name)
    module = re.search(
        r"^version: (\S+)$",
        (root / "MODULE.yaml").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not module or module[1] != manifest["version"]:
        raise ValueError("manifest and MODULE.yaml versions differ")
    return manifest


def package_files(root):
    included = []
    for name in PACKAGE_FILES:
        path = inside(root, "./" + name)
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p != root):
            raise ValueError(f"symlink resource: {name}")
        included.append((path, name))
    return included


def build(source, output):
    source = source.resolve()
    manifest = validate(source)
    files = package_files(source)
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists; choose a new ZIP path")
    if output.resolve() == source or source in output.resolve().parents:
        raise ValueError("write the archive outside its source directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    stream = output.open(
        "xb"
    )  # Exclusive claim; failures here must not delete another file.
    try:
        with (
            stream,
            zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive,
        ):
            for path, name in files:
                archive.write(path, name)
    except Exception:
        if output.is_file():
            output.unlink()
        raise
    return {
        "name": manifest["name"],
        "version": manifest["version"],
        "files": len(files),
        "archive": str(output.resolve()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(args.source, args.out)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"package error: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    sys.exit(main())
