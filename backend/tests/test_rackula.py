import io
import zipfile

import yaml

from app.core.rackula import build_layout
from app.models import Entity


def test_layout_stacks_hosts_from_the_top():
    hosts = [
        (
            Entity(id=1, source="pve", kind="node", external_id="pve1", name="pve1"),
            {"cpus": 8, "memory_bytes": 34359738368},
        ),
        (
            Entity(id=2, source="nas", kind="linux_host", external_id="nas", name="nas01"),
            {"os": "Debian 12"},
        ),
    ]
    layout = build_layout(hosts, height=12)
    rack = layout["rack"]
    assert rack["height"] == 12 and rack["width"] == 19
    assert [d["position"] for d in rack["devices"]] == [12, 11]
    assert rack["devices"][0]["notes"].startswith("8 CPUs; 32 GiB RAM")
    slugs = {t["slug"] for t in layout["device_types"]}
    assert {d["device_type"] for d in rack["devices"]} == slugs
    assert all(t["category"] == "server" and t["u_height"] == 1 for t in layout["device_types"])
    assert layout["metadata"]["schema_version"] == "1.0"
    # Same machine, same placement id on the next export.
    assert build_layout(hosts)["rack"]["devices"][0]["id"] == rack["devices"][0]["id"]


def test_rack_grows_to_fit():
    hosts = [
        (Entity(id=i, source="s", kind="node", external_id=str(i), name=f"n{i}"), {})
        for i in range(5)
    ]
    assert build_layout(hosts, height=2)["rack"]["height"] == 5


def test_rackula_download_on_demo(client):
    r = client.get("/api/export/rackula.zip")
    assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        assert zf.namelist() == ["homelab/homelab.yaml"]
        layout = yaml.safe_load(zf.read("homelab/homelab.yaml"))
    # Only pve1 is physical: docker-01 and adguard run on guests.
    assert [d["name"] for d in layout["rack"]["devices"]] == ["pve1"]
    assert client.get("/api/export/rackula.zip", params={"height": 0}).status_code == 422
