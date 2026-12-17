"""Links DNS records and DHCP leases to the machine that owns the address.

An address points to, in this order: a VM or LXC with that IP, a Linux host, a Docker host. A
CNAME points to the record of its target name. Addresses two machines share never match.
"""

from __future__ import annotations

from app.collectors.base import CollectedEntity
from app.core.upstreams import Index

GlobalKey = tuple[str, str, str]


def resolve_names(
    entities: list[tuple[str, CollectedEntity]],
) -> list[tuple[GlobalKey, GlobalKey, str]]:
    guests, linux_hosts, docker_hosts, records = Index(), Index(), Index(), Index()
    for source, e in entities:
        key = (source, e.kind, e.external_id)
        a = e.attributes
        if e.kind in ("vm", "lxc"):
            guests.add(a.get("ips") or [], key)
        elif e.kind == "linux_host":
            linux_hosts.add([a.get("address")], key)
        elif e.kind == "docker_host":
            docker_hosts.add([a.get("address")], key)
        elif e.kind == "dns_record":
            records.add([e.name], key)

    def machine(address: str | None) -> GlobalKey | None:
        return guests.get(address) or linux_hosts.get(address) or docker_hosts.get(address)

    links: list[tuple[GlobalKey, GlobalKey, str]] = []
    for source, e in entities:
        key = (source, e.kind, e.external_id)
        if e.kind == "dns_record":
            targets = []
            for answer in (e.attributes.get("dns") or {}).get("answers") or []:
                target = machine(answer) or records.get(answer)
                if target and target != key and target not in targets:
                    targets.append(target)
            links += [(key, t, "resolves_to") for t in targets]
        elif e.kind == "dhcp_lease":
            target = machine((e.attributes.get("dhcp") or {}).get("ip"))
            if target:
                links.append((key, target, "resolves_to"))
    return links
