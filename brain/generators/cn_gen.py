"""Computer Networks generators (subnetting uses Python's ipaddress module as the reference)."""
from __future__ import annotations

import ipaddress
import math
import random
from fractions import Fraction

from ..qtypes import Raw, fmt
from .registry import register


def _rand_ip(rng):
    return f"{rng.choice([10, 172, 192])}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


@register("cn", "Subnetting")
def subnet_details(rng: random.Random, d: str) -> Raw:
    prefix = rng.randint(24, 29) if d != "Easy" else rng.choice([24, 25, 26])
    ip = f"192.168.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    net = ipaddress.ip_network(f"{ip}/{prefix}", strict=False)
    kind = rng.choice(["network", "broadcast", "hosts", "first", "last"])
    pick = {"network": str(net.network_address), "broadcast": str(net.broadcast_address), "hosts": str(net.num_addresses - 2),
            "first": str(net.network_address + 1), "last": str(net.broadcast_address - 1)}
    labels = {"network": "network address", "broadcast": "broadcast address", "hosts": "number of usable host addresses", "first": "first usable host address", "last": "last usable host address"}
    c = pick[kind]
    if kind == "hosts":
        wrong = [str(net.num_addresses), str(net.num_addresses - 1), str(net.num_addresses // 2 - 2), str(net.num_addresses * 2 - 2)]
    else:
        wrong = [v for k, v in pick.items() if k != kind and k != "hosts"] + [str(ipaddress.ip_address(ip))]
        wrong = [w for w in wrong if w != c]
    return Raw(f"A host has the address {ip}/{prefix}. What is the {labels[kind]} of its subnet?", c, wrong,
               f"/{prefix} leaves {32 - prefix} host bits: {net.num_addresses} addresses, of which the first (network) and last (broadcast) are not usable.", "Subnetting")


@register("cn", "Subnetting")
def subnet_counts(rng, d):
    kind = rng.choice(["hosts", "mask", "prefix", "borrow"])
    if kind == "hosts":
        p = rng.randint(20, 30); c = 2 ** (32 - p) - 2
        text, wrong, why = f"How many usable hosts does a /{p} network support?", [2 ** (32 - p), 2 ** (32 - p) - 1, 2 ** (31 - p) - 2, 2 ** (33 - p) - 2], "Usable hosts = 2^(32 − prefix) − 2."
    elif kind == "mask":
        p = rng.randint(17, 30); mask = str(ipaddress.ip_network(f"0.0.0.0/{p}").netmask); c = mask
        text, why = f"Write the prefix /{p} as a dotted-decimal subnet mask.", f"{p} one-bits followed by {32 - p} zero-bits."
        wrong = [str(ipaddress.ip_network(f"0.0.0.0/{p + k}").netmask) for k in (-1, 1, 2)] + [str(ipaddress.ip_network(f"0.0.0.0/{p - 2}").netmask)]
    elif kind == "prefix":
        p = rng.randint(17, 30); mask = str(ipaddress.ip_network(f"0.0.0.0/{p}").netmask); c = f"/{p}"
        text, why = f"What prefix length corresponds to the mask {mask}?", "Count the one-bits in the mask."
        wrong = [f"/{p + k}" for k in (-1, 1, 2, -2)]
    else:
        b = rng.randint(1, 5); c = f"{2 ** b} subnets, {2 ** (8 - b) - 2} hosts each"
        text, why = f"A Class C network (/24) borrows {b} bits for subnetting. How many subnets and usable hosts per subnet result?", "Subnets = 2^b; hosts per subnet = 2^(8−b) − 2."
        wrong = [f"{2 ** (b + 1)} subnets, {2 ** (8 - b) - 2} hosts each", f"{2 ** b} subnets, {2 ** (8 - b)} hosts each", f"{2 ** b - 1} subnets, {2 ** (8 - b) - 2} hosts each", f"{2 ** b} subnets, {2 ** (7 - b) - 2} hosts each"]
    return Raw(text, c if isinstance(c, str) else str(c), [str(w) for w in wrong], why, "Subnetting")


@register("cn", "IP Addressing", ("Easy", "Medium"))
def ip_class(rng, d):
    first = rng.choice([rng.randint(1, 126), rng.randint(128, 191), rng.randint(192, 223), rng.randint(224, 239), rng.randint(240, 254)])
    cls = "A" if first <= 126 else "B" if first <= 191 else "C" if first <= 223 else "D" if first <= 239 else "E"
    ip = f"{first}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    c = f"Class {cls}"
    return Raw(f"To which address class does {ip} belong?", c, [f"Class {x}" for x in "ABCDE" if x != cls], "Class A: 1–126, B: 128–191, C: 192–223, D (multicast): 224–239, E: 240–255.", "IP Addressing")


@register("cn", "IP Addressing", ("Easy", "Medium"))
def ip_binary(rng, d):
    v = rng.randint(1, 254)
    if rng.random() < 0.5:
        c, text, wrong = format(v, "08b"), f"Convert the IP octet {v} to 8-bit binary.", []
        for i in rng.sample(range(8), 4):
            wrong.append("".join("1" if (j == i and ch == "0") else "0" if (j == i) else ch for j, ch in enumerate(c)))
        why = "Write the number as a sum of powers of two (128, 64, 32, …)."
    else:
        b = format(v, "08b"); c, text = str(v), f"Convert the octet {b} to decimal."
        wrong, why = [str(v + 1), str(v - 1), str(int(b[::-1], 2)), str(v + 16)], "Add the place values of every 1-bit."
    return Raw(text, c, wrong, why, "IP Addressing")


@register("cn", "Delays")
def delays(rng, d):
    size_b, rate = rng.choice([1000, 1500, 2000, 500]), rng.choice([1, 2, 10, 100])
    tt = Fraction(size_b * 8, rate * 10 ** 6) * 1000          # ms
    dist, speed = rng.choice([1000, 2000, 5000]), 2 * 10 ** 5   # km, km/s (2×10^8 m/s)
    tp = Fraction(dist, speed) * 1000                          # ms
    kind = rng.choice(["tt", "tp", "total"])
    if kind == "tt":
        c, text, why = f"{float(tt):.2f} ms", f"A {size_b}-byte packet is sent over a {rate} Mbps link. What is the transmission delay?", "Transmission delay = packet size (bits) / bandwidth."
        wrong = [f"{float(tt * 8):.2f} ms", f"{float(tt / 8):.2f} ms", f"{float(tp):.2f} ms", f"{float(tt + tp):.2f} ms"]
    elif kind == "tp":
        c, text, why = f"{float(tp):.2f} ms", f"A link is {dist} km long and signals travel at 2 × 10⁸ m/s. What is the propagation delay?", "Propagation delay = distance / speed."
        wrong = [f"{float(tp * 2):.2f} ms", f"{float(tp / 2):.2f} ms", f"{float(tt):.2f} ms", f"{float(tp * 10):.2f} ms"]
    else:
        c, text, why = f"{float(tt + tp):.2f} ms", f"A {size_b}-byte packet is sent over a {rate} Mbps, {dist} km link (signal speed 2 × 10⁸ m/s). Ignoring queuing, what is the total delay to deliver it?", "Total = transmission delay + propagation delay."
        wrong = [f"{float(tt):.2f} ms", f"{float(tp):.2f} ms", f"{float(tt + 2 * tp):.2f} ms", f"{float(tt * tp):.2f} ms"]
    return Raw(text, c, wrong, why, "Delays")


@register("cn", "Flow Control", ("Medium", "Hard"))
def flow_control(rng, d):
    kind = rng.choice(["gbn", "sr", "bits", "bdp", "stopwait"])
    if kind == "gbn":
        k = rng.randint(2, 5); c = 2 ** k - 1
        text, wrong, why = f"With {k}-bit sequence numbers, what is the maximum sender window size in Go-Back-N?", [2 ** k, 2 ** (k - 1), 2 ** k - 2, k], "GBN window ≤ 2^k − 1."
    elif kind == "sr":
        k = rng.randint(2, 5); c = 2 ** (k - 1)
        text, wrong, why = f"With {k}-bit sequence numbers, what is the maximum sender window size in Selective Repeat?", [2 ** k, 2 ** k - 1, 2 ** (k - 2), k], "SR window ≤ 2^(k−1)."
    elif kind == "bits":
        w = rng.choice([7, 15, 31, 63]); c = int(math.log2(w + 1))
        text, wrong, why = f"Go-Back-N uses a window of {w}. How many bits are needed for the sequence number field (minimum)?", [c + 1, c - 1, w, int(math.log2(w))], "Need 2^k − 1 ≥ window."
    elif kind == "bdp":
        bw, rtt = rng.choice([1, 2, 10, 100]), rng.choice([10, 20, 50, 100]); c = bw * 10 ** 6 * rtt // 1000
        text, wrong, why = f"A link has bandwidth {bw} Mbps and round-trip time {rtt} ms. What is its bandwidth-delay product (in bits)?", [c * 2, c // 2, c * 1000, bw * rtt], "BDP = bandwidth × RTT."
        c = f"{c:,}"; wrong = [f"{w:,}" for w in wrong]
        return Raw(text, c, wrong, why, "Flow Control")
    else:
        tt, tp = rng.choice([(1, 1), (2, 3), (1, 2), (4, 2), (1, 4)])
        eff = Fraction(1, 1 + 2 * Fraction(tp, tt))
        c = f"{float(eff * 100):.1f}%"
        text, why = f"In Stop-and-Wait, transmission time is {tt} ms and one-way propagation time is {tp} ms. What is the link utilisation?", "Efficiency = 1 / (1 + 2a), where a = Tp / Tt."
        wrong = [f"{float(Fraction(1, 1 + Fraction(tp, tt)) * 100):.1f}%", f"{float(Fraction(tt, tp) * 100 if tt < tp else Fraction(tp, tt) * 100):.1f}%", f"{float(Fraction(1, 2 + 2 * Fraction(tp, tt)) * 100):.1f}%", f"{float(eff * 200):.1f}%"]
        return Raw(text, c, wrong, why, "Flow Control")
    return Raw(text, str(c), [str(w) for w in wrong], why, "Flow Control")


@register("cn", "Error Detection")
def error_detection(rng, d):
    kind = rng.choice(["hamming", "parity", "check_bits", "crc_len"])
    if kind == "hamming":
        n = rng.randint(6, 9); a = "".join(rng.choice("01") for _ in range(n)); b = "".join(rng.choice("01") for _ in range(n))
        c = sum(x != y for x, y in zip(a, b))
        text, wrong, why = f"What is the Hamming distance between {a} and {b}?", [c + 1, max(0, c - 1), n - c, n], "Count the positions where the bits differ."
    elif kind == "parity":
        n = rng.randint(6, 9); data = "".join(rng.choice("01") for _ in range(n)); even = rng.random() < 0.5
        bit = data.count("1") % 2 if even else 1 - data.count("1") % 2
        c = str(bit)
        text = f"Data bits: {data}. What parity bit must be appended for {'even' if even else 'odd'} parity?"
        return Raw(text, f"{bit} (codeword {data}{bit})", [f"{1 - bit} (codeword {data}{1 - bit})", f"{bit} (codeword {bit}{data})", f"{1 - bit} (codeword {1 - bit}{data})", f"0 (codeword {data}0)" if bit else f"1 (codeword {data}1)"], "Even parity makes the total number of 1s even; odd parity makes it odd.", "Error Detection")
    elif kind == "check_bits":
        m = rng.choice([4, 7, 8, 11, 12, 16]); r = 1
        while 2 ** r < m + r + 1:
            r += 1
        c, text, wrong, why = r, f"How many parity (check) bits does a Hamming code need for {m} data bits?", [r + 1, r - 1, m // 2, r + 2], "Smallest r with 2^r ≥ m + r + 1."
    else:
        g = rng.choice(["1011", "1101", "10011", "100101"]); c = len(g) - 1
        text, wrong, why = f"A CRC uses the generator polynomial bits {g}. How many CRC (check) bits are appended to the data?", [len(g), len(g) + 1, len(g) - 2, 2 * len(g)], "The CRC length equals the degree of the generator = (number of generator bits) − 1."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Error Detection")
