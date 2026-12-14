"""Export, inspect and restore confirmed settings and role history.

Bundles are private runtime data. Restore always creates a new working folder;
it never merges or overwrites another session. Only referenced state and validated
optional public-research settings/history are included.
"""

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath

from research import EARLY_STATE, SETTINGS, validate_leads, validate_settings
from runtime import working_path
from state import parse_timestamp
from targets import prepare, validate_state_name

PROFILE = "onepromptman-profile.md"
TARGETS = "talent-alpha-targets.json"
LIMIT = 16 * 1024 * 1024


def read_text(path):
    if path.stat().st_size > LIMIT:
        raise ValueError("file exceeds the 16 MiB continuity limit")
    with path.open(encoding="utf-8", newline="") as stream:
        return stream.read()


def safe_name(name):
    if not isinstance(name, str) or not name or "\\" in name:
        raise ValueError("bundle paths must be portable relative paths")
    path = PurePosixPath(name)
    if path.is_absolute() or PureWindowsPath(name).drive:
        raise ValueError("bundle paths must be relative")
    for part in name.split("/"):
        if (
            part in ("", ".", "..")
            or part.endswith((".", " "))
            or re.search(r'[<>:"|?*\x00-\x1f]', part)
        ):
            raise ValueError("unsafe relative bundle path")
        if re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part):
            raise ValueError("reserved bundle path")
    return path


def source_path(work, name):
    safe_name(name)
    result = work
    for part in PurePosixPath(name).parts:
        result = result / part
        if result.is_symlink():
            raise ValueError("symlinks are not supported in continuity files")
    if work not in result.resolve().parents:
        raise ValueError("state path escapes the working folder")
    return result


def path_key(path):
    """Recognize case and Win32 trailing-dot/space aliases before creating files."""
    return tuple(part.rstrip(". ").casefold() for part in path.resolve().parts)


