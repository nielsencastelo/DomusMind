"""Aparelhos que se anunciam na rede da casa, por mDNS, SSDP e pelo aviso da Tuya. Só pergunta "quem está aí?": não entra em nenhum.

Precisa rodar fora do Docker e do WSL, que não enxergam esses avisos no Windows. Uso: python radar.py
"""

import json
import re
import select
import socket
import struct
import time

MDNS, SSDP = ("224.0.0.251", 5353), ("239.255.255.250", 1900)
# serviço anunciado: (integração do Home Assistant, marca, dá para ligar e desligar pelo Domus)
SERVICES = {
    "_hue._tcp": ("hue", "Philips Hue", True),
    "_shelly._tcp": ("shelly", "Shelly", True),
    "_ewelink._tcp": ("sonoff", "Sonoff (eWeLink)", True),
    "_esphomelib._tcp": ("esphome", "ESPHome", True),
    "_wled._tcp": ("wled", "WLED", True),
    "_elg._tcp": ("elgato", "Elgato", True),
    "_nanoleafapi._tcp": ("nanoleaf", "Nanoleaf", True),
    "_leap._tcp": ("lutron_caseta", "Lutron", True),
    "_miio._udp": ("xiaomi_miio", "Xiaomi", True),
    "_hap._tcp": ("homekit_controller", "HomeKit", True),
    "_matter._tcp": ("matter", "Matter", True),
    "_home-assistant._tcp": ("", "Home Assistant", False),
    "_googlecast._tcp": ("cast", "Google Cast", False),
    "_androidtvremote2._tcp": ("androidtv_remote", "Android TV", False),
    "_airplay._tcp": ("apple_tv", "AirPlay", False),
    "_amzn-wplay._tcp": ("", "Amazon Echo / Fire TV", False),
    "_sonos._tcp": ("sonos", "Sonos", False),
    "_axis-video._tcp": ("axis", "Axis", False),
}
# trechos da resposta SSDP
SIGNS = (
    ("hue-bridgeid", "hue", "Philips Hue", True),
    ("belkin:device", "wemo", "Belkin Wemo", True),
    ("wifi_bulb", "yeelight", "Yeelight", True),
    ("webos", "webostv", "LG webOS", False),
    ("lge", "webostv", "LG webOS", False),
    ("samsung", "samsungtv", "Samsung", False),
    ("roku", "roku", "Roku", False),
    ("sonos", "sonos", "Sonos", False),
)


def question(names):
    head = struct.pack(">6H", 0, 0, len(names), 0, 0, 0)
    body = b"".join(
        b"".join(bytes([len(p)]) + p.encode() for p in (n + ".local").split(".")) + b"\0" + struct.pack(">HH", 12, 1) for n in names)
    return head + body


def _name(data, at, depth=0):
    """Nome DNS, seguindo a compressão com limite: o pacote vem da rede e não é confiável."""
    parts, end = [], None
    while True:
        size = data[at]
        if size == 0:
            return ".".join(parts), end or at + 1
        if size & 0xC0 == 0xC0:
            end = end or at + 2
            at, depth = (size & 0x3F) << 8 | data[at + 1], depth + 1
            if depth > 10:
                raise ValueError
            continue
        parts.append(data[at + 1:at + 1 + size].decode("utf8", "replace"))
        at += size + 1
        if len(parts) > 40:
            raise ValueError


def answers(data):
    """(tipo, nome, valor) dos registros PTR e TXT de uma resposta mDNS."""
    try:
        _, _, asked, *counts = struct.unpack(">6H", data[:12])
        at, found = 12, []
        for _ in range(asked):
            at = _name(data, at)[1] + 4
        for _ in range(min(sum(counts), 200)):
            name, at = _name(data, at)
            kind, _, _, size = struct.unpack(">HHIH", data[at:at + 10])
            at += 10
            if kind == 12:
                found.append(("PTR", name, _name(data, at)[0]))
            elif kind == 16:
                texts, i = {}, at
                while i < at + size:
                    key, _, value = data[i + 1:i + 1 + data[i]].decode("utf8", "replace").partition("=")
                    texts[key.lower()] = value
                    i += data[i] + 1
                found.append(("TXT", name, texts))
            at += size
        return found
    except (IndexError, struct.error, ValueError):
        return []


