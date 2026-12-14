"""Exercise optional public-research continuity through the real portable CLIs."""

import json
import subprocess
import sys
import zipfile

import pytest
from test_continuity import cli, export_bundle, restore, saved_workspace
from test_package import build, extracted
from test_targets import run as configure
from test_targets import target

SETTINGS = "talent-alpha-research-settings.json"
EARLY_STATE = "talent-alpha-early-state.json"
RESOURCES = (
    "skills/talent-alpha/scripts/research.py",
    "skills/talent-alpha/references/PUBLIC_SOURCE_RESEARCH.md",
)


def research_settings():
    return {
        "schema_version": 1,
        "organization": "Example Co",
        "employers": [
            {
                "name": "Fictional Example Systems",
                "priority": "high",
                "role_ids": ["ENG-01"],
                "active": True,
            }
        ],
    }


def early_state():
    return {
        "schema_version": 1,
        "organization": "Example Co",
        "leads": {
            "fictional-lead": {
                "signal": {
                    "id": "fictional-lead",
                    "company": "Fictional Example Systems",
                    "kind": "employee_report",
                    "summary": "Unverified fictional team restructuring report.",
                    "event_date": None,
                    "published_date": "2026-12-14",
                    "observed_date": "2026-12-14",
                    "target_ids": ["ENG-01"],
                    "fit_reason": "Possible engineering team fit, location unknown.",
                    "functions": ["Engineering"],
                    "locations": [],
                    "evidence": "anonymous",
                    "sources": [
                        {
                            "url": "https://example.com/fictional-original",
                            "origin": "https://example.com/fictional-original",
                            "platform": "other",
                        }
                    ],
                },
                "first_observed": "2026-12-14",
                "last_material": "2026-12-14",
                "expires_on": "2027-01-13",
                "status": "active",
                "origins": ["https://example.com/fictional-original"],
            }
        },
    }


def write_research(work, names=(SETTINGS, EARLY_STATE)):
    values = {SETTINGS: research_settings(), EARLY_STATE: early_state()}
    for name in names:
        (work / name).write_bytes(
            (json.dumps(values[name], indent=2) + "\r\n").encode("utf-8")
        )


@pytest.mark.parametrize(
    "names", [(SETTINGS,), (EARLY_STATE,), (SETTINGS, EARLY_STATE)]
)
def test_optional_research_files_round_trip_exactly_without_other_files(
    tmp_path, names
):
    work = tmp_path / "original research"
    saved_workspace(work)
    write_research(work, names)
    (work / "private-notes.txt").write_text("fictional private note")
    bundle = tmp_path / "research bundle.json"
    result = cli("export", "--work-dir", work, "--out", bundle)
    assert result.returncode == 0, result.stderr
    files = json.loads(bundle.read_text())["files"]
    assert set(files) & {SETTINGS, EARLY_STATE} == set(names)
    assert "private-notes.txt" not in files and ".env" not in files
    restored = tmp_path / "restored research with spaces"
    result = restore(bundle, restored)
    assert result.returncode == 0, result.stderr
    for name in names:
        assert (restored / name).read_bytes() == (work / name).read_bytes()


def test_old_schema_one_bundle_still_restores_without_research_defaults(tmp_path):
    _, bundle, _ = export_bundle(tmp_path)
    data = json.loads(bundle.read_text())
    assert data["schema_version"] == 1
    restored = tmp_path / "old schema session"
    result = restore(bundle, restored)
    assert result.returncode == 0, result.stderr
    assert not (restored / SETTINGS).exists()
    assert not (restored / EARLY_STATE).exists()


@pytest.mark.parametrize("name", [SETTINGS, EARLY_STATE])
@pytest.mark.parametrize("problem", ["organization", "unknown_role", "extra_field"])
def test_export_rejects_invalid_research_before_creating_bundle(
    tmp_path, name, problem
):
    work = tmp_path / "invalid research"
    saved_workspace(work)
    value = research_settings() if name == SETTINGS else early_state()
    if problem == "organization":
        value["organization"] = "Different Fictional Organization"
    elif problem == "unknown_role":
        if name == SETTINGS:
            value["employers"][0]["role_ids"] = ["UNKNOWN"]
        else:
            value["leads"]["fictional-lead"]["signal"]["target_ids"] = ["UNKNOWN"]
    else:
        value["credential"] = "never-transfer"
    (work / name).write_text(json.dumps(value))
    bundle = tmp_path / "invalid bundle.json"
    result = cli("export", "--work-dir", work, "--out", bundle)
    assert result.returncode != 0
    assert not bundle.exists()


@pytest.mark.parametrize("name", [SETTINGS, EARLY_STATE])
def test_restore_rejects_mismatched_optional_organization_without_writes(
    tmp_path, name
):
    _, bundle, _ = export_bundle(tmp_path)
    data = json.loads(bundle.read_text())
    value = research_settings() if name == SETTINGS else early_state()
    value["organization"] = "Different Fictional Organization"
    data["files"][name] = json.dumps(value)
    bundle.write_text(json.dumps(data))
    restored = tmp_path / "invalid restore"
    result = restore(bundle, restored)
    assert result.returncode != 0
    assert "organization" in result.stderr
    assert not restored.exists()


