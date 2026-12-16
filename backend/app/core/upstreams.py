"""Links a domain's proxy upstreams (host:port) to whatever answers there.

Order of preference for an upstream `host:port`:
1. a container whose name, Compose service or container IP is `host` (Docker DNS / bridge IP)
2. a Docker host at `host` with a container that publishes `port` there
3. a Linux host at `host` with a systemd service listening on `port`
4. the Docker or Linux host itself
5. a VM or LXC with that IP or name

A name or address that two candidates share is ambiguous and never matches. Each upstream gets
`matched` set to the target's name, or None so the UI can show what Labdex could not place.
"""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable

from app.collectors.base import CollectedEntity

GlobalKey = tuple[str, str, str]


def norm(value: str) -> str:
    """Canonical form, so '2001:db8:0::1' and '2001:db8::1' or 'Host' and 'host' compare equal."""
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return value.strip().lower()


class Index:
    """candidate -> key, dropping candidates that point to more than one key."""

    def __init__(self) -> None:
        self._map: dict[str, GlobalKey] = {}
        self._ambiguous: set[str] = set()

    def add(self, candidates: Iterable[str | None], key: GlobalKey) -> None:
        for c in candidates:
            if not c:
                continue
            c = norm(str(c))
            if c in self._map and self._map[c] != key:
                self._ambiguous.add(c)
            self._map[c] = key

    def get(self, candidate: str | None) -> GlobalKey | None:
        if not candidate:
            return None
        c = norm(candidate)
        return None if c in self._ambiguous else self._map.get(c)


def _is_loopback(address: str) -> bool:
    """True for 127.0.0.0/8, ::1 and 'localhost': nothing outside the host can reach those."""
    address = address.strip().strip("[]").split("%", 1)[0]
    if address.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def _published_ports(container: CollectedEntity) -> set[int]:
    """'0.0.0.0:8080->80/tcp' -> {8080}; ports bound to loopback only are left out."""
    ports = set()
    for p in (container.attributes.get("network") or {}).get("ports") or []:
        m = re.match(r"^(.*):(\d+)->", p)
        if m and not _is_loopback(m.group(1)):
            ports.add(int(m.group(2)))
    return ports


def _service_ports(service: CollectedEntity) -> set[int]:
    """'0.0.0.0:53' / '[::]:53' -> {53}; ports bound to loopback only are left out."""
    ports = set()
    for p in (service.attributes.get("runtime") or {}).get("ports") or []:
        address, _, tail = str(p).rpartition(":")
        if tail.isdigit() and not _is_loopback(address):
            ports.add(int(tail))
    return ports


def resolve(
    entities: list[tuple[str, CollectedEntity]],
    relations: Iterable[tuple[GlobalKey, GlobalKey, str]] = (),
) -> list[tuple[GlobalKey, GlobalKey, str]]:
    by_key = {(s, e.kind, e.external_id): e for s, e in entities}
    runs_on = {f: t for f, t, rel in relations if rel == "runs_on"}

    containers, docker_hosts, linux_hosts, guests = Index(), Index(), Index(), Index()
    published: dict[tuple[GlobalKey, int], GlobalKey] = {}
    listening: dict[tuple[GlobalKey, int], GlobalKey] = {}
    for key, e in by_key.items():
        a = e.attributes
        if e.kind == "container":
            network = a.get("network") or {}
            compose = a.get("compose") or {}
            containers.add([e.name, compose.get("service"), *(network.get("ips") or [])], key)
            host = runs_on.get(key)
            for port in _published_ports(e) if host else ():
                published[(host, port)] = key
        elif e.kind == "docker_host":
            docker_hosts.add([a.get("address"), e.name], key)
        elif e.kind == "linux_host":
            linux_hosts.add([a.get("address"), e.name], key)
        elif e.kind == "service":
            host = runs_on.get(key)
            for port in _service_ports(e) if host else ():
                listening[(host, port)] = key
        elif e.kind in ("vm", "lxc"):
            guests.add([*(a.get("ips") or []), e.name], key)

    links = []
    for key, e in by_key.items():
        if e.kind != "domain":
            continue
        for upstream in (e.attributes.get("proxy") or {}).get("upstreams") or []:
            host, port = upstream.get("host"), upstream.get("port")
            docker_host, linux_host = docker_hosts.get(host), linux_hosts.get(host)
            target = (
                containers.get(host)
                or published.get((docker_host, port))
                or listening.get((linux_host, port))
                or docker_host
                or linux_host
                or guests.get(host)
            )
            upstream["matched"] = by_key[target].name if target else None
            if target:
                links.append((key, target, "routes_to"))
    return links
