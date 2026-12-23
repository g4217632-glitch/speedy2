import os
import sys
import math
import json
import time
import struct
import io
import random
from typing import Dict, List, Tuple, Optional, Any

import pygame

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

try:
    import levels as _base_levels
    BASE_SPEED = float(_base_levels.PLAYER_SPEED)
    BASE_ACCEL = float(_base_levels.PLAYER_ACCELERATION)
    BASE_JUMP = float(_base_levels.JUMP_FORCE)
    BASE_GRAVITY = float(_base_levels.GRAVITY)
except Exception:
    BASE_SPEED = 340.0
    BASE_ACCEL = 2200.0
    BASE_JUMP = 640.0
    BASE_GRAVITY = 1650.0


# ==============================================================================
# КОНСТАНТЫ И ПАЛИТРА
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_BLACK        = (0, 0, 0)
CLR_INK          = (12, 10, 16)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (246, 248, 252)

CLR_RED          = (236, 36, 52)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (108, 12, 24)
CLR_GOLD         = (255, 214, 58)
CLR_GOLD_HI      = (255, 248, 188)
CLR_GOLD_LO      = (180, 112, 22)
CLR_CYAN         = (72, 222, 248)
CLR_PINK         = (255, 68, 184)
CLR_PURPLE       = (176, 62, 252)
CLR_MATRIX       = (46, 224, 108)
CLR_MATRIX_HI    = (176, 255, 198)
CLR_SKY          = (132, 208, 250)

GLYPHS = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+<>?@")
DIGITS = list("0123456789")

SOUL_COLORS = [
    (66, 252, 255),
    (255, 160, 64),
    (52, 104, 255),
    (213, 53, 217),
    (46, 216, 72),
    (255, 238, 56),
]

SOUL_CHIME_FREQS = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]

HEAL_WORDS = ["достоинство", "честь", "решимость", "душа", "поддержка", "счастье"]


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНОВ (SPEEDY, НУАР, 6 ДУШ)
# ==============================================================================
def find_file(*candidates: str) -> Optional[str]:
    bases = [
        _THIS_DIR,
        _ROOT_DIR,
        os.path.abspath("."),
        os.path.join(_ROOT_DIR, "Assets"),
        os.path.join(_ROOT_DIR, "assets"),
        os.path.join(_ROOT_DIR, "Assets", "sounds"),
        os.path.join(_ROOT_DIR, "assets", "sounds"),
        os.path.join(_ROOT_DIR, "Assets", "pictures"),
        os.path.join(_THIS_DIR, "Assets"),
        os.path.join(_THIS_DIR, "sounds"),
    ]
    try:
        meipass = sys._MEIPASS  # type: ignore[attr-defined]
        bases.extend([
            meipass,
            os.path.join(meipass, "Assets"),
            os.path.join(meipass, "Assets", "sounds"),
            os.path.join(meipass, "story"),
        ])
    except AttributeError:
        pass

    for rel in candidates:
        if os.path.isabs(rel) and os.path.exists(rel):
            return rel
        for b in bases:
            p = os.path.join(b, rel)
            if os.path.exists(p):
                return p
    return None


def _get_save_file() -> str:
    if sys.platform == "win32":
        appdata = os.getenv("APPDATA")
        if appdata:
            return os.path.join(appdata, "Speedy2Journey", "speedy2_save.json")
    return os.path.join(os.path.expanduser("~"), ".speedy2_journey", "speedy2_save.json")


def _parse_characters_txt() -> List[Dict[str, str]]:
    path = find_file("characters.txt", os.path.join("Assets", "characters.txt"))
    if not path:
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return []

    chars: List[Dict[str, str]] = []
    for block in content.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        char = {"name": "", "desc": "", "sprite": "", "code": ""}
        for raw_line in block.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if low.startswith("name:"):
                char["name"] = line[5:].strip()
            elif low.startswith("desc:"):
                char["desc"] = line[5:].strip()
            elif low.startswith("code"):
                parts = line.split(":", 1)
                char["code"] = parts[1].strip() if len(parts) > 1 else "yes"
            elif "." in line and ":" not in line:
                char["sprite"] = line
        if char["name"]:
            chars.append(char)
    return chars


def _load_sprite(name: str, size: Tuple[int, int] = (38, 48)) -> Optional[pygame.Surface]:
    p = find_file(name, os.path.join("Assets", name))
    if not p:
        return None
    try:
        s = pygame.image.load(p)
        try:
            s = s.convert_alpha()
        except Exception:
            s = s.convert()
        return pygame.transform.scale(s, size)
    except Exception:
        return None


def _make_procedural_speedy(body_col: Tuple[int, int, int], size: Tuple[int, int] = (38, 48)) -> pygame.Surface:
    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_INK, (3, 2, 13, 20))
    pygame.draw.rect(small, body_col, (4, 3, 11, 18))
    hi = (min(255, body_col[0] + 65), min(255, body_col[1] + 65), min(255, body_col[2] + 65))
    pygame.draw.rect(small, hi, (4, 3, 11, 3))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_GOLD, (4, 14, 11, 2))
    return pygame.transform.scale(small, size)