def clean(text):
    text = " ".join(re.sub(r"[^\w .,()'&+-]", " ", str(text)).split())
    return "" if re.search(r"[0-9A-Fa-f]{16}", text) else text[:60]  # código interno não ajuda a pessoa


def from_mdns(ip, data):
    records, found = answers(data), []
    texts = {name: value for kind, name, value in records if kind == "TXT"}
    for kind, name, target in records:
        service = name.removesuffix(".local")
        if kind != "PTR" or service not in SERVICES:
            continue
        domain, brand, control = SERVICES[service]
        extra = texts.get(target, {})
        shown = extra.get("fn") or extra.get("friendly_name") or extra.get("name") or target.removesuffix("." + name)
        found.append(dict(ip=ip, name=clean(shown), brand=brand, domain=domain, control=control))
    return found


def from_ssdp(ip, data):
    text = data.decode("utf8", "replace").lower()
    return next(([dict(ip=ip, name="", brand=brand, domain=domain, control=control)] for sign, domain, brand, control in SIGNS if sign in text), [])


def addresses():
    """Endereços deste computador na rede da casa. Havendo 192.168, fica só nela: as outras costumam ser VPN, Docker ou WSL."""
    found = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))  # só escolhe a interface; UDP não envia nada aqui
        found.add(probe.getsockname()[0])
    except OSError:
        pass
    finally:
        probe.close()
    private = sorted(a for a in found if re.match(r"10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.", a))
    return [a for a in private if a.startswith("192.168.")] or private


def scan(seconds=4.0):
    """Lista sem repetição, primeiro o que o Domus consegue ligar e desligar."""
    sockets, readers = [], {}

    def add(kind, bind, port=0):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            if port == MDNS[1]:  # divide a porta com o sistema, para ouvir quem só responde a todos
                s.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_REUSEPORT", socket.SO_REUSEADDR), 1)
                for a in mine:
                    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(MDNS[0]) + socket.inet_aton(a))
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)  # não sai da rede da casa
            s.bind((bind, port))
            sockets.append(s)
            readers[s] = kind
            return s
        except OSError:
            s.close()

    packets = [question(list(SERVICES)[i:i + 6]) for i in range(0, len(SERVICES), 6)]
    search = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n").encode()
    mine = addresses()
    pairs = [(add("mdns", a), add("ssdp", a)) for a in mine]
    add("mdns", "", MDNS[1])
    for port in (6666, 6667):
        add("tuya", "", port)

    def ask():
        for mdns, ssdp in pairs:
            for s, target, messages in ((mdns, MDNS, packets), (ssdp, SSDP, [search])):
                for message in messages if s else ():
                    try:
                        s.sendto(message, target)
                    except OSError:
                        pass

    found, start, asked = {}, time.monotonic(), 0
    try:
        while (now := time.monotonic() - start) < seconds and sockets:
            if asked < 2 and now >= asked:
                ask()
                asked += 1
            for s in select.select(sockets, [], [], 0.2)[0]:
                try:
                    data, (ip, _) = s.recvfrom(9000)
                except OSError:
                    continue
                kind = readers[s]
                items = (from_mdns(ip, data) if kind == "mdns" else from_ssdp(ip, data) if kind == "ssdp"
                         else [dict(ip=ip, name="", brand="Tuya / Smart Life", domain="tuya", control=True)])
                for item in items:
                    old = found.get((ip, item["brand"]))
                    if not old or (item["name"] and not old["name"]):
                        found[ip, item["brand"]] = item
    finally:
        for s in sockets:
            s.close()
    return sorted(found.values(), key=lambda d: (not d["control"], d["brand"], d["ip"]))[:100]


if __name__ == "__main__":
    print(json.dumps(scan(), ensure_ascii=False, indent=1))
