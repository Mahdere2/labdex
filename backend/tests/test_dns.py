from app.collectors.base import CollectedEntity
from app.collectors.dns import adguard_result, pihole_result
from app.core.names import resolve_names


def by_name(result):
    return {e.name: e for e in result.entities}


def test_adguard_rewrites_and_leases():
    result = by_name(
        adguard_result(
            [
                {"domain": "NAS.lan.", "answer": "10.0.10.30"},
                {"domain": "nas.lan", "answer": "fd00::30"},
                {"domain": "photos.lan", "answer": "nas.lan"},
                {"domain": "", "answer": "1.2.3.4"},
            ],
            {
                "enabled": True,
                "leases": [
                    {"mac": "AA:BB:CC:00:00:01", "ip": "10.0.10.50", "hostname": "phone"},
                    {"mac": "aa:bb:cc:00:00:02", "ip": "10.0.10.30", "hostname": "nas"},
                ],
                "static_leases": [
                    {"mac": "aa:bb:cc:00:00:02", "ip": "10.0.10.30", "hostname": "nas"}
                ],
            },
        )
    )
    nas = result["nas.lan"].attributes["dns"]
    assert nas["answers"] == ["10.0.10.30", "fd00::30"] and nas["types"] == ["A", "AAAA"]
    assert result["photos.lan"].attributes["dns"]["types"] == ["CNAME"]
    assert result["phone"].external_id == "aa:bb:cc:00:00:01"
    assert result["nas"].attributes["dhcp"]["static"] is True
    assert len(result) == 4


def test_adguard_without_dhcp():
    assert [
        e.kind for e in adguard_result([], {"enabled": False, "leases": [{"ip": "x"}]}).entities
    ] == []
    assert adguard_result([], None).entities == []


def test_pihole_hosts_cnames_and_leases():
    result = by_name(
        pihole_result(
            ["10.0.10.30 nas.lan nas", "bad"],
            ["photos.lan,nas.lan,300", "broken"],
            [
                {
                    "ip": "10.0.10.50",
                    "hwaddr": "aa:bb:cc:00:00:01",
                    "name": "phone",
                    "expires": 1767000000,
                },
                {"ip": "10.0.10.60", "hwaddr": "aa:bb:cc:00:00:03", "name": "*", "expires": 0},
            ],
        )
    )
    assert set(result) == {"nas.lan", "nas", "photos.lan", "phone", "10.0.10.60"}
    assert result["photos.lan"].attributes["dns"]["answers"] == ["nas.lan"]
    assert result["10.0.10.60"].attributes["dhcp"]["static"] is True
    assert result["phone"].attributes["dhcp"]["static"] is False


def test_names_link_to_machines():
    def ent(kind, eid, **attrs):
        return ("s", CollectedEntity(kind=kind, external_id=eid, name=eid, attributes=attrs))

    entities = [
        ent("vm", "101", ips=["10.0.10.21"]),
        ent("docker_host", "docker-01", address="10.0.10.21"),
        ent("linux_host", "nas", address="10.0.10.30"),
        ent("vm", "a", ips=["10.0.10.99"]),
        ent("vm", "b", ips=["10.0.10.99"]),
        ent("linux_host", "host-99", address="10.0.10.99"),  # must not win over the ambiguous VMs
        ent("dns_record", "docker.lan", dns={"answers": ["10.0.10.21"]}),
        ent("dns_record", "nas.lan", dns={"answers": ["10.0.10.30"]}),
        ent("dns_record", "alias.lan", dns={"answers": ["nas.lan"]}),
        ent("dns_record", "dup.lan", dns={"answers": ["10.0.10.99"]}),
        ent("dhcp_lease", "aa", dhcp={"ip": "10.0.10.30"}),
        ent("dhcp_lease", "bb", dhcp={"ip": "10.0.10.77"}),
    ]
    links = {(f[2], t[2]) for f, t, rel in resolve_names(entities) if rel == "resolves_to"}
    assert links == {
        ("docker.lan", "101"),  # the VM wins over the Docker host on it
        ("nas.lan", "nas"),
        ("alias.lan", "nas.lan"),
        ("aa", "nas"),
    }


class FakeResponse:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self.data


def test_pihole_collector_logs_in_and_out(monkeypatch):
    import requests

    from app.collectors.dns import PiholeCollector
    from app.config import SourceConfig

    calls = []

    def post(self, url, json=None, timeout=None):
        calls.append(("POST", url, json))
        return FakeResponse({"session": {"valid": True, "sid": "abc"}})

    def get(self, url, timeout=None):
        calls.append(("GET", url, self.headers.get("X-FTL-SID")))
        if url.endswith("/hosts"):
            return FakeResponse({"config": {"dns": {"hosts": ["10.0.0.5 nas.lan"]}}})
        if url.endswith("/cnameRecords"):
            return FakeResponse({"config": {"dns": {"cnameRecords": []}}})
        return FakeResponse({}, 404)  # DHCP disabled

    def delete(self, url, timeout=None):
        calls.append(("DELETE", url, self.headers.get("X-FTL-SID")))
        return FakeResponse({})

    monkeypatch.setattr(requests.Session, "post", post)
    monkeypatch.setattr(requests.Session, "get", get)
    monkeypatch.setattr(requests.Session, "delete", delete)
    source = SourceConfig(name="ph", type="pihole", options={"url": "http://ph/", "password": "pw"})
    result = PiholeCollector().collect(source)
    assert [e.name for e in result.entities] == ["nas.lan"]
    assert calls[0] == ("POST", "http://ph/api/auth", {"password": "pw"})
    assert all(c[2] == "abc" for c in calls[1:])
    assert calls[-1][0] == "DELETE"
