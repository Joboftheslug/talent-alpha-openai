"""Plan public-source research and validate untiered early leads.

The host performs searches. This module never authenticates to or scrapes a social
platform. Review is read-only; record requires a digest-bound independent PASS.
"""

import argparse
import copy
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SOCIAL = {
    "linkedin": "site:linkedin.com/posts OR site:linkedin.com/feed/update",
    "x": "site:x.com OR site:twitter.com",
    "reddit": "site:reddit.com",
}
TRIGGERS = '("laid off" OR restructuring OR "open to work" OR acquisition OR "looking for" OR redundancy)'
SETTINGS = "talent-alpha-research-settings.json"
EARLY_STATE = "talent-alpha-early-state.json"
EVIDENCE = {
    "official",
    "independent_reports",
    "employee",
    "anonymous",
    "secondhand",
    "user_reported",
}
KINDS = {
    "workforce_event",
    "acquisition_uncertainty",
    "employee_report",
    "funding_uncertainty",
}


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("dates must be ISO YYYY-MM-DD")
    return date.fromisoformat(value)


def period(start, end):
    if day(start) > day(end):
        raise ValueError("period start must not follow end")


def text(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or any(ord(c) < 32 for c in value)
    ):
        raise ValueError("expected nonempty single-line text")
    return value.strip()


def strings(value, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError("expected a list" + (" with values" if nonempty else ""))
    if any(not isinstance(v, str) or not v.strip() for v in value):
        raise ValueError("list entries must be nonempty strings")
    if len({v.casefold() for v in value}) != len(value):
        raise ValueError("duplicate list values")
    return value


def url(value):
    text(value)
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"https", "http"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        raise ValueError("sources need public HTTP(S) URLs without credentials")
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/")
    query = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.casefold().startswith("utm_")
        and key.casefold() not in {"fbclid", "gclid", "msclkid"}
    ]
    if host in {
        "twitter.com",
        "www.twitter.com",
        "mobile.twitter.com",
        "x.com",
        "www.x.com",
    }:
        host = "x.com"
        status = re.search(r"/status/(\d+)(?:/|$)", path)
        if status:
            path = "/i/status/" + status[1]
            query = []
    elif host in {"linkedin.com", "www.linkedin.com"}:
        host = "www.linkedin.com"
        activity = re.search(
            r"(?:activity-|urn:li:activity:)(\d{10,})(?:-[A-Za-z0-9]+)?$", path
        )
        if activity:
            path = "/feed/update/urn:li:activity:" + activity[1]
        query = [
            (key, value)
            for key, value in query
            if key.casefold() not in {"trk", "trackingid", "lipi"}
        ]
    elif host in {"reddit.com", "www.reddit.com", "old.reddit.com"}:
        host = "www.reddit.com"
    return urlunsplit(
        (
            "https"
            if host in {"x.com", "www.linkedin.com", "www.reddit.com"}
            else parsed.scheme.lower(),
            host,
            path,
            urlencode(sorted(query)),
            "",
        )
    )


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def validate_settings(value, organization=None, role_ids=None):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema_version", "organization", "employers"}
        or type(value.get("schema_version")) is not int
        or value["schema_version"] != 1
    ):
        raise ValueError("invalid research settings schema")
    text(value["organization"])
    if organization is not None and value["organization"] != organization:
        raise ValueError("research settings organization differs from targets")
    if not isinstance(value["employers"], list):
        raise TypeError("employers must be a list")
    names = set()
    for employer in value["employers"]:
        if not isinstance(employer, dict) or set(employer) != {
            "name",
            "priority",
            "role_ids",
            "active",
        }:
            raise ValueError("invalid employer settings")
        name = text(employer["name"]).casefold()
        if name in names:
            raise ValueError("duplicate employer")
        names.add(name)
        if (
            employer["priority"] not in {"high", "normal"}
            or type(employer["active"]) is not bool
        ):
            raise ValueError("invalid employer priority or active flag")
        strings(employer["role_ids"], nonempty=True)
        if role_ids is not None and not set(employer["role_ids"]) <= set(role_ids):
            raise ValueError("unknown employer role ID")
    return value


def quoted(value):
    # Query syntax is data, never a shell command. Prevent embedded operators.
    return '"' + re.sub(r'["\r\n]', " ", value).strip() + '"'


