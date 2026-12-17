"""#48: a partial scan never replaces a complete runbook in the export."""

from datetime import UTC, datetime, timedelta

import yaml
from sqlmodel import select

from app.config import SourceConfig
from app.core.export import build_export
from app.core.scan import run_scan
from app.models import RunbookSnapshot


def _source(tmp_path, name, containers):
    data = {
        "entities": [
            {"kind": "docker_host", "id": name, "attributes": {"address": f"10.0.0.{len(name)}"}},
            *({"kind": "container", "id": c, "attributes": {}} for c in containers),
        ],
        "relations": [{"from": c, "to": name, "type": "runs_on"} for c in containers],
    }
    path = tmp_path / f"{name}.yaml"
    path.write_text(yaml.safe_dump(data))
    return SourceConfig(name=name, type="demo", options={"file": str(path)})


def _broken(name):
    return SourceConfig(name=name, type="demo", options={"file": "/missing.yaml"})


def test_failed_source_keeps_its_hosts_runbook(tmp_path, session):
    a = _source(tmp_path, "dockera", ["app-a"])
    b = _source(tmp_path, "dockerb", ["app-b"])
    first = run_scan(session, [a, b])
    build_export(session)

    a2 = _source(tmp_path, "dockera", ["app-a", "app-new"])
    partial = run_scan(session, [a2, _broken("dockerb")])
    assert partial.status == "partial"
    files = build_export(session)

    # The healthy host is refreshed and complete.
    assert "app-new" in files["runbook/dockera.md"]
    assert "Incomplete" not in files["runbook/dockera.md"]
    assert "Kept from" not in files["runbook/dockera.md"]
    # The host whose source failed keeps its last complete runbook, and says so.
    kept = files["runbook/dockerb.md"]
    assert "app-b" in kept
    assert f"Kept from scan {first.id}" in kept
    assert "`dockerb`" in kept
    assert "Incomplete" not in kept
    assert "Outdated" not in kept
    assert "runbook/dockerb.md" in files["README.md"]

    # Once the source is back, the runbook is fresh again.
    run_scan(session, [a2, b])
    files = build_export(session)
    assert "Kept from" not in files["runbook/dockerb.md"]


def test_old_kept_runbook_is_flagged(tmp_path, session):
    b = _source(tmp_path, "dockerb", ["app-b"])
    run_scan(session, [b])
    build_export(session)
    snap = session.exec(select(RunbookSnapshot)).one()
    snap.scan_started_at = datetime.now(UTC) - timedelta(days=30)
    session.add(snap)
    session.commit()
    run_scan(session, [_broken("dockerb"), _source(tmp_path, "other", [])])
    assert "Outdated" in build_export(session)["runbook/dockerb.md"]


def test_partial_scan_without_kept_runbook_warns(tmp_path, session):
    run_scan(session, [_source(tmp_path, "dockera", ["app-a"]), _broken("dockerb")])
    files = build_export(session)
    # The sources of a host are only known from a complete scan: warn, and keep nothing yet.
    assert "Incomplete" in files["runbook/dockera.md"]
    assert session.exec(select(RunbookSnapshot)).all() == []


def test_removed_host_drops_its_kept_runbook(tmp_path, session):
    run_scan(session, [_source(tmp_path, "dockera", []), _source(tmp_path, "dockerb", [])])
    build_export(session)
    assert len(session.exec(select(RunbookSnapshot)).all()) == 2
    run_scan(session, [_source(tmp_path, "dockera", [])])
    files = build_export(session)
    assert "runbook/dockerb.md" not in files
    assert len(session.exec(select(RunbookSnapshot)).all()) == 1
