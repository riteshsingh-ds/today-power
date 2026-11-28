"""Subject certificates (PNG / PDF) with a QR code and signed, verifiable certificate IDs.

Design: navy side panel (emblem, score, skills, QR) + white main area with the founder's signature and an approval seal.
Each subject uses its own accent colour and emblem monogram.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import math
import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from typing import Any, Optional

import segno
from PIL import Image, ImageDraw, ImageFont

from . import config, subjects

FONT_FILES = {"bold": "Poppins-Bold.ttf", "med": "Poppins-Medium.ttf", "reg": "Poppins-Regular.ttf",
              "script": "Lora-Italic-Variable.ttf", "mono": "DejaVuSansMono-Bold.ttf"}
NAVY, NAVY_2, INK, MUTED, SOFT = (11, 18, 32), (17, 28, 51), (15, 23, 42), (100, 116, 139), (203, 213, 225)


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@lru_cache(maxsize=4)
def _signature_image(tint: Optional[tuple] = None) -> Optional[Image.Image]:
    path = config.ASSETS_DIR / "signature.png"
    if not path.exists():
        return None
    img = Image.open(path).convert("RGBA")
    if tint:
        solid = Image.new("RGBA", img.size, tint + (255,))
        solid.putalpha(img.getchannel("A"))
        img = solid
    return img


@lru_cache(maxsize=64)
def _font(key: str, px: int):
    try:
        return ImageFont.truetype(str(config.ASSETS_DIR / "fonts" / FONT_FILES[key]), px)
    except OSError:
        return ImageFont.load_default(size=px)


class Canvas:
    """Draws in 1x coordinates, renders at 2x for smooth edges."""

    def __init__(self, w: int, h: int, bg, ss: int = 2) -> None:
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), bg + (255,))
        self.d = ImageDraw.Draw(self.img)

    def rect(self, box, fill=None, outline=None, width=1, radius=0):
        x0, y0, x1, y1 = [v * self.ss for v in box]
        if radius:
            self.d.rounded_rectangle((x0, y0, x1, y1), radius * self.ss, fill, outline, width * self.ss)
        else:
            self.d.rectangle((x0, y0, x1, y1), fill, outline, width * self.ss)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        s = self.ss
        self.d.ellipse(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s), fill, outline, width * s)

    def poly(self, pts, fill):
        self.d.polygon([(x * self.ss, y * self.ss) for x, y in pts], fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(x * self.ss, y * self.ss) for x, y in pts], fill=fill, width=int(width * self.ss), joint="curve")

    def translucent_circles(self, circles, clip_right: int):
        """Draw (cx, cy, r, rgb, alpha) circles, clipped to x < clip_right."""
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        s = self.ss
        for cx, cy, r, rgb, a in circles:
            ld.ellipse(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s), fill=rgb + (a,))
        layer.paste((0, 0, 0, 0), (clip_right * s, 0, self.w * s, self.h * s))
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def paste(self, image: Image.Image, cx: float, bottom: float, height: float) -> None:
        w = image.width * height / image.height
        scaled = image.resize((max(1, int(w * self.ss)), max(1, int(height * self.ss))), Image.LANCZOS)
        self.img.alpha_composite(scaled, (int((cx - w / 2) * self.ss), int((bottom - height) * self.ss)))
        self.d = ImageDraw.Draw(self.img)

    def tw(self, s: str, key: str, size: int) -> float:
        return self.d.textlength(s, font=_font(key, size * self.ss)) / self.ss

    def text(self, x, y, s, key, size, fill, anchor="la"):
        self.d.text((x * self.ss, y * self.ss), s, font=_font(key, size * self.ss), fill=fill, anchor=anchor)

    def fit(self, s: str, key: str, size: int, max_w: float, min_size: int = 26) -> int:
        while size > min_size and self.tw(s, key, size) > max_w:
            size -= 2
        return size

    def wrap(self, s: str, key: str, size: int, max_w: float) -> list[str]:
        lines, cur = [], ""
        for word in s.split():
            trial = f"{cur} {word}".strip()
            if self.tw(trial, key, size) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = word
        return lines + ([cur] if cur else [])

    def spaced(self, x, y, s, key, size, fill, spacing):
        for ch in s:
            self.text(x, y, ch, key, size, fill)
            x += self.tw(ch, key, size) + spacing

    def qr(self, data: str, x: float, y: float, size: float, dark=NAVY) -> None:
        code = segno.make(data, error="m", micro=False)
        matrix = [list(row) for row in code.matrix]
        n = len(matrix)
        border = 2
        cell = size / (n + 2 * border)
        self.rect((x, y, x + size, y + size), fill=(255, 255, 255), radius=10)
        for r, row in enumerate(matrix):
            for c, v in enumerate(row):
                if v:
                    px, py = x + (c + border) * cell, y + (r + border) * cell
                    self.d.rectangle((px * self.ss, py * self.ss, (px + cell) * self.ss, (py + cell) * self.ss), fill=dark)

    def png(self) -> bytes:
        out = io.BytesIO()
        self.img.convert("RGB").resize((self.w, self.h), Image.LANCZOS).save(out, "PNG", optimize=True)
        return out.getvalue()

    def pdf(self) -> bytes:
        out = io.BytesIO()
        self.img.convert("RGB").resize((self.w, self.h), Image.LANCZOS).save(out, "PDF", resolution=150.0)
        return out.getvalue()


def _star(cx, cy, big, small, n=5):
    return [(cx + (big if i % 2 == 0 else small) * math.cos(-math.pi / 2 + i * math.pi / n),
             cy + (big if i % 2 == 0 else small) * math.sin(-math.pi / 2 + i * math.pi / n)) for i in range(n * 2)]


def _seal(c: Canvas, cx, cy, r, accent) -> None:
    for i in range(30):
        a = i * 2 * math.pi / 30
        c.circle(cx + (r - r * 0.08) * math.cos(a), cy + (r - r * 0.08) * math.sin(a), r * 0.12, fill=accent)
    c.circle(cx, cy, r * 0.92, fill=accent)
    c.circle(cx, cy, r * 0.74, outline=NAVY, width=max(2, int(r * 0.03)))
    c.circle(cx, cy, r * 0.64, fill=(255, 255, 255))
    c.text(cx, cy - r * 0.36, "DAILY BRAIN", "bold", max(10, int(r * 0.12)), NAVY, "mm")
    c.text(cx, cy - r * 0.02, "APPROVED", "bold", max(12, int(r * 0.2)), NAVY, "mm")
    c.poly(_star(cx, cy + r * 0.36, r * 0.17, r * 0.07), accent)


def _fmt_pct(p: float) -> str:
    return f"{p:.0f}%" if abs(p - round(p)) < 0.005 else f"{p:.1f}%"


def _date(stamp: str) -> str:
    try:
        return datetime.fromisoformat(stamp).astimezone().strftime("%B %d, %Y").replace(" 0", " ")
    except ValueError:
        return stamp[:10]


def _canvas(att: dict[str, Any], holder: str, code: str) -> Canvas:
    sub = subjects.get(att["subject"])
    accent = _rgb(sub.color)
    W, H, BAND = 1754, 1240, 500
    c = Canvas(W, H, (255, 255, 255))

    # ---------------------------------------------------------------- side panel
    c.rect((0, 0, BAND, H), fill=NAVY)
    c.translucent_circles([(60, 140, 260, accent, 40), (430, 900, 330, accent, 28), (480, 520, 150, accent, 22)], BAND)
    c.rect((56, 56, 112, 112), fill=accent, radius=14)
    c.text(84, 85, "DBC", "mono", 22, NAVY, "mm")
    c.text(130, 70, "Daily Brain", "bold", 28, (255, 255, 255), "lm")
    c.text(130, 102, "Challenge", "bold", 28, (255, 255, 255), "lm")

    cx, cy = BAND // 2, 292
    c.circle(cx, cy, 120, outline=accent, width=8)
    c.circle(cx, cy, 101, fill=NAVY_2)
    size = c.fit(sub.code, "mono", 72, 160, 34)
    c.text(cx, cy + 2, sub.code, "mono", size, accent, "mm")
    for dx, dy, r in [(-145, -55, 6), (150, -18, 8), (-135, 85, 5), (145, 95, 6)]:
        c.circle(cx + dx, cy + dy, r, fill=accent)
    c.spaced(cx - 92, 440, "CERTIFIED", "bold", 24, (255, 255, 255), 6)

    pct = float(att["percent"])
    grade = att.get("grade") or "B"
    remark = next((r for m, g, r in config.GRADES if g == grade), "Good")
    c.text(56, 506, "SCORE", "med", 20, (148, 163, 184))
    c.text(56, 530, _fmt_pct(pct), "mono", 104, (255, 255, 255))
    gw = 58 + c.tw(f"Grade {grade}", "bold", 28)
    c.rect((56, 652, 56 + gw, 704), fill=accent, radius=26)
    c.text(56 + gw / 2, 678, f"Grade {grade}", "bold", 28, NAVY, "mm")
    c.text(56 + gw + 18, 678, remark, "med", 26, (226, 232, 240), "lm")

    mm, ss = divmod(int(att.get("duration_sec", 0) or 0), 60)
    rows = [("Marks", f"{att['correct']} / {att['total']}"), ("Pass mark", f"{config.PASS_PERCENT:.0f}%"), ("Time taken", f"{mm}m {ss:02d}s")]
    y = 748
    for label, value in rows:
        c.line([(56, y - 12), (BAND - 56, y - 12)], (30, 41, 66), 2)
        c.text(56, y + 10, label, "reg", 24, (148, 163, 184), "lm")
        c.text(BAND - 56, y + 10, value, "med", 26, (255, 255, 255), "rm")
        y += 50
    c.text(56, 918, "SKILLS ASSESSED", "med", 18, (148, 163, 184))
    for i, skill in enumerate(sub.skills[:4]):
        c.circle(62, 960 + i * 32, 5, fill=accent)
        c.text(80, 960 + i * 32, skill, "reg", 23, (226, 232, 240), "lm")

    # ----------------------------------------------------------- main area
    left, right = BAND + 70, W - 90
    c.rect((BAND, 0, W, 14), fill=accent)
    c.spaced(left, 96, "CERTIFICATE OF ACHIEVEMENT", "bold", 28, accent, 5)
    size = c.fit(sub.name, "bold", 88, right - left, 40)
    c.text(left, 215, sub.name, "bold", size, INK, "lm")
    c.line([(left, 290), (left + 120, 290)], accent, 6)
    c.text(left, 372, "This is to certify that", "script", 36, MUTED, "lm")
    size = c.fit(holder, "bold", 108, right - left, 52)
    c.text(left, 470, holder, "bold", size, INK, "lm")
    c.line([(left, 540), (right, 540)], SOFT, 2)
    body = (f"has successfully passed the {sub.name} certification assessment on Daily Brain Challenge, "
            f"scoring {_fmt_pct(pct)} ({att['correct']} of {att['total']} marks) against the pass criteria of {config.PASS_PERCENT:.0f}%, "
            f"and is awarded Grade {grade} ({remark}).")
    for i, line in enumerate(c.wrap(body, "reg", 31, right - left)[:4]):
        c.text(left, 596 + i * 50, line, "reg", 31, (51, 65, 85), "lm")

    base = 1010
    c.line([(left, base), (left + 340, base)], INK, 2)
    c.text(left, base - 28, _date(att["finished_at"]), "med", 30, INK, "lm")
    c.text(left, base + 32, "Date of issue", "reg", 24, MUTED, "lm")

    _seal(c, (left + right) // 2 - 20, base - 40, 112, accent)

    sx = right - 190
    c.line([(right - 380, base), (right, base)], INK, 2)
    signature = _signature_image()
    if signature is not None:
        c.paste(signature, sx, base - 4, 170)
    else:
        c.text(sx, base - 50, config.FOUNDER_NAME, "script", 56, INK, "mm")
    c.text(sx, base + 32, config.FOUNDER_NAME, "med", 25, INK, "mm")
    c.text(sx, base + 64, f"{config.FOUNDER_TITLE}, {config.APP_NAME}", "reg", 22, MUTED, "mm")

    c.text(left, H - 86, f"Certificate ID  {code}", "mono", 22, MUTED, "lm")
    c.text(left, H - 54, f"Verify at {config.PUBLIC_URL} (scan the QR code or enter the ID under Certificates)", "reg", 20, (148, 163, 184), "lm")

    # QR (bottom-left of the side panel)
    c.qr(f"{config.PUBLIC_URL}/?verify={code}", 56, H - 150, 116)
    c.text(196, H - 106, "Scan to verify", "med", 24, (255, 255, 255), "lm")
    c.text(196, H - 74, "this certificate online", "reg", 22, (148, 163, 184), "lm")
    return c


def certificate_png(att: dict[str, Any], holder: str, code: str) -> bytes:
    return _canvas(att, holder, code).png()


def certificate_pdf(att: dict[str, Any], holder: str, code: str) -> bytes:
    return _canvas(att, holder, code).pdf()


# ------------------------------------------------------------ signed IDs
_CODE_RE = re.compile(r"^DBC-(\d{5,})-([A-Z]{1,4})-(\d{3})-([0-9A-F]{6})$")


def _sig(attempt_id: int, subject_id: str, percent: float) -> str:
    msg = f"{attempt_id}:{subject_id}:{percent:.2f}".encode()
    return hmac.new(config.CERT_SECRET.encode(), msg, hashlib.sha256).hexdigest()[:6].upper()


def certificate_code(attempt_id: int, subject_id: str, percent: float) -> str:
    code = subjects.get(subject_id).code
    return f"DBC-{attempt_id:05d}-{code}-{int(round(percent)):03d}-{_sig(attempt_id, subject_id, percent)}"


@dataclass(frozen=True)
class Verified:
    holder: str
    subject: str
    percent: float
    grade: str
    correct: int
    total: int
    issued: str
    code: str


def verify_certificate(db, code: str) -> Optional[Verified]:
    """Return the certificate details if ``code`` is genuine (signed, passed and matches the stored attempt)."""
    m = _CODE_RE.match((code or "").strip().upper())
    if not m:
        return None
    attempt_id, mono, _pct, sig = int(m[1]), m[2], int(m[3]), m[4]
    att = db.get_attempt(attempt_id)
    if not att or att["mode"] != "exam" or not att["passed"]:
        return None
    sub = subjects.BY_ID.get(att["subject"])
    if sub is None or sub.code != mono:
        return None
    if not hmac.compare_digest(sig, _sig(attempt_id, att["subject"], att["percent"])):
        return None
    if int(round(att["percent"])) != _pct:
        return None
    return Verified(att["user_name"], sub.name, att["percent"], att["grade"], att["correct"], att["total"], _date(att["finished_at"]), m.group(0))
