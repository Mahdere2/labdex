"""Rebuild runbook per host: "if this machine dies tomorrow, here is how to rebuild it".

A host is a Proxmox guest (VM or LXC), or a Docker or Linux host that does not run on one.
Everything that runs on it (transitively, via `runs_on`) belongs to its runbook. The runbook is
derived from the latest finished scan; only the state of its open tasks is stored.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath
from typing import Any

from sqlmodel import Session, select

from app.core.masking import MASK
from app.models import Entity, EntitySnapshot, Relation, RunbookTask, Scan

GUEST_KINDS = ("vm", "lxc")
HOST_KINDS = (*GUEST_KINDS, "docker_host", "linux_host")
# Bind sources that are part of the OS or Docker itself, not user data.
SYSTEM_PATHS = ("/var/run/", "/run/", "/proc", "/sys", "/dev", "/etc/localtime", "/etc/timezone")


class Inventory:
    """The latest finished scan, indexed for runbook building."""

    def __init__(self, session: Session):
        self.scan = session.exec(
            select(Scan).where(Scan.status != "running").order_by(Scan.id.desc())
        ).first()
        scan_id = self.scan.id if self.scan else -1
        # Membership by snapshot: `last_seen_scan` can point to a scan that finished later.
        in_scan = select(EntitySnapshot.entity_id).where(EntitySnapshot.scan_id == scan_id)
        self.entities = {
            e.id: e for e in session.exec(select(Entity).where(Entity.id.in_(in_scan)))
        }
        self.attributes: dict[int, dict[str, Any]] = {
            s.entity_id: s.attributes
            for s in session.exec(select(EntitySnapshot).where(EntitySnapshot.scan_id == scan_id))
        }
        self.out: dict[int, list[tuple[str, int]]] = defaultdict(list)
        self.into: dict[int, list[tuple[str, int]]] = defaultdict(list)
        for r in session.exec(select(Relation).where(Relation.scan_id == scan_id)):
            if r.from_id in self.entities and r.to_id in self.entities:
                self.out[r.from_id].append((r.type, r.to_id))
                self.into[r.to_id].append((r.type, r.from_id))

    def attrs(self, entity_id: int) -> dict[str, Any]:
        return self.attributes.get(entity_id) or {}

    def targets(self, entity_id: int, rel: str) -> list[int]:
        return [t for r, t in self.out[entity_id] if r == rel]

    def sources(self, entity_id: int, rel: str) -> list[int]:
        return [s for r, s in self.into[entity_id] if r == rel]

    def hosts(self) -> list[Entity]:
        """Guests, plus Docker and Linux hosts that do not run on a known guest."""

        def is_host(e: Entity) -> bool:
            if e.kind in GUEST_KINDS:
                return True
            on_guest = any(
                self.entities[t].kind in GUEST_KINDS for t in self.targets(e.id, "runs_on")
            )
            return e.kind in HOST_KINDS and not on_guest

        hosts = [e for e in self.entities.values() if is_host(e)]
        return sorted(hosts, key=lambda e: (e.name.lower(), e.kind))

    def subtree(self, host_id: int) -> list[Entity]:
        """Everything that runs on the host, directly or through a Docker or Linux host."""
        seen, stack = {host_id}, [host_id]
        while stack:
            for child in self.sources(stack.pop(), "runs_on"):
                if child not in seen:
                    seen.add(child)
                    stack.append(child)
        return [self.entities[i] for i in seen]


def _start_order(inv: Inventory, projects: list[Entity]) -> list[Entity]:
    """Compose projects whose containers others depend on come first; otherwise by name."""
    members = {p.id: set(inv.sources(p.id, "member_of")) for p in projects}
    project_of = {c: p for p, cs in members.items() for c in cs}
    needs: dict[int, set[int]] = {p.id: set() for p in projects}
    for p in projects:
        for c in members[p.id]:
            for dep in inv.targets(c, "depends_on"):
                if project_of.get(dep, p.id) != p.id:
                    needs[p.id].add(project_of[dep])
    ordered: list[Entity] = []
    remaining = sorted(projects, key=lambda p: p.name.lower())
    while remaining:
        ready = [p for p in remaining if needs[p.id] <= {o.id for o in ordered}] or remaining[:1]
        ordered.append(ready[0])
        remaining.remove(ready[0])
    return ordered


def _is_data_path(source: str) -> bool:
    return not any(source == p.rstrip("/") or source.startswith(p) for p in SYSTEM_PATHS)


def build_runbook(inv: Inventory, host: Entity, stored: list[RunbookTask]) -> dict[str, Any]:
    entities = inv.subtree(host.id)
    by_kind: dict[str, list[Entity]] = defaultdict(list)
    for e in sorted(entities, key=lambda e: e.name.lower()):
        by_kind[e.kind].append(e)
    ids = {e.id for e in entities}

    # Machine: the guest's own settings plus what its Docker/Linux host reported.
    machine: dict[str, Any] = {"kind": host.kind, "name": host.name}
    node = next(iter(inv.targets(host.id, "runs_on")), None)
    if node is not None and inv.entities[node].kind == "node":
        machine["node"] = inv.entities[node].name
    for e in [host, *by_kind["docker_host"], *by_kind["linux_host"]]:
        for key in ("cores", "memory_mb", "ips", "address", "os", "kernel", "docker_version"):
            value = inv.attrs(e.id).get(key)
            if value not in (None, "", []) and key not in machine:
                machine[key] = value
    packages = sorted(
        {p for e in by_kind["linux_host"] for p in inv.attrs(e.id).get("manual_packages") or []}
    )

    tasks: list[dict[str, Any]] = []

    def task(key: str, kind: str, text: str, **params: Any) -> None:
        """`text` is the English wording for the Markdown export; the UI translates `kind`."""
        tasks.append({"key": key, "kind": kind, "params": params, "text": text, "custom": False})

    # Backup list: bind mounts and named volumes that hold data.
    backup: list[dict[str, Any]] = []
    for c in by_kind["container"]:
        storage = inv.attrs(c.id).get("storage") or {}
        for b in storage.get("binds") or []:
            if _is_data_path(b.get("source") or ""):
                backup.append(
                    {
                        "container": c.name,
                        "type": "bind",
                        "source": b["source"],
                        "target": b.get("target"),
                        "read_only": bool(b.get("read_only")),
                    }
                )
        for v in storage.get("volumes") or []:
            backup.append(
                {
                    "container": c.name,
                    "type": "volume",
                    "source": v.get("name"),
                    "target": v.get("target"),
                    "read_only": bool(v.get("read_only")),
                }
            )

    # Steps in start order: own systemd services first (often DNS or storage), then Compose.
    steps: list[dict[str, Any]] = []
    for s in by_kind["service"]:
        a = inv.attrs(s.id)
        if (a.get("unit") or {}).get("origin") == "package":
            continue
        steps.append(
            {
                "type": "service",
                "id": s.id,
                "name": s.name,
                "unit": (a.get("unit") or {}).get("name"),
                "files": a.get("files") or [],
            }
        )
        # The unit file alone is not enough: the program it starts lives somewhere else.
        runtime = a.get("runtime") or {}
        folder = runtime.get("working_dir") or str(
            PurePosixPath((runtime.get("exec_start") or "").split(" ")[0]).parent
        )
        if folder and not folder.startswith(("/usr", "/bin", "/sbin", "/lib")) and folder != ".":
            task(
                f"service_files:{s.name}",
                "service_files",
                f"Back up {folder}: {s.name} runs from there and it is not part of a package.",
                path=folder,
                service=s.name,
            )
    projects = [
        p
        for p in inv.entities.values()
        if p.kind == "compose_project" and set(inv.sources(p.id, "member_of")) & ids
    ]
    for p in _start_order(inv, projects):
        a = inv.attrs(p.id)
        files = a.get("files") or []
        containers = sorted(inv.entities[c].name for c in inv.sources(p.id, "member_of"))
        steps.append(
            {
                "type": "compose",
                "id": p.id,
                "name": p.name,
                "working_dir": a.get("working_dir"),
                "files": files,
                "containers": containers,
            }
        )
        for f in files:
            if not f.get("content"):
                task(
                    f"compose_file:{p.name}:{f.get('path')}",
                    "compose_file",
                    f"Keep a copy of {f.get('path')} (Compose project {p.name}); Labdex could "
                    f"not read it ({f.get('error') or 'no file'}).",
                    path=f.get("path"),
                    project=p.name,
                )
    # Containers outside Compose have to be recreated by hand.
    for c in by_kind["container"]:
        if not (inv.attrs(c.id).get("compose") or {}).get("project"):
            task(
                f"container:{c.name}",
                "container",
                f"Write down how container {c.name} is started; it is not part of a Compose "
                "project.",
                container=c.name,
            )

    # Secrets: values Labdex never stores.
    for c in by_kind["container"]:
        env = (inv.attrs(c.id).get("config") or {}).get("env") or {}
        for var, value in sorted(env.items()):
            if value == MASK:
                task(
                    f"secret:{c.name}:{var}",
                    "secret",
                    f"Store {var} of {c.name} in your password manager; Labdex does not keep it.",
                    var=var,
                    container=c.name,
                )

    routes = []
    for d in inv.entities.values():
        if d.kind != "domain":
            continue
        for target in inv.targets(d.id, "routes_to"):
            if target in ids:
                proxy = inv.attrs(d.id).get("proxy") or {}
                routes.append(
                    {
                        "domain": d.name,
                        "target": inv.entities[target].name,
                        "proxy": proxy.get("type"),
                        "upstreams": [u.get("url") for u in proxy.get("upstreams") or []],
                    }
                )
    routes.sort(key=lambda r: r["domain"])

    task(
        "network",
        "network",
        "Router and firewall: DHCP reservation or static IP, port forwards, "
        "DNS records and firewall rules for this host.",
    )
    if backup:
        task("backup", "backup", "Check that every path in the backup list is in a working backup.")

    state = {t.key: t for t in stored}
    for t in tasks:
        row = state.get(t["key"])
        t["done"] = bool(row and row.done)
    tasks += [
        {
            "key": t.key,
            "kind": "custom",
            "params": {},
            "text": t.text or "",
            "custom": True,
            "done": t.done,
        }
        for t in sorted(stored, key=lambda t: t.id or 0)
        if t.key.startswith("custom:")
    ]

    return {
        "host": {"id": host.id, "name": host.name, "kind": host.kind},
        "scan_id": inv.scan.id if inv.scan else None,
        "machine": machine,
        "packages": packages,
        "steps": steps,
        "backup": backup,
        "routes": routes,
        "tasks": tasks,
    }


def stored_tasks(session: Session, host_id: int) -> list[RunbookTask]:
    return list(session.exec(select(RunbookTask).where(RunbookTask.host_id == host_id)))


def all_runbooks(session: Session) -> list[dict[str, Any]]:
    inv = Inventory(session)
    return [build_runbook(inv, h, stored_tasks(session, h.id)) for h in inv.hosts()]
