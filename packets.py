"""Small deterministic DNS trace for this exercise. Does not open a network socket."""

import struct
from ipaddress import IPv4Address


def checksum(data):
    total = sum(struct.unpack("!10H", data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return (~total) & 65535


def capture(events):
    blob = bytearray(struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 101))
    for index, (t, label) in enumerate(events):
        dns = struct.pack("!6H", index, 256, 1, 0, 0, 0)
        dns += bytes([len(label)]) + label.encode("ascii") + b"\x07example\0\0\1\0\1"
        udp = struct.pack("!4H", 52000 + index, 53, len(dns) + 8, 0) + dns
        ip = struct.pack(
            "!BBHHHBBH4s4s",
            69,
            0,
            len(udp) + 20,
            index,
            0,
            64,
            17,
            0,
            IPv4Address("192.0.2.10").packed,
            IPv4Address("192.0.2.53").packed,
        )
        packet = ip[:10] + struct.pack("!H", checksum(ip)) + ip[12:] + udp
        blob.extend(struct.pack("<4I", t, 0, len(packet), len(packet)) + packet)
    return bytes(blob)


def decode(data):
    # Deliberately narrow decoder for our generated, uncompressed two-label records.
    if data[:24] != capture([]):
        raise ValueError("Unexpected fixture header")
    pos = 24
    while pos < len(data):
        if pos + 16 > len(data):
            raise ValueError("Short record header")
        t, _, n, original = struct.unpack_from("<4I", data, pos)
        pos += 16
        p = data[pos : pos + n]
        if (
            n != original
            or n != len(p)
            or n < 55
            or checksum(p[:20]) != 0
            or p[22:24] != b"\x005"
        ):
            raise ValueError("Invalid fixture packet")
        size = p[40]
        if p[41 + size :] != b"\x07example\0\0\1\0\1":
            raise ValueError("Unexpected fixture name")
        yield t, p[41 : 41 + size].decode("ascii")
        pos += n
