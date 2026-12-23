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
# КОНСТАНТЫ И ПАЛИТРА (ЛЮБОВНОЕ ИЗМЕРЕНИЕ + ЦВЕТА МЕНЮ ИЗ main.py)
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_BLACK        = (0, 0, 0)
CLR_INK          = (12, 10, 22)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (248, 246, 238)
CLR_TEXT_MUTED   = (176, 174, 204)
CLR_TEXT_FAINT   = (114, 112, 144)

# Розово-сиреневая палитра Любовного Измерения
CLR_LOVE_TOP     = (255, 202, 230)
CLR_LOVE_MID     = (236, 182, 242)
CLR_LOVE_BOT     = (212, 162, 232)
CLR_LOVE_OUTLINE = (96, 42, 86)
CLR_LOVE_CAP     = (244, 126, 182)
CLR_LOVE_CAP_HI  = (255, 238, 248)
CLR_LOVE_CAP_LO  = (194, 78, 136)
CLR_LOVE_BODY    = (186, 126, 196)
CLR_LOVE_SEAM    = (142, 84, 156)
CLR_LOVE_TEXT    = (156, 28, 98)

# Цвета оригинального меню прохождения из main.py
CLR_PANEL        = (32, 28, 52)
CLR_PANEL_ALT    = (22, 20, 38)
CLR_PANEL_HI     = (64, 58, 98)
CLR_PANEL_LO     = (18, 15, 32)
CLR_AMBER        = (252, 196, 56)
CLR_AMBER_HI     = (255, 238, 146)
CLR_AMBER_LO     = (168, 102, 24)
CLR_EMERALD      = (72, 208, 104)
CLR_RED          = (236, 44, 62)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (112, 14, 26)
CLR_PINK         = (255, 76, 178)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА ЭКИПИРОВАННОГО СКИНА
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


def load_equipped_speedy_sprite() -> pygame.Surface:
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
    chars = [c for c in all_parsed if not c.get("code")]
    unlocked_low = {x.lower() for x in unlocked_codes}
    for cc in code_chars:
        if cc["name"].lower() in unlocked_low:
            chars.append(cc)
    if "spidey" in unlocked_low and not any(c["name"] == "Spidey" for c in chars):
        chars.append({"name": "Spidey", "sprite": "spidey.png", "code": ""})

    sprite_name = "personash.png"
    if 0 <= selected_idx < len(chars) and chars[selected_idx].get("sprite"):
        sprite_name = chars[selected_idx]["sprite"]

    img_path = find_file(sprite_name, os.path.join("Assets", sprite_name))
    if img_path:
        try:
            surf = pygame.image.load(img_path)
            try:
                surf = surf.convert_alpha()
            except Exception:
                surf = surf.convert()
            return pygame.transform.scale(surf, (38, 48))
        except Exception:
            pass

    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_INK, (3, 2, 13, 20))
    pygame.draw.rect(small, (72, 218, 248), (4, 3, 11, 18))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
    return pygame.transform.scale(small, (38, 48))


# ==============================================================================
# ШРИФТЫ И UI (СОВПАДАЕТ С main.py ДЛЯ ФЕЙКОВОГО МЕНЮ)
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