def section(text, name):
    matches = list(
        re.finditer(
            r"^## " + re.escape(name) + r"\s*\n(.*?)(?=^## |\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
    )
    if len(matches) != 1:
        raise ValueError(f"profile needs exactly one {name} section")
    return matches[0][1]


def profile_info(text):
    organization = re.search(
        r"^name:\s*(.+)$", section(text, "Organization"), re.MULTILINE
    )
    if not organization:
        raise ValueError("profile needs an organization")
    organization = re.sub(r"\s*\(stated by user\)\s*$", "", organization[1]).strip()
    if not organization:
        raise ValueError("profile needs a nonempty organization")
    kit = section(text, "Kit: talent-alpha")
    if re.search(r"^setup_incomplete:", kit, re.MULTILINE):
        raise ValueError("finish setup before exporting history")
    role = re.search(r"^open_role:\s*(\{[^\n]*\})\s*$", kit, re.MULTILINE)
    if role:
        role = json.loads(role[1])
    else:
        # Original profiles use an indented role block; do not evaluate arbitrary YAML.
        block = re.search(
            r"^open_role:[ \t]*\n((?:[ \t]+[^\n]*\n?)+)", kit, re.MULTILINE
        )
        if not block:
            raise ValueError("profile needs an open role")
        role = {}
        for field in ("title", "location", "id"):
            value = re.search(r"^\s+" + field + r":\s*(.+)$", block[1], re.MULTILINE)
            if value:
                role[field] = value[1].strip()
    if not isinstance(role, dict) or any(
        not isinstance(role.get(k), str) or not role[k].strip()
        for k in ("title", "location")
    ):
        raise ValueError("profile role needs title and location")
    state = re.search(r"^state_file:\s*(.+)$", kit, re.MULTILINE)
    return organization, role, state[1].strip() if state else "talent-alpha-state.json"


def state_text(text):
    value = json.loads(text)
    if (
        not isinstance(value, dict)
        or type(value.get("schema_version")) is not int
        or value["schema_version"] != 1
    ):
        raise ValueError("unsupported state schema")
    seen = value.get("seen_events")
    if not isinstance(seen, dict):
        raise TypeError("seen_events must be an object")
    for key, record in seen.items():
        if not isinstance(key, str) or not key or not isinstance(record, dict):
            raise ValueError("invalid seen event")
        parse_timestamp(record["first_seen_at"])
        if not isinstance(record.get("company"), str):
            raise TypeError("state company must be a string")
    if value.get("last_run_at") is not None:
        parse_timestamp(value["last_run_at"])
    return value


def inventory(files):
    if not isinstance(files, dict) or PROFILE not in files:
        raise ValueError("bundle needs a profile")
    if any(not isinstance(value, str) for value in files.values()):
        raise ValueError("bundle files must contain UTF-8 text")
    for name in files:
        safe_name(name)
    if len({n.casefold() for n in files}) != len(files):
        raise ValueError("case-insensitive path collision")
    organization, active, active_state = profile_info(files[PROFILE])
    states = {active_state}
    roles = [active.get("id") or f"{active['title']} @ {active['location']}"]
    details = [active]
    if TARGETS in files:
        # Reuse the production registry validator before trusting state paths.
        with tempfile.TemporaryDirectory(prefix="talent-alpha-validate-") as temporary:
            path = Path(temporary) / TARGETS
            path.write_text(files[TARGETS], encoding="utf-8")
            targets = prepare(path)
        if any(c["companyName"] != organization for c in targets):
            raise ValueError("target organization differs from the profile")
        roles = [c["openRole"]["id"] for c in targets]
        details = [c["openRole"] for c in targets]
        if active.get("id") not in roles:
            raise ValueError("active role is absent from target registry")
        active_config = next(c for c in targets if c["openRole"]["id"] == active["id"])
        if any(
            active.get(key) != active_config["openRole"].get(key)
            for key in ("title", "location")
        ):
            raise ValueError("active role differs from target registry")
        states = set()
        active_expected = None
        for config in targets:
            ns = config["stateNamespace"]
            state = config.get("stateFile") or (
                f"talent-alpha-state-{ns}.json" if ns else "talent-alpha-state.json"
            )
            states.add(state)
            if config["openRole"]["id"] == active["id"]:
                active_expected = state
        if active_state != active_expected:
            raise ValueError("active state path differs from target registry")
    optional = {SETTINGS, EARLY_STATE} & files.keys()
    allowed = {PROFILE} | ({TARGETS} if TARGETS in files else set()) | states | optional
    if states & {PROFILE, TARGETS, SETTINGS, EARLY_STATE}:
        raise ValueError("state paths must not replace settings")
    if len({s.casefold() for s in states}) != len(states):
        raise ValueError("state path collision")
    for state in states:
        safe_name(state)
        validate_state_name(state)
    if SETTINGS in files:
        validate_settings(json.loads(files[SETTINGS]), organization, roles)
    if EARLY_STATE in files:
        validate_leads(json.loads(files[EARLY_STATE]), organization, roles)
    return organization, roles, details, states, allowed


def validate(bundle):
    if (
        not isinstance(bundle, dict)
        or type(bundle.get("schema_version")) is not int
        or bundle["schema_version"] != 1
    ):
        raise ValueError("unsupported continuity schema")
    files = bundle.get("files")
    organization, roles, details, states, allowed = inventory(files)
    if set(files) != allowed:
        raise ValueError("bundle contains missing or unexpected files")
    if bundle.get("organization") != organization or bundle.get("roles") != roles:
        raise ValueError("bundle identity does not match its settings")
    for state in states:
        state_text(files[state])
    return {
        "organization": organization,
        "roles": roles,
        "role_details": details,
        "files": sorted(files),
    }


def export(work, output):
    work = working_path(work)
    output = working_path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("export destination already exists")
    files = {PROFILE: read_text(source_path(work, PROFILE))}
    registry = source_path(work, TARGETS)
    if registry.exists():
        files[TARGETS] = read_text(registry)
    for name in (SETTINGS, EARLY_STATE):
        path = source_path(work, name)
        if path.exists():
            files[name] = read_text(path)
    organization, roles, _, states, _ = inventory(files)
    protected = {PROFILE, TARGETS, SETTINGS, EARLY_STATE} | states
    if any(path_key(output) == path_key(source_path(work, name)) for name in protected):
        raise ValueError("export destination aliases settings or history")
    for name in states:
        path = source_path(work, name)
        files[name] = (
            read_text(path)
            if path.exists()
            else json.dumps(
                {"schema_version": 1, "seen_events": {}, "last_run_at": None}
            )
            + "\n"
        )
    bundle = {
        "schema_version": 1,
        "organization": organization,
        "roles": roles,
        "files": files,
    }
    summary = validate(bundle)
    encoded = json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"
    if len(encoded.encode("utf-8")) > LIMIT:
        raise ValueError("bundle exceeds the 16 MiB continuity limit")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded)
    return summary


def restore(bundle, destination, organization, roles):
    summary = validate(bundle)
    if organization != summary["organization"] or sorted(roles) != sorted(
        summary["roles"]
    ):
        raise ValueError("confirm the exact organization and role IDs shown by inspect")
    if destination.exists() or destination.is_symlink():
        raise ValueError(
            "restore requires a new working folder; existing data is never overwritten"
        )
    destination = working_path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(
        tempfile.mkdtemp(prefix=".talent-alpha-restore-", dir=destination.parent)
    )
    try:
        for name, content in bundle["files"].items():
            path = source_path(stage, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        if destination.exists() or destination.is_symlink():
            raise ValueError("restore destination appeared during validation")
        stage.rename(destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    exp = commands.add_parser("export")
    exp.add_argument("--work-dir", type=Path, required=True)
    exp.add_argument("--out", type=Path, required=True)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("--bundle", type=Path, required=True)
    res = commands.add_parser("restore")
    res.add_argument("--bundle", type=Path, required=True)
    res.add_argument("--work-dir", type=Path, required=True)
    res.add_argument("--organization", required=True)
    res.add_argument("--role", action="append", required=True)
    args = parser.parse_args()
    try:
        if args.command == "export":
            summary = export(args.work_dir, args.out)
        else:
            bundle = json.loads(read_text(args.bundle))
            summary = (
                validate(bundle)
                if args.command == "inspect"
                else restore(bundle, args.work_dir, args.organization, args.role)
            )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"continuity error: {exc}\n")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