def make_plan(targets, settings, start, end, selected_roles=None, lead_state=None):
    period(start, end)
    if not targets:
        raise ValueError("at least one target is required")
    organizations = {c["companyName"] for c in targets}
    all_ids = [c["openRole"]["id"] for c in targets]
    if len(organizations) != 1 or len(set(all_ids)) != len(all_ids):
        raise ValueError("targets need one organization and unique role IDs")
    organization = next(iter(organizations))
    validate_settings(settings, organization, all_ids)
    selected = (
        all_ids if selected_roles is None else strings(selected_roles, nonempty=True)
    )
    if not set(selected) <= set(all_ids):
        raise ValueError("unknown selected role ID")
    configs = [copy.deepcopy(c) for c in targets if c["openRole"]["id"] in selected]
    queries = []

    def add(source, scope, roles, terms, employer=None):
        query = {
            "source": source,
            "scope": scope,
            "role_ids": roles,
            "query": terms,
            "employer": employer,
        }
        query["id"] = digest(query)[:20]
        queries.append(query)

    employers = copy.deepcopy(settings["employers"])
    if lead_state is not None:
        validate_leads(lead_state, organization, all_ids)
        for record in lead_state["leads"].values():
            if record["status"] != "active" or not day(record["first_observed"]) <= day(
                end
            ) < day(record["expires_on"]):
                continue
            signal = record["signal"]
            existing = next(
                (
                    e
                    for e in employers
                    if e["name"].casefold() == signal["company"].casefold()
                ),
                None,
            )
            if existing is None:
                employers.append(
                    {
                        "name": signal["company"],
                        "priority": "high",
                        "role_ids": signal["target_ids"],
                        "active": True,
                    }
                )
            elif existing["active"]:
                existing["role_ids"] = sorted(
                    set(existing["role_ids"]) | set(signal["target_ids"])
                )
    for employer in employers:
        if not employer["active"]:
            continue
        roles = [
            c["openRole"]["id"]
            for c in configs
            if c["openRole"]["id"] in employer["role_ids"]
            and employer["name"].casefold()
            not in {
                v.casefold()
                for v in c.get("sourcingCriteria", {}).get("excludeCompanies", [])
            }
        ]
        if not roles:
            continue
        # Company-wide checks avoid losing an early signal with an unknown team.
        for source, site in SOCIAL.items():
            add(
                source,
                "priority" if employer["priority"] == "high" else "employer",
                roles,
                f"({site}) {quoted(employer['name'])} {TRIGGERS}",
                employer["name"],
            )
    for config in configs:
        role = config["openRole"]
        criteria = config.get("sourcingCriteria", {})
        terms = list(
            dict.fromkeys(
                [role["title"], *role.get("functions", []), *criteria.get("skills", [])]
            )
        )
        role_query = "(" + " OR ".join(quoted(v) for v in terms) + ")"
        exclusions = " ".join(
            "-" + quoted(v) for v in criteria.get("excludeCompanies", [])
        )
        for source, site in SOCIAL.items():
            add(
                source,
                "discovery",
                [role["id"]],
                f"({site}) {role_query} {TRIGGERS} {exclusions}".strip(),
            )
        add(
            "layoffs.fyi",
            "discovery",
            [role["id"]],
            "https://layoffs.fyi/ — inspect dated entries; follow original evidence and assess saved role, sector and location fit",
        )
    return {
        "schema_version": 1,
        "organization": organization,
        "role_ids": [c["openRole"]["id"] for c in configs],
        "period": {"start": start, "end": end},
        "all_role_ids": all_ids,
        "targets": configs,
        "queries": queries,
        "access_scope": "public/indexed only",
        "date_policy": "Search broadly; verify event, publication and observation dates separately. Search-engine date filters are not event dates.",
    }


def coverage(plan, observations):
    if not isinstance(observations, list):
        raise TypeError("coverage observations must be a list")
    ids = {q["id"] for q in plan["queries"]}
    checks = {}
    for row in observations:
        if (
            not isinstance(row, dict)
            or set(row) != {"query_id", "status", "note", "links"}
            or row["query_id"] not in ids
            or row["query_id"] in checks
        ):
            raise ValueError("unknown, duplicate or malformed coverage query")
        if row["status"] not in {"results", "no_result", "inaccessible", "deferred"}:
            raise ValueError("invalid coverage status")
        text(row["note"])
        strings(row["links"])
        for link in row["links"]:
            url(link)
        if row["status"] == "results" and not row["links"]:
            raise ValueError("results coverage needs observed links")
        if row["status"] == "no_result" and row["links"]:
            raise ValueError("no_result cannot contain result links")
        checks[row["query_id"]] = copy.deepcopy(row)
    ordered = [
        checks.get(
            q["id"],
            {
                "query_id": q["id"],
                "status": "deferred",
                "note": "No recorded check; could not establish coverage.",
                "links": [],
            },
        )
        for q in plan["queries"]
    ]
    return {
        "access_scope": "public/indexed only",
        "complete": all(r["status"] in {"results", "no_result"} for r in ordered),
        "checks": ordered,
    }


