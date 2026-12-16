"""Links entities across sources, e.g. a Docker host that is really a Proxmox VM."""

from __future__ import annotations

from app.collectors.base import CollectedEntity

# (source name, kind, external_id)
GlobalKey = tuple[str, str, str]


def match(entities: list[tuple[str, CollectedEntity]]) -> list[tuple[GlobalKey, GlobalKey, str]]:
    guests: dict[str, GlobalKey] = {}
    ambiguous: set[str] = set()
    for source, e in entities:
        if e.kind in ("vm", "lxc"):
            key = (source, e.kind, e.external_id)
            for candidate in [*(e.attributes.get("ips") or []), e.name.lower()]:
                # An address or name that two guests share proves nothing: skip it.
                if candidate in guests and guests[candidate] != key:
                    ambiguous.add(candidate)
                guests[candidate] = key
    for candidate in ambiguous:
        del guests[candidate]

    linux_hosts: dict[str, GlobalKey] = {}
    for source, e in entities:
        if e.kind == "linux_host":
            for candidate in (e.attributes.get("address"), e.name.lower()):
                if candidate:
                    linux_hosts[candidate] = (source, e.kind, e.external_id)

    links = []
    for source, e in entities:
        if e.kind not in ("docker_host", "linux_host"):
            continue
        candidates = [c for c in (e.attributes.get("address"), e.name.lower()) if c]
        # Docker on a host we also read over SSH: Docker runs on that host, which runs on its VM.
        if e.kind == "docker_host":
            host = next((linux_hosts[c] for c in candidates if c in linux_hosts), None)
            if host:
                links.append(((source, e.kind, e.external_id), host, "runs_on"))
                continue
        guest = next((guests[c] for c in candidates if c in guests), None)
        if guest:
            links.append(((source, e.kind, e.external_id), guest, "runs_on"))
    return links
