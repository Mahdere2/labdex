import io
import subprocess
import zipfile

from sqlmodel import Session

from app import db
from app.core.export import build_export, git_publish, write_export


def _files(client):
    with Session(db.get_engine()) as session:
        return build_export(session)


def test_export_pages_overview_and_notes(client):
    topo = client.get("/api/topology").json()
    vw = next(n for n in topo["nodes"] if n["name"] == "vaultwarden")
    client.put(f"/api/entities/{vw['id']}/note", json={"markdown": "Backup: nightly"})

    files = _files(client)
    overview = files["README.md"]
    assert "```mermaid" in overview
    assert "flowchart LR" in overview
    pages = [p for p in files if p != "README.md" and not p.startswith("runbook/")]
    assert len(pages) == len(topo["nodes"])

    page = next(c for p, c in files.items() if p == "container/vaultwarden.md")
    assert "Backup: nightly" in page
    assert "](../" in page  # relations link to other pages

    immich = next(c for p, c in files.items() if p.startswith("compose_project/immich"))
    assert "DB_PASSWORD: '********'" in immich
    assert "SECRET_PASSWORD" not in "".join(files.values())


def test_export_zip_endpoint(client):
    r = client.get("/api/export.zip")
    assert r.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "labdex/README.md" in names


def test_write_export_removes_only_stale_generated_files(tmp_path):
    (tmp_path / "own.md").write_text("mine")
    write_export({"README.md": "a", "host/old.md": "x"}, tmp_path)
    write_export({"README.md": "b"}, tmp_path)
    assert not (tmp_path / "host/old.md").exists()
    assert (tmp_path / "own.md").read_text() == "mine"
    assert (tmp_path / "README.md").read_text() == "b"


def test_git_publish_commits_and_pushes(tmp_path):
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True, capture_output=True)

    write_export({"README.md": "hello"}, work)
    assert git_publish(work, "Update docs", push=False) == "committed"
    assert git_publish(work, "Update docs", push=False) == "unchanged"
    write_export({"README.md": "hello again"}, work)
    subprocess.run(["git", "-C", str(work), "push", "-q", "-u", "origin", "HEAD"], check=True)
    assert git_publish(work, "Update docs", push=True) == "pushed"
    log = subprocess.run(
        ["git", "-C", str(remote), "log", "--format=%an %s"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert log.count("Update docs") == 2


def test_git_publish_requires_working_copy(tmp_path):
    import pytest

    with pytest.raises(RuntimeError, match="not a Git working copy"):
        git_publish(tmp_path, "x", push=False)