def wrap_text(text: str, font: pygame.font.Font, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.size(test)[0] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text(surface: pygame.Surface, font: pygame.font.Font, text: str,
              color: Tuple[int, int, int], center: Tuple[int, int] = None,
              pos: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_INK,
              shadow_off: int = 1, max_width: int = None):
    txt_s = font.render(text, True, color)
    shd_s = font.render(text, True, shadow_col) if shadow_col else None
    if max_width and txt_s.get_width() > max_width:
        r = max_width / txt_s.get_width()
        nh = max(10, int(txt_s.get_height() * r))
        txt_s = pygame.transform.smoothscale(txt_s, (max_width, nh))
        if shd_s:
            shd_s = pygame.transform.smoothscale(shd_s, (max_width, nh))
    rect = txt_s.get_rect()
    if center is not None:
        rect.center = center
    elif pos is not None:
        rect.topleft = pos
    if shd_s:
        surface.blit(shd_s, (rect.x + shadow_off, rect.y + shadow_off))
    surface.blit(txt_s, rect)


def draw_pixel_box(surface: pygame.Surface, rect: pygame.Rect,
                   bg: Tuple[int, int, int] = CLR_PANEL,
                   outline: Tuple[int, int, int] = CLR_INK,
                   bevel_hi: Tuple[int, int, int] = CLR_PANEL_HI,
                   bevel_lo: Tuple[int, int, int] = CLR_PANEL_LO,
                   px: int = 3, shadow: bool = True,
                   rivets: bool = False, stripe_top: Optional[Tuple[int, int, int]] = None):
    r = pygame.Rect(rect)
    if shadow:
        shd = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        shd.fill((8, 6, 16, 120))
        surface.blit(shd, (r.x + px * 2, r.y + px * 2))

    pygame.draw.rect(surface, outline, (r.x + px, r.y, r.w - px * 2, r.h))
    pygame.draw.rect(surface, outline, (r.x, r.y + px, r.w, r.h - px * 2))
    inner = pygame.Rect(r.x + px, r.y + px, r.w - px * 2, r.h - px * 2)
    pygame.draw.rect(surface, bg, inner)
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, inner.w - px, px))
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, px, inner.h - px))
    pygame.draw.rect(surface, bevel_lo, (inner.x + px, inner.bottom - px, inner.w - px, px))
    pygame.draw.rect(surface, bevel_lo, (inner.right - px, inner.y + px, px, inner.h - px))

    if stripe_top:
        pygame.draw.rect(surface, stripe_top, (inner.x + px, inner.y + px, inner.w - px * 2, px * 2))
    if rivets and inner.w > px * 10 and inner.h > px * 10:
        off = px * 2
        for rx, ry in (
            (inner.x + off, inner.y + off),
            (inner.right - off - px, inner.y + off),
            (inner.x + off, inner.bottom - off - px),
            (inner.right - off - px, inner.bottom - off - px),
        ):
            pygame.draw.rect(surface, bevel_lo, (rx + 1, ry + 1, px, px))
            pygame.draw.rect(surface, bevel_hi, (rx, ry, px, px))


def _make_chunky_title(text: str, base_size: int, scale: int,
                       top_col: Tuple[int, int, int], bot_col: Tuple[int, int, int]) -> pygame.Surface:
    f = load_font(base_size, bold=True, mono=False)
    raw = f.render(text, False, (255, 255, 255))
    rw, rh = raw.get_size()
    if rw == 0 or rh == 0:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    split_y = int(rh * 0.52)
    pad = 2
    small = pygame.Surface((rw + pad * 2 + 2, rh + pad * 2 + 2), pygame.SRCALPHA)
    fg = []
    for y in range(rh):
        for x in range(rw):
            px = raw.get_at((x, y))
            if px.r > 128 and px.a > 128:
                fg.append((x, y))
    for x, y in fg:
        small.set_at((pad + x + 2, pad + y + 2), (20, 12, 34, 255))
    for x, y in fg:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                if ox or oy:
                    small.set_at((pad + x + ox, pad + y + oy), (*CLR_INK, 255))
    for x, y in fg:
        c = top_col if y < split_y else bot_col
        small.set_at((pad + x, pad + y), (*c, 255))
    return pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))


# ==============================================================================
# АУДИО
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
        rng = random.Random(1414)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.35
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.68 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.32
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(560, 680, 0.024, 0.10, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["crumble"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 62, 0.16, 0.22, False, noise=True)))
        self.sfx["collect"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 1180, 0.34, 0.28, True)))
        self.sfx["crack"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(210, 52, 0.34, 0.30, False, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 42, 0.60, 0.34, True, noise=True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))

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
            "sound14m.mp3", os.path.join("Assets", "sound14m.mp3"), os.path.join("Assets", "sounds", "sound14m.mp3"),
            "party.mp3", os.path.join("Assets", "party.mp3"), os.path.join("Assets", "sounds", "party.mp3"),
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.80)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception:
                pass

    def fadeout_music(self, ms: int = 1200):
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
# ВИЗУАЛ: РОЗОВО-СИРЕНЕВОЕ НЕБО, ПРОСВЕЧИВАЮЩИЕСЯ БЕЛЫЕ СЕРДЕЧКИ, ПЛАТФОРМЫ, ФЕЙКОВОЕ МЕНЮ
# ==============================================================================
_WHITE_HEART_CACHE: Dict[int, pygame.Surface] = {}


def get_white_pixel_heart(scale: int) -> pygame.Surface:
    if scale in _WHITE_HEART_CACHE:
        return _WHITE_HEART_CACHE[scale]
    rows = [
        "01100110",
        "11111111",
        "11111111",
        "11111111",
        "01111110",
        "00111100",
        "00011000",
    ]
    base = pygame.Surface((8, 7), pygame.SRCALPHA)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == "1":
                base.set_at((x, y), (255, 255, 255, 255))
    scaled = pygame.transform.scale(base, (8 * scale, 7 * scale))
    _WHITE_HEART_CACHE[scale] = scaled
    return scaled