@pytest.mark.parametrize(
    "state_name",
    [
        SETTINGS,
        EARLY_STATE,
        SETTINGS.upper(),
        "history/" + EARLY_STATE,
        SETTINGS + ".",
        EARLY_STATE + " ",
    ],
)
def test_activation_rejects_research_state_aliases_before_profile_changes(
    tmp_path, state_name
):
    work = tmp_path / "settings alias"
    saved_workspace(work)
    profile = work / "onepromptman-profile.md"
    before = profile.read_bytes()
    config = target()
    config["stateFile"] = state_name
    result = configure(work, [config])
    assert result.returncode != 0
    assert "collides" in result.stderr
    assert profile.read_bytes() == before


@pytest.mark.parametrize(
    "name", [SETTINGS, EARLY_STATE, SETTINGS + ".", EARLY_STATE + " "]
)
def test_export_destination_cannot_create_a_research_input_alias(tmp_path, name):
    work = tmp_path / "export alias"
    saved_workspace(work)
    destination = work / name
    result = cli("export", "--work-dir", work, "--out", destination)
    assert result.returncode != 0
    assert not destination.exists()


def test_packaged_research_cli_runs_from_path_with_spaces_and_excludes_private_data(
    tmp_path,
):
    installed = extracted(tmp_path)
    for name in RESOURCES:
        assert (installed / name).is_file()
    work = tmp_path / "external research workspace"
    saved_workspace(work)
    write_research(work)
    output = work / "planned checks.json"
    result = subprocess.run(
        [
            sys.executable,
            str(installed / RESOURCES[0]),
            "plan",
            "--targets",
            str(work / "talent-alpha-targets.json"),
            "--settings",
            str(work / SETTINGS),
            "--start",
            "2026-12-08",
            "--end",
            "2026-12-14",
            "--out",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    plan = json.loads(output.read_text())
    assert plan["organization"] == "Example Co"
    assert {q["source"] for q in plan["queries"]} >= {
        "linkedin",
        "x",
        "reddit",
        "layoffs.fyi",
    }
    write_research(installed)
    archive = tmp_path / "clean research package.zip"
    result = build(archive, installed)
    assert result.returncode == 0, result.stderr
    with zipfile.ZipFile(archive) as package:
        assert SETTINGS not in package.namelist()
        assert EARLY_STATE not in package.namelist()


@pytest.mark.parametrize("resource", RESOURCES)
def test_package_and_runtime_reject_missing_research_resources(tmp_path, resource):
    installed = extracted(tmp_path)
    missing = installed / resource
    if missing.exists():
        missing.unlink()
    archive = tmp_path / "missing research resource.zip"
    result = build(archive, installed)
    assert result.returncode != 0
    assert resource in result.stderr
    assert not archive.exists()
    capabilities = tmp_path / "capabilities.json"
    capabilities.write_text(
        json.dumps(
            {
                "host": "research package test",
                "web_search": True,
                "independent_agents": True,
                "persistence": "session",
            }
        )
    )
    result = subprocess.run(
        [
            sys.executable,
            str(installed / "skills/talent-alpha/scripts/runtime.py"),
            "check",
            "--work-dir",
            str(tmp_path / "work"),
            "--capabilities",
            str(capabilities),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert resource in result.stdout


@pytest.mark.parametrize("name", [SETTINGS, EARLY_STATE])
def test_restore_rejects_unknown_research_role_before_any_writes(tmp_path, name):
    _, bundle, _ = export_bundle(tmp_path)
    data = json.loads(bundle.read_text())
    value = research_settings() if name == SETTINGS else early_state()
    if name == SETTINGS:
        value["employers"][0]["role_ids"] = ["UNKNOWN"]
    else:
        value["leads"]["fictional-lead"]["signal"]["target_ids"] = ["UNKNOWN"]
    data["files"][name] = json.dumps(value)
    bundle.write_text(json.dumps(data))
    restored = tmp_path / "unknown role restore"
    result = restore(bundle, restored)
    assert result.returncode != 0
    assert "unknown" in result.stderr
    assert not restored.exists()


@pytest.mark.parametrize("name", [SETTINGS, EARLY_STATE, EARLY_STATE.upper()])
def test_restore_rejects_ranked_state_aliasing_research_before_any_writes(
    tmp_path, name
):
    _, bundle, _ = export_bundle(tmp_path)
    data = json.loads(bundle.read_text())
    registry = json.loads(data["files"]["talent-alpha-targets.json"])
    registry["targets"][0]["stateFile"] = name
    data["files"]["talent-alpha-targets.json"] = json.dumps(registry)
    data["files"]["onepromptman-profile.md"] = data["files"][
        "onepromptman-profile.md"
    ].replace("state_file: talent-alpha-state-ENG-01.json", "state_file: " + name)
    data["files"][name] = data["files"].pop("talent-alpha-state-ENG-01.json")
    bundle.write_text(json.dumps(data))
    restored = tmp_path / "state alias restore"
    result = restore(bundle, restored)
    assert result.returncode != 0
    assert "collides" in result.stderr
    assert not restored.exists()