def validate_signals(value, target_ids, observed_on):
    today = day(observed_on)
    if not isinstance(value, list):
        raise TypeError("signals must be a list")
    ids = set()
    required = {
        "id",
        "company",
        "kind",
        "summary",
        "event_date",
        "published_date",
        "observed_date",
        "target_ids",
        "fit_reason",
        "functions",
        "locations",
        "evidence",
        "sources",
    }
    for signal in value:
        if not isinstance(signal, dict) or set(signal) != required:
            raise ValueError("invalid signal fields; company/team evidence only")
        for key in ("id", "company", "summary", "fit_reason"):
            text(signal[key])
        if signal["id"] in ids:
            raise ValueError("duplicate signal ID")
        ids.add(signal["id"])
        if signal["kind"] not in KINDS or signal["evidence"] not in EVIDENCE:
            raise ValueError("invalid signal kind or evidence status")
        observed = day(signal["observed_date"])
        if observed > today:
            raise ValueError("observation date is after run date")
        for key in ("event_date", "published_date"):
            if signal[key] is not None and day(signal[key]) > observed:
                raise ValueError("event/publication date is after observation")
        strings(signal["target_ids"], nonempty=True)
        if not set(signal["target_ids"]) <= set(target_ids):
            raise ValueError("unknown signal target ID")
        strings(signal["functions"])
        strings(signal["locations"])
        if not isinstance(signal["sources"], list) or (
            not signal["sources"] and signal["evidence"] != "user_reported"
        ):
            raise ValueError(
                "signal needs original source links or user_reported status"
            )
        origins = set()
        for source in signal["sources"]:
            if not isinstance(source, dict) or set(source) != {
                "url",
                "origin",
                "platform",
            }:
                raise ValueError("invalid source fields")
            url(source["url"])
            origins.add(url(source["origin"]))
            if source["platform"] not in {
                *SOCIAL,
                "official",
                "news",
                "layoffs.fyi",
                "other",
            }:
                raise ValueError("invalid source platform")
        if signal["evidence"] == "independent_reports" and len(origins) < 2:
            raise ValueError(
                "corroboration needs independent original sources, not reposts"
            )
    return value


def classify_signal(signal, start, end):
    period(start, end)
    event = signal["event_date"]
    if event is not None and not day(start) <= day(event) <= day(end):
        return "background"
    if event is None or signal["evidence"] not in {"official", "independent_reports"}:
        return "verification_queue"
    return (
        "workforce_candidate"
        if signal["kind"] == "workforce_event"
        else "early_development"
    )


def facts(signal):
    result = {key: signal[key] for key in ("event_date", "evidence", "kind")}
    for key in ("functions", "locations"):
        result[key] = sorted({value.strip().casefold() for value in signal[key]})
    return result


def version(signal):
    return digest({"facts": facts(signal), "published_date": signal["published_date"]})


def origins(signal):
    return sorted({url(source["origin"]) for source in signal["sources"]})