class LoveBackground:
    """Мягкий розово-сиреневый фон с просвечивающимися белыми сердечками."""
    def __init__(self):
        self.bg_surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        half_h = INTERNAL_HEIGHT // 2
        for y in range(0, INTERNAL_HEIGHT, 8):
            if y < half_h:
                k = y / half_h
                c = tuple(int(CLR_LOVE_TOP[i] + (CLR_LOVE_MID[i] - CLR_LOVE_TOP[i]) * k) for i in range(3))
            else:
                k = (y - half_h) / (INTERNAL_HEIGHT - half_h)
                c = tuple(int(CLR_LOVE_MID[i] + (CLR_LOVE_BOT[i] - CLR_LOVE_MID[i]) * k) for i in range(3))
            pygame.draw.rect(self.bg_surf, c, (0, y, INTERNAL_WIDTH, 8))

        self.hearts: List[Dict[str, Any]] = []
        for _ in range(34):
            self.hearts.append({
                "x": random.uniform(0, INTERNAL_WIDTH),
                "y": random.uniform(0, INTERNAL_HEIGHT),
                "vy": random.uniform(-34.0, -14.0),
                "phase": random.uniform(0.0, math.pi * 2.0),
                "sc": random.choice([3, 4, 5, 7, 9]),
                "alpha": random.randint(36, 92),
                "depth": random.uniform(0.10, 0.30),
            })

    def update(self, dt: float):
        for h in self.hearts:
            h["phase"] += dt * 1.8
            h["y"] += h["vy"] * dt
            if h["y"] < -90:
                h["y"] = INTERNAL_HEIGHT + 70
                h["x"] = random.uniform(0, INTERNAL_WIDTH)

    def draw(self, surface: pygame.Surface, cam_x: float = 0.0):
        surface.blit(self.bg_surf, (0, 0))
        for h in self.hearts:
            hs = get_white_pixel_heart(h["sc"]).copy()
            flick = 0.78 + 0.22 * math.sin(h["phase"])
            hs.set_alpha(int(h["alpha"] * flick))
            sx = int((h["x"] + math.sin(h["phase"]) * 14.0 - cam_x * h["depth"]) % (INTERNAL_WIDTH + 120)) - 60
            surface.blit(hs, (sx, int(h["y"])))


