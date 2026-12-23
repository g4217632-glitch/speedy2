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
CLR_INK          = (12, 10, 22)
CLR_WHITE        = (255, 255, 255)
CLR_TEXT_PRIMARY = (246, 248, 252)

# Любовное Измерение (розово-сиреневая палитра из 14 миссии)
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

CLR_PINK         = (255, 68, 178)
CLR_PINK_HI      = (255, 188, 228)
CLR_RED          = (236, 38, 56)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (112, 14, 26)
CLR_CYAN         = (72, 222, 248)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНА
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
    pygame.draw.rect(small, (252, 196, 56), (4, 14, 11, 2))
    return pygame.transform.scale(small, (38, 48))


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
              pos: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = None,
              shadow_off: int = 2, max_width: int = None):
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


def draw_wrapped_above(surface: pygame.Surface, font: pygame.font.Font, text: str,
                       color: Tuple[int, int, int], anchor_x: int, bottom_y: int, max_w: int = 440):
    lines = wrap_text(text, font, max_w)
    if not lines:
        return
    lh = font.get_height() + 6
    start_y = bottom_y - len(lines) * lh
    cx = max(max_w // 2 + 24, min(INTERNAL_WIDTH - max_w // 2 - 24, anchor_x))
    for i, ln in enumerate(lines):
        draw_text(surface, font, ln, color, center=(cx, start_y + i * lh))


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
        rng = random.Random(1515)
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

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(560, 680, 0.024, 0.10, True)))
        self.sfx["type_cat"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(680, 790, 0.024, 0.09, False)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(108, 56, 0.18, 0.26, True)))
        self.sfx["arena_slam"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(160, 44, 0.36, 0.30, False, noise=True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["dash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 220, 0.12, 0.20, True)))
        self.sfx["shoot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(660, 320, 0.09, 0.14, False)))
        self.sfx["hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 68, 0.24, 0.28, True, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["heart_heal"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 980, 0.14, 0.18, False)))
        self.sfx["teleport"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(300, 1260, 0.56, 0.26, True)))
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
            "sound15m.mp3", os.path.join("Assets", "sound15m.mp3"), os.path.join("Assets", "sounds", "sound15m.mp3"),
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

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.music_playing = False


# ==============================================================================
# ВИЗУАЛ: ЛЮБОВНЫЙ ФОН, СЕРДЕЧКИ, АРЕНА И ОДНОЦВЕТНАЯ БЕЛАЯ КОШКА
# ==============================================================================
_HEART_CACHE: Dict[Tuple[int, Tuple[int, int, int]], pygame.Surface] = {}


def get_heart_surf(scale: int, color: Tuple[int, int, int]) -> pygame.Surface:
    key = (scale, color)
    if key in _HEART_CACHE:
        return _HEART_CACHE[key]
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
                base.set_at((x, y), (*color, 255))
    scaled = pygame.transform.scale(base, (8 * scale, 7 * scale))
    _HEART_CACHE[key] = scaled
    return scaled


def build_white_cat_frames() -> List[pygame.Surface]:
    """Одноцветная белая пиксельная кошка (чисто белая, 2 кадра лёгкого шевеления хвостом)."""
    raw_frames = [
        [
            "0011000011000000",
            "0011100111000000",
            "0011111111000000",
            "0011111111000000",
            "0001111110000000",
            "0000111100000010",
            "0001111110000110",
            "0011111111000110",
            "0011111111001100",
            "0111111111101100",
            "0111111111111000",
            "0111111111110000",
            "0011111111100000",
            "0011100011100000",
            "0011000001100000",
        ],
        [
            "0011000011000000",
            "0011100111000000",
            "0011111111000000",
            "0011111111000000",
            "0001111110000000",
            "0000111100000000",
            "0001111110000011",
            "0011111111000110",
            "0011111111001100",
            "0111111111101100",
            "0111111111111000",
            "0111111111110000",
            "0011111111100000",
            "0011100011100000",
            "0011000001100000",
        ],
    ]
    out: List[pygame.Surface] = []
    for rows in raw_frames:
        h = len(rows)
        w = len(rows[0])
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "1":
                    s.set_at((x, y), (255, 255, 255, 255))
        out.append(pygame.transform.scale(s, (w * 3, h * 3)))
    return out


class LoveBackground:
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

        self.hearts: List[Dict[str, Any]] = [
            {
                "x": random.uniform(20, INTERNAL_WIDTH - 20),
                "y": random.uniform(20, INTERNAL_HEIGHT - 20),
                "vy": random.uniform(-32.0, -14.0),
                "ph": random.uniform(0.0, math.pi * 2.0),
                "sc": random.choice([3, 4, 5, 7]),
                "alpha": random.randint(42, 95),
            }
            for _ in range(30)
        ]

    def update(self, dt: float):
        for h in self.hearts:
            h["ph"] += dt * 1.9
            h["y"] += h["vy"] * dt
            if h["y"] < -70:
                h["y"] = INTERNAL_HEIGHT + 60
                h["x"] = random.uniform(20, INTERNAL_WIDTH - 20)

    def pick_random_origin(self) -> Tuple[float, float]:
        h = random.choice(self.hearts)
        return (h["x"], h["y"])

    def draw(self, surface: pygame.Surface, danger_tint: float = 0.0):
        surface.blit(self.bg_surf, (0, 0))
        if danger_tint > 0.01:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((95, 12, 34, int(175 * danger_tint)))
            surface.blit(ov, (0, 0))
        for h in self.hearts:
            hs = get_heart_surf(h["sc"], CLR_WHITE).copy()
            hs.set_alpha(int(h["alpha"] * (0.78 + 0.22 * math.sin(h["ph"]))))
            surface.blit(hs, (int(h["x"] + math.sin(h["ph"]) * 12.0), int(h["y"])))


def draw_love_arena_floor(surface: pygame.Surface, floor_y: int, wall_y: int):
    # Цельная платформа во весь экран (как для боссфайта)
    r = pygame.Rect(0, floor_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - floor_y + 20)
    pygame.draw.rect(surface, CLR_LOVE_OUTLINE, r)
    inner = r.inflate(-6, -6)
    pygame.draw.rect(surface, CLR_LOVE_BODY, inner)
    pygame.draw.rect(surface, CLR_LOVE_CAP, (inner.x, inner.y, inner.w, 10))
    pygame.draw.rect(surface, CLR_LOVE_CAP_HI, (inner.x, inner.y, inner.w, 3))
    pygame.draw.rect(surface, CLR_LOVE_CAP_LO, (inner.x, inner.y + 9, inner.w, 2))
    for x in range(48, INTERNAL_WIDTH, 48):
        pygame.draw.line(surface, CLR_LOVE_SEAM, (x, inner.y + 12), (x, inner.bottom), 2)

    # Боковые барьеры-стенки арены
    for fx in (0, INTERNAL_WIDTH - 28):
        fr = pygame.Rect(fx, wall_y, 28, max(0, floor_y - wall_y))
        if fr.h > 4:
            pygame.draw.rect(surface, CLR_LOVE_OUTLINE, fr)
            pygame.draw.rect(surface, CLR_LOVE_BODY, fr.inflate(-4, -4))
            for py in range(fr.top + 10, fr.bottom - 10, 26):
                pygame.draw.rect(surface, CLR_LOVE_CAP, (fr.x + 5, py, fr.w - 10, 10))


class HeartProjectile:
    """Сердечко, вылетающее с фона (или падающее сверхбыстро) в игрока."""
    def __init__(self, x: float, y: float, vx: float, vy: float,
                 scale: int = 4, color: Tuple[int, int, int] = CLR_PINK,
                 telegraph_dur: float = 0.25):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.scale = scale
        self.color = color
        self.telegraph = telegraph_dur
        self.alive = True
        self.age = 0.0

    def update(self, dt: float):
        self.age += dt
        if self.telegraph > 0.0:
            self.telegraph -= dt
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-120 <= self.x <= INTERNAL_WIDTH + 120 and -120 <= self.y <= INTERNAL_HEIGHT + 120):
            self.alive = False

    def get_hitbox(self) -> pygame.Rect:
        hw = 4 * self.scale - 4
        hh = 3 * self.scale - 3
        return pygame.Rect(int(self.x - hw), int(self.y - hh), hw * 2, hh * 2)

    def draw(self, surface: pygame.Surface):
        hs = get_heart_surf(self.scale, self.color)
        if self.telegraph > 0.0:
            # Короткий вспыхнувший ореол на фоне перед вылетом
            rad = 6 * self.scale
            gs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*CLR_WHITE, 145), (rad + 4, rad + 4), rad, 3)
            surface.blit(gs, (int(self.x - rad - 4), int(self.y - rad - 4)))
        surface.blit(hs, hs.get_rect(center=(int(self.x), int(self.y))))


class HealingHeart:
    """Сердечко, которое летит от белой кошки в Speedy."""
    def __init__(self, x: float, y: float, target_pos: Tuple[float, float]):
        self.x = x
        self.y = y
        self.tx, self.ty = target_pos
        self.speed = random.uniform(210.0, 320.0)
        self.scale = random.choice([2, 3])
        self.color = random.choice([CLR_PINK, CLR_PINK_HI, CLR_WHITE])
        self.alive = True

    def update(self, dt: float) -> bool:
        dx = self.tx - self.x
        dy = self.ty - self.y
        d = math.hypot(dx, dy)
        if d < 18.0:
            self.alive = False
            return True  # долетело до Speedy
        self.x += (dx / d) * self.speed * dt
        self.y += (dy / d) * self.speed * dt
        return False

    def draw(self, surface: pygame.Surface):
        hs = get_heart_surf(self.scale, self.color)
        surface.blit(hs, hs.get_rect(center=(int(self.x), int(self.y))))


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


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 15-Й МИССИИ
# ==============================================================================
class Mission15Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = LoveBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.cat_frames = build_white_cat_frames()

        self.font_huge = load_font(48, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)

        # Фазы:
        # INTRO -> BUILD_ARENA -> MSG_START_DODGE -> WAVE_1 -> MSG_LOVE -> WAVE_2
        # -> MSG_NOIR -> KILL_RAIN -> CAT_SCENE -> HEARTS_TO_PLAYER -> TELEPORT_BACK -> ARENA_RETURN
        # + DEATH_ANIM (если умер раньше финального дождя)
        self.phase = "INTRO"
        self.retry_wave = "WAVE_1"
        self.audio.start_music()

        self.text_lines: List[Tuple[str, str]] = []
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = None

        # Арена (выезжает при сборке)
        self.target_floor_y = 590
        self.arena_floor_y = 740.0
        self.arena_wall_y = -280.0
        self.danger_tint = 0.0

        # Игрок Speedy
        self.px = INTERNAL_WIDTH / 2.0 - 19.0
        self.py = float(self.target_floor_y) - 48.0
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

        # Атаки сердечками
        self.wave_timer = 0.0
        self.wave_duration = 9.5
        self.spawn_cd = 0.0
        self.hearts_proj: List[HeartProjectile] = []

        # Сцена с белой кошкой
        self.cat_floor_y = 540
        self.cat_px = 500.0
        self.cat_x = 710.0
        self.cat_alpha = 0.0
        self.cat_lines = [
            ("cat", "прасти миня... эта как будто была ни я... как бутда мной кто то управляит..."),
            ("self", "Нуар."),
            ("cat", "ааа этат пид#р??? ну такда понила..."),
            ("cat", "ну вобщим я тибя лав <3"),
        ]
        self.heal_hearts: List[HealingHeart] = []
        self.heal_spawn_t = 0.0
        self.phase_timer = 0.0
        self.tp_timer = 0.0

        # Обычная смерть (до сюжетного дождя)
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        self._start_text("INTRO", [
            ("прадолжим.!", "love"),
            ("ща пагодь минутку арену сделаю...", "love"),
        ], self._start_build_arena)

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

    # --------------------------------------------------------------------------
    # ПЕРЕХОДЫ ФАЗ
    # --------------------------------------------------------------------------
    def _start_text(self, phase: str, lines: List[Tuple[str, str]], next_fn):
        self.phase = phase
        self.text_lines = lines
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = next_fn

    def _start_build_arena(self):
        self.phase = "BUILD_ARENA"
        self.phase_timer = 0.0
        self.arena_floor_y = 740.0
        self.arena_wall_y = -260.0
        self.audio.play("arena_slam")
        self._trigger_shake(0.32, 7.0)

    def _start_msg_dodge(self):
        self._start_text("MSG_START_DODGE", [
            ("типерь укланяйся от моих сердечек (ты не любишь миня)", "love"),
        ], lambda: self._start_wave("WAVE_1", 9.5))

    def _start_wave(self, wave_name: str, dur: float):
        self.phase = wave_name
        self.retry_wave = wave_name
        self.wave_timer = 0.0
        self.wave_duration = dur
        self.spawn_cd = 0.20
        self.hearts_proj.clear()
        self.hp = self.max_hp
        self.invuln_t = 0.0
        self.danger_tint = 0.0
        self.is_dashing = False
        self.dash_cd = 0.0
        self.dash_trails.clear()
        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = float(self.target_floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.on_ground = True
        self.audio.start_music()

    def _start_msg_love(self):
        self.hearts_proj.clear()
        self._start_text("MSG_LOVE", [
            ("узрииии моя любовь1!!!!11", "love"),
        ], lambda: self._start_wave("WAVE_2", 8.5))

    def _start_msg_noir(self):
        self.hearts_proj.clear()
        self._start_text("MSG_NOIR", [
            ("а еще нуар прасил передать тебе!!!", "love"),
            ("Ты сдохнешь.", "scary"),
        ], self._start_kill_rain)

    def _start_kill_rain(self):
        self.phase = "KILL_RAIN"
        self.phase_timer = 0.0
        self.spawn_cd = 0.02
        self.hearts_proj.clear()
        self._trigger_shake(0.35, 10.0)

    def _start_cat_scene(self):
        self.audio.stop_music()
        self.hearts_proj.clear()
        self.phase = "CAT_SCENE"
        self.cat_alpha = 0.0
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.phase_timer = 0.0
        self.heal_hearts.clear()

    def _start_hearts_to_player(self):
        self.phase = "HEARTS_TO_PLAYER"
        self.phase_timer = 0.0
        self.heal_spawn_t = 0.0
        self.heal_hearts.clear()

    def _start_teleport_back(self):
        self.phase = "TELEPORT_BACK"
        self.tp_timer = 0.0
        self.audio.play("teleport")
        self._trigger_shake(0.24, 6.0)
        for _ in range(36):
            self.particles.append(Particle(
                self.cat_px + 19.0 + random.uniform(-22, 22),
                self.cat_floor_y - 24.0 + random.uniform(-24, 24),
                random.uniform(-120, 120), random.uniform(-340, -60),
                random.choice([CLR_PINK, CLR_PINK_HI, CLR_WHITE]), 0.70, 5.0
            ))

    def _start_arena_return(self):
        self.phase = "ARENA_RETURN"
        self.phase_timer = 0.0
        self.danger_tint = 0.0
        self.arena_floor_y = float(self.target_floor_y)
        self.arena_wall_y = float(self.target_floor_y - 260)
        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = float(self.target_floor_y) - self.ph
        self.hearts_proj.clear()

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self.hearts_proj.clear()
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

                if self.phase in ("INTRO", "MSG_START_DODGE", "MSG_LOVE", "MSG_NOIR") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_text()
                elif self.phase == "CAT_SCENE" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_cat_dialogue()
                elif self.phase in ("WAVE_1", "WAVE_2") and event.key in (pygame.K_q, pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self._try_dash()
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_wave(self.retry_wave, 9.5 if self.retry_wave == "WAVE_1" else 8.5)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO", "MSG_START_DODGE", "MSG_LOVE", "MSG_NOIR"):
                    self._advance_text()
                elif self.phase == "CAT_SCENE":
                    self._advance_cat_dialogue()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_wave(self.retry_wave, 9.5 if self.retry_wave == "WAVE_1" else 8.5)

    def _advance_text(self):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt, style = self.text_lines[self.dlg_idx]
        if style == "scary" and self.dlg_char < len(txt):
            return
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.text_lines) and self.dlg_next_fn:
                self.dlg_next_fn()

    def _advance_cat_dialogue(self):
        if self.cat_alpha < 200 or self.dlg_idx >= len(self.cat_lines):
            return
        _, txt = self.cat_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.cat_lines):
                self._start_hearts_to_player()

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

        if self.phase in ("INTRO", "MSG_START_DODGE", "MSG_LOVE", "MSG_NOIR"):
            self._update_text(dt)
        elif self.phase == "BUILD_ARENA":
            self.phase_timer += dt
            u = min(1.0, self.phase_timer / 1.1)
            ease = 1.0 - (1.0 - u) ** 3
            self.arena_floor_y = 740.0 + (self.target_floor_y - 740.0) * ease
            self.arena_wall_y = -260.0 + (self.target_floor_y - 260.0 + 260.0) * ease
            if self.phase_timer >= 1.25:
                self.arena_floor_y = float(self.target_floor_y)
                self.arena_wall_y = float(self.target_floor_y - 260)
                self._start_msg_dodge()
        elif self.phase in ("WAVE_1", "WAVE_2"):
            self._update_wave(dt)
        elif self.phase == "KILL_RAIN":
            self._update_kill_rain(dt)
        elif self.phase == "CAT_SCENE":
            self._update_cat_scene(dt)
        elif self.phase == "HEARTS_TO_PLAYER":
            self._update_hearts_to_player(dt)
        elif self.phase == "TELEPORT_BACK":
            self.tp_timer += dt
            if self.tp_timer >= 1.0:
                self._start_arena_return()
        elif self.phase == "ARENA_RETURN":
            self.phase_timer += dt
            if self.phase_timer >= 1.35:
                self.completed = True
                self.running = False
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_text(self, dt: float):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt, style = self.text_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            delay = 0.095 if style == "scary" else 0.032
            if self.dlg_timer >= delay:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if style == "scary":
                    if txt[self.dlg_char - 1] != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.18, 6.0)
                elif self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "scary":
                self._trigger_shake(0.10, 8.0)
            self.dlg_pause += dt
            if self.dlg_pause >= (1.15 if style == "scary" else 1.55):
                self._advance_text()

    def _move_player(self, dt: float):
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

        self.px = max(30.0, min(INTERNAL_WIDTH - 30.0 - self.pw, self.px + self.pvx * dt))
        self.py += self.pvy * dt
        if self.py + self.ph >= self.target_floor_y:
            was_air = not self.on_ground
            self.py = float(self.target_floor_y) - self.ph
            self.pvy = 0.0
            self.on_ground = True
            if was_air:
                self.audio.play("land")

    def _tick_trail(self, t: Dict[str, Any], dt: float) -> bool:
        t["life"] -= dt
        return t["life"] > 0

    def _damage_player(self):
        if self.invuln_t > 0.0 or self.is_dashing:
            return
        self.hp -= 1
        self.invuln_t = 0.85
        self.audio.play("hit")
        self._trigger_shake(0.24, 9.0)
        if self.hp <= 0:
            self._trigger_death()

    def _update_wave(self, dt: float):
        self.wave_timer += dt
        self._move_player(dt)

        self.spawn_cd -= dt
        if self.spawn_cd <= 0.0 and self.wave_timer < self.wave_duration - 1.2:
            pcx, pcy = self.px + self.pw / 2.0, self.py + self.ph / 2.0
            cnt = 1 if self.phase == "WAVE_1" else (2 if random.random() < 0.55 else 1)
            for _ in range(cnt):
                # Сердца вылетают прямо с позиций сердечек на фоне!
                ox, oy = self.bg.pick_random_origin()
                while oy > self.target_floor_y - 110.0:
                    ox, oy = self.bg.pick_random_origin()
                dx, dy = pcx - ox, pcy - oy
                d = max(1.0, math.hypot(dx, dy))
                spd = random.uniform(410.0, 520.0) if self.phase == "WAVE_1" else random.uniform(540.0, 680.0)
                self.hearts_proj.append(HeartProjectile(
                    ox, oy, (dx / d) * spd, (dy / d) * spd,
                    scale=4, color=random.choice([CLR_PINK, CLR_RED]),
                    telegraph_dur=0.34 if self.phase == "WAVE_1" else 0.24
                ))
            self.audio.play("shoot")
            self.spawn_cd = random.uniform(0.55, 0.78) if self.phase == "WAVE_1" else random.uniform(0.32, 0.46)

        p_hit = pygame.Rect(int(self.px + 6), int(self.py + 6), int(self.pw - 12), int(self.ph - 8))
        kept: List[HeartProjectile] = []
        for h in self.hearts_proj:
            h.update(dt)
            if not h.alive:
                continue
            if h.telegraph <= 0.0 and p_hit.colliderect(h.get_hitbox()):
                self._damage_player()
                if self.phase == "DEATH_ANIM":
                    return
                continue
            kept.append(h)
        self.hearts_proj = kept

        if self.wave_timer >= self.wave_duration and len(self.hearts_proj) == 0:
            if self.phase == "WAVE_1":
                self._start_msg_love()
            else:
                self._start_msg_noir()

    def _update_kill_rain(self, dt: float):
        """Сверхбыстрый дождь сердец, который неизбежно убивает игрока."""
        self.phase_timer += dt
        self.danger_tint = min(1.0, self.phase_timer * 1.1)
        self._move_player(dt)

        self.spawn_cd -= dt
        if self.spawn_cd <= 0.0:
            pcx = self.px + self.pw / 2.0
            for i in range(4):
                bx = (pcx + random.uniform(-90, 90)) if i == 0 else random.uniform(30, INTERNAL_WIDTH - 30)
                self.hearts_proj.append(HeartProjectile(
                    bx, -40.0 - random.uniform(0, 60),
                    random.uniform(-40, 40), random.uniform(980.0, 1340.0),
                    scale=random.choice([4, 5, 6]), color=CLR_RED if i % 2 == 0 else CLR_PINK,
                    telegraph_dur=0.0
                ))
            self.spawn_cd = 0.055

        p_hit = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        kept: List[HeartProjectile] = []
        for h in self.hearts_proj:
            h.update(dt)
            if not h.alive:
                continue
            if p_hit.colliderect(h.get_hitbox()) or self.phase_timer >= 2.2:
                self.audio.play("hit")
                self._trigger_shake(0.35, 14.0)
                self._start_cat_scene()
                return
            kept.append(h)
        self.hearts_proj = kept

    def _update_cat_scene(self, dt: float):
        self.phase_timer += dt
        if self.cat_alpha < 255.0:
            self.cat_alpha = min(255.0, self.cat_alpha + 260.0 * dt)
            return

        if self.dlg_idx >= len(self.cat_lines):
            return
        who, txt = self.cat_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.034:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type_cat" if who == "cat" else "type")
        else:
            self.dlg_pause += dt
            if self.dlg_pause >= (1.65 if len(txt) < 40 else 2.25):
                self._advance_cat_dialogue()

    def _update_hearts_to_player(self, dt: float):
        self.phase_timer += dt
        self.heal_spawn_t -= dt
        if self.phase_timer < 1.35 and self.heal_spawn_t <= 0.0:
            self.heal_spawn_t = 0.11
            self.heal_hearts.append(HealingHeart(
                self.cat_x + 24.0 + random.uniform(-16, 16),
                self.cat_floor_y - 24.0 + random.uniform(-20, 12),
                (self.cat_px + 19.0, self.cat_floor_y - 24.0)
            ))

        kept: List[HealingHeart] = []
        for hh in self.heal_hearts:
            arrived = hh.update(dt)
            if arrived:
                self.audio.play("heart_heal")
                for _ in range(6):
                    self.particles.append(Particle(
                        self.cat_px + 19.0, self.cat_floor_y - 24.0,
                        random.uniform(-90, 90), random.uniform(-110, 20),
                        random.choice([CLR_PINK, CLR_PINK_HI, CLR_WHITE]), 0.42, 4.0
                    ))
            else:
                kept.append(hh)
        self.heal_hearts = kept

        if self.phase_timer >= 1.9 and len(self.heal_hearts) == 0:
            self._start_teleport_back()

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
        self.canvas.fill(CLR_BLACK)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase in ("CAT_SCENE", "HEARTS_TO_PLAYER", "TELEPORT_BACK"):
            self._draw_cat_scene(ox, oy)
        elif self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)
        else:
            self._draw_love_arena(ox, oy)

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

    def _draw_love_arena(self, ox: int, oy: int):
        self.bg.draw(self.canvas, danger_tint=self.danger_tint)

        if self.phase != "INTRO":
            draw_love_arena_floor(self.canvas, int(self.arena_floor_y + oy), int(self.arena_wall_y + oy))

        for h in self.hearts_proj:
            h.draw(self.canvas)

        for t in self.dash_trails:
            a = int(185 * (t["life"] / t["max_life"]))
            ts = pygame.Surface((26, 34), pygame.SRCALPHA)
            ts.fill((*CLR_CYAN, a))
            self.canvas.blit(ts, (int(t["x"] - 13), int(t["y"] - 17)))

        if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        for p in self.particles:
            p.draw(self.canvas)

        if self.phase in ("INTRO", "MSG_START_DODGE", "MSG_LOVE", "MSG_NOIR") and self.dlg_idx < len(self.text_lines):
            txt, style = self.text_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            lines = wrap_text(shown, self.font_huge if style == "scary" else self.font_head, INTERNAL_WIDTH - 140)
            col = CLR_RED if style == "scary" else CLR_LOVE_TEXT
            shd = CLR_RED_DARK if style == "scary" else CLR_WHITE
            lh = (self.font_huge if style == "scary" else self.font_head).get_height() + 8
            for i, ln in enumerate(lines):
                draw_text(self.canvas, self.font_huge if style == "scary" else self.font_head,
                          ln, col, center=(INTERNAL_WIDTH // 2 + ox, 200 + i * lh + oy), shadow_col=shd, shadow_off=2)

        if self.phase in ("WAVE_1", "WAVE_2"):
            for i in range(self.max_hp):
                hr = pygame.Rect(24 + i * 32, 20, 24, 18)
                pygame.draw.rect(self.canvas, CLR_LOVE_OUTLINE, hr)
                pygame.draw.rect(self.canvas, CLR_PINK if i < self.hp else (238, 210, 228), hr.inflate(-4, -4))

        if self.phase == "ARENA_RETURN":
            if self.phase_timer < 0.45:
                fa = int((1.0 - self.phase_timer / 0.45) * 255)
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((255, 220, 240, fa))
                self.canvas.blit(ov, (0, 0))
            elif self.phase_timer > 0.85:
                fa = int(min(255, ((self.phase_timer - 0.85) / 0.50) * 255))
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((0, 0, 0, fa))
                self.canvas.blit(ov, (0, 0))

    def _draw_cat_scene(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)

        # Speedy стоит на чёрном экране
        sp_y = self.cat_floor_y - 48 + oy
        if self.phase == "TELEPORT_BACK":
            p = min(1.0, self.tp_timer / 1.0)
            env = math.sin(p * math.pi)
            bw = max(4, int(56 * env))
            cx = int(self.cat_px + 19 + ox)
            cy = int(sp_y + 24)
            col_s = pygame.Surface((bw + 24, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(col_s, (*CLR_PINK, int(130 * env)), (6, 0, bw + 12, INTERNAL_HEIGHT))
            pygame.draw.rect(col_s, (*CLR_WHITE, int(230 * env)), (12, 0, bw, INTERNAL_HEIGHT))
            self.canvas.blit(col_s, (cx - (bw + 24) // 2, 0))

            ratio = max(0.05, 1.0 - p)
            sw = max(2, int(self.player_sprite.get_width() * ratio))
            sh = max(2, int(self.player_sprite.get_height() * (1.0 + p * 0.9)))
            sc = pygame.transform.scale(self.player_sprite, (sw, sh))
            sc.set_alpha(int(255 * ratio))
            self.canvas.blit(sc, sc.get_rect(center=(cx, cy)))
        else:
            self.canvas.blit(self.player_sprite, (int(self.cat_px + ox), sp_y))

        # Одноцветная белая кошка
        cat_sp = self.cat_frames[int(time.time() * 3.0) % len(self.cat_frames)].copy()
        cat_sp.set_alpha(int(self.cat_alpha))
        self.canvas.blit(cat_sp, (int(self.cat_x + ox), self.cat_floor_y - cat_sp.get_height() + oy))

        # Летящие сердечки от кошки в Speedy
        for hh in self.heal_hearts:
            hh.draw(self.canvas)

        for p in self.particles:
            p.draw(self.canvas)

        if self.phase == "CAT_SCENE" and self.cat_alpha >= 200 and self.dlg_idx < len(self.cat_lines):
            who, txt = self.cat_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            if who == "cat":
                draw_wrapped_above(self.canvas, self.font_sub, shown, CLR_WHITE,
                                   int(self.cat_x + 24), int(self.cat_floor_y - 72), max_w=460)
            else:
                draw_wrapped_above(self.canvas, self.font_sub, shown, CLR_CYAN,
                                   int(self.cat_px + 19), int(self.cat_floor_y - 72), max_w=320)

        if self.phase == "TELEPORT_BACK" and self.tp_timer > 0.65:
            fa = int(min(255, ((self.tp_timer - 0.65) / 0.35) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 220, 240, fa))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 15")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission15Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()