def validate_leads(state, organization=None, role_ids=None):
    if (
        not isinstance(state, dict)
        or set(state) != {"schema_version", "organization", "leads"}
        or type(state.get("schema_version")) is not int
        or state["schema_version"] != 1
        or not isinstance(state["leads"], dict)
    ):
        raise ValueError("invalid early state schema")
    text(state["organization"])
    if organization is not None and state["organization"] != organization:
        raise ValueError("early state organization differs from targets")
    for key, record in state["leads"].items():
        text(key)
        if not isinstance(record, dict) or set(record) - {"versions"} != {
            "signal",
            "first_observed",
            "last_material",
            "expires_on",
            "status",
            "origins",
        }:
            raise ValueError("invalid early lead record")
        for field in ("first_observed", "last_material", "expires_on"):
            day(record[field])
        if day(record["first_observed"]) > day(record["last_material"]) or day(
            record["expires_on"]
        ) != day(record["last_material"]) + timedelta(days=30):
            raise ValueError("invalid early lead watch period")
        if record["status"] not in {"active", "archived"}:
            raise ValueError("invalid early lead status")
        strings(record["origins"])
        for origin in record["origins"]:
            url(origin)
        signal = record["signal"]
        if "versions" in record:
            strings(record["versions"], nonempty=True)
            if (
                any(
                    not re.fullmatch(r"[0-9a-f]{64}", item)
                    for item in record["versions"]
                )
                or version(signal) not in record["versions"]
            ):
                raise ValueError("invalid early lead versions")
        validate_signals(
            [signal],
            role_ids if role_ids is not None else signal["target_ids"],
            record["last_material"],
        )
        if signal["id"] != key or not set(origins(signal)) <= {
            url(origin) for origin in record["origins"]
        }:
            raise ValueError("early lead identity or origins mismatch")
    return state


def update_leads(state, signals, as_of, organization):
    current = day(as_of)
    state = (
        copy.deepcopy(state)
        if state is not None
        else {"schema_version": 1, "organization": organization, "leads": {}}
    )
    validate_leads(state, organization)
    all_roles = {role for s in signals for role in s["target_ids"]}
    validate_signals(signals, all_roles, as_of)
    leads = state["leads"]
    if any(day(r["last_material"]) > current for r in leads.values()):
        raise ValueError("cannot record older runs over newer early history")
    for record in leads.values():
        record["origins"] = sorted({url(origin) for origin in record["origins"]})
        record.setdefault("versions", [version(record["signal"])])
        if day(record["expires_on"]) <= current:
            record["status"] = "archived"
    report_ids = []
    for supplied in signals:
        signal = copy.deepcopy(supplied)
        incoming = set(origins(signal))
        key = signal["id"]
        if key not in leads:
            key = next(
                (
                    k
                    for k, r in leads.items()
                    if r["signal"]["company"].casefold() == signal["company"].casefold()
                    and incoming & set(r["origins"])
                ),
                key,
            )
        record = leads.get(key)
        if (
            record
            and record["signal"]["company"].casefold() != signal["company"].casefold()
        ):
            raise ValueError("lead ID belongs to another company")
        material = record is None or (
            bool(incoming)
            and version(signal) not in record["versions"]
            and (
                signal["published_date"] is None
                or record["signal"]["published_date"] is None
                or day(signal["published_date"])
                >= day(record["signal"]["published_date"])
            )
            and facts(signal) != facts(record["signal"])
            and signal["event_date"] is not None
            and (
                record["signal"]["event_date"] is None
                or day(signal["event_date"]) >= day(record["signal"]["event_date"])
            )
        )
        if record:
            record["origins"] = sorted(set(record["origins"]) | incoming)
            old_roles = set(record["signal"]["target_ids"])
            record["signal"]["target_ids"] = sorted(
                old_roles | set(signal["target_ids"])
            )
            if (
                set(signal["target_ids"]) - old_roles
                and signal["fit_reason"] != record["signal"]["fit_reason"]
            ):
                record["signal"]["fit_reason"] += (
                    " Additional target assessment: " + signal["fit_reason"]
                )
        if material:
            if record:
                signal["target_ids"] = sorted(
                    set(signal["target_ids"]) | set(record["signal"]["target_ids"])
                )
                old_fit = record["signal"]["fit_reason"]
                if old_fit != signal["fit_reason"]:
                    signal["fit_reason"] = (
                        old_fit + " Updated assessment: " + signal["fit_reason"]
                    )
            signal["id"] = key
            leads[key] = {
                "signal": signal,
                "first_observed": record["first_observed"] if record else as_of,
                "last_material": as_of,
                "expires_on": (current + timedelta(days=30)).isoformat(),
                "status": "active",
                "versions": sorted(
                    set(record["versions"] if record else []) | {version(signal)}
                ),
                "origins": sorted(
                    incoming | (set(record["origins"]) if record else set())
                ),
            }
            report_ids.append(key)
    validate_leads(state, organization)
    return {"state": state, "report_ids": report_ids}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_new(path, value, protected=()):
    from runtime import working_path

    path = working_path(path)
    if path.name.casefold() in {
        "onepromptman-profile.md",
        "talent-alpha-targets.json",
        SETTINGS,
        EARLY_STATE,
    } or path.name.casefold().startswith("talent-alpha-state"):
        raise ValueError("output must not replace private settings or history")
    if (
        path.exists()
        or path.is_symlink()
        or any(path.resolve() == p.resolve() for p in protected if p)
    ):
        raise ValueError("output already exists or aliases an input")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def review(plan, observations, signals, state, as_of, historical=False):
    period(**plan["period"])
    if day(plan["period"]["end"]) > day(as_of):
        raise ValueError("report period extends beyond observation date")
    validate_signals(signals, plan["role_ids"], as_of)
    if state is not None:
        validate_leads(state, plan["organization"], plan["all_role_ids"])
    # Historical reports are repeatable and do not dedupe against or alter daily memory.
    proposal = update_leads(
        None if historical else state, signals, as_of, plan["organization"]
    )
    groups = {
        key: []
        for key in (
            "workforce_candidate",
            "early_development",
            "verification_queue",
            "background",
        )
    }
    for signal in signals:
        groups[classify_signal(signal, **plan["period"])].append(signal)
    result = {
        "schema_version": 1,
        "organization": plan["organization"],
        "period": plan["period"],
        "as_of": as_of,
        "historical": historical,
        "coverage": coverage(plan, observations),
        "groups": groups,
        "report_ids": proposal["report_ids"],
        "previous_state_digest": digest(state),
        "proposed_state": proposal["state"],
        "publication_rule": "Untiered companion only. workforce_candidate still needs the original ranked evidence pipeline. Acquisition does not establish redundancies or staff availability.",
    }
    result["review_digest"] = digest(result)
    return result


def record_review(reviewed, verdict, state_path):
    from runtime import working_path
    from targets import write_profile

    state_path = working_path(state_path)
    if state_path.name != EARLY_STATE or state_path.is_symlink():
        raise ValueError("record requires the dedicated early-state file")
    supplied_digest = reviewed.get("review_digest")
    payload = {k: v for k, v in reviewed.items() if k != "review_digest"}
    if supplied_digest != digest(payload) or verdict != {
        "status": "PASS",
        "review_digest": supplied_digest,
    }:
        raise ValueError(
            "record requires an independent PASS bound to the exact review digest"
        )
    if reviewed["historical"]:
        raise ValueError("historical reviews must not update daily history")
    existing = read(state_path) if state_path.exists() else None
    if digest(existing) != reviewed["previous_state_digest"]:
        raise ValueError("early history changed after review; review again")
    validate_leads(reviewed["proposed_state"], reviewed["organization"])
    state_path.parent.mkdir(parents=True, exist_ok=True)
    write_profile(
        state_path,
        json.dumps(reviewed["proposed_state"], indent=2, ensure_ascii=False) + "\n",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    planning = commands.add_parser("plan")
    planning.add_argument("--targets", type=Path, required=True)
    planning.add_argument("--settings", type=Path)
    planning.add_argument(
        "--state",
        type=Path,
        help="optional daily early-lead history for follow-up searches",
    )
    planning.add_argument("--start", required=True)
    planning.add_argument("--end", required=True)
    planning.add_argument("--role", action="append")
    planning.add_argument("--out", type=Path, required=True)
    reviewing = commands.add_parser("review")
    for name in ("plan", "observations", "signals", "state", "out"):
        reviewing.add_argument("--" + name, type=Path, required=True)
    reviewing.add_argument("--as-of", required=True)
    reviewing.add_argument("--historical", action="store_true")
    recording = commands.add_parser("record")
    for name in ("review", "verdict", "state"):
        recording.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            from targets import prepare

            targets = prepare(args.targets)
            prefs = (
                read(args.settings)
                if args.settings
                else {
                    "schema_version": 1,
                    "organization": targets[0]["companyName"],
                    "employers": [],
                }
            )
            result = make_plan(
                targets,
                prefs,
                args.start,
                args.end,
                args.role,
                read(args.state) if args.state else None,
            )
            write_new(args.out, result, [args.targets, args.settings, args.state])
        elif args.command == "review":
            state = read(args.state) if args.state.exists() else None
            result = review(
                read(args.plan),
                read(args.observations),
                read(args.signals),
                state,
                args.as_of,
                args.historical,
            )
            write_new(
                args.out,
                result,
                [args.plan, args.observations, args.signals, args.state],
            )
        else:
            record_review(read(args.review), read(args.verdict), args.state)
        print("Research " + args.command + " completed")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"research error: {exc}\n")


if __name__ == "__main__":
    main()