def draw_love_platform(surface: pygame.Surface, rect: pygame.Rect, crack_ratio: float = 0.0, is_finish: bool = False):
    r = pygame.Rect(rect)
    pygame.draw.rect(surface, CLR_LOVE_OUTLINE, r)
    inner = r.inflate(-4, -4)
    if inner.w <= 0 or inner.h <= 0:
        return
    pygame.draw.rect(surface, CLR_LOVE_BODY, inner)
    for y in range(inner.y + 12, inner.bottom, 10):
        pygame.draw.line(surface, CLR_LOVE_SEAM, (inner.x, y), (inner.right, y), 2)
    for x in range(inner.x + 24, inner.right, 24):
        pygame.draw.line(surface, CLR_LOVE_SEAM, (x, inner.y + 8), (x, inner.bottom), 2)

    cap_c = CLR_EMERALD if is_finish else CLR_LOVE_CAP
    cap_hi = (210, 255, 222) if is_finish else CLR_LOVE_CAP_HI
    cap_lo = (36, 138, 72) if is_finish else CLR_LOVE_CAP_LO
    pygame.draw.rect(surface, cap_c, (inner.x, inner.y, inner.w, 8))
    pygame.draw.rect(surface, cap_hi, (inner.x, inner.y, inner.w, 3))
    pygame.draw.rect(surface, cap_lo, (inner.x, inner.y + 7, inner.w, 2))

    # Реалистичные трещины под игроком
    if crack_ratio > 0.04:
        n_cr = min(5, 1 + int(crack_ratio * 5))
        step = max(26, inner.w // (n_cr + 1))
        for i in range(1, n_cr + 1):
            cx = inner.x + i * step
            pts = [(cx, inner.y)]
            depth_y = int(inner.h * min(1.0, crack_ratio * 1.15))
            segs = 3
            for s in range(1, segs + 1):
                px = cx + (-6 if s % 2 == 1 else 7)
                py = inner.y + int((s / segs) * depth_y)
                pts.append((px, py))
            pygame.draw.lines(surface, CLR_BLACK, False, pts, 3 if crack_ratio > 0.55 else 2)
            if crack_ratio > 0.65 and i % 2 == 0:
                pygame.draw.line(surface, CLR_WHITE, pts[0], pts[-1], 1)


def build_fake_complete_menu(elapsed_time: float, deaths: int) -> pygame.Surface:
    """Точная копия оверлея прохождения уровня из main.py (_render_level_complete_overlay)."""
    mw, mh = 580, 594
    surf = pygame.Surface((mw, mh), pygame.SRCALPHA)

    font_sub = load_font(17, bold=True, mono=False)
    font_body = load_font(15, bold=False, mono=False)
    font_mono = load_font(15, bold=True, mono=True)

    p_rect = pygame.Rect(0, 0, mw, mh)
    draw_pixel_box(surf, p_rect, bg=CLR_PANEL, outline=CLR_AMBER,
                   bevel_hi=CLR_AMBER_HI, bevel_lo=CLR_PANEL_LO,
                   px=3, shadow=False, rivets=True, stripe_top=CLR_EMERALD)

    hdr = _make_chunky_title("УРОВЕНЬ ПРОЙДЕН", 14, 2, CLR_EMERALD, (164, 252, 186))
    surf.blit(hdr, hdr.get_rect(center=(mw // 2, 38)))
    pygame.draw.rect(surf, CLR_INK, (16, 66, mw - 32, 3))

    draw_text(surf, font_sub, "Территория пройдена: Любовное Измерение", CLR_TEXT_MUTED, pos=(28, 82))
    draw_text(surf, font_sub, "Фрагмент карты: Розовый сон", CLR_AMBER_HI, pos=(28, 108))

    spec_box = pygame.Rect(28, 138, 524, 258)
    draw_pixel_box(surf, spec_box, bg=CLR_PANEL_ALT, bevel_hi=(48, 44, 78),
                   bevel_lo=(10, 8, 20), px=3, shadow=False)

    # Большое белое/розовое сердечко в центре рамки
    big_heart = get_white_pixel_heart(15).copy()
    tint = pygame.Surface(big_heart.get_size(), pygame.SRCALPHA)
    tint.fill((255, 130, 200, 255))
    big_heart.blit(tint, (0, 0), special_flags=pygame.BLEND_MULT)
    surf.blit(big_heart, big_heart.get_rect(center=spec_box.center))

    m = int(elapsed_time // 60)
    s = int(elapsed_time % 60)
    ms = int((elapsed_time * 100) % 100)
    draw_text(surf, font_mono, f"Время: {m:02d}:{s:02d}.{ms:02d}  |  Смерти: {deaths}", CLR_TEXT_PRIMARY, pos=(28, 418))
    draw_text(surf, font_body, "Прогресс синхронизирован с журналом экспедиции.", CLR_TEXT_FAINT, pos=(28, 446))

    # Две оригинальные кнопки из main.py
    btn_w, btn_h = 250, 48
    by = 520
    b1 = pygame.Rect(mw // 2 - btn_w - 14, by, btn_w, btn_h)
    b2 = pygame.Rect(mw // 2 + 14, by, btn_w, btn_h)
    draw_pixel_box(surf, b1, bg=(196, 126, 28), outline=CLR_INK, bevel_hi=(252, 206, 78), bevel_lo=(118, 66, 16), px=3, shadow=False)
    draw_text(surf, font_sub, "СЛЕДУЮЩИЙ", (255, 248, 224), center=b1.center)
    draw_pixel_box(surf, b2, bg=CLR_PANEL, outline=CLR_INK, bevel_hi=CLR_PANEL_HI, bevel_lo=CLR_PANEL_LO, px=3, shadow=False)
    draw_text(surf, font_body, "СПИСОК УРОВНЕЙ", CLR_TEXT_PRIMARY, center=b2.center)

    return surf


def _build_menu_crack_overlay(w: int, h: int) -> pygame.Surface:
    """Ветвящиеся трещины по поверхности фейкового меню прохождения."""
    rng = random.Random(14014)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = w // 2, h // 2 - 20
    for _ in range(9):
        ang = rng.uniform(0.0, math.pi * 2.0)
        x, y = float(cx), float(cy)
        length = rng.uniform(190.0, 340.0)
        steps = 8
        for s in range(steps):
            ang += rng.uniform(-0.34, 0.34)
            step = length / steps
            nx = x + math.cos(ang) * step
            ny = y + math.sin(ang) * step
            lw = max(1, 5 - s // 2)
            pygame.draw.line(surf, CLR_WHITE, (x + 2, y + 1), (nx + 2, ny + 1), lw)
            pygame.draw.line(surf, CLR_BLACK, (x, y), (nx, ny), lw)
            if 1 < s < steps - 1 and rng.random() < 0.45:
                ba = ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0)
                bx = nx + math.cos(ba) * rng.uniform(35, 85)
                by = ny + math.sin(ba) * rng.uniform(35, 85)
                pygame.draw.line(surf, CLR_BLACK, (nx, ny), (bx, by), max(1, lw - 1))
            x, y = nx, ny
    return surf


# ==============================================================================
# ЧАСТИЦЫ И ОСКОЛКИ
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

    def draw(self, surface: pygame.Surface, cam_x: float = 0.0, cam_y: float = 0.0):
        sz = max(2, int(self.size * (self.life / self.max_life)))
        pygame.draw.rect(surface, self.color, (int(self.x - cam_x - sz // 2), int(self.y - cam_y - sz // 2), sz, sz))


class SpriteShard:
    def __init__(self, img: pygame.Surface, x: float, y: float, vx: float, vy: float, rot_spd: float):
        self.img = img
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.angle = 0.0
        self.rot_spd = rot_spd
        self.gravity = 780.0

    def update(self, dt: float) -> bool:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.rot_spd * dt
        return self.y < INTERNAL_HEIGHT + 220

    def draw(self, surface: pygame.Surface):
        rot = pygame.transform.rotate(self.img, self.angle)
        surface.blit(rot, rot.get_rect(center=(int(self.x), int(self.y))))


def build_shatter_shards(sprite: pygame.Surface, cx: float, cy: float,
                         scale: int = 1, cols: int = 6, rows: int = 8) -> List[SpriteShard]:
    big = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale)) if scale != 1 else sprite
    bw, bh = big.get_size()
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
            ang = math.atan2(py - cy, px - cx) + random.uniform(-0.45, 0.45)
            spd = random.uniform(130.0, 440.0)
            shards.append(SpriteShard(sub, px, py, math.cos(ang) * spd, math.sin(ang) * spd - random.uniform(70, 230), random.uniform(-380, 380)))
    return shards


def generate_love_level() -> Dict[str, Any]:
    """Генерирует уровень Любовного Измерения, где все платформы трескаются под игроком."""
    rng = random.Random(14004)
    platforms: List[Dict[str, Any]] = []

    cur_x = 60.0
    cur_y = 500.0
    platforms.append({
        "rect": [cur_x, cur_y, 260.0, 34.0],
        "type": "start",
        "touch_timer": 0.0,
        "crumbled": False,
        "break_time": 1.65,
    })
    start_pos = (cur_x + 90.0, cur_y - 48.0)
    cur_x += 260.0

    for _ in range(18):
        gap = rng.uniform(72.0, 118.0)
        cur_x += gap
        cur_y = max(350.0, min(555.0, cur_y + rng.choice([-45.0, -20.0, 0.0, 20.0, 45.0])))
        pw = rng.uniform(150.0, 225.0)
        platforms.append({
            "rect": [cur_x, cur_y, pw, 32.0],
            "type": "crack",
            "touch_timer": 0.0,
            "crumbled": False,
            "break_time": 1.05,
        })
        cur_x += pw

    # Финишная платформа
    cur_x += 82.0
    end_w = 240.0
    platforms.append({
        "rect": [cur_x, cur_y, end_w, 38.0],
        "type": "finish",
        "touch_timer": 0.0,
        "crumbled": False,
        "break_time": 9999.0,
    })
    finish_pos = (cur_x + end_w / 2.0, cur_y - 48.0)
    total_width = cur_x + end_w + 220.0

    return {
        "start_pos": start_pos,
        "platforms": platforms,
        "finish_pos": finish_pos,
        "total_width": total_width,
    }


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 14-Й МИССИИ
# ==============================================================================
class Mission14Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = LoveBackground()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)

        # Фазы:
        # INTRO -> RUN_LEVEL -> FAKE_COMPLETE -> MENU_CRACK -> MENU_SHATTER -> OUTRO -> DONE
        # + DEATH_ANIM
        self.phase = "INTRO"
        self.audio.start_music()

        self.intro_lines = [
            "ти не будеш адыхать!!! играй са мной вечнаааа!!! <3 <3 <3",
            "ахахахаххххахахаха",
            "беги с этих платфорМ им СкоРа ХаНа!",
        ]
        self.outro_lines = [
            "мАя ашибка..!",
            "ну лана",
        ]
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0

        # Фоновые реплики во время бега
        self.bg_msg = ""
        self.bg_msg_timer = 0.0
        self.triggered_35 = False
        self.triggered_70 = False

        # Уровень и игрок
        self.level_data: Dict[str, Any] = {}
        self.px = 0.0
        self.py = 0.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 34.0
        self.ph = 44.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.camera_x = 0.0
        self.run_time = 0.0
        self.deaths = 0

        # Фейковое меню прохождения из main.py
        self.fake_menu_surf: Optional[pygame.Surface] = None
        self.menu_crack_surf: Optional[pygame.Surface] = None
        self.menu_pos = (INTERNAL_WIDTH // 2, 353)
        self.menu_timer = 0.0
        self.menu_shards: List[SpriteShard] = []

        # Смерть
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.end_fade = 0.0

        self._reset_level()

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

    def _reset_level(self):
        self.level_data = generate_love_level()
        sx, sy = self.level_data["start_pos"]
        self.px = sx
        self.py = sy
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.14
        self.jump_buf = 0.0
        self.camera_x = 0.0
        self.run_time = 0.0
        self.triggered_35 = False
        self.triggered_70 = False
        self.particles.clear()
        self.audio.start_music()

    def _show_bg_msg(self, text: str, duration: float = 2.8):
        self.bg_msg = text
        self.bg_msg_timer = duration
        self.audio.play("type")

    def _start_run_level(self):
        self.phase = "RUN_LEVEL"
        self._show_bg_msg("нужно бежать с ниххх иначе памрешь...", 3.0)

    def _start_fake_complete(self):
        self.phase = "FAKE_COMPLETE"
        self.menu_timer = 0.0
        self.fake_menu_surf = build_fake_complete_menu(self.run_time, self.deaths)
        self.menu_crack_surf = _build_menu_crack_overlay(580, 594)
        self.menu_shards.clear()
        self.audio.play("collect")

    def _start_menu_crack(self):
        self.phase = "MENU_CRACK"
        self.menu_timer = 0.0
        self.audio.play("crack")
        self._trigger_shake(0.65, 8.0)

    def _start_menu_shatter(self):
        self.phase = "MENU_SHATTER"
        self.menu_timer = 0.0
        self.audio.play("shatter")
        self._trigger_shake(0.45, 13.0)
        if self.fake_menu_surf is not None and self.menu_crack_surf is not None:
            combined = self.fake_menu_surf.copy()
            combined.blit(self.menu_crack_surf, (0, 0))
            self.menu_shards = build_shatter_shards(combined, self.menu_pos[0], self.menu_pos[1], scale=1, cols=7, rows=8)

    def _start_outro(self):
        self.phase = "OUTRO"
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.audio.fadeout_music(2600)

    def _trigger_death(self):
        self.deaths += 1
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self._trigger_shake(0.28, 10.0)

    # --------------------------------------------------------------------------
    # СОБЫТИЯ И ВВОД
    # --------------------------------------------------------------------------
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
                if self.phase == "INTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_intro()
                elif self.phase == "OUTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_outro()
                elif self.phase == "FAKE_COMPLETE" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._start_menu_crack()
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._reset_level()
                    self._start_run_level()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase == "INTRO":
                    self._advance_intro()
                elif self.phase == "OUTRO":
                    self._advance_outro()
                elif self.phase == "FAKE_COMPLETE":
                    self._start_menu_crack()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._reset_level()
                        self._start_run_level()

    def _advance_intro(self):
        if self.dlg_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.intro_lines):
                self._start_run_level()

    def _advance_outro(self):
        if self.dlg_idx >= len(self.outro_lines):
            return
        txt = self.outro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.outro_lines):
                self.phase = "DONE"
                self.end_fade = 0.0

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.bg.update(dt)

        if self.bg_msg_timer > 0:
            self.bg_msg_timer = max(0.0, self.bg_msg_timer - dt)

        if self.phase == "INTRO":
            self._update_intro(dt)
        elif self.phase == "RUN_LEVEL":
            self._update_run_level(dt)
        elif self.phase == "FAKE_COMPLETE":
            self.menu_timer += dt
            if self.menu_timer >= 1.75:
                self._start_menu_crack()
        elif self.phase == "MENU_CRACK":
            self.menu_timer += dt
            self._trigger_shake(0.08, 4.0 + self.menu_timer * 7.0)
            if self.menu_timer >= 1.15:
                self._start_menu_shatter()
        elif self.phase == "MENU_SHATTER":
            self.menu_timer += dt
            self.menu_shards = [s for s in self.menu_shards if s.update(dt)]
            if self.menu_timer >= 1.45:
                self._start_outro()
        elif self.phase == "OUTRO":
            self._update_outro(dt)
        elif self.phase == "DONE":
            self.end_fade = min(255.0, self.end_fade + 220.0 * dt)
            if self.end_fade >= 255.0:
                self.completed = True
                self.running = False
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_intro(self, dt: float):
        if self.dlg_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.030:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            # На 3-й фразе стартовая платформа уже слегка трескается под Speedy
            if self.dlg_idx == 2:
                self.level_data["platforms"][0]["touch_timer"] = min(0.85, self.dlg_pause * 0.55)
            self.dlg_pause += dt
            if self.dlg_pause >= 1.45:
                self._advance_intro()

    def _update_run_level(self, dt: float):
        self.run_time += dt

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * BASE_SPEED * 1.15
        rate = BASE_ACCEL * 1.2 if move_axis != 0 else BASE_ACCEL * 1.5
        if move_axis != 0:
            self.facing_right = move_axis > 0
        if self.pvx < target_vx:
            self.pvx = min(target_vx, self.pvx + rate * dt)
        elif self.pvx > target_vx:
            self.pvx = max(target_vx, self.pvx - rate * dt)

        if self.on_ground:
            self.coyote = 0.14
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if jump_held:
            self.jump_buf = 0.14
        else:
            self.jump_buf = max(0.0, self.jump_buf - dt)

        if self.jump_buf > 0.0 and self.coyote > 0.0:
            self.pvy = -BASE_JUMP * 1.04
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px += self.pvx * dt

        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for plat in self.level_data["platforms"]:
            if plat["crumbled"]:
                continue
            r = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr.colliderect(r):
                if self.pvx > 0:
                    self.px = float(r.left) - self.pw
                elif self.pvx < 0:
                    self.px = float(r.right)
                self.pvx = 0.0
                pr.x = int(self.px)

        self.py += self.pvy * dt
        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        was_ground = self.on_ground
        self.on_ground = False
        for plat in self.level_data["platforms"]:
            if plat["crumbled"]:
                continue
            r = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr.colliderect(r):
                if self.pvy > 0:
                    self.py = float(r.top) - self.ph
                    self.pvy = 0.0
                    self.on_ground = True
                    if not was_ground:
                        self.audio.play("land")
                elif self.pvy < 0:
                    self.py = float(r.bottom)
                    self.pvy = 0.0
                pr.y = int(self.py)

        if self.py > 880.0:
            self._trigger_death()
            return

        # Трескающиеся под игроком платформы!
        for plat in self.level_data["platforms"]:
            if plat["crumbled"] or plat["type"] == "finish":
                continue
            px, py, pw, ph = plat["rect"]
            touching = (
                self.px + self.pw > px + 2.0 and
                self.px < px + pw - 2.0 and
                abs((self.py + self.ph) - py) <= 6.0
            )
            if touching or plat["touch_timer"] > 0.0:
                plat["touch_timer"] += dt
                if random.random() < 0.22:
                    self.particles.append(Particle(
                        px + random.uniform(4, pw - 4), py + ph,
                        random.uniform(-30, 30), random.uniform(25, 95),
                        random.choice([CLR_LOVE_CAP, CLR_LOVE_BODY, CLR_WHITE]),
                        0.40, 5.0, gravity=340.0
                    ))
                if plat["touch_timer"] >= plat["break_time"]:
                    plat["crumbled"] = True
                    self.audio.play("crumble")
                    for _ in range(14):
                        self.particles.append(Particle(
                            px + random.uniform(8, pw - 8), py + ph / 2.0,
                            random.uniform(-140, 140), random.uniform(-120, 40),
                            random.choice([CLR_LOVE_CAP, CLR_LOVE_BODY, CLR_LOVE_OUTLINE]),
                            0.55, 7.0, gravity=440.0
                        ))

        # Сюжетные реплики во время бега
        prog = self.px / max(1.0, self.level_data["finish_pos"][0])
        if not self.triggered_35 and prog >= 0.35:
            self.triggered_35 = True
            self._show_bg_msg("так держат! маладец xD =3 <3", 2.8)
        elif not self.triggered_70 and prog >= 0.70:
            self.triggered_70 = True
            self._show_bg_msg("ахахахаха!!! забавно", 2.8)

        # Дошёл до финиша -> фейковое меню прохождения!
        fx, fy = self.level_data["finish_pos"]
        if pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph)).colliderect(
            pygame.Rect(int(fx - 38), int(fy - 44), 76, 92)
        ):
            self._start_fake_complete()
            return

        target_cam = self.px - 380.0 + self.pvx * 0.28
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.5)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

    def _update_outro(self, dt: float):
        if self.dlg_idx >= len(self.outro_lines):
            return
        txt = self.outro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.048:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.dlg_pause += dt
            if self.dlg_pause >= 1.55:
                self._advance_outro()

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
                    random.choice([CLR_PINK, CLR_RED, CLR_WHITE]), 0.65, 6.0, gravity=460.0
                ))
        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_LOVE_TOP)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)
        else:
            self._draw_love_world(ox, oy)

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

    def _draw_love_world(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        cam_y = -oy

        self.bg.draw(self.canvas, cam_x=cam_x)

        view_l = cam_x - 120
        view_r = cam_x + INTERNAL_WIDTH + 120

        # Платформы
        for p_idx, plat in enumerate(self.level_data["platforms"]):
            if plat["crumbled"]:
                continue
            px, py, pw, ph = plat["rect"]
            if px + pw < view_l or px > view_r:
                continue
            ratio = (plat["touch_timer"] / plat["break_time"]) if plat["type"] != "finish" else 0.0
            jx = int(math.sin(time.time() * 58.0 + p_idx) * 2.5) if ratio > 0.1 else 0
            r = pygame.Rect(int(px - cam_x) + jx, int(py - cam_y), int(pw), int(ph))
            draw_love_platform(self.canvas, r, crack_ratio=ratio, is_finish=(plat["type"] == "finish"))

        # Финишное сердечко
        fx, fy = self.level_data["finish_pos"]
        if view_l <= fx <= view_r:
            fsx, fsy = int(fx - cam_x), int(fy - cam_y + math.sin(time.time() * 3.8) * 6.0)
            fh = get_white_pixel_heart(6)
            self.canvas.blit(fh, fh.get_rect(center=(fsx, fsy)))

        # Speedy
        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (int(self.px - cam_x), int(self.py - cam_y)))

        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)

        # Текст интро / фоновые реплики во время бега / аутро
        if self.phase == "INTRO" and self.dlg_idx < len(self.intro_lines):
            shown = self.intro_lines[self.dlg_idx][:self.dlg_char]
            lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 140)
            for i, ln in enumerate(lines):
                draw_text(self.canvas, self.font_head, ln, CLR_LOVE_TEXT,
                          center=(INTERNAL_WIDTH // 2 + ox, 195 + i * 38), shadow_col=CLR_WHITE, shadow_off=2)

        elif self.phase == "RUN_LEVEL" and self.bg_msg_timer > 0 and self.bg_msg:
            draw_text(self.canvas, self.font_head, self.bg_msg, CLR_LOVE_TEXT,
                      center=(INTERNAL_WIDTH // 2, 130), shadow_col=CLR_WHITE, shadow_off=2)

        elif self.phase in ("FAKE_COMPLETE", "MENU_CRACK"):
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((10, 8, 22, 210))
            self.canvas.blit(ov, (0, 0))
            if self.fake_menu_surf is not None:
                jx = int(random.uniform(-3, 3)) if self.phase == "MENU_CRACK" else 0
                jy = int(random.uniform(-3, 3)) if self.phase == "MENU_CRACK" else 0
                mr = self.fake_menu_surf.get_rect(center=(self.menu_pos[0] + jx + ox, self.menu_pos[1] + jy + oy))
                self.canvas.blit(self.fake_menu_surf, mr)
                if self.phase == "MENU_CRACK" and self.menu_crack_surf is not None:
                    self.canvas.blit(self.menu_crack_surf, mr)

        elif self.phase == "MENU_SHATTER":
            ov_a = int(210 * max(0.0, 1.0 - self.menu_timer / 1.1))
            if ov_a > 2:
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((10, 8, 22, ov_a))
                self.canvas.blit(ov, (0, 0))
            for sh in self.menu_shards:
                sh.draw(self.canvas)

        elif self.phase in ("OUTRO", "DONE") and self.dlg_idx < len(self.outro_lines):
            shown = self.outro_lines[self.dlg_idx][:self.dlg_char]
            draw_text(self.canvas, self.font_head, shown, CLR_LOVE_TEXT,
                      center=(INTERNAL_WIDTH // 2 + ox, 200), shadow_col=CLR_WHITE, shadow_off=2)

        if self.end_fade > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.end_fade)))
            self.canvas.blit(ov, (0, 0))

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

    # --------------------------------------------------------------------------
    # ЦИКЛ
    # --------------------------------------------------------------------------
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 14")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission14Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()