def load_skins() -> Tuple[pygame.Surface, pygame.Surface, List[pygame.Surface]]:
    selected_idx = 0
    unlocked_codes: List[str] = []
    save_path = _get_save_file()

    if os.path.exists(save_path):
        try:
            with open(save_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            selected_idx = int(data.get("selected_character", 0))
            unlocked_codes = list(data.get("unlocked_codes", []))
        except Exception:
            pass

    all_parsed = _parse_characters_txt()
    if not all_parsed:
        all_parsed = [{"name": "Классик Speedy", "sprite": "personash.png", "code": ""}]

    code_chars = [c for c in all_parsed if c.get("code")]
    unlocked_chars = [c for c in all_parsed if not c.get("code")]
    unlocked_low = {x.lower() for x in unlocked_codes}
    for cc in code_chars:
        if cc["name"].lower() in unlocked_low:
            unlocked_chars.append(cc)
    if "spidey" in unlocked_low and not any(c["name"] == "Spidey" for c in unlocked_chars):
        unlocked_chars.append({"name": "Spidey", "sprite": "spidey.png", "code": ""})

    eq_name = "personash.png"
    if 0 <= selected_idx < len(unlocked_chars) and unlocked_chars[selected_idx].get("sprite"):
        eq_name = unlocked_chars[selected_idx]["sprite"]

    equipped = _load_sprite(eq_name) or _make_procedural_speedy(CLR_CYAN)

    noir = None
    for cand in ("nuarspeedy.png", "Nuarspeedy.png", "nuarspeedy.jpg", "noir.png"):
        noir = _load_sprite(cand)
        if noir is not None:
            break
    if noir is None:
        small = pygame.Surface((19, 24), pygame.SRCALPHA)
        pygame.draw.rect(small, CLR_WHITE, (2, 1, 15, 22))
        pygame.draw.rect(small, CLR_BLACK, (3, 2, 13, 20))
        pygame.draw.rect(small, (38, 38, 46), (4, 3, 11, 4))
        pygame.draw.rect(small, CLR_WHITE, (6, 7, 3, 2))
        pygame.draw.rect(small, CLR_WHITE, (11, 7, 3, 2))
        pygame.draw.rect(small, (180, 184, 196), (4, 14, 11, 2))
        noir = pygame.transform.scale(small, (38, 48))

    others: List[pygame.Surface] = []
    used = {os.path.basename(eq_name).lower(), "nuarspeedy.png"}
    for ch in all_parsed:
        sn = ch.get("sprite", "").strip()
        if not sn:
            continue
        low = os.path.basename(sn).lower()
        if "nuarspeedy" in low or low in used:
            continue
        s = _load_sprite(sn)
        if s is not None:
            others.append(s)
            used.add(low)
        if len(others) >= 6:
            break

    if len(others) < 6:
        for extra in ("personash.png", "spidey.png"):
            if extra.lower() in used:
                continue
            s = _load_sprite(extra)
            if s is not None:
                others.append(s)
                used.add(extra.lower())
            if len(others) >= 6:
                break

    ic = 0
    while len(others) < 6:
        others.append(_make_procedural_speedy(SOUL_COLORS[ic % 6]))
        ic += 1

    return equipped, noir, others[:6]


def load_space_bg() -> pygame.Surface:
    p = find_file("bg1.png", "bg1.jpg", "bg.png", "bg.jpg")
    if p:
        try:
            return pygame.transform.scale(pygame.image.load(p).convert(), (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    for y in range(0, INTERNAL_HEIGHT, 8):
        k = y / INTERNAL_HEIGHT
        pygame.draw.rect(surf, (int(10 + 18 * k), int(10 + 14 * k), int(24 + 42 * k)), (0, y, INTERNAL_WIDTH, 8))
    rng = random.Random(42)
    for _ in range(120):
        sx = rng.randint(0, INTERNAL_WIDTH // 4 - 1) * 4
        sy = rng.randint(0, INTERNAL_HEIGHT // 4 - 1) * 4
        pygame.draw.rect(surf, (235, 242, 255), (sx, sy, 3, 3))
    return surf


# ==============================================================================
# ШРИФТЫ И UI
# ==============================================================================
_FONT_CACHE: Dict[Tuple[int, bool, bool], pygame.font.Font] = {}


def load_font(size: int, bold: bool = False, mono: bool = False) -> pygame.font.Font:
    key = (size, bold, mono)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    p = find_file("pixel_font.ttf", "font.ttf", os.path.join("Assets", "pixel_font.ttf"))
    if p:
        try:
            f = pygame.font.Font(p, size)
            _FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    names = ("Consolas", "DejaVu Sans Mono", "Courier New") if mono else ("Segoe UI", "Verdana", "DejaVu Sans", "Arial")
    for n in names:
        try:
            f = pygame.font.SysFont(n, size, bold=bold)
            if f:
                _FONT_CACHE[key] = f
                return f
        except Exception:
            pass
    f = pygame.font.SysFont("Arial", size, bold=bold)
    _FONT_CACHE[key] = f
    return f


def draw_text(surface: pygame.Surface, font: pygame.font.Font, text: str,
              color: Tuple[int, int, int], center: Tuple[int, int] = None,
              pos: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_BLACK,
              shadow_off: int = 2):
    txt_s = font.render(text, True, color)
    rect = txt_s.get_rect()
    if center is not None:
        rect.center = center
    elif pos is not None:
        rect.topleft = pos
    if shadow_col:
        shd_s = font.render(text, True, shadow_col)
        surface.blit(shd_s, (rect.x + shadow_off, rect.y + shadow_off))
    surface.blit(txt_s, rect)


def draw_pixel_box(surface: pygame.Surface, rect: pygame.Rect,
                   bg: Tuple[int, int, int], outline: Tuple[int, int, int] = CLR_INK,
                   bevel_hi: Tuple[int, int, int] = CLR_WHITE,
                   bevel_lo: Tuple[int, int, int] = CLR_RED_DARK, px: int = 3):
    r = pygame.Rect(rect)
    shd = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
    shd.fill((0, 0, 0, 140))
    surface.blit(shd, (r.x + px * 2, r.y + px * 2))
    pygame.draw.rect(surface, outline, (r.x + px, r.y, r.w - px * 2, r.h))
    pygame.draw.rect(surface, outline, (r.x, r.y + px, r.w, r.h - px * 2))
    inner = pygame.Rect(r.x + px, r.y + px, r.w - px * 2, r.h - px * 2)
    pygame.draw.rect(surface, bg, inner)
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, inner.w - px, px))
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, px, inner.h - px))
    pygame.draw.rect(surface, bevel_lo, (inner.x + px, inner.bottom - px, inner.w - px, px))
    pygame.draw.rect(surface, bevel_lo, (inner.right - px, inner.y + px, px, inner.h - px))


# ==============================================================================
# АУДИО (ГРОМКИЙ ДЕМОНИЧЕСКИЙ СМЕХ, КРИК, УДАР, АККОРДЫ ДУШ, МУЗЫКА)
# ==============================================================================
class StoryAudio:
    def __init__(self):
        self.enabled = True
        self.sfx: Dict[str, pygame.mixer.Sound] = {}
        self.music_playing = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._build_sfx()
        except Exception:
            self.enabled = False

    def _make_wav(self, f0: float, f1: float, dur: float, vol: float = 0.24,
                  square: bool = True, noise: bool = False) -> bytes:
        rate = 22050
        n = max(1, int(rate * dur))
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        phase = 0.0
        rng = random.Random(1818)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.35
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.70 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.30
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _make_chord_wav(self, freqs: List[float], dur: float = 0.42, vol: float = 0.20, square: bool = True) -> bytes:
        rate = 22050
        n = max(1, int(rate * dur))
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        for i in range(n):
            t = i / n
            env = min(1.0, t * 22.0) * ((1.0 - t) ** 1.35)
            s = i / rate
            if square:
                w = sum(1.0 if math.sin(2.0 * math.pi * f * s) >= 0 else -1.0 for f in freqs) / max(1, len(freqs))
            else:
                w = sum(math.sin(2.0 * math.pi * f * s) for f in freqs) / max(1, len(freqs))
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _make_loud_laugh(self) -> bytes:
        rate = 22050
        dur = 1.35
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        rng = random.Random(6660)
        bursts = 7
        bn = max(1, n // bursts)
        p1, p2 = 0.0, 0.0
        for i in range(n):
            bi = i // bn
            lt = (i % bn) / bn
            f1 = 185.0 - bi * 10.0 - lt * 40.0
            f2 = f1 * 1.48 + math.sin(i * 0.05) * 18.0
            p1 += 2.0 * math.pi * max(55.0, f1) / rate
            p2 += 2.0 * math.pi * max(80.0, f2) / rate
            sq = (1.0 if math.sin(p1) >= 0 else -1.0) * 0.55 + (1.0 if math.sin(p2) >= 0 else -1.0) * 0.45
            raw = (sq + rng.uniform(-0.35, 0.35)) * 1.9
            clipped = max(-0.96, min(0.96, raw))
            env = math.sin(lt * math.pi) ** 0.5
            val = int(max(-32767, min(32767, 0.46 * env * clipped * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _make_scream(self) -> bytes:
        rate = 22050
        dur = 1.6
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        rng = random.Random(9991)
        phase = 0.0
        for i in range(n):
            t = i / n
            freq = 640.0 - 440.0 * (t ** 0.8) + math.sin(i * 0.04) * 55.0
            phase += 2.0 * math.pi * max(60.0, freq) / rate
            raw = ((1.0 if math.sin(phase) >= 0 else -1.0) * 0.6 + rng.uniform(-0.5, 0.5)) * 2.2
            clipped = max(-0.96, min(0.96, raw))
            env = min(1.0, t * 18.0) * ((1.0 - t) ** 0.8)
            val = int(max(-32767, min(32767, 0.44 * env * clipped * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["dash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 220, 0.12, 0.20, True)))
        self.sfx["tackle"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 48, 0.45, 0.34, False, noise=True)))
        self.sfx["transform"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 740, 1.1, 0.30, True, noise=True)))
        self.sfx["loud_laugh"] = pygame.mixer.Sound(io.BytesIO(self._make_loud_laugh()))
        self.sfx["scream"] = pygame.mixer.Sound(io.BytesIO(self._make_scream()))
        self.sfx["atk_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(460, 110, 0.22, 0.30, True, noise=True)))
        self.sfx["heal"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 1080, 0.24, 0.22, False)))
        self.sfx["hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 70, 0.22, 0.28, True, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["punch"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(200, 32, 0.55, 0.38, False, noise=True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))
        for idx, fq in enumerate(SOUL_CHIME_FREQS):
            self.sfx[f"soul_{idx}"] = pygame.mixer.Sound(
                io.BytesIO(self._make_chord_wav([fq, fq * 1.5], 0.38, 0.20, square=True))
            )

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def start_music(self):
        if not self.enabled or self.music_playing:
            return
        p = find_file(
            "sound18m.mp3", os.path.join("Assets", "sound18m.mp3"), os.path.join("Assets", "sounds", "sound18m.mp3"),
            "extremefight2.mp3", os.path.join("Assets", "extremefight2.mp3"),
            "extremefight.mp3", os.path.join("Assets", "extremefight.mp3"),
            "finale.mp3", os.path.join("Assets", "finale.mp3"),
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.84)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception:
                pass

    def fadeout_music(self, ms: int = 1600):
        if self.enabled:
            try:
                pygame.mixer.music.fadeout(ms)
            except Exception:
                pass
        self.music_playing = False

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.music_playing = False


# ==============================================================================
# ДЕТАЛИЗИРОВАННОЕ АНИМИРОВАННОЕ ЛИЦО БОССА В СТИЛЕ A-90 (ROOMS / DOORS)
# ==============================================================================
def _build_a90_frame(seed: int, mouth_open: float, angry: float, red_rage: float) -> pygame.Surface:
    w, h = 320, 340
    cx, cy = w // 2, h // 2 - 4
    rng = random.Random(seed)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    face_pts = []
    for i in range(44):
        a = (i / 44.0) * math.pi * 2.0
        rx = 114.0 - max(0.0, math.sin(a)) * 18.0 + rng.uniform(-3.0, 3.0)
        ry = 148.0 + rng.uniform(-3.5, 3.5)
        if 0.35 < math.sin(a) < 0.85:
            rx *= 0.84
        face_pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))

    aura_pts = [(cx + (px - cx) * 1.12, cy + (py - cy) * 1.10) for px, py in face_pts]
    pygame.draw.polygon(surf, (10, 8, 12, 240), aura_pts)
    pygame.draw.polygon(surf, (238, 236, 236), face_pts)

    shade_s = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(950):
        px = rng.randint(cx - 125, cx + 125)
        py = rng.randint(cy - 155, cy + 155)
        dx, dy = (px - cx) / 112.0, (py - cy) / 145.0
        d = dx * dx + dy * dy
        if d > 1.05:
            continue
        darkness = min(1.0, d * 0.92 + rng.uniform(-0.15, 0.25))
        if darkness > 0.35:
            val = max(0, int((1.0 - darkness) * 140))
            sz = rng.choice([2, 3, 4, 5])
            a = rng.randint(90, 215)
            pygame.draw.rect(shade_s, (val, val, val, a), (px, py, sz, sz))
    surf.blit(shade_s, (0, 0))

    pygame.draw.polygon(surf, (18, 16, 20), face_pts, 8)

    for fy in range(-96, -54, 9):
        pts = [(cx - 56 + i * 14, cy + fy + int(math.sin(i * 0.8) * (4 + angry * 4)) + rng.randint(-2, 2)) for i in range(9)]
        pygame.draw.lines(surf, (28, 26, 30), False, pts, 3)

    for side in (-1, 1):
        for k in range(7):
            sx = cx + side * (56 + k * 7)
            sy = cy + 6 + k * 5
            pygame.draw.line(surf, (32, 30, 34), (sx, sy), (sx + side * 12, sy + 28), 2)

    pygame.draw.line(surf, (20, 18, 22), (cx - 10, cy - 36), (cx - 16, cy + 18), 4)
    pygame.draw.line(surf, (20, 18, 22), (cx + 10, cy - 36), (cx + 16, cy + 18), 4)
    pygame.draw.line(surf, CLR_WHITE, (cx, cy - 30), (cx, cy + 12), 4)
    pygame.draw.ellipse(surf, (6, 6, 8), (cx - 22, cy + 10, 16, 12))
    pygame.draw.ellipse(surf, (6, 6, 8), (cx + 6, cy + 10, 16, 12))

    ey = cy - 38
    for side in (-1, 1):
        ex = cx + side * 48
        for ring, col, rad_x, rad_y in (
            (0, (38, 34, 38, 210), 42, 32),
            (1, (14, 12, 16, 240), 34, 25),
            (2, (2, 2, 4, 255), 26, 20),
        ):
            es = pygame.Surface((rad_x * 2 + 6, rad_y * 2 + 6), pygame.SRCALPHA)
            pygame.draw.ellipse(es, col, (3, 3, rad_x * 2, rad_y * 2))
            surf.blit(es, (ex - rad_x - 3, ey - rad_y - 3))

        for m in range(4):
            off = m * 5
            pygame.draw.arc(surf, (18, 16, 20), (ex - 38, ey + 14 + off, 76, 16), 0.1, math.pi - 0.1, 2)

        pr = 5 if angry > 0.5 else 4
        p_col = (255, int(255 * (1.0 - red_rage)), int(255 * (1.0 - red_rage)))
        px = ex + rng.randint(-3, 3)
        py = ey + rng.randint(-2, 2)
        pygame.draw.circle(surf, (255, 255, 255, 95) if red_rage < 0.3 else (255, 30, 50, 140), (px, py), pr + 6)
        pygame.draw.circle(surf, p_col, (px, py), pr)

        by_in = ey - 16 + int(angry * 12)
        by_out = ey - 36 - int(angry * 6)
        pygame.draw.line(surf, (8, 6, 10), (ex - side * 34, by_in), (ex + side * 38, by_out), 10)
        pygame.draw.line(surf, (8, 6, 10), (ex - side * 30, by_in - 6), (ex + side * 34, by_out - 6), 4)

    my = cy + 56
    mw = int(124 + mouth_open * 30)
    mh = int(34 + mouth_open * 76)
    mr = pygame.Rect(cx - mw // 2, my - mh // 2, mw, mh)

    pygame.draw.rect(surf, (26, 24, 28), mr.inflate(18, 16), border_radius=18)
    pygame.draw.rect(surf, (4, 3, 6), mr, border_radius=14)

    tooth_n = 9
    tw = max(8, (mw - 12) // tooth_n)
    th_top = max(8, min(22, mh // 3))
    th_bot = max(7, min(19, mh // 3))
    for i in range(tooth_n):
        tx = mr.left + 6 + i * tw + rng.randint(-1, 1)
        shade = rng.randint(185, 245)
        tc = (shade, shade - int(red_rage * 45), shade - int(red_rage * 45))
        pygame.draw.rect(surf, tc, (tx + 1, mr.top + 3, tw - 3, th_top + rng.randint(-2, 4)))
        if mouth_open > 0.25:
            pygame.draw.rect(surf, tc, (tx + 1, mr.bottom - th_bot - 3, tw - 3, th_bot + rng.randint(-2, 3)))

    if mouth_open > 0.35:
        pygame.draw.ellipse(surf, (130 if red_rage > 0.3 else 22, 12, 20), (cx - mw // 3, my - mh // 6, (mw * 2) // 3, mh // 3))

    for _ in range(18):
        gy = rng.randint(cy - 140, cy + 140)
        gx = rng.randint(cx - 120, cx + 80)
        gw = rng.randint(18, 76)
        col = (255, 32, 48, 120) if (red_rage > 0.2 and rng.random() < 0.45) else (0, 0, 0, 145)
        gs = pygame.Surface((gw, rng.choice([2, 3, 5])), pygame.SRCALPHA)
        gs.fill(col)
        surf.blit(gs, (gx, gy))

    if red_rage > 0.2:
        tint = pygame.Surface((w, h), pygame.SRCALPHA)
        tint.fill((255, 20, 42, int(68 * red_rage)))
        surf.blit(tint, (0, 0), special_flags=pygame.BLEND_MULT)

    return surf


def build_a90_animation_set() -> Dict[str, List[pygame.Surface]]:
    return {
        "idle": [_build_a90_frame(100 + i, 0.20, 0.65, 0.05) for i in range(4)],
        "laugh": [_build_a90_frame(200 + i, 0.85 if i % 2 == 0 else 0.55, 0.90, 0.32) for i in range(4)],
        "attack": [_build_a90_frame(300 + i, 0.42 + (i % 2) * 0.25, 1.0, 0.50) for i in range(4)],
        "hurt": [_build_a90_frame(400 + i, 0.95, 1.0, 0.85) for i in range(4)],
        "scream": [_build_a90_frame(500 + i, 1.0, 1.0, 0.92) for i in range(4)],
    }


def _build_scribble_knot_small(seed: int = 7770) -> pygame.Surface:
    rng = random.Random(seed)
    sz = 92
    c = sz // 2
    surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
    for num_nodes, r_min, r_max, width in ((26, 20, 40, 3), (18, 8, 28, 3)):
        anchors = []
        a = rng.uniform(0, 6.28)
        for i in range(num_nodes):
            a += rng.uniform(1.2, 2.9)
            r = rng.uniform(r_min, r_max) if i % 2 == 0 else rng.uniform(3, 14)
            anchors.append((c + math.cos(a) * r, c + math.sin(a) * r))
        if len(anchors) >= 2:
            pygame.draw.lines(surf, CLR_WHITE, False, anchors, width + 2)
            pygame.draw.lines(surf, CLR_BLACK, False, anchors, width)
    return surf


def build_creepy_laugh_face() -> pygame.Surface:
    s = pygame.Surface((56, 56), pygame.SRCALPHA)
    pygame.draw.circle(s, CLR_BLACK, (28, 28), 26)
    pygame.draw.circle(s, CLR_WHITE, (28, 28), 22)
    pygame.draw.line(s, CLR_BLACK, (12, 16), (24, 24), 4)
    pygame.draw.line(s, CLR_BLACK, (44, 16), (32, 24), 4)
    pygame.draw.circle(s, CLR_RED, (19, 24), 3)
    pygame.draw.circle(s, CLR_RED, (37, 24), 3)
    pygame.draw.arc(s, CLR_BLACK, (10, 22, 36, 26), math.pi, 2 * math.pi, 5)
    for tx in range(16, 42, 6):
        pygame.draw.line(s, CLR_BLACK, (tx, 35), (tx, 43), 2)
    return s


# ==============================================================================
# СНАРЯДЫ, ХИЛ-СЛОВА ОТ ДУШ, НОТЫ И ЧАСТИЦЫ
# ==============================================================================
class Particle:
    def __init__(self, x: float, y: float, vx: float, vy: float, color: Tuple[int, int, int],
                 life: float, size: float = 5.0, gravity: float = 0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.life = life
        self.max_life = max(0.01, life)
        self.size = size
        self.gravity = gravity

    def update(self, dt: float) -> bool:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface):
        sz = max(2, int(self.size * (self.life / self.max_life)))
        pygame.draw.rect(surface, self.color, (int(self.x - sz // 2), int(self.y - sz // 2), sz, sz))


class SpriteShard:
    def __init__(self, img: pygame.Surface, x: float, y: float, vx: float, vy: float, rot_spd: float):
        self.img = img
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.angle = 0.0
        self.rot_spd = rot_spd
        self.gravity = 760.0

    def update(self, dt: float) -> bool:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.rot_spd * dt
        return self.y < INTERNAL_HEIGHT + 160

    def draw(self, surface: pygame.Surface):
        rot = pygame.transform.rotate(self.img, self.angle)
        surface.blit(rot, rot.get_rect(center=(int(self.x), int(self.y))))


def build_shatter_shards(sprite: pygame.Surface, cx: float, cy: float, scale: int = 2) -> List[SpriteShard]:
    big = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale))
    bw, bh = big.get_size()
    cols, rows = 6, 8
    cw, ch = max(2, bw // cols), max(2, bh // rows)
    shards: List[SpriteShard] = []
    sx, sy = cx - bw / 2.0, cy - bh / 2.0
    for r in range(rows):
        for c in range(cols):
            rx, ry = c * cw, r * ch
            rw, rh = min(cw, bw - rx), min(ch, bh - ry)
            if rw <= 0 or rh <= 0:
                continue
            sub = big.subsurface((rx, ry, rw, rh)).copy()
            px, py = sx + rx + rw / 2.0, sy + ry + rh / 2.0
            ang = math.atan2(py - cy, px - cx) + random.uniform(-0.5, 0.5)
            spd = random.uniform(140.0, 440.0)
            shards.append(SpriteShard(sub, px, py, math.cos(ang) * spd, math.sin(ang) * spd - random.uniform(60, 220), random.uniform(-420, 420)))
    return shards


class ChaosProjectile:
    """Снаряды финального боя: spike / symbol / note / digit / face / knot / shard."""
    def __init__(self, kind: str, x: float, y: float, vx: float, vy: float,
                 surf: Optional[pygame.Surface] = None, radius: int = 16):
        self.kind = kind
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.surf = surf
        self.radius = radius
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-220, 220) if kind in ("knot", "shard", "face") else 0.0
        self.alive = True

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        if not (-160 <= self.x <= INTERNAL_WIDTH + 160 and -160 <= self.y <= INTERNAL_HEIGHT + 160):
            self.alive = False

    def get_hitbox(self) -> pygame.Rect:
        if self.kind == "spike":
            return pygame.Rect(int(self.x - 12), int(self.y - 16), 24, 34)
        r = max(9, self.radius - 3)
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        if self.surf is not None:
            img = pygame.transform.rotate(self.surf, self.angle) if abs(self.spin) > 1.0 else self.surf
            surface.blit(img, img.get_rect(center=(ix, iy)))
        elif self.kind == "spike":
            # Шип стоит нормально вертикально основанием на полу (остриём вверх)
            base_y = iy + 18
            tip_y = iy - 22
            pts = [(ix - 16, base_y), (ix, tip_y), (ix + 16, base_y)]
            pygame.draw.polygon(surface, CLR_RED, pts)
            pygame.draw.polygon(surface, CLR_WHITE, pts, 2)
        else:
            sz = self.radius
            pts = [(ix, iy - sz), (ix + sz, iy), (ix, iy + sz), (ix - sz, iy)]
            pygame.draw.polygon(surface, CLR_WHITE, pts)
            pygame.draw.polygon(surface, CLR_RED, pts, 2)


class HealFlyingItem:
    """Слово или нотка, брошенные душой (другим Speedy) прямо в игрока для отхила."""
    def __init__(self, x: float, y: float, tx: float, ty: float, surf: pygame.Surface, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.tx = tx
        self.ty = ty
        self.surf = surf
        self.color = color
        self.speed = 380.0
        self.alive = True

    def update(self, dt: float) -> bool:
        dx, dy = self.tx - self.x, self.ty - self.y
        d = math.hypot(dx, dy)
        if d < 20.0:
            self.alive = False
            return True
        self.x += (dx / d) * self.speed * dt
        self.y += (dy / d) * self.speed * dt
        return False

    def draw(self, surface: pygame.Surface):
        surface.blit(self.surf, self.surf.get_rect(center=(int(self.x), int(self.y))))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 18-Й МИССИИ
# ==============================================================================
class Mission18Runner:
    MAX_ATTACKS = 18

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.player_sprite, self.noir_sprite, self.other_skins = load_skins()
        self.space_bg = load_space_bg()
        self.a90_frames = build_a90_animation_set()
        self.knot_surf = _build_scribble_knot_small()
        self.laugh_face_surf = build_creepy_laugh_face()

        self.font_mega = load_font(62, bold=True, mono=False)
        self.font_huge = load_font(44, bold=True, mono=True)
        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)
        self.font_mono = load_font(22, bold=True, mono=True)

        self.sym_surfs = {g: self.font_mono.render(g, True, CLR_MATRIX_HI) for g in GLYPHS}
        self.dig_surfs = {d: self.font_mono.render(d, True, CLR_GOLD_HI) for d in DIGITS}
        self.note_surfs = [
            load_font(28, bold=True).render("♪", True, c) for c in (CLR_PINK, CLR_CYAN, CLR_WHITE)
        ]
        self.word_surfs = [
            self.font_sub.render(w, True, SOUL_COLORS[i]) for i, w in enumerate(HEAL_WORDS)
        ]

        # Фазы:
        # FLAT_CHASE -> NOIR_TRANSFORM -> BOSS_LAUGH_1 -> BOSS_FIGHT
        # -> HEAL_WORDS -> HEAL_NOTES -> BOSS_LAUGH_2
        # -> BOSS_DEATH -> NOIR_PUNCH_OUT -> DIMENSIONS_FLIGHT -> THE_END
        # + DEATH_ANIM
        self.phase = "FLAT_CHASE"
        self.floor_y = 560
        self.scene_t = 0.0

        self.chase_t = 0.0
        self.chase_scroll = 0.0
        self.chase_px = 180.0
        self.chase_noir_x = 980.0
        self.chase_spikes: List[ChaosProjectile] = []
        self.chase_spawn_cd = 0.7

        self.px = 180.0
        self.py = float(self.floor_y) - 48.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 38.0
        self.ph = 48.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.dash_cd = 0.0
        self.dash_dur = 0.0
        self.is_dashing = False
        self.dash_trails: List[Dict[str, Any]] = []

        self.hp = 3
        self.max_hp = 3
        self.invuln_t = 0.0

        self.phase_t = 0.0
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 228.0
        self.boss_state = "idle"
        self.boss_hurt_t = 0.0
        self.boss_scale = 1.0
        self.attacks_done = 0
        self.attack_timer = 0.0
        self.attack_sub_cd = 0.0
        self.did_laugh_2 = False
        self.did_heal_1 = False
        self.did_heal_2 = False
        self.projectiles: List[ChaosProjectile] = []

        self.atk_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 96, 440, 192, 50)
        self.atk_btn_alpha = 0.0
        self.atk_btn_visible = False
        self.atk_btn_cd = 2.6

        # Сцены лечения душами в стиле Undertale (отдельный чёрный экран)
        self.saved_px = 0.0
        self.saved_py = 0.0
        self.soul_scene_stage = "fade_in"  # fade_in -> spawn -> throw -> fade_out
        self.soul_scene_t = 0.0
        self.souls_visible = 0
        self.soul_spawn_cd = 0.0
        self.soul_pop_times: List[float] = [-1.0] * 6
        self.soul_fade = 0.0
        self.soul_orbit_ang = -math.pi * 0.5
        self.heal_round = 0
        self.heal_items: List[HealFlyingItem] = []
        self.heal_spawn_t = 0.0

        self.noir_out_x = INTERNAL_WIDTH / 2.0 - 19.0
        self.noir_out_y = 250.0
        self.noir_out_vx = 0.0
        self.noir_out_vy = 0.0
        self.punch_stage = "drop"
        self.punch_t = 0.0
        self.speedy_knock_vx = 0.0
        self.speedy_knock_vy = 0.0

        self.dim_idx = 0
        self.dim_t = 0.0
        self.dim_speed = 1100.0
        self.dim_list = ["royal", "love", "disco", "hell", "labyrinth", "matrix", "space"]
        self.flight_rot = 0.0

        self.end_t = 0.0
        self.end_stage = "the_end"

        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.white_flash = 0.0

    def _trigger_shake(self, dur: float, intensity: float):
        self.shake_timer = max(self.shake_timer, dur)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _get_logical_mouse_pos(self) -> Tuple[int, int]:
        mx, my = pygame.mouse.get_pos()
        win_w, win_h = self.screen.get_size()
        if win_w <= 0 or win_h <= 0:
            return (0, 0)
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
        if scale <= 0:
            return (0, 0)
        ox = (win_w - int(INTERNAL_WIDTH * scale)) // 2
        oy = (win_h - int(INTERNAL_HEIGHT * scale)) // 2
        return (
            max(0, min(INTERNAL_WIDTH - 1, int((mx - ox) / scale))),
            max(0, min(INTERNAL_HEIGHT - 1, int((my - oy) / scale))),
        )

    def _start_transform(self):
        self.phase = "NOIR_TRANSFORM"
        self.phase_t = 0.0
        self.chase_spikes.clear()
        self.white_flash = 230.0
        self.audio.play("tackle")
        self.audio.play("transform")
        self._trigger_shake(0.95, 14.0)

    def _start_boss_laugh_1(self):
        self.phase = "BOSS_LAUGH_1"
        self.phase_t = 0.0
        self.boss_state = "laugh"
        self.floor_y = 590
        self.px = INTERNAL_WIDTH / 2.0 - 19.0
        self.py = float(self.floor_y) - self.ph
        self.hp = self.max_hp
        self.invuln_t = 0.0
        self.attacks_done = 0
        self.did_laugh_2 = False
        self.did_heal_1 = False
        self.did_heal_2 = False
        self.audio.start_music()
        self.audio.play("loud_laugh")
        self._trigger_shake(1.25, 15.0)

    def _start_boss_fight(self):
        self.phase = "BOSS_FIGHT"
        self.boss_state = "attack"
        self.attack_timer = 0.0
        self.attack_sub_cd = 0.15
        self.atk_btn_visible = False
        self.atk_btn_cd = 2.4

    def _start_boss_laugh_2(self):
        self.did_laugh_2 = True
        self.phase = "BOSS_LAUGH_2"
        self.phase_t = 0.0
        self.boss_state = "laugh"
        self.projectiles.clear()
        self.audio.play("loud_laugh")
        self._trigger_shake(1.15, 14.0)

    def _enter_soul_scene(self, phase_name: str):
        self.phase = phase_name
        self.phase_t = 0.0
        self.saved_px = self.px
        self.saved_py = self.py
        self.pvx = 0.0
        self.pvy = 0.0
        self.is_dashing = False
        self.dash_trails.clear()
        self.projectiles.clear()
        self.particles.clear()
        self.heal_items.clear()
        self.atk_btn_visible = False
        self.boss_state = "idle"

        self.soul_scene_stage = "fade_in"
        self.soul_scene_t = 0.0
        self.souls_visible = 0
        self.soul_spawn_cd = 0.22
        self.soul_pop_times = [-1.0] * 6
        self.soul_fade = 0.0
        self.soul_orbit_ang = -math.pi * 0.5
        self.heal_round = 0
        self.heal_spawn_t = 0.25

    def _start_heal_words(self):
        self.did_heal_1 = True
        self._enter_soul_scene("HEAL_WORDS")

    def _start_heal_notes(self):
        self.did_heal_2 = True
        self._enter_soul_scene("HEAL_NOTES")

    def _start_boss_death(self):
        self.phase = "BOSS_DEATH"
        self.phase_t = 0.0
        self.boss_state = "scream"
        self.projectiles.clear()
        self.atk_btn_visible = False
        self.audio.fadeout_music(1500)
        self.audio.play("scream")
        self._trigger_shake(2.4, 16.0)

    def _start_noir_punch_out(self):
        self.phase = "NOIR_PUNCH_OUT"
        self.punch_stage = "drop"
        self.punch_t = 0.0
        self.noir_out_x = INTERNAL_WIDTH / 2.0 - 19.0
        self.noir_out_y = 210.0
        self.noir_out_vx = 0.0
        self.noir_out_vy = -120.0
        self.px = 260.0
        self.py = float(self.floor_y) - self.ph
        self.facing_right = True

    def _start_dimensions_flight(self):
        self.phase = "DIMENSIONS_FLIGHT"
        self.dim_idx = 0
        self.dim_t = 0.0
        self.dim_speed = 1150.0
        self.flight_rot = 0.0
        self.particles.clear()

    def _start_the_end(self):
        self.phase = "THE_END"
        self.end_t = 0.0
        self.end_stage = "the_end"

    def _trigger_attack_button(self):
        if not self.atk_btn_visible or self.phase != "BOSS_FIGHT":
            return
        self.atk_btn_visible = False
        self.atk_btn_alpha = 0.0
        self.atk_btn_cd = random.uniform(3.2, 4.8)
        self.boss_hurt_t = 0.35
        self.boss_state = "hurt"
        self.attacks_done += 1
        self.audio.play("atk_hit")
        self.white_flash = 160.0
        self._trigger_shake(0.28, 12.0)
        for _ in range(28):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 380)
            self.particles.append(Particle(
                self.boss_x, self.boss_y, math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_WHITE, CLR_RED, CLR_GOLD]), 0.50, 7.0
            ))
        self._check_boss_milestones()

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self.projectiles.clear()
        self._trigger_shake(0.28, 10.0)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    is_fs = bool(self.screen.get_flags() & pygame.FULLSCREEN)
                    if is_fs:
                        self.screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)
                    else:
                        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    return
                if self.phase == "BOSS_FIGHT":
                    if event.key in (pygame.K_q, pygame.K_LSHIFT, pygame.K_RSHIFT):
                        self._try_dash()
                    elif event.key in (pygame.K_f, pygame.K_RETURN) and self.atk_btn_visible:
                        self._trigger_attack_button()
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_boss_laugh_1()
                elif self.phase == "THE_END" and self.end_stage == "speedy3" and self.end_t > 2.2:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.completed = True
                        self.running = False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase == "BOSS_FIGHT" and self.atk_btn_visible:
                    if self.atk_btn_rect.collidepoint(mpos):
                        self._trigger_attack_button()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_boss_laugh_1()
                elif self.phase == "THE_END" and self.end_stage == "speedy3" and self.end_t > 2.2:
                    self.completed = True
                    self.running = False

    def _try_dash(self):
        if self.is_dashing or self.dash_cd > 0.0:
            return
        self.is_dashing = True
        self.dash_dur = 0.14
        self.dash_cd = 0.85
        self.pvx = 760.0 if self.facing_right else -760.0
        self.pvy = 0.0
        self.audio.play("dash")
        for i in range(4):
            self.dash_trails.append({
                "x": self.px + self.pw / 2.0 + ((-12 if self.facing_right else 12) * (i + 1)),
                "y": self.py + self.ph / 2.0,
                "life": 0.22,
                "max_life": 0.22,
            })

    def update(self, dt: float):
        self.scene_t += dt
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0
        if self.white_flash > 0.0:
            self.white_flash = max(0.0, self.white_flash - 420.0 * dt)

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase == "FLAT_CHASE":
            self._update_flat_chase(dt)
        elif self.phase == "NOIR_TRANSFORM":
            self.phase_t += dt
            self.boss_scale = min(1.0, self.phase_t / 1.4)
            if self.phase_t >= 1.85:
                self._start_boss_laugh_1()
        elif self.phase == "BOSS_LAUGH_1":
            self.phase_t += dt
            if self.phase_t >= 1.4:
                self._start_boss_fight()
        elif self.phase == "BOSS_LAUGH_2":
            self.phase_t += dt
            if self.phase_t >= 1.35:
                self.phase = "BOSS_FIGHT"
                self.boss_state = "attack"
                self.attack_timer = 0.0
        elif self.phase == "BOSS_FIGHT":
            self._update_boss_fight(dt)
        elif self.phase == "HEAL_WORDS":
            self._update_heal_scene(dt, mode="words")
        elif self.phase == "HEAL_NOTES":
            self._update_heal_scene(dt, mode="notes")
        elif self.phase == "BOSS_DEATH":
            self._update_boss_death(dt)
        elif self.phase == "NOIR_PUNCH_OUT":
            self._update_noir_punch_out(dt)
        elif self.phase == "DIMENSIONS_FLIGHT":
            self._update_dimensions_flight(dt)
        elif self.phase == "THE_END":
            self._update_the_end(dt)
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _move_player(self, dt: float, allow_left_right: bool = True):
        if self.invuln_t > 0:
            self.invuln_t = max(0.0, self.invuln_t - dt)
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
        if self.is_dashing:
            self.dash_dur -= dt
            if self.dash_dur <= 0:
                self.is_dashing = False
        self.dash_trails = [t for t in self.dash_trails if self._tick_trail(t, dt)]

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if allow_left_right:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                move_axis -= 1.0
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        if not self.is_dashing:
            target_vx = move_axis * 460.0
            rate = BASE_ACCEL * 1.2 if move_axis != 0 else BASE_ACCEL * 1.6
            if move_axis != 0:
                self.facing_right = move_axis > 0
            if self.pvx < target_vx:
                self.pvx = min(target_vx, self.pvx + rate * dt)
            elif self.pvx > target_vx:
                self.pvx = max(target_vx, self.pvx - rate * dt)

        if self.on_ground:
            self.coyote = 0.13
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if jump_held:
            self.jump_buf = 0.13
        else:
            self.jump_buf = max(0.0, self.jump_buf - dt)

        if self.jump_buf > 0.0 and self.coyote > 0.0 and not self.is_dashing:
            self.pvy = -670.0
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        if not self.is_dashing:
            self.pvy += BASE_GRAVITY * dt
        else:
            self.pvy = 0.0

        if allow_left_right:
            self.px = max(24.0, min(INTERNAL_WIDTH - self.pw - 24.0, self.px + self.pvx * dt))
        self.py += self.pvy * dt
        if self.py + self.ph >= self.floor_y:
            was_air = not self.on_ground
            self.py = float(self.floor_y) - self.ph
            self.pvy = 0.0
            self.on_ground = True
            if was_air:
                self.audio.play("land")

    def _tick_trail(self, t: Dict[str, Any], dt: float) -> bool:
        t["life"] -= dt
        return t["life"] > 0

    def _update_flat_chase(self, dt: float):
        self.chase_t += dt
        accel_mul = 1.0 + self.chase_t * 0.20
        self.chase_scroll += 520.0 * accel_mul * dt
        self._move_player(dt, allow_left_right=False)

        self.chase_px += (68.0 + self.chase_t * 11.0) * dt
        self.px = self.chase_px

        if random.random() < 0.45:
            self.particles.append(Particle(
                self.px, self.py + random.uniform(6, 42),
                -random.uniform(180, 340), random.uniform(-25, 25),
                random.choice([CLR_GOLD, CLR_CYAN, CLR_WHITE]), 0.26, 4.0
            ))

        self.chase_spawn_cd -= dt
        if self.chase_spawn_cd <= 0.0 and (self.chase_noir_x - self.chase_px) > 190.0:
            self.chase_spikes.append(ChaosProjectile("spike", self.chase_noir_x - 10.0, float(self.floor_y) - 18.0, -560.0 - self.chase_t * 22.0, 0.0, radius=16))
            self.chase_spawn_cd = max(0.75, 1.25 - self.chase_t * 0.04)

        p_hit = pygame.Rect(int(self.px + 6), int(self.py + 6), int(self.pw - 12), int(self.ph - 8))
        kept = []
        for sp in self.chase_spikes:
            sp.update(dt)
            if not sp.alive:
                continue
            if self.invuln_t <= 0 and p_hit.colliderect(sp.get_hitbox()):
                self.invuln_t = 0.65
                self.chase_px = max(140.0, self.chase_px - 65.0)
                self.audio.play("hit")
                self._trigger_shake(0.18, 7.0)
                continue
            kept.append(sp)
        self.chase_spikes = kept

        if self.chase_px + 34.0 >= self.chase_noir_x:
            self._start_transform()

    def _spawn_boss_attack_wave(self):
        pcx, pcy = self.px + self.pw / 2.0, self.py + self.ph / 2.0

        if self.attacks_done == 0:
            for _ in range(3):
                sx = random.choice([20.0, INTERNAL_WIDTH - 20.0])
                vx = 470.0 if sx < 100 else -470.0
                self.projectiles.append(ChaosProjectile("spike", sx, float(self.floor_y) - 18.0, vx, 0.0, radius=15))
            for _ in range(4):
                ox = self.boss_x + random.uniform(-120, 120)
                oy = self.boss_y + random.uniform(20, 90)
                ang = math.atan2(pcy - oy, pcx - ox) + random.uniform(-0.25, 0.25)
                surf = self.sym_surfs[random.choice(GLYPHS)]
                self.projectiles.append(ChaosProjectile("symbol", ox, oy, math.cos(ang) * 430.0, math.sin(ang) * 430.0, surf=surf, radius=14))
            for _ in range(3):
                ox = self.boss_x + random.uniform(-140, 140)
                oy = self.boss_y + random.uniform(0, 80)
                ang = math.atan2(pcy - oy, pcx - ox) + random.uniform(-0.3, 0.3)
                surf = random.choice(self.note_surfs)
                self.projectiles.append(ChaosProjectile("note", ox, oy, math.cos(ang) * 400.0, math.sin(ang) * 400.0, surf=surf, radius=14))
        else:
            side = random.choice([-1, 1])
            kind = random.choice(["digit", "face", "knot", "symbol", "note", "spike", "shard"])
            if kind == "spike":
                sx = 10.0 if side > 0 else INTERNAL_WIDTH - 10.0
                self.projectiles.append(ChaosProjectile("spike", sx, float(self.floor_y) - 18.0, side * 530.0, 0.0, radius=15))
            elif kind == "digit":
                for _ in range(2):
                    sx = 10.0 if side > 0 else INTERNAL_WIDTH - 10.0
                    sy = random.uniform(320.0, float(self.floor_y) - 35.0)
                    surf = self.dig_surfs[random.choice(DIGITS)]
                    self.projectiles.append(ChaosProjectile("digit", sx, sy, side * random.uniform(430, 560), random.uniform(-40, 40), surf=surf, radius=14))
            elif kind == "face":
                sx = 10.0 if side > 0 else INTERNAL_WIDTH - 10.0
                sy = random.uniform(380.0, float(self.floor_y) - 44.0)
                self.projectiles.append(ChaosProjectile("face", sx, sy, side * random.uniform(380, 480), random.uniform(-50, 50), surf=self.laugh_face_surf, radius=24))
            elif kind == "knot":
                sx = 10.0 if side > 0 else INTERNAL_WIDTH - 10.0
                sy = max(260.0, min(float(self.floor_y) - 48.0, pcy + random.uniform(-60, 40)))
                self.projectiles.append(ChaosProjectile("knot", sx, sy, side * 390.0, random.uniform(-25, 25), surf=self.knot_surf, radius=30))
            elif kind == "symbol":
                ox = self.boss_x + random.uniform(-110, 110)
                oy = self.boss_y + 40.0
                ang = math.atan2(pcy - oy, pcx - ox)
                self.projectiles.append(ChaosProjectile("symbol", ox, oy, math.cos(ang) * 470.0, math.sin(ang) * 470.0, surf=self.sym_surfs[random.choice(GLYPHS)], radius=14))
            elif kind == "note":
                sx = 10.0 if side > 0 else INTERNAL_WIDTH - 10.0
                sy = random.uniform(300.0, float(self.floor_y) - 30.0)
                self.projectiles.append(ChaosProjectile("note", sx, sy, side * 460.0, random.uniform(-60, 60), surf=random.choice(self.note_surfs), radius=14))
            else:
                sx = random.uniform(100, INTERNAL_WIDTH - 100)
                self.projectiles.append(ChaosProjectile("shard", sx, -20.0, random.uniform(-80, 80), 470.0, radius=14))

    def _check_boss_milestones(self):
        if self.attacks_done >= self.MAX_ATTACKS:
            self._start_boss_death()
            return
        if self.attacks_done >= 1 and not self.did_laugh_2:
            self._start_boss_laugh_2()
        elif self.attacks_done >= 6 and not self.did_heal_1:
            self._start_heal_words()
        elif self.attacks_done >= 12 and not self.did_heal_2:
            self._start_heal_notes()

    def _update_boss_fight(self, dt: float):
        self._move_player(dt, allow_left_right=True)
        if self.boss_hurt_t > 0:
            self.boss_hurt_t = max(0.0, self.boss_hurt_t - dt)
            if self.boss_hurt_t <= 0:
                self.boss_state = "attack"

        if self.atk_btn_visible:
            self.atk_btn_alpha = min(210.0, self.atk_btn_alpha + 260.0 * dt)
        else:
            self.atk_btn_cd -= dt
            if self.atk_btn_cd <= 0 and self.attacks_done >= 2:
                self.atk_btn_visible = True
                self.atk_btn_alpha = 0.0
                self.atk_btn_rect.centerx = random.randint(240, INTERNAL_WIDTH - 240)
                self.atk_btn_rect.centery = random.randint(390, 460)

        self.attack_timer += dt
        self.attack_sub_cd -= dt
        if self.attack_sub_cd <= 0:
            self._spawn_boss_attack_wave()
            self.attack_sub_cd = 0.56 if self.attacks_done == 0 else max(0.28, 0.44 - self.attacks_done * 0.008)

        if self.attack_timer >= 2.1:
            self.attack_timer = 0.0
            self.attacks_done += 1
            self._check_boss_milestones()
            if self.phase != "BOSS_FIGHT":
                return

        p_hit = pygame.Rect(int(self.px + 6), int(self.py + 6), int(self.pw - 12), int(self.ph - 8))
        kept = []
        for pr in self.projectiles:
            pr.update(dt)
            if not pr.alive:
                continue
            if self.invuln_t <= 0 and not self.is_dashing and p_hit.colliderect(pr.get_hitbox()):
                self.hp -= 1
                self.invuln_t = 0.90
                self.audio.play("hit")
                self._trigger_shake(0.24, 9.0)
                if self.hp <= 0:
                    self._trigger_death()
                    return
                continue
            kept.append(pr)
        self.projectiles = kept

    def _soul_pos(self, idx: int, cx: float, cy: float, radius: float = 220.0) -> Tuple[float, float]:
        a = self.soul_orbit_ang + idx * (2.0 * math.pi / 6.0)
        return (cx + math.cos(a) * radius, cy + math.sin(a) * radius * 0.88)

    def _update_heal_scene(self, dt: float, mode: str):
        """Отдельная чёрная сцена душ в стиле Undertale: fade_in -> spawn -> throw -> fade_out."""
        self.phase_t += dt
        self.soul_scene_t += dt
        cx, cy = INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0

        if self.soul_scene_stage == "fade_in":
            self.soul_fade = min(255.0, (self.soul_scene_t / 0.30) * 255.0)
            if self.soul_scene_t >= 0.34:
                self.soul_scene_stage = "spawn"
                self.soul_scene_t = 0.0
                self.soul_fade = 0.0
                self.soul_spawn_cd = 0.18

        elif self.soul_scene_stage == "spawn":
            self.soul_spawn_cd -= dt
            if self.souls_visible < 6 and self.soul_spawn_cd <= 0.0:
                idx = self.souls_visible
                self.soul_pop_times[idx] = self.phase_t
                self.audio.play(f"soul_{idx}")
                self.souls_visible += 1
                self.soul_spawn_cd = 0.26 if self.souls_visible < 6 else 0.42
            elif self.souls_visible >= 6 and self.soul_spawn_cd <= 0.0:
                self.soul_scene_stage = "throw"
                self.soul_scene_t = 0.0
                self.heal_spawn_t = 0.05

        elif self.soul_scene_stage == "throw":
            self.soul_orbit_ang += dt * 0.45
            self.heal_spawn_t -= dt

            if mode == "words":
                if self.heal_round < 18 and self.heal_spawn_t <= 0.0:
                    idx = self.heal_round % 6
                    sx, sy = self._soul_pos(idx, cx, cy, 220.0)
                    self.heal_items.append(HealFlyingItem(sx, sy, cx, cy, self.word_surfs[idx], SOUL_COLORS[idx]))
                    self.audio.play("heal")
                    self.heal_round += 1
                    self.heal_spawn_t = 0.22
                done_spawning = (self.heal_round >= 18)
            else:
                if self.soul_scene_t < 2.2 and self.heal_spawn_t <= 0.0:
                    idx = random.randrange(6)
                    sx, sy = self._soul_pos(idx, cx, cy, 220.0)
                    self.heal_items.append(HealFlyingItem(sx, sy, cx, cy, random.choice(self.note_surfs), SOUL_COLORS[idx]))
                    self.audio.play("heal")
                    self.heal_spawn_t = 0.16
                done_spawning = (self.soul_scene_t >= 2.2)

            kept = []
            for it in self.heal_items:
                if it.update(dt):
                    self.hp = min(self.max_hp, self.hp + 1)
                    for _ in range(5):
                        self.particles.append(Particle(
                            cx, cy, random.uniform(-90, 90), random.uniform(-90, 30), it.color, 0.35, 4.0
                        ))
                else:
                    kept.append(it)
            self.heal_items = kept

            if done_spawning and len(self.heal_items) == 0:
                self.hp = self.max_hp
                self.soul_scene_stage = "fade_out"
                self.soul_scene_t = 0.0

        elif self.soul_scene_stage == "fade_out":
            self.soul_fade = min(255.0, (self.soul_scene_t / 0.35) * 255.0)
            if self.soul_scene_t >= 0.40:
                self.px = self.saved_px
                self.py = self.saved_py
                self.white_flash = 200.0
                if mode == "words":
                    self.phase = "BOSS_LAUGH_2"
                    self.phase_t = 0.0
                    self.boss_state = "laugh"
                    self.audio.play("loud_laugh")
                    self._trigger_shake(1.1, 13.0)
                else:
                    self.phase = "BOSS_FIGHT"
                    self.boss_state = "attack"
                    self.attack_timer = 0.0

    def _update_boss_death(self, dt: float):
        self.phase_t += dt
        if random.random() < 0.7:
            self.particles.append(Particle(
                self.boss_x + random.uniform(-110, 110),
                self.boss_y + random.uniform(-130, 130),
                random.uniform(-220, 220), random.uniform(-240, 80),
                random.choice([CLR_WHITE, CLR_BLACK, CLR_RED]), 0.65, random.choice([4, 6, 8]), gravity=280.0
            ))
        if self.phase_t >= 2.4:
            self._start_noir_punch_out()

    def _update_noir_punch_out(self, dt: float):
        self.punch_t += dt
        if self.punch_stage == "drop":
            self.noir_out_vy += 960.0 * dt
            self.noir_out_y += self.noir_out_vy * dt
            if self.noir_out_y >= self.floor_y - 48:
                self.noir_out_y = float(self.floor_y - 48)
                self.punch_stage = "rush"
                self.punch_t = 0.0
                self.audio.play("land")
        elif self.punch_stage == "rush":
            dx = (self.px + 32.0) - self.noir_out_x
            self.noir_out_x += math.copysign(min(abs(dx), 680.0 * dt), dx)
            if abs(dx) < 12.0:
                self.punch_stage = "hit"
                self.punch_t = 0.0
                self.speedy_knock_vx = 1080.0
                self.speedy_knock_vy = -260.0
                self.white_flash = 255.0
                self.audio.play("punch")
                self._trigger_shake(0.45, 16.0)
                for _ in range(28):
                    ang = random.random() * math.pi * 2
                    spd = random.uniform(120, 420)
                    self.particles.append(Particle(
                        self.px + 20, self.py + 24, math.cos(ang) * spd, math.sin(ang) * spd,
                        random.choice([CLR_WHITE, CLR_RED, CLR_GOLD]), 0.50, 6.0
                    ))
        elif self.punch_stage == "hit":
            self.px += self.speedy_knock_vx * dt
            self.py += self.speedy_knock_vy * dt
            self.speedy_knock_vy += 680.0 * dt
            if self.punch_t >= 0.85:
                self.punch_stage = "flee"
                self.punch_t = 0.0
        elif self.punch_stage == "flee":
            self.noir_out_x -= 560.0 * dt
            if self.noir_out_x < -120.0:
                self._start_dimensions_flight()

    def _update_dimensions_flight(self, dt: float):
        self.dim_t += dt
        self.flight_rot += dt * (280.0 if self.dim_idx < 5 else max(60.0, 280.0 * (1.0 - self.dim_t * 0.45)))
        if self.dim_idx >= 5:
            self.dim_speed = max(140.0, self.dim_speed - 360.0 * dt)

        dur = 1.25 if self.dim_idx < len(self.dim_list) - 1 else 2.2
        if self.dim_t >= dur:
            self.dim_t = 0.0
            self.dim_idx += 1
            if self.dim_idx >= len(self.dim_list):
                self._start_the_end()

    def _update_the_end(self, dt: float):
        self.end_t += dt
        if self.end_stage == "the_end" and self.end_t >= 3.2:
            self.end_stage = "gap"
            self.end_t = 0.0
        elif self.end_stage == "gap" and self.end_t >= 0.9:
            self.end_stage = "speedy3"
            self.end_t = 0.0
        elif self.end_stage == "speedy3" and self.end_t >= 7.5:
            self.completed = True
            self.running = False

    def _update_death_anim(self, dt: float):
        self.death_timer += dt
        if not self.shattered and self.death_timer >= 1.0:
            self.shattered = True
            self.audio.play("shatter")
            self._trigger_shake(0.30, 11.0)
            self.death_shards = build_shatter_shards(self.player_sprite, INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0, scale=2)
            for _ in range(30):
                ang = random.random() * math.pi * 2
                spd = random.uniform(80.0, 320.0)
                self.particles.append(Particle(
                    INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                    math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                    random.choice([CLR_RED, CLR_WHITE, CLR_GOLD]), 0.65, 6.0, gravity=460.0
                ))
        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    def draw(self):
        self.canvas.fill(CLR_BLACK)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "FLAT_CHASE":
            self._draw_flat_chase(ox, oy)
        elif self.phase == "NOIR_TRANSFORM":
            self._draw_transform(ox, oy)
        elif self.phase in ("BOSS_LAUGH_1", "BOSS_LAUGH_2", "BOSS_FIGHT", "BOSS_DEATH"):
            self._draw_boss_fight(ox, oy)
        elif self.phase in ("HEAL_WORDS", "HEAL_NOTES"):
            self._draw_soul_heal_scene(ox, oy)
        elif self.phase == "NOIR_PUNCH_OUT":
            self._draw_noir_punch_out(ox, oy)
        elif self.phase == "DIMENSIONS_FLIGHT":
            self._draw_dimensions_flight(ox, oy)
        elif self.phase == "THE_END":
            self._draw_the_end()
        elif self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)

        if self.white_flash > 1.0:
            fl = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            fl.fill((255, 255, 255, int(self.white_flash)))
            self.canvas.blit(fl, (0, 0))

        win_w, win_h = self.screen.get_size()
        if win_w <= 0 or win_h <= 0:
            return
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
        sw, sh = max(1, int(INTERNAL_WIDTH * scale)), max(1, int(INTERNAL_HEIGHT * scale))
        dx, dy = (win_w - sw) // 2, (win_h - sh) // 2

        scaled = pygame.transform.scale(self.canvas, (sw, sh)) if (sw != INTERNAL_WIDTH or sh != INTERNAL_HEIGHT) else self.canvas
        if dx > 0 or dy > 0:
            self.screen.fill(CLR_BLACK)
        self.screen.blit(scaled, (dx, dy))
        pygame.display.flip()

    def _draw_flat_chase(self, ox: int, oy: int):
        for y in range(0, INTERNAL_HEIGHT, 16):
            k = y / INTERNAL_HEIGHT
            pygame.draw.rect(self.canvas, (int(18 + 30 * k), int(10 + 10 * k), int(22 + 12 * k)), (0, y, INTERNAL_WIDTH, 16))
        for i in range(14):
            lx = int((i * 180 - self.chase_scroll * 1.4) % (INTERNAL_WIDTH + 200)) - 100
            ly = 80 + (i * 41) % 440
            pygame.draw.rect(self.canvas, (255, 224, 150), (lx, ly, 86, 2))

        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT - self.floor_y + 20))
        pygame.draw.rect(self.canvas, CLR_GOLD, (0, self.floor_y + 2 + oy, INTERNAL_WIDTH, 6))
        off = int(self.chase_scroll) % 64
        for x in range(-64, INTERNAL_WIDTH + 64, 64):
            pygame.draw.line(self.canvas, (76, 54, 34), (x - off, self.floor_y + 10 + oy), (x - off, INTERNAL_HEIGHT), 2)

        for sp in self.chase_spikes:
            sp.draw(self.canvas)

        self.canvas.blit(self.noir_sprite, (int(self.chase_noir_x + ox), int(self.floor_y - 48 + oy)))

        if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

        for p in self.particles:
            p.draw(self.canvas)

    def _draw_transform(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        for _ in range(10):
            sy = random.randint(0, INTERNAL_HEIGHT - 8)
            sh = random.choice([3, 6, 12])
            pygame.draw.rect(self.canvas, (255, 255, 255) if random.random() < 0.4 else (62, 18, 24), (0, sy, INTERNAL_WIDTH, sh))

        frame = self.a90_frames["scream"][int(self.scene_t * 16) % 4]
        sc = max(0.2, self.boss_scale)
        drawn = pygame.transform.scale(frame, (int(frame.get_width() * sc), int(frame.get_height() * sc)))
        self.canvas.blit(drawn, drawn.get_rect(center=(int(self.boss_x + ox), int(self.boss_y + oy))))

    def _draw_omega_bg(self, ox: int, oy: int):
        self.canvas.fill((12, 8, 12))
        for k in range(6):
            sy = int((self.scene_t * (140 + k * 45) + k * 120) % INTERNAL_HEIGHT)
            s = pygame.Surface((INTERNAL_WIDTH, 18), pygame.SRCALPHA)
            s.fill((180, 20, 34, 34) if k % 2 == 0 else (255, 255, 255, 16))
            self.canvas.blit(s, (0, sy))
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        pygame.draw.rect(self.canvas, (150, 150, 164), (0, self.floor_y + 2 + oy, INTERNAL_WIDTH, 4))

    def _draw_boss_fight(self, ox: int, oy: int):
        self._draw_omega_bg(ox, oy)

        frames = self.a90_frames.get(self.boss_state, self.a90_frames["idle"])
        fps = 16.0 if self.boss_state in ("laugh", "scream", "hurt") else 9.0
        frame = frames[int(self.scene_t * fps) % len(frames)]
        jitter = 9.0 if self.boss_state in ("laugh", "scream") else (5.0 if self.boss_state == "hurt" else 2.5)
        bx = int(self.boss_x + ox + math.sin(self.scene_t * 48.0) * jitter)
        by = int(self.boss_y + oy + math.cos(self.scene_t * 43.0) * jitter)
        self.canvas.blit(frame, frame.get_rect(center=(bx, by)))

        for pr in self.projectiles:
            pr.draw(self.canvas)

        for t in self.dash_trails:
            a = int(185 * (t["life"] / t["max_life"]))
            ts = pygame.Surface((26, 34), pygame.SRCALPHA)
            ts.fill((*CLR_CYAN, a))
            self.canvas.blit(ts, (int(t["x"] - 13), int(t["y"] - 17)))

        if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        if self.atk_btn_visible and self.phase == "BOSS_FIGHT":
            btn_s = pygame.Surface((self.atk_btn_rect.w, self.atk_btn_rect.h), pygame.SRCALPHA)
            a = int(self.atk_btn_alpha * (0.72 + 0.28 * math.sin(self.scene_t * 9.0)))
            pygame.draw.rect(btn_s, (196, 126, 28, a), (0, 0, self.atk_btn_rect.w, self.atk_btn_rect.h))
            pygame.draw.rect(btn_s, (255, 240, 170, a), (0, 0, self.atk_btn_rect.w, self.atk_btn_rect.h), 3)
            txt_s = self.font_sub.render("АТАКА", True, CLR_WHITE)
            txt_s.set_alpha(a)
            btn_s.blit(txt_s, txt_s.get_rect(center=(self.atk_btn_rect.w // 2, self.atk_btn_rect.h // 2)))
            self.canvas.blit(btn_s, self.atk_btn_rect.topleft)

        for p in self.particles:
            p.draw(self.canvas)

        for i in range(self.max_hp):
            hr = pygame.Rect(24 + i * 32, 20, 24, 18)
            pygame.draw.rect(self.canvas, CLR_INK, hr)
            pygame.draw.rect(self.canvas, CLR_RED if i < self.hp else (46, 18, 24), hr.inflate(-4, -4))

    def _draw_soul_heal_scene(self, ox: int, oy: int):
        """Отдельная сцена душ в стиле Undertale: чистый чёрный экран без босса и фона."""
        if self.soul_scene_stage == "fade_in":
            self._draw_boss_fight(ox, oy)
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.soul_fade)))
            self.canvas.blit(ov, (0, 0))
            return

        self.canvas.fill(CLR_BLACK)
        cx = INTERNAL_WIDTH // 2 + ox
        cy = INTERNAL_HEIGHT // 2 + oy

        # 6 душ появляются по кругу вокруг Speedy без кружков
        for i in range(self.souls_visible):
            sk = self.other_skins[i]
            sx_f, sy_f = self._soul_pos(i, cx, cy, 220.0)
            sy_f += math.sin(self.phase_t * 3.5 + i) * 6.0

            age = max(0.0, self.phase_t - self.soul_pop_times[i])
            if age < 0.25:
                u = age / 0.25
                sc = 1.0 + math.sin(u * math.pi) * 0.32 if u > 0.35 else (u / 0.35) * 1.12
            else:
                sc = 1.0

            sw = max(2, int(sk.get_width() * sc))
            sh = max(2, int(sk.get_height() * sc))
            drawn = pygame.transform.scale(sk, (sw, sh)) if (sw, sh) != sk.get_size() else sk
            self.canvas.blit(drawn, drawn.get_rect(center=(int(sx_f), int(sy_f))))

        for it in self.heal_items:
            it.draw(self.canvas)

        for p in self.particles:
            p.draw(self.canvas)

        # Speedy стоит по центру на чёрном экране
        big_sp = pygame.transform.scale(
            self.player_sprite,
            (int(self.player_sprite.get_width() * 1.25), int(self.player_sprite.get_height() * 1.25))
        )
        self.canvas.blit(big_sp, big_sp.get_rect(center=(cx, cy)))

        # Полоска HP сверху слева, чтобы было видно восполнение здоровья
        for i in range(self.max_hp):
            hr = pygame.Rect(24 + i * 32, 20, 24, 18)
            pygame.draw.rect(self.canvas, CLR_INK, hr)
            pygame.draw.rect(self.canvas, CLR_RED if i < self.hp else (46, 18, 24), hr.inflate(-4, -4))

        if self.soul_scene_stage == "fade_out":
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 255, 255, int(self.soul_fade)))
            self.canvas.blit(ov, (0, 0))

    def _draw_noir_punch_out(self, ox: int, oy: int):
        self._draw_omega_bg(ox, oy)
        n_sp = self.noir_sprite if self.punch_stage != "flee" else pygame.transform.flip(self.noir_sprite, True, False)
        self.canvas.blit(n_sp, (int(self.noir_out_x + ox), int(self.noir_out_y + oy)))
        s_sp = self.player_sprite if self.punch_stage != "hit" else pygame.transform.rotate(self.player_sprite, -self.punch_t * 520.0)
        self.canvas.blit(s_sp, (int(self.px + ox), int(self.py + oy)))
        for p in self.particles:
            p.draw(self.canvas)

    def _draw_dimensions_flight(self, ox: int, oy: int):
        dim = self.dim_list[min(self.dim_idx, len(self.dim_list) - 1)]
        if dim == "royal":
            for y in range(0, INTERNAL_HEIGHT, 12):
                k = y / INTERNAL_HEIGHT
                pygame.draw.rect(self.canvas, (250 - int(35 * k), 208 - int(74 * k), 96 - int(58 * k)), (0, y, INTERNAL_WIDTH, 12))
        elif dim == "love":
            for y in range(0, INTERNAL_HEIGHT, 12):
                k = y / INTERNAL_HEIGHT
                pygame.draw.rect(self.canvas, (255 - int(40 * k), 202 - int(40 * k), 230), (0, y, INTERNAL_WIDTH, 12))
        elif dim == "disco":
            for y in range(0, INTERNAL_HEIGHT, 12):
                k = y / INTERNAL_HEIGHT
                pygame.draw.rect(self.canvas, (int(48 + 140 * k), 18, int(112 + 52 * k)), (0, y, INTERNAL_WIDTH, 12))
        elif dim == "hell":
            for y in range(0, INTERNAL_HEIGHT, 12):
                k = y / INTERNAL_HEIGHT
                pygame.draw.rect(self.canvas, (int(28 + 90 * k), 10, int(18 + 12 * k)), (0, y, INTERNAL_WIDTH, 12))
        elif dim == "labyrinth":
            self.canvas.fill(CLR_SKY)
        elif dim == "matrix":
            self.canvas.fill((4, 10, 6))
            for gx in range(0, INTERNAL_WIDTH, 42):
                gy = int((self.scene_t * 260 + gx * 7) % INTERNAL_HEIGHT)
                self.canvas.blit(self.sym_surfs[GLYPHS[(gx // 42) % len(GLYPHS)]], (gx, gy))
        else:
            self.canvas.fill((10, 10, 24))
            self.canvas.blit(self.space_bg, (0, 0))

        line_cnt = 18 if self.dim_idx < 5 else 6
        for i in range(line_cnt):
            lx = int((i * 190 - self.scene_t * self.dim_speed) % (INTERNAL_WIDTH + 220)) - 110
            ly = (i * 53 + self.dim_idx * 37) % INTERNAL_HEIGHT
            pygame.draw.rect(self.canvas, CLR_WHITE, (lx, ly, int(40 + self.dim_speed * 0.08), 3))

        rot = pygame.transform.rotate(self.player_sprite, -self.flight_rot)
        self.canvas.blit(rot, rot.get_rect(center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy)))

    def _draw_the_end(self):
        self.canvas.fill(CLR_BLACK)
        if self.end_stage == "the_end":
            a = min(1.0, self.end_t / 0.85)
            col = (int(250 * a), int(250 * a), int(254 * a))
            draw_text(self.canvas, self.font_mega, "The End...", col, center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))
        elif self.end_stage == "speedy3":
            a = min(1.0, self.end_t / 0.90)
            gcol = (int(255 * a), int(214 * a), int(64 * a))
            wcol = (int(240 * a), int(246 * a), int(255 * a))
            draw_text(self.canvas, self.font_mega, "Speedy 3 (2027)", gcol, center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2 - 36))
            draw_text(self.canvas, self.font_head, "COMING SOON!", wcol, center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2 + 42))

    def _draw_death_anim(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        if not self.shattered:
            jx = ox + int(math.sin(self.death_timer * 65.0) * (3 + self.death_timer * 6))
            jy = oy + int(math.cos(self.death_timer * 55.0) * 2)
            big = pygame.transform.scale(self.player_sprite, (self.player_sprite.get_width() * 2, self.player_sprite.get_height() * 2))
            self.canvas.blit(big, big.get_rect(center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 - 40 + jy)))
        else:
            for sh in self.death_shards:
                sh.draw(self.canvas)
            for p in self.particles:
                p.draw(self.canvas)

            bg = (220, 64, 72) if self.restart_hovered else (156, 36, 48)
            hi = CLR_RED_HI if self.restart_hovered else CLR_RED
            draw_pixel_box(self.canvas, self.restart_btn_rect, bg=bg, bevel_hi=hi, bevel_lo=CLR_RED_DARK, px=3)
            draw_text(self.canvas, self.font_sub, "Рестарт", CLR_TEXT_PRIMARY,
                      center=self.restart_btn_rect.center)

    def run(self) -> bool:
        try:
            while self.running:
                dt = min(0.05, self.clock.tick(FPS) / 1000.0)
                self.handle_events()
                self.update(dt)
                self.draw()
        finally:
            self.audio.stop_music()
        return self.completed


def run_mission(screen: Optional[pygame.Surface] = None, **_kwargs) -> bool:
    owns_pygame = not pygame.get_init()
    if owns_pygame:
        pygame.init()
    created_screen = screen is None
    if screen is None:
        pygame.display.set_caption("Speedy 2 — Story: Миссия 18")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission18Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()