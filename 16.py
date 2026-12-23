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

# Любовное Измерение (розово-сиреневая палитра из 14–15 миссий)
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
CLR_RED          = (236, 38, 56)
CLR_AMBER        = (252, 204, 58)
CLR_GOLD         = (255, 212, 56)
CLR_GOLD_HI      = (255, 248, 178)
CLR_GOLD_DARK    = (184, 118, 22)
CLR_CYAN         = (72, 222, 248)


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
    pygame.draw.rect(small, CLR_CYAN, (4, 3, 11, 18))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
    return pygame.transform.scale(small, (38, 48))


# ==============================================================================
# ШРИФТЫ И ТЕКСТ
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


def dist_point_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    lsq = dx * dx + dy * dy
    if lsq <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / lsq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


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
        rng = random.Random(1616)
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

    def _make_gold_chord(self) -> bytes:
        rate = 22050
        dur = 1.1
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        for i in range(n):
            t = i / n
            env = min(1.0, t * 14.0) * ((1.0 - t) ** 1.3)
            s = i / rate
            w = (
                0.36 * math.sin(2 * math.pi * 523.25 * s) +
                0.30 * math.sin(2 * math.pi * 659.25 * s) +
                0.28 * math.sin(2 * math.pi * 783.99 * s) +
                0.24 * math.sin(2 * math.pi * 1046.5 * s)
            )
            val = int(max(-32767, min(32767, 0.28 * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(640, 760, 0.022, 0.09, False)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["ak_shot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 72, 0.09, 0.22, True, noise=True)))
        self.sfx["target_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 1080, 0.16, 0.26, True)))
        self.sfx["sphere_drop"] = pygame.mixer.Sound(io.BytesIO(self._make_gold_chord()))
        self.sfx["teleport"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(340, 1380, 0.65, 0.28, True)))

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
            "sound16m.mp3", os.path.join("Assets", "sound16m.mp3"), os.path.join("Assets", "sounds", "sound16m.mp3"),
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
# ВИЗУАЛ: ФОН, АРЕНА, AK-47, МИШЕНИ, ПУЛИ, ЧАСТИЦЫ И ЗОЛОТАЯ СФЕРА
# ==============================================================================
_HEART_CACHE: Dict[int, pygame.Surface] = {}


def get_white_heart(scale: int) -> pygame.Surface:
    if scale in _HEART_CACHE:
        return _HEART_CACHE[scale]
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
    _HEART_CACHE[scale] = scaled
    return scaled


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
                "vy": random.uniform(-30.0, -14.0),
                "ph": random.uniform(0.0, math.pi * 2.0),
                "sc": random.choice([3, 4, 5, 7]),
                "alpha": random.randint(42, 92),
            }
            for _ in range(30)
        ]

    def update(self, dt: float):
        for h in self.hearts:
            h["ph"] += dt * 1.8
            h["y"] += h["vy"] * dt
            if h["y"] < -70:
                h["y"] = INTERNAL_HEIGHT + 60
                h["x"] = random.uniform(20, INTERNAL_WIDTH - 20)

    def draw(self, surface: pygame.Surface):
        surface.blit(self.bg_surf, (0, 0))
        for h in self.hearts:
            hs = get_white_heart(h["sc"]).copy()
            hs.set_alpha(int(h["alpha"] * (0.78 + 0.22 * math.sin(h["ph"]))))
            surface.blit(hs, (int(h["x"] + math.sin(h["ph"]) * 12.0), int(h["y"])))


def draw_love_arena_floor(surface: pygame.Surface, floor_y: int):
    r = pygame.Rect(0, floor_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - floor_y + 20)
    pygame.draw.rect(surface, CLR_LOVE_OUTLINE, r)
    inner = r.inflate(-6, -6)
    pygame.draw.rect(surface, CLR_LOVE_BODY, inner)
    pygame.draw.rect(surface, CLR_LOVE_CAP, (inner.x, inner.y, inner.w, 10))
    pygame.draw.rect(surface, CLR_LOVE_CAP_HI, (inner.x, inner.y, inner.w, 3))
    pygame.draw.rect(surface, CLR_LOVE_CAP_LO, (inner.x, inner.y + 9, inner.w, 2))
    for x in range(48, INTERNAL_WIDTH, 48):
        pygame.draw.line(surface, CLR_LOVE_SEAM, (x, inner.y + 12), (x, inner.bottom), 2)

    for fx in (0, INTERNAL_WIDTH - 28):
        fr = pygame.Rect(fx, floor_y - 260, 28, 260)
        pygame.draw.rect(surface, CLR_LOVE_OUTLINE, fr)
        pygame.draw.rect(surface, CLR_LOVE_BODY, fr.inflate(-4, -4))
        for py in range(fr.top + 10, fr.bottom - 10, 26):
            pygame.draw.rect(surface, CLR_LOVE_CAP, (fr.x + 5, py, fr.w - 10, 10))


def create_ak47_surface() -> pygame.Surface:
    s = pygame.Surface((24, 10), pygame.SRCALPHA)
    WOOD = (162, 96, 42)
    WOOD_HI = (198, 128, 66)
    METAL = (56, 62, 74)
    METAL_HI = (102, 110, 126)

    pygame.draw.rect(s, CLR_INK, (0, 2, 6, 5))
    pygame.draw.rect(s, WOOD, (1, 3, 4, 3))
    pygame.draw.rect(s, WOOD_HI, (1, 3, 4, 1))
    pygame.draw.rect(s, CLR_INK, (5, 1, 9, 5))
    pygame.draw.rect(s, METAL, (6, 2, 7, 3))
    pygame.draw.rect(s, METAL_HI, (6, 2, 7, 1))
    pygame.draw.rect(s, CLR_INK, (6, 5, 3, 4))
    pygame.draw.rect(s, WOOD, (7, 6, 1, 2))
    pygame.draw.rect(s, CLR_INK, (10, 5, 3, 3))
    pygame.draw.rect(s, CLR_INK, (11, 7, 3, 3))
    pygame.draw.rect(s, (132, 74, 34), (11, 6, 1, 2))
    pygame.draw.rect(s, (132, 74, 34), (12, 8, 1, 1))
    pygame.draw.rect(s, CLR_INK, (13, 1, 5, 4))
    pygame.draw.rect(s, WOOD, (14, 2, 3, 2))
    pygame.draw.rect(s, WOOD_HI, (14, 2, 3, 1))
    pygame.draw.rect(s, CLR_INK, (17, 1, 7, 3))
    pygame.draw.rect(s, METAL_HI, (18, 2, 5, 1))
    pygame.draw.rect(s, CLR_INK, (21, 0, 2, 2))
    return pygame.transform.scale(s, (50, 22))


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


class Bullet:
    def __init__(self, x: float, y: float, tx: float, ty: float):
        self.x = x
        self.y = y
        self.prev_x = x
        self.prev_y = y
        dx, dy = tx - x, ty - y
        d = max(1.0, math.hypot(dx, dy))
        spd = 1320.0
        self.vx = (dx / d) * spd
        self.vy = (dy / d) * spd
        self.life = 1.1

    def update(self, dt: float) -> bool:
        self.prev_x, self.prev_y = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0 and -60 <= self.x <= INTERNAL_WIDTH + 60 and -60 <= self.y <= INTERNAL_HEIGHT + 60

    def draw(self, surface: pygame.Surface):
        ang = math.atan2(self.vy, self.vx)
        x2 = self.x - math.cos(ang) * 16
        y2 = self.y - math.sin(ang) * 16
        pygame.draw.line(surface, CLR_INK, (int(self.x), int(self.y)), (int(x2), int(y2)), 7)
        pygame.draw.line(surface, CLR_AMBER, (int(self.x), int(self.y)), (int(x2), int(y2)), 3)


class ShootingTarget:
    """Мишень с концентрическими кольцами и плавным покачиванием."""
    def __init__(self, x: float, y: float, radius: int = 30, amp_x: float = 0.0, amp_y: float = 12.0, spd: float = 2.0):
        self.base_x = x
        self.base_y = y
        self.x = x
        self.y = y
        self.radius = radius
        self.amp_x = amp_x
        self.amp_y = amp_y
        self.spd = spd
        self.phase = random.uniform(0.0, math.pi * 2.0)
        self.pop_t = 0.0
        self.alive = True

    def update(self, dt: float):
        self.pop_t += dt
        self.phase += dt * self.spd
        self.x = self.base_x + math.sin(self.phase) * self.amp_x
        self.y = self.base_y + math.cos(self.phase * 1.2) * self.amp_y

    def draw(self, surface: pygame.Surface):
        sc = min(1.0, self.pop_t / 0.22)
        r = max(4, int(self.radius * sc))
        ix, iy = int(self.x), int(self.y)
        pygame.draw.circle(surface, CLR_LOVE_OUTLINE, (ix, iy), r + 3)
        pygame.draw.circle(surface, CLR_WHITE, (ix, iy), r)
        pygame.draw.circle(surface, CLR_PINK, (ix, iy), max(3, int(r * 0.72)))
        pygame.draw.circle(surface, CLR_WHITE, (ix, iy), max(2, int(r * 0.44)))
        pygame.draw.circle(surface, CLR_RED, (ix, iy), max(2, int(r * 0.22)))


def draw_golden_sphere(surface: pygame.Surface, cx: float, cy: float, radius: int, t: float):
    """Сакральная золотая сфера телепортации в Царские Покои."""
    ix, iy = int(cx), int(cy)

    # Расходящиеся золотые кольца-аура
    for k in range(2):
        rr = int(radius + 14 + ((t * 46.0 + k * 24.0) % 48.0))
        aa = max(0, int(145 * (1.0 - (rr - radius - 14) / 48.0)))
        gs = pygame.Surface((rr * 2 + 8, rr * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(gs, (*CLR_GOLD_HI, aa), (rr + 4, rr + 4), rr, 3)
        surface.blit(gs, (ix - rr - 4, iy - rr - 4))

    # Мягкое сияние
    aura_r = radius + 20
    au = pygame.Surface((aura_r * 2 + 8, aura_r * 2 + 8), pygame.SRCALPHA)
    pygame.draw.circle(au, (*CLR_GOLD, 95), (aura_r + 4, aura_r + 4), aura_r)
    surface.blit(au, (ix - aura_r - 4, iy - aura_r - 4))

    # Сама золотая сфера
    pygame.draw.circle(surface, CLR_GOLD_DARK, (ix, iy), radius + 3)
    pygame.draw.circle(surface, CLR_GOLD, (ix, iy), radius)
    pygame.draw.circle(surface, CLR_GOLD_HI, (ix - radius // 3, iy - radius // 3), max(4, radius // 2))
    pygame.draw.circle(surface, CLR_WHITE, (ix - radius // 3 - 2, iy - radius // 3 - 2), max(2, radius // 5))

    # Вращающиеся золотые искорки вокруг сферы
    for k in range(4):
        ang = t * 2.8 + k * (math.pi * 0.5)
        sx = int(ix + math.cos(ang) * (radius + 18))
        sy = int(iy + math.sin(ang) * (radius + 12))
        pygame.draw.rect(surface, CLR_WHITE, (sx - 3, sy - 3, 6, 6))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 16-Й МИССИИ
# ==============================================================================
class Mission16Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = LoveBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.ak47_img = create_ak47_surface()

        self.font_head = load_font(28, bold=True, mono=False)
        self.font_mono = load_font(20, bold=True, mono=True)

        self.floor_y = 590
        self.scene_t = 0.0

        # Фазы: INTRO -> SHOOT_TARGETS -> OUTRO_TEXT -> SPHERE_DROP -> SPHERE_WAIT -> TELEPORT_OUT
        self.phase = "INTRO"
        self.audio.start_music()

        self.intro_lines = [
            "ну что? прадолжим?",
            "кароч, твая задача стрелять па маим мишеням.",
            "удачки!",
        ]
        self.outro_lines = [
            "маладчина! кстаааа, я тя ща отпущу, но я скажу где есть нуар!!!",
            "нуар сейчас в царских пакоях, они тут па саседству.",
            "я дам тебе сакраввенный сфера для телепорта туда!!!",
        ]
        self.text_lines = self.intro_lines
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = self._start_shooting

        # Игрок Speedy
        self.px = INTERNAL_WIDTH / 2.0 - 19.0
        self.py = float(self.floor_y) - 48.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 38.0
        self.ph = 48.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buf = 0.0

        # АК-47
        self.has_ak = False
        self.aim_angle = 0.0
        self.shoot_cd = 0.0
        self.recoil_t = 0.0
        self.muzzle_t = 0.0
        self.bullets: List[Bullet] = []

        # Мишени (3 волны по 4 мишени = 12 целей)
        self.target_waves: List[List[ShootingTarget]] = []
        self.wave_idx = 0
        self.targets: List[ShootingTarget] = []
        self.total_targets = 12
        self.hits_done = 0

        # Золотая сфера телепортации в Царские Покои
        self.sphere_x = INTERNAL_WIDTH * 0.72
        self.sphere_y = -60.0
        self.sphere_vy = 0.0
        self.sphere_radius = 28
        self.sphere_landed = False
        self.tp_timer = 0.0

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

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

    def _build_target_waves(self) -> List[List[ShootingTarget]]:
        w1 = [
            ShootingTarget(240, 260, 32, 0, 12, 1.8),
            ShootingTarget(520, 190, 32, 0, 14, 2.1),
            ShootingTarget(790, 210, 32, 0, 12, 1.9),
            ShootingTarget(1040, 280, 32, 0, 14, 2.0),
        ]
        w2 = [
            ShootingTarget(250, 240, 28, 55, 16, 2.3),
            ShootingTarget(640, 175, 28, 85, 14, 2.6),
            ShootingTarget(1010, 240, 28, 55, 16, 2.3),
            ShootingTarget(440, 340, 28, 40, 18, 2.4),
        ]
        w3 = [
            ShootingTarget(230, 195, 25, 65, 22, 2.9),
            ShootingTarget(520, 310, 25, 70, 20, 3.1),
            ShootingTarget(790, 200, 25, 70, 22, 3.0),
            ShootingTarget(1040, 325, 25, 60, 20, 2.8),
        ]
        return [w1, w2, w3]

    # --------------------------------------------------------------------------
    # ПЕРЕХОДЫ ФАЗ
    # --------------------------------------------------------------------------
    def _start_shooting(self):
        self.phase = "SHOOT_TARGETS"
        self.has_ak = True
        self.target_waves = self._build_target_waves()
        self.wave_idx = 0
        self.targets = self.target_waves[0]
        self.total_targets = sum(len(w) for w in self.target_waves)
        self.hits_done = 0
        self.bullets.clear()
        self.audio.play("type")

    def _start_outro_text(self):
        self.phase = "OUTRO_TEXT"
        self.has_ak = False
        self.bullets.clear()
        self.text_lines = self.outro_lines
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = self._start_sphere_drop

    def _start_sphere_drop(self):
        self.phase = "SPHERE_DROP"
        # Роняем сферу в стороне от игрока, чтобы он сам подошёл и коснулся её
        if self.px + 19.0 < INTERNAL_WIDTH * 0.5:
            self.sphere_x = INTERNAL_WIDTH * 0.72
        else:
            self.sphere_x = INTERNAL_WIDTH * 0.28
        self.sphere_y = -60.0
        self.sphere_vy = 140.0
        self.sphere_landed = False
        self.audio.play("sphere_drop")

    def _start_teleport_out(self):
        self.phase = "TELEPORT_OUT"
        self.tp_timer = 0.0
        self.audio.fadeout_music(1100)
        self.audio.play("teleport")
        self._trigger_shake(0.32, 9.0)
        cx, cy = self.px + self.pw / 2.0, self.py + self.ph / 2.0
        for _ in range(52):
            ang = random.random() * math.pi * 2
            spd = random.uniform(70, 340)
            self.particles.append(Particle(
                cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 110.0,
                random.choice([CLR_GOLD, CLR_GOLD_HI, CLR_WHITE]), 0.85, 6.0
            ))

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
                if self.phase in ("INTRO", "OUTRO_TEXT") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_text()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase in ("INTRO", "OUTRO_TEXT"):
                    self._advance_text()

    def _advance_text(self):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt = self.text_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.text_lines) and self.dlg_next_fn:
                self.dlg_next_fn()

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        self.scene_t += dt
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.bg.update(dt)

        if self.phase in ("INTRO", "OUTRO_TEXT"):
            self._update_text(dt)
        elif self.phase == "SHOOT_TARGETS":
            self._move_player(dt)
            self._update_shooting(dt)
        elif self.phase in ("SPHERE_DROP", "SPHERE_WAIT"):
            self._move_player(dt)
            self._update_sphere(dt)
        elif self.phase == "TELEPORT_OUT":
            self.tp_timer += dt
            if self.tp_timer >= 1.25:
                self.completed = True
                self.running = False

    def _update_text(self, dt: float):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt = self.text_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.032:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.dlg_pause += dt
            if self.dlg_pause >= (1.85 if len(txt) > 42 else 1.35):
                self._advance_text()

    def _move_player(self, dt: float):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * BASE_SPEED * 1.15
        rate = BASE_ACCEL * 1.2 if move_axis != 0 else BASE_ACCEL * 1.6
        if move_axis != 0 and not self.has_ak:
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

        if self.jump_buf > 0.0 and self.coyote > 0.0:
            self.pvy = -BASE_JUMP * 1.02
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px = max(30.0, min(INTERNAL_WIDTH - 30.0 - self.pw, self.px + self.pvx * dt))
        self.py += self.pvy * dt
        if self.py + self.ph >= self.floor_y:
            was_air = not self.on_ground
            self.py = float(self.floor_y) - self.ph
            self.pvy = 0.0
            self.on_ground = True
            if was_air:
                self.audio.play("land")

    def _update_shooting(self, dt: float):
        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.recoil_t > 0:
            self.recoil_t = max(0.0, self.recoil_t - dt)
        if self.muzzle_t > 0:
            self.muzzle_t = max(0.0, self.muzzle_t - dt)

        for tg in self.targets:
            if tg.alive:
                tg.update(dt)

        gun_x = self.px + self.pw / 2.0
        gun_y = self.py + 26.0
        mx, my = self._get_logical_mouse_pos()
        keys = pygame.key.get_pressed()
        mouse_down = pygame.mouse.get_pressed()[0]
        key_fire = keys[pygame.K_f] or keys[pygame.K_e]

        if key_fire and not mouse_down:
            alive = [t for t in self.targets if t.alive]
            if alive:
                nearest = min(alive, key=lambda t: math.hypot(t.x - gun_x, t.y - gun_y))
                tx, ty = nearest.x, nearest.y
            else:
                tx, ty = float(mx), float(my)
        else:
            tx, ty = float(mx), float(my)

        self.aim_angle = math.atan2(ty - gun_y, tx - gun_x)
        self.facing_right = (abs(self.aim_angle) <= math.pi / 2)

        if (mouse_down or key_fire) and self.shoot_cd <= 0.0:
            self.shoot_cd = 0.14
            self.recoil_t = 0.07
            self.muzzle_t = 0.045
            self.audio.play("ak_shot")
            bx = gun_x + math.cos(self.aim_angle) * 30.0
            by = gun_y + math.sin(self.aim_angle) * 30.0
            self.bullets.append(Bullet(bx, by, tx, ty))
            self.particles.append(Particle(
                gun_x, gun_y,
                -math.cos(self.aim_angle) * random.uniform(60, 110),
                random.uniform(-140, -80),
                CLR_AMBER, 0.36, 4.0, gravity=520.0
            ))

        kept_bullets: List[Bullet] = []
        for b in self.bullets:
            if not b.update(dt):
                continue
            hit = False
            for tg in self.targets:
                if not tg.alive:
                    continue
                if dist_point_to_segment(tg.x, tg.y, b.prev_x, b.prev_y, b.x, b.y) <= tg.radius + 6:
                    tg.alive = False
                    hit = True
                    self.hits_done += 1
                    self.audio.play("target_hit")
                    self._trigger_shake(0.10, 4.5)
                    for _ in range(18):
                        ang = random.random() * math.pi * 2
                        spd = random.uniform(80, 290)
                        self.particles.append(Particle(
                            tg.x, tg.y, math.cos(ang) * spd, math.sin(ang) * spd,
                            random.choice([CLR_PINK, CLR_RED, CLR_WHITE, CLR_GOLD]),
                            0.48, 6.0, gravity=340.0
                        ))
                    break
            if not hit:
                kept_bullets.append(b)
        self.bullets = kept_bullets

        if all(not tg.alive for tg in self.targets):
            self.wave_idx += 1
            if self.wave_idx < len(self.target_waves):
                self.targets = self.target_waves[self.wave_idx]
            else:
                self._start_outro_text()

    def _update_sphere(self, dt: float):
        hover_y = float(self.floor_y - self.sphere_radius - 22)
        if self.phase == "SPHERE_DROP":
            self.sphere_vy += 760.0 * dt
            self.sphere_y += self.sphere_vy * dt
            if random.random() < 0.5:
                self.particles.append(Particle(
                    self.sphere_x + random.uniform(-16, 16), self.sphere_y,
                    random.uniform(-30, 30), random.uniform(-90, -20),
                    random.choice([CLR_GOLD, CLR_GOLD_HI, CLR_WHITE]), 0.45, 5.0
                ))
            if self.sphere_y >= hover_y:
                self.sphere_y = hover_y
                if abs(self.sphere_vy) > 180.0:
                    self.sphere_vy = -self.sphere_vy * 0.42
                    self._trigger_shake(0.12, 4.0)
                else:
                    self.phase = "SPHERE_WAIT"
                    self.sphere_landed = True
        else:
            self.sphere_y = hover_y + math.sin(self.scene_t * 3.8) * 7.0

        # Speedy касается золотой сферы -> телепортируется в Царские Покои!
        p_rect = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        s_rect = pygame.Rect(
            int(self.sphere_x - self.sphere_radius - 6),
            int(self.sphere_y - self.sphere_radius - 6),
            (self.sphere_radius + 6) * 2,
            (self.sphere_radius + 6) * 2,
        )
        if p_rect.colliderect(s_rect):
            self._start_teleport_out()

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_LOVE_TOP)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        self.bg.draw(self.canvas)
        draw_love_arena_floor(self.canvas, int(self.floor_y + oy))

        # Мишени
        if self.phase == "SHOOT_TARGETS":
            for tg in self.targets:
                if tg.alive:
                    tg.draw(self.canvas)

        # Пули
        for b in self.bullets:
            b.draw(self.canvas)

        # Золотая сфера
        if self.phase in ("SPHERE_DROP", "SPHERE_WAIT"):
            draw_golden_sphere(self.canvas, self.sphere_x + ox, self.sphere_y + oy, self.sphere_radius, self.scene_t)

        # Speedy (+ AK-47 во время стрельбы по мишеням)
        cx = int(self.px + self.pw / 2.0 + ox)
        cy = int(self.py + self.ph / 2.0 + oy)
        if self.phase == "TELEPORT_OUT":
            p = min(1.0, self.tp_timer / 1.25)
            env = math.sin(p * math.pi)
            bw = max(4, int(62 * env))
            col_s = pygame.Surface((bw + 28, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(col_s, (*CLR_GOLD, int(135 * env)), (6, 0, bw + 16, INTERNAL_HEIGHT))
            pygame.draw.rect(col_s, (*CLR_WHITE, int(235 * env)), (14, 0, bw, INTERNAL_HEIGHT))
            self.canvas.blit(col_s, (cx - (bw + 28) // 2, 0))

            ratio = max(0.05, 1.0 - p)
            sw = max(2, int(self.player_sprite.get_width() * ratio))
            sh = max(2, int(self.player_sprite.get_height() * (1.0 + p * 0.9)))
            sc = pygame.transform.scale(self.player_sprite, (sw, sh))
            sc.set_alpha(int(255 * ratio))
            self.canvas.blit(sc, sc.get_rect(center=(cx, cy)))
        else:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

            if self.has_ak:
                recoil = int((self.recoil_t / 0.07) * 6) if self.recoil_t > 0 else 0
                gun_img = self.ak47_img
                deg = -math.degrees(self.aim_angle)
                if abs(self.aim_angle) > math.pi / 2:
                    gun_img = pygame.transform.flip(self.ak47_img, False, True)
                rot_gun = pygame.transform.rotate(gun_img, deg)
                gx = cx - int(math.cos(self.aim_angle) * recoil)
                gy = cy + 2 - int(math.sin(self.aim_angle) * recoil)
                self.canvas.blit(rot_gun, rot_gun.get_rect(center=(gx, gy)))
                if self.muzzle_t > 0:
                    mx = int(gx + math.cos(self.aim_angle) * 28)
                    my = int(gy + math.sin(self.aim_angle) * 28)
                    pygame.draw.circle(self.canvas, CLR_AMBER, (mx, my), 9)
                    pygame.draw.circle(self.canvas, CLR_WHITE, (mx, my), 4)

        for p in self.particles:
            p.draw(self.canvas)

        # Компактный прицел и счётчик мишеней во время стрельбы
        if self.phase == "SHOOT_TARGETS":
            draw_text(self.canvas, self.font_mono, f"МИШЕНИ: {self.hits_done} / {self.total_targets}",
                      CLR_LOVE_TEXT, pos=(42, 18), shadow_col=CLR_WHITE, shadow_off=2)
            mx, my = self._get_logical_mouse_pos()
            pygame.draw.circle(self.canvas, CLR_LOVE_OUTLINE, (mx, my), 12, 2)
            pygame.draw.line(self.canvas, CLR_RED, (mx - 16, my), (mx + 16, my), 2)
            pygame.draw.line(self.canvas, CLR_RED, (mx, my - 16), (mx, my + 16), 2)

        # Реплики на фоне
        if self.phase in ("INTRO", "OUTRO_TEXT") and self.dlg_idx < len(self.text_lines):
            shown = self.text_lines[self.dlg_idx][:self.dlg_char]
            lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 140)
            lh = self.font_head.get_height() + 8
            for i, ln in enumerate(lines):
                draw_text(self.canvas, self.font_head, ln, CLR_LOVE_TEXT,
                          center=(INTERNAL_WIDTH // 2 + ox, 195 + i * lh), shadow_col=CLR_WHITE, shadow_off=2)

        # Золотисто-белая вспышка телепортации в Царские Покои
        if self.phase == "TELEPORT_OUT" and self.tp_timer > 0.55:
            fa = int(min(255, ((self.tp_timer - 0.55) / 0.70) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 246, 200, fa))
            self.canvas.blit(ov, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 16")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission16Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()