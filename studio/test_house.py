"""Radar da rede e leitura das etapas do Home Assistant, sem rede. O caminho completo está em tests/ha/check_house.py."""

import struct
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from testkit import config, reset, s

import house
import radar

H = {"Authorization": "Bearer " + s.ADMIN}


def dns(*records):
    def name(n):
        return b"".join(bytes([len(p.encode())]) + p.encode() for p in n.split("|")) + b"\0"

    body = b""
    for kind, owner, value in records:
        data = name(value) if kind == 12 else b"".join(bytes([len(t)]) + t for t in value)
        body += name(owner) + struct.pack(">HHIH", kind, 1, 60, len(data)) + data
    return struct.pack(">6H", 0, 0x8400, 0, len(records), 0, 0) + body


class House(unittest.TestCase):
    def setUp(self):
        reset(config())
        self.ui = TestClient(s.app, headers=H, base_url="http://127.0.0.1:8787")

    def test_radar_reads_announcements(self):
        packet = dns((12, "_shelly|_tcp|local", "shelly1-ABC|_shelly|_tcp|local"), (12, "_ipp|_tcp|local", "Impressora|_ipp|_tcp|local"),
                     (12, "_googlecast|_tcp|local", "x1|_googlecast|_tcp|local"), (16, "x1|_googlecast|_tcp|local", [b"fn=TV <b>sala</b>", b"id=1"]))
        self.assertEqual([(d["brand"], d["name"], d["control"]) for d in radar.from_mdns("192.168.0.5", packet)],
                         [("Shelly", "shelly1-ABC", True), ("Google Cast", "TV b sala b", False)])
        self.assertEqual(radar.from_ssdp("192.168.0.6", b"HTTP/1.1 200 OK\r\nhue-bridgeid: 1\r\n")[0]["domain"], "hue")
        self.assertEqual(radar.from_ssdp("192.168.0.7", b"HTTP/1.1 200 OK\r\nSERVER: roteador\r\n"), [])

    def test_radar_survives_hostile_packets(self):
        loop = struct.pack(">6H", 0, 0, 0, 1, 0, 0) + b"\xc0\x0c"
        for packet in (b"", b"\0" * 12, loop, b"\xff" * 300, dns((12, "_hue|_tcp|local", "a"))[:-3]):
            self.assertIsInstance(radar.from_mdns("192.168.0.5", packet), list)

    def test_radar_asks_only_the_home_network(self):
        with patch.object(radar.socket, "getaddrinfo", return_value=[(0, 0, 0, "", (a, 0)) for a in ("10.8.0.2", "172.19.208.1", "192.168.2.9", "8.8.8.8")]), \
                patch.object(radar.socket, "socket", side_effect=lambda *_: unittest.mock.Mock(getsockname=lambda: ("10.8.0.2", 1))):
            self.assertEqual(radar.addresses(), ["192.168.2.9"])

    def test_fields_and_texts(self):
        cases = ((dict(type="string", name="password", required=True, default="x"), "password", None),
                 (dict(type="string", name="host", description=dict(suggested_value="1.2.3.4")), "text", "1.2.3.4"),
                 (dict(name="secret", selector=dict(text=dict(type="password"))), "password", None),
                 (dict(type="select", name="m", options=[["a", "A"]], default="a"), "select", "a"),
                 (dict(name="n", selector=dict(select=dict(multiple=True, options=["x"]))), "many", None),
                 (dict(name="e", selector=dict(entity={})), "other", None))
        for raw, kind, value in cases:
            f = house.field(raw, "")
            self.assertEqual((f["type"], f["value"]), (kind, value), raw)
        self.assertEqual(house.plain("**Oi** {name} <script>x</script> [aqui](http://x)", dict(name="Ana")), "Oi Ana x aqui")

    def test_risky_plugs(self):
        for name in ("Portão da garagem", "Bomba da piscina", "Aquecedor", "Garage door", "Cerradura"):
            self.assertTrue(house.CAREFUL.search(house.policy.norm(name)), name)
        for name in ("Luz da sala", "Abajur", "Ventilador", "Importador"):
            self.assertFalse(house.CAREFUL.search(house.policy.norm(name)), name)

    def test_routes_are_closed_and_addresses_local(self):
        for method, route in (("GET", "/ha/status"), ("POST", "/ha/start"), ("GET", "/ha/devices"), ("GET", "/ha/radar"), ("POST", "/ha/connect"), ("POST", "/ha/setup")):
            self.assertEqual(TestClient(s.app).request(method, route, json={}).status_code, 403, route)
            self.assertEqual(TestClient(s.voice, headers=H).request(method, route, json={}).status_code, 404, route)
        for url in ("http://exemplo.com:8123", "http://8.8.8.8", "file:///etc/passwd", "http://a@192.168.0.2"):
            self.assertIn(self.ui.post("/ha/address", json=dict(url=url)).status_code, (400, 422), url)
        self.assertEqual(self.ui.post("/ha/start").json()["code"], "no_helper")
        self.assertEqual(self.ui.get("/ha/devices").json()["code"], "ha_token")
        self.assertEqual(self.ui.post("/ha/connect", json=dict(code="c" * 20, state="s" * 20)).json()["code"], "ha_login")
        self.assertEqual(self.ui.get("/ha/flows/..%2F..%2Fapi").status_code in (404, 422), True)


if __name__ == "__main__":
    unittest.main()
