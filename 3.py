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

CLR_INK          = (12, 10, 18)
CLR_SKY          = (132, 208, 250)
CLR_WHITE        = (252, 254, 255)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_THOUGHT = (176, 224, 252)
CLR_TEXT_MUTED   = (168, 178, 196)

CLR_RED          = (236, 44, 60)
CLR_RED_HI       = (255, 152, 162)
CLR_RED_DARK     = (118, 14, 26)
CLR_AMBER        = (252, 200, 62)
CLR_CYAN         = (74, 224, 244)
CLR_EMERALD      = (68, 214, 112)


# ==============================================================================
# ПОИСК РЕСУРСОВ И ЗАГРУЗКА СКИНА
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
              color: Tuple[int, int, int], pos: Tuple[int, int] = None,
              center: Tuple[int, int] = None, right_x: int = None, top_y: int = None,
              shadow_col: Optional[Tuple[int, int, int]] = CLR_INK,
              shadow_off: int = 2) -> pygame.Rect:
    txt_s = font.render(text, True, color)
    rect = txt_s.get_rect()
    if center is not None:
        rect.center = center
    elif right_x is not None and top_y is not None:
        rect.topright = (right_x, top_y)
    elif pos is not None:
        rect.topleft = pos
    if shadow_col:
        shd_s = font.render(text, True, shadow_col)
        surface.blit(shd_s, (rect.x + shadow_off, rect.y + shadow_off))
    surface.blit(txt_s, rect)
    return rect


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


def dist_point_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    lsq = dx * dx + dy * dy
    if lsq <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / lsq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


# ==============================================================================
# АУДИО (sound3m / sound3mb + SFX)
# ==============================================================================
class StoryAudio:
    def __init__(self):
        self.enabled = True
        self.sfx: Dict[str, pygame.mixer.Sound] = {}
        self.current_track: Optional[str] = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._build_sfx()
        except Exception:
            self.enabled = False

    def _make_wav(self, f0: float, f1: float, dur: float, vol: float = 0.25,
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
        rng = random.Random(1337)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.4
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.7 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.3
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 62, 0.18, 0.26, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["ak_shot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 70, 0.09, 0.24, True, noise=True)))
        self.sfx["mob_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 180, 0.07, 0.20, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.32, 0.28, True, noise=True)))
        self.sfx["teleport"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(300, 1180, 0.42, 0.24, True)))
        self.sfx["throw"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(420, 860, 0.14, 0.22, True)))
        self.sfx["pickup"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(500, 940, 0.12, 0.22, True)))
        self.sfx["stomp"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(130, 38, 0.28, 0.32, False, noise=True)))
        self.sfx["boss_hurt"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(360, 110, 0.30, 0.30, True)))
        self.sfx["boss_die"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(420, 42, 0.72, 0.32, True, noise=True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def play_music(self, base_name: str):
        if not self.enabled or self.current_track == base_name:
            return
        self.stop_music()
        candidates = []
        for ext in (".mp3", ".ogg", ".wav"):
            fname = base_name + ext
            candidates.extend([
                fname,
                os.path.join("Assets", fname),
                os.path.join("Assets", "sounds", fname),
                os.path.join("sounds", fname),
            ])
        p = find_file(*candidates)
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.85)
                pygame.mixer.music.play(-1)
                self.current_track = base_name
            except Exception as e:
                print(f"[Story3] Cannot play {base_name}: {e}")

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.current_track = None


# ==============================================================================
# ВИЗУАЛ: НЕБЕСНЫЙ ФОН С БЕЛЫМИ ПОЛОСКАМИ, ПЛАТФОРМЫ, AK-47, МОНСТРЫ, БОСС
# ==============================================================================
class SkyStripesBackground:
    def __init__(self):
        self.stripes: List[Dict[str, Any]] = []
        for _ in range(28):
            self.stripes.append({
                "x": random.uniform(0, INTERNAL_WIDTH),
                "y": random.uniform(14, INTERNAL_HEIGHT - 20),
                "w": random.randint(90, 280),
                "h": random.choice([2, 3, 4]),
                "speed": random.uniform(18.0, 52.0),
                "phase": random.uniform(0.0, math.pi * 2),
                "base_alpha": random.randint(22, 54),
            })

    def update(self, dt: float, speed_mul: float = 1.0):
        for s in self.stripes:
            s["x"] -= s["speed"] * speed_mul * dt
            s["phase"] += dt * (1.8 * speed_mul)
            if s["x"] + s["w"] < -20:
                s["x"] = INTERNAL_WIDTH + random.uniform(10, 120)
                s["y"] = random.uniform(14, INTERNAL_HEIGHT - 20)

    def draw(self, surface: pygame.Surface, rage_tint: float = 0.0):
        if rage_tint > 0.01:
            r = int(CLR_SKY[0] + (210 - CLR_SKY[0]) * rage_tint * 0.28)
            g = int(CLR_SKY[1] * (1.0 - rage_tint * 0.16))
            b = int(CLR_SKY[2] * (1.0 - rage_tint * 0.16))
            surface.fill((r, g, b))
        else:
            surface.fill(CLR_SKY)

        for s in self.stripes:
            flicker = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(s["phase"]))
            alpha = max(8, min(85, int(s["base_alpha"] * flicker)))
            surf = pygame.Surface((s["w"], s["h"]), pygame.SRCALPHA)
            surf.fill((255, 255, 255, alpha))
            surface.blit(surf, (int(s["x"]), int(s["y"])))


def draw_three_stripe_platform(surface: pygame.Surface, rect: pygame.Rect):
    r = pygame.Rect(rect)
    if r.w < 8 or r.h < 12:
        pygame.draw.rect(surface, CLR_INK, r)
        return
    outline = 2
    stripe_h = max(4, (r.h - outline * 4) // 3)
    total_h = stripe_h * 3 + outline * 4
    pygame.draw.rect(surface, CLR_INK, (r.x, r.y, r.w, total_h))
    for i in range(3):
        sy = r.y + outline + i * (stripe_h + outline)
        pygame.draw.rect(surface, CLR_WHITE, (r.x + outline, sy, r.w - outline * 2, stripe_h))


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
    return pygame.transform.scale(s, (48, 20))


def build_tripod_mob_surface(walk_frame: int = 0, hurt: bool = False) -> pygame.Surface:
    s = pygame.Surface((24, 26), pygame.SRCALPHA)
    body_c = CLR_RED_HI if hurt else CLR_WHITE
    shade_c = CLR_RED if hurt else (212, 220, 232)

    pygame.draw.rect(s, CLR_INK, (4, 3, 16, 13))
    pygame.draw.rect(s, CLR_INK, (3, 5, 18, 9))
    pygame.draw.rect(s, body_c, (5, 4, 14, 11))
    pygame.draw.rect(s, body_c, (4, 6, 16, 7))
    pygame.draw.rect(s, shade_c, (5, 12, 14, 3))

    dy1 = -1 if walk_frame == 0 else 1
    dy2 = 1 if walk_frame == 0 else -1
    dy3 = -1 if walk_frame == 0 else 0

    for lx, dy in ((5, dy1), (11, dy2), (17, dy3)):
        pygame.draw.rect(s, CLR_INK, (lx - 1, 15, 4, 9 + dy))
        pygame.draw.rect(s, body_c, (lx, 15, 2, 7 + dy))
        pygame.draw.rect(s, CLR_INK, (lx - 1, 22 + dy, 5, 2))

    pygame.draw.rect(s, CLR_INK, (7, 7, 3, 4))
    pygame.draw.rect(s, CLR_INK, (14, 7, 3, 4))
    pygame.draw.rect(s, CLR_RED if hurt else CLR_WHITE, (8, 8, 1, 1))
    pygame.draw.rect(s, CLR_RED if hurt else CLR_WHITE, (15, 8, 1, 1))

    return pygame.transform.scale(s, (48, 52))


# ==============================================================================
# ЧАСТИЦЫ И РАСПАД СПРАЙТА В КЛОЧЬЯ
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
    def __init__(self, img: pygame.Surface, x: float, y: float, vx: float, vy: float, rot_spd: float, life: float = 1.6):
        self.img = img
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.angle = 0.0
        self.rot_spd = rot_spd
        self.gravity = 760.0
        self.life = life

    def update(self, dt: float) -> bool:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.rot_spd * dt
        self.life -= dt
        return self.life > 0 and self.y < INTERNAL_HEIGHT + 160

    def draw(self, surface: pygame.Surface, cam_x: float = 0.0, cam_y: float = 0.0):
        rot = pygame.transform.rotate(self.img, self.angle)
        surface.blit(rot, rot.get_rect(center=(int(self.x - cam_x), int(self.y - cam_y))))


def build_shatter_shards(sprite: pygame.Surface, cx: float, cy: float,
                         scale: int = 1, cols: int = 5, rows: int = 6, life: float = 1.5) -> List[SpriteShard]:
    big = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale)) if scale != 1 else sprite
    bw, bh = big.get_size()
    cw = max(2, bw // cols)
    ch = max(2, bh // rows)
    shards: List[SpriteShard] = []
    start_x = cx - bw / 2.0
    start_y = cy - bh / 2.0
    for r in range(rows):
        for c in range(cols):
            rx = c * cw
            ry = r * ch
            rw = min(cw, bw - rx)
            rh = min(ch, bh - ry)
            if rw <= 0 or rh <= 0:
                continue
            sub = big.subsurface((rx, ry, rw, rh)).copy()
            px = start_x + rx + rw / 2.0
            py = start_y + ry + rh / 2.0
            ang = math.atan2(py - cy, px - cx) + random.uniform(-0.5, 0.5)
            spd = random.uniform(130.0, 420.0)
            shards.append(SpriteShard(
                sub, px, py,
                math.cos(ang) * spd,
                math.sin(ang) * spd - random.uniform(80.0, 240.0),
                random.uniform(-460.0, 460.0),
                life=life
            ))
    return shards


# ==============================================================================
# СУЩНОСТИ ЭТАПА 1: ПУЛИ И ТРЁХНОГИЕ МОНСТРЫ
# ==============================================================================
class Bullet:
    def __init__(self, x: float, y: float, direction: int):
        self.x = x
        self.y = y
        self.vx = direction * 960.0
        self.life = 0.95

    def update(self, dt: float) -> bool:
        self.x += self.vx * dt
        self.life -= dt
        return self.life > 0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 8), int(self.y - 3), 16, 6)

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float):
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        pygame.draw.rect(surface, CLR_INK, (sx - 9, sy - 4, 18, 8))
        pygame.draw.rect(surface, CLR_AMBER, (sx - 7, sy - 2, 14, 4))
        pygame.draw.rect(surface, CLR_WHITE, (sx - 2, sy - 1, 6, 2))


class TripodMob:
    def __init__(self, plat_rect: pygame.Rect, spawn_x: float):
        self.w = 48.0
        self.h = 52.0
        self.x = spawn_x
        self.y = float(plat_rect.top) - self.h
        self.min_x = float(plat_rect.left) + 6.0
        self.max_x = float(plat_rect.right) - self.w - 6.0
        self.vx = random.choice([-1.0, 1.0]) * random.uniform(85.0, 130.0)
        self.hp = 3
        self.hurt_timer = 0.0
        self.walk_t = random.uniform(0.0, 2.0)
        self.alive = True

    def update(self, dt: float):
        if not self.alive:
            return
        self.walk_t += dt * 7.0
        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.x += self.vx * dt
        if self.x <= self.min_x:
            self.x = self.min_x
            self.vx = abs(self.vx)
        elif self.x >= self.max_x:
            self.x = self.max_x
            self.vx = -abs(self.vx)

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x + 6), int(self.y + 6), int(self.w - 12), int(self.h - 8))


def generate_homeland_level() -> Dict[str, Any]:
    rng = random.Random(30303)
    platforms: List[pygame.Rect] = []
    mobs: List[TripodMob] = []

    start_plat = pygame.Rect(40, 500, 240, 32)
    platforms.append(start_plat)
    cur_x = start_plat.right
    cur_y = 500

    for i in range(14):
        gap = rng.randint(80, 125)
        cur_x += gap
        dy = rng.choice([-60, -35, 0, 35, 60])
        cur_y = max(340, min(560, cur_y + dy))
        pw = rng.randint(210, 340)
        plat = pygame.Rect(cur_x, cur_y, pw, 32)
        platforms.append(plat)

        if i % 4 == 2 and pw >= 260:
            mobs.append(TripodMob(plat, plat.left + 32.0))
            mobs.append(TripodMob(plat, plat.right - 90.0))
        else:
            mobs.append(TripodMob(plat, plat.centerx - 24.0))

        cur_x = plat.right

    cur_x += 95
    end_plat = pygame.Rect(cur_x, cur_y, 260, 36)
    platforms.append(end_plat)
    finish_pos = (end_plat.centerx, end_plat.top - 48)
    total_width = end_plat.right + 220

    return {
        "start_pos": (start_plat.left + 60.0, float(start_plat.top) - 48.0),
        "platforms": platforms,
        "mobs": mobs,
        "finish_pos": finish_pos,
        "total_width": float(total_width),
    }


# ==============================================================================
# СУЩНОСТИ БОССФАЙТА: БАЛЛИСТИЧЕСКИЕ ШИПЫ, БРОСОК БЕЗ ТУННЕЛИРОВАНИЯ, ВОЛНЫ
# ==============================================================================
SPIKE_GRAVITY = 520.0


class BossSpikeProjectile:
    """Шип босса: летит по точной параболе с учётом гравитации. Голубой можно подобрать после падения."""
    def __init__(self, x: float, y: float, target_x: float, floor_y: float,
                 flight_time: float = 0.85, can_drop: bool = False):
        self.x = x
        self.y = y
        self.floor_y = floor_y
        self.can_drop = can_drop
        self.dropped = False
        self.alive = True
        self.age = 0.0

        t = max(0.45, flight_time)
        tx = max(60.0, min(INTERNAL_WIDTH - 60.0, target_x))
        ty = floor_y - 10.0
        # Точная баллистика, чтобы шип реально прилетал в расчётную точку пола!
        self.vx = (tx - x) / t
        self.vy = (ty - y - 0.5 * SPIKE_GRAVITY * t * t) / t

    def update(self, dt: float):
        self.age += dt
        if self.dropped:
            return
        self.vy += SPIKE_GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.y >= self.floor_y - 12.0:
            if self.can_drop:
                self.y = self.floor_y - 12.0
                self.vx = 0.0
                self.vy = 0.0
                self.dropped = True
            else:
                self.alive = False
        elif self.x < -80 or self.x > INTERNAL_WIDTH + 80:
            self.alive = False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 10), int(self.y - 10), 20, 20)

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        if self.dropped:
            bob = int(math.sin(self.age * 7.0) * 3)
            aura = pygame.Surface((48, 48), pygame.SRCALPHA)
            pygame.draw.circle(aura, (74, 224, 244, 95), (24, 24), 20)
            surface.blit(aura, (ix - 24, iy - 24 + bob))
            pts = [(ix, iy - 18 + bob), (ix + 11, iy + 10 + bob), (ix - 11, iy + 10 + bob)]
            pygame.draw.polygon(surface, CLR_CYAN, pts)
            pygame.draw.polygon(surface, CLR_WHITE, [(ix, iy - 12 + bob), (ix + 5, iy + 6 + bob), (ix - 5, iy + 6 + bob)])
            pygame.draw.polygon(surface, CLR_INK, pts, 3)
        else:
            ang = math.atan2(self.vy, self.vx)
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            tip = (ix + cos_a * 20, iy + sin_a * 20)
            left = (ix - cos_a * 12 - sin_a * 10, iy - sin_a * 12 + cos_a * 10)
            right = (ix - cos_a * 12 + sin_a * 10, iy - sin_a * 12 - cos_a * 10)
            col = CLR_CYAN if self.can_drop else CLR_WHITE
            pygame.draw.polygon(surface, col, [tip, left, right])
            pygame.draw.polygon(surface, CLR_INK, [tip, left, right], 3)


class PlayerThrownSpike:
    """Шип, который Speedy метнул в босса (проверка отрезком исключает туннелирование)."""
    def __init__(self, x: float, y: float, target_x: float, target_y: float):
        self.x = x
        self.y = y
        self.prev_x = x
        self.prev_y = y
        dx = target_x - x
        dy = target_y - y
        d = max(1.0, math.hypot(dx, dy))
        spd = 1080.0
        self.vx = (dx / d) * spd
        self.vy = (dy / d) * spd
        self.alive = True

    def update(self, dt: float):
        self.prev_x, self.prev_y = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-100 <= self.x <= INTERNAL_WIDTH + 100 and -100 <= self.y <= INTERNAL_HEIGHT + 100):
            self.alive = False

    def hits_boss(self, boss_x: float, boss_y: float, radius: float = 96.0) -> bool:
        return dist_point_to_segment(boss_x, boss_y, self.prev_x, self.prev_y, self.x, self.y) <= radius

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        ang = math.atan2(self.vy, self.vx)
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        tip = (ix + cos_a * 22, iy + sin_a * 22)
        left = (ix - cos_a * 14 - sin_a * 11, iy - sin_a * 14 + cos_a * 11)
        right = (ix - cos_a * 14 + sin_a * 11, iy - sin_a * 14 - cos_a * 11)
        pygame.draw.polygon(surface, CLR_CYAN, [tip, left, right])
        pygame.draw.polygon(surface, CLR_WHITE, [tip, (ix, iy), left])
        pygame.draw.polygon(surface, CLR_INK, [tip, left, right], 3)


class StompWave:
    def __init__(self, x: float, floor_y: float, direction: int):
        self.x = x
        self.floor_y = floor_y
        self.vx = direction * 430.0
        self.w = 34.0
        self.h = 34.0
        self.alive = True

    def update(self, dt: float):
        self.x += self.vx * dt
        if self.x < -60 or self.x > INTERNAL_WIDTH + 60:
            self.alive = False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.w / 2), int(self.floor_y - self.h), int(self.w), int(self.h))

    def draw(self, surface: pygame.Surface):
        r = self.get_rect()
        pts = [(r.left, r.bottom), (r.centerx, r.top), (r.right, r.bottom)]
        pygame.draw.polygon(surface, CLR_WHITE, pts)
        pygame.draw.polygon(surface, CLR_INK, pts, 3)


def draw_giant_tripod_boss(surface: pygame.Surface, cx: float, cy: float, floor_y: float,
                           eye_state: str, player_pos: Tuple[float, float],
                           t: float, leg_lift: float = 0.0, hurt_flash: float = 0.0):
    ix, iy = int(cx), int(cy)
    body_col = CLR_RED_HI if hurt_flash > 0 else CLR_WHITE
    shade_col = CLR_RED if hurt_flash > 0 else (218, 226, 236)

    if eye_state == "rage":
        for k in range(6):
            ang = t * 6.0 + k * (math.pi / 3)
            ax = ix + int(math.cos(ang) * 115)
            ay = iy + int(math.sin(ang) * 95)
            pygame.draw.rect(surface, CLR_RED, (ax - 5, ay - 5, 10, 10))

    leg_anchors = [(-66, 0.0), (0, 1.0), (66, 0.5)]
    for lx_off, phase in leg_anchors:
        step_bob = int(math.sin(t * 4.5 + phase * 3.0) * 6)
        foot_y = int(floor_y - leg_lift * 120.0 + step_bob)
        foot_y = min(int(floor_y), foot_y)
        knee_x = ix + lx_off + int(math.sin(t * 4.5 + phase * 3.0) * 8)
        top_x = ix + int(lx_off * 0.72)
        top_y = iy + 58

        pygame.draw.line(surface, CLR_INK, (top_x, top_y), (knee_x, foot_y - 12), 24)
        pygame.draw.line(surface, body_col, (top_x, top_y), (knee_x, foot_y - 12), 16)
        foot_r = pygame.Rect(knee_x - 20, foot_y - 16, 40, 18)
        pygame.draw.rect(surface, CLR_INK, foot_r)
        pygame.draw.rect(surface, body_col, foot_r.inflate(-6, -6))

    lumps = [
        (ix, iy, 96, 80),
        (ix - 56, iy + 14, 52, 48),
        (ix + 58, iy + 10, 54, 48),
        (ix - 34, iy - 44, 48, 40),
        (ix + 38, iy - 40, 50, 40),
        (ix, iy + 36, 76, 44),
    ]
    for lx, ly, rx, ry in lumps:
        pygame.draw.ellipse(surface, CLR_INK, (lx - rx - 5, ly - ry - 5, (rx + 5) * 2, (ry + 5) * 2))
    for lx, ly, rx, ry in lumps:
        pygame.draw.ellipse(surface, body_col, (lx - rx, ly - ry, rx * 2, ry * 2))
    pygame.draw.ellipse(surface, shade_col, (ix - 76, iy + 34, 152, 36))

    left_eye = (ix - 34, iy - 10)
    right_eye = (ix + 34, iy - 10)

    px, py = player_pos
    dx = px - ix
    dy = py - iy
    dist = max(1.0, math.hypot(dx, dy))
    look_x = int((dx / dist) * 7)
    look_y = int((dy / dist) * 5)

    if eye_state == "hurt":
        for (ex, ey), sign in ((left_eye, 1), (right_eye, -1)):
            p1 = (ex - 16 * sign, ey - 14)
            p2 = (ex + 12 * sign, ey)
            p3 = (ex - 16 * sign, ey + 14)
            pygame.draw.lines(surface, CLR_INK, False, [p1, p2, p3], 7)
            pygame.draw.rect(surface, CLR_CYAN, (ex - 12 * sign, ey + 16, 6, 10))
    elif eye_state == "rage":
        for (ex, ey), sign in ((left_eye, 1), (right_eye, -1)):
            pygame.draw.rect(surface, CLR_INK, (ex - 20, ey - 14, 40, 28))
            pygame.draw.rect(surface, CLR_RED, (ex - 15, ey - 9, 30, 18))
            pygame.draw.rect(surface, CLR_AMBER, (ex + look_x - 6, ey + look_y - 5, 12, 10))
            pygame.draw.rect(surface, CLR_WHITE, (ex + look_x - 2, ey + look_y - 2, 4, 4))
            pygame.draw.line(surface, CLR_INK, (ex - 24 * sign, ey - 24), (ex + 22 * sign, ey - 4), 9)
    elif eye_state == "attack":
        for (ex, ey), sign in ((left_eye, 1), (right_eye, -1)):
            pygame.draw.rect(surface, CLR_INK, (ex - 18, ey - 13, 36, 26))
            pygame.draw.rect(surface, CLR_WHITE, (ex - 14, ey - 9, 28, 18))
            pygame.draw.rect(surface, CLR_RED_DARK, (ex + look_x - 6, ey + look_y - 6, 12, 12))
            pygame.draw.rect(surface, CLR_RED, (ex + look_x - 3, ey + look_y - 3, 6, 6))
            pygame.draw.line(surface, CLR_INK, (ex - 22 * sign, ey - 20), (ex + 20 * sign, ey - 6), 7)
    else:
        for ex, ey in (left_eye, right_eye):
            pygame.draw.rect(surface, CLR_INK, (ex - 18, ey - 16, 36, 32))
            pygame.draw.rect(surface, CLR_WHITE, (ex - 14, ey - 12, 28, 24))
            pygame.draw.rect(surface, CLR_INK, (ex + look_x - 6, ey + look_y - 6, 12, 12))
            pygame.draw.rect(surface, CLR_WHITE, (ex + look_x - 4, ey + look_y - 4, 4, 4))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 3-Й МИССИИ
# ==============================================================================
class Mission3Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.sky_bg = SkyStripesBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.ak47_img = create_ak47_surface()
        self.mob_sprites = [
            build_tripod_mob_surface(0, False),
            build_tripod_mob_surface(1, False),
            build_tripod_mob_surface(0, True),
        ]

        self.font_huge = load_font(48, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        self.phase = "INTRO_1"
        self.retry_target = "STAGE_CLEAR"

        self.cutscene_lines: List[Tuple[str, str]] = []
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = None

        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.particles: List[Particle] = []
        self.shards: List[SpriteShard] = []

        self.px = 0.0
        self.py = 0.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 34.0
        self.ph = 44.0
        self.facing_right = True
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.shoot_cd = 0.0
        self.recoil_t = 0.0
        self.muzzle_t = 0.0

        self.level_data: Dict[str, Any] = {}
        self.camera_x = 0.0
        self.bullets: List[Bullet] = []
        self.mobs: List[TripodMob] = []
        self.total_mobs = 0

        self.tp_timer = 0.0
        self.tp_duration = 0.65

        self.floor_y = 590
        self.boss_hp = 6
        self.boss_max_hp = 6
        self.boss_x = 880.0
        self.boss_y = 442.0
        self.boss_t = 0.0
        self.boss_phase = 0.0  # непрерывная фаза движения!
        self.boss_eye_state = "idle"
        self.boss_hurt_timer = 0.0
        self.boss_rage_timer = 0.0
        self.boss_attack_anim = 0.0
        self.boss_attack_cd = 1.2
        self.boss_spike_attacks = 0
        self.boss_stomp_state = "none"
        self.boss_stomp_timer = 0.0
        self.boss_leg_lift = 0.0
        self.rage_followup_stomp_cd = 0.0

        self.boss_spikes: List[BossSpikeProjectile] = []
        self.thrown_spikes: List[PlayerThrownSpike] = []
        self.stomp_waves: List[StompWave] = []
        self.holding_spike = False
        self.boss_dying_timer = 0.0

        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self._start_intro_1()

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

    def _start_cutscene(self, phase_name: str, lines: List[Tuple[str, str]], next_fn):
        self.phase = phase_name
        self.cutscene_lines = lines
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = next_fn
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    def _start_intro_1(self):
        self.audio.stop_music()
        self._start_cutscene("INTRO_1", [
            ("В этот момент, Speedy навсегда покинул Матрицу.", "normal"),
            ("Но вдруг, возникла новая проблема.", "normal"),
            ("Его родина полностью забилась монстрами.", "normal"),
            ("Это нужно исправить.", "normal"),
            ("П Р И К О Н Ч И  И Х!", "scary"),
        ], self._start_stage_clear)

    def _start_stage_clear(self):
        self.phase = "STAGE_CLEAR"
        self.retry_target = "STAGE_CLEAR"
        self.level_data = generate_homeland_level()
        self.mobs = self.level_data["mobs"]
        self.total_mobs = len(self.mobs)
        self.bullets.clear()
        self.particles.clear()
        self.shards.clear()

        sx, sy = self.level_data["start_pos"]
        self.px = sx
        self.py = sy
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.12
        self.jump_buf = 0.0
        self.shoot_cd = 0.0
        self.recoil_t = 0.0
        self.muzzle_t = 0.0
        self.camera_x = 0.0

        self.audio.play_music("sound3m")

    def _start_intro_2(self):
        self.audio.stop_music()
        self._start_cutscene("INTRO_2", [
            ("Ты убил их. Может быть, у них была семья?", "normal"),
            ("Но тебя это не волнует.", "normal"),
            ("Т Ы  -  И  Е С Т Ь  Г Л А В Н Ы Й  М О Н С Т Р", "scary"),
            ("У Б Е Й  П О С Л Е Д Н Е Г О.", "scary"),
            ("Что за мысли...? Кто это говорит?..", "thought"),
            ("Это я так говорю... Не может быть.", "thought"),
            ("Разберись с последним монстром здесь, а я попробую понять откуда эти мысли.", "normal"),
        ], self._start_teleport_to_boss)

    def _start_teleport_to_boss(self):
        self.phase = "TELEPORT_TO_BOSS"
        self.retry_target = "BOSS_FIGHT"
        self.tp_timer = 0.0
        self.tp_duration = 0.65
        self._init_boss_arena_state()
        self.audio.play("teleport")
        self.audio.play_music("sound3mb")

    def _init_boss_arena_state(self):
        self.particles.clear()
        self.shards.clear()
        self.boss_spikes.clear()
        self.thrown_spikes.clear()
        self.stomp_waves.clear()
        self.holding_spike = False

        self.px = 180.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.14
        self.jump_buf = 0.0

        self.boss_hp = self.boss_max_hp
        self.boss_x = 880.0
        self.boss_y = float(self.floor_y) - 148.0
        self.boss_t = 0.0
        self.boss_phase = 0.0
        self.boss_eye_state = "idle"
        self.boss_hurt_timer = 0.0
        self.boss_rage_timer = 0.0
        self.boss_attack_anim = 0.0
        self.boss_attack_cd = 1.15
        self.boss_spike_attacks = 0
        self.boss_stomp_state = "none"
        self.boss_stomp_timer = 0.0
        self.boss_leg_lift = 0.0
        self.rage_followup_stomp_cd = 0.0

    def _start_boss_fight(self):
        self.phase = "BOSS_FIGHT"
        self.retry_target = "BOSS_FIGHT"
        self._init_boss_arena_state()
        self.audio.play_music("sound3mb")

    def _start_outro(self):
        self.audio.stop_music()
        self._start_cutscene("OUTRO", [
            ("Т Ы  Р Е А Л Ь Н О Е  Ч У Д О В И Щ Е", "scary"),
            ("Я понял. Сигнал идет из Матрицы. Но как вернуться туда?", "thought"),
        ], self._finish_mission)

    def _finish_mission(self):
        self.completed = True
        self.running = False

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self._trigger_shake(0.28, 10.0)

    def _restart_from_death(self):
        self.audio.play("click")
        if self.retry_target == "BOSS_FIGHT":
            self._start_boss_fight()
        else:
            self._start_stage_clear()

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

                if self.phase in ("INTRO_1", "INTRO_2", "OUTRO") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._try_skip_cutscene_line()

                if self.phase == "BOSS_FIGHT" and event.key in (pygame.K_f, pygame.K_e, pygame.K_x, pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self._try_throw_spike()

                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self._restart_from_death()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO_1", "INTRO_2", "OUTRO"):
                    self._try_skip_cutscene_line()
                elif self.phase == "BOSS_FIGHT":
                    self._try_throw_spike()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self._restart_from_death()

    def _try_skip_cutscene_line(self):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if style == "scary" and self.cut_char < len(text):
            return
        if self.cut_char < len(text):
            self.cut_char = len(text)
        else:
            self._next_cutscene_line()

    def _next_cutscene_line(self):
        self.cut_idx += 1
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        if self.cut_idx >= len(self.cutscene_lines):
            if self.cut_next_fn:
                self.cut_next_fn()

    def _try_throw_spike(self):
        if not self.holding_spike:
            return
        self.holding_spike = False
        self.audio.play("throw")
        self.facing_right = (self.boss_x >= self.px)
        self.thrown_spikes.append(PlayerThrownSpike(
            self.px + self.pw / 2.0,
            self.py + self.ph / 2.0,
            self.boss_x,
            self.boss_y
        ))

    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.shards = [s for s in self.shards if s.update(dt)]

        if self.phase in ("INTRO_1", "INTRO_2", "OUTRO"):
            self._update_cutscene(dt)
        elif self.phase == "STAGE_CLEAR":
            self.sky_bg.update(dt, 1.0)
            self._update_stage_clear(dt)
        elif self.phase == "TELEPORT_TO_BOSS":
            self.sky_bg.update(dt, 1.5)
            self.tp_timer += dt
            if random.random() < 0.55:
                self.particles.append(Particle(
                    self.px + self.pw / 2.0 + random.uniform(-18, 18),
                    self.py + self.ph,
                    random.uniform(-40, 40), random.uniform(-240, -90),
                    CLR_WHITE, 0.35, 5.0
                ))
            if self.tp_timer >= self.tp_duration:
                self.phase = "BOSS_FIGHT"
        elif self.phase == "BOSS_FIGHT":
            self.sky_bg.update(dt, 2.4 if self.boss_rage_timer > 0 else 1.4)
            self._update_boss_fight(dt)
        elif self.phase == "BOSS_DYING":
            self.sky_bg.update(dt, 0.8)
            self.boss_dying_timer += dt
            if self.boss_dying_timer >= 1.5:
                self._start_outro()
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_cutscene(self, dt: float):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_timer += dt
            ch = text[self.cut_char]
            delay = (0.16 if ch != " " else 0.08) if style == "scary" else 0.036
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style == "scary":
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.18, 4.0 + min(8.0, self.cut_char * 0.25))
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "scary":
                self._trigger_shake(0.10, 9.0)
            self.cut_pause += dt
            wait_t = 1.45 if style == "scary" else 1.75
            if self.cut_pause >= wait_t:
                self._next_cutscene_line()

    def _move_player(self, dt: float, platforms: List[pygame.Rect],
                     speed: float = BASE_SPEED, jump_force: float = BASE_JUMP,
                     clamp_x: Optional[Tuple[float, float]] = None):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * speed
        rate = BASE_ACCEL if move_axis != 0 else BASE_ACCEL * 1.5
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

        if self.jump_buf > 0.0 and self.coyote > 0.0:
            self.pvy = -jump_force
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px += self.pvx * dt

        if clamp_x is not None:
            lo, hi = clamp_x
            if self.px < lo:
                self.px = lo
                self.pvx = 0.0
            elif self.px + self.pw > hi:
                self.px = hi - self.pw
                self.pvx = 0.0

        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for plat in platforms:
            if pr.colliderect(plat):
                if self.pvx > 0:
                    self.px = float(plat.left) - self.pw
                elif self.pvx < 0:
                    self.px = float(plat.right)
                self.pvx = 0.0
                pr.x = int(self.px)

        self.py += self.pvy * dt
        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        was_ground = self.on_ground
        self.on_ground = False
        for plat in platforms:
            if pr.colliderect(plat):
                if self.pvy > 0:
                    self.py = float(plat.top) - self.ph
                    self.pvy = 0.0
                    self.on_ground = True
                    if not was_ground:
                        self.audio.play("land")
                elif self.pvy < 0:
                    self.py = float(plat.bottom)
                    self.pvy = 0.0
                pr.y = int(self.py)

    def _update_stage_clear(self, dt: float):
        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.recoil_t > 0:
            self.recoil_t = max(0.0, self.recoil_t - dt)
        if self.muzzle_t > 0:
            self.muzzle_t = max(0.0, self.muzzle_t - dt)

        self._move_player(dt, self.level_data["platforms"], speed=BASE_SPEED * 1.05, jump_force=BASE_JUMP * 1.04)

        if self.py > 900.0:
            self._trigger_death()
            return

        keys = pygame.key.get_pressed()
        mouse_down = pygame.mouse.get_pressed()[0]
        firing = mouse_down or keys[pygame.K_f] or keys[pygame.K_e] or keys[pygame.K_x] or keys[pygame.K_LSHIFT]
        if firing and self.shoot_cd <= 0.0:
            if mouse_down:
                mx, _ = self._get_logical_mouse_pos()
                screen_px = self.px + self.pw / 2.0 - self.camera_x
                self.facing_right = (mx >= screen_px)
            d = 1 if self.facing_right else -1
            bx = self.px + (self.pw + 22.0 if d > 0 else -22.0)
            by = self.py + 24.0
            self.bullets.append(Bullet(bx, by, d))
            self.shoot_cd = 0.14
            self.recoil_t = 0.07
            self.muzzle_t = 0.045
            self.audio.play("ak_shot")
            self.particles.append(Particle(
                self.px + self.pw / 2.0, self.py + 22.0,
                -d * random.uniform(60, 110), random.uniform(-140, -80),
                CLR_AMBER, 0.38, 4.0, gravity=520.0
            ))

        kept_bullets: List[Bullet] = []
        for b in self.bullets:
            if not b.update(dt):
                continue
            br = b.get_rect()
            hit = False
            for mob in self.mobs:
                if not mob.alive:
                    continue
                if br.colliderect(mob.get_rect()):
                    hit = True
                    mob.hp -= 1
                    mob.hurt_timer = 0.12
                    if mob.hp <= 0:
                        mob.alive = False
                        self.audio.play("shatter")
                        self._trigger_shake(0.14, 5.0)
                        self.shards.extend(build_shatter_shards(
                            self.mob_sprites[0],
                            mob.x + mob.w / 2.0, mob.y + mob.h / 2.0,
                            scale=1, cols=5, rows=5, life=1.35
                        ))
                        for _ in range(18):
                            ang = random.random() * math.pi * 2
                            spd = random.uniform(70, 260)
                            self.particles.append(Particle(
                                mob.x + mob.w / 2.0, mob.y + mob.h / 2.0,
                                math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                                random.choice([CLR_WHITE, CLR_RED, CLR_INK]),
                                0.50, 6.0, gravity=480.0
                            ))
                    else:
                        self.audio.play("mob_hit")
                        for _ in range(6):
                            self.particles.append(Particle(
                                b.x, b.y,
                                random.uniform(-120, 120), random.uniform(-120, 40),
                                random.choice([CLR_WHITE, CLR_RED_HI]), 0.25, 4.0
                            ))
                    break
            if not hit:
                kept_bullets.append(b)
        self.bullets = kept_bullets

        p_hit = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        alive_count = 0
        for mob in self.mobs:
            if not mob.alive:
                continue
            alive_count += 1
            mob.update(dt)
            if p_hit.colliderect(mob.get_rect()):
                self._trigger_death()
                return

        fx, fy = self.level_data["finish_pos"]
        fin_rect = pygame.Rect(int(fx - 36), int(fy - 44), 72, 92)
        if alive_count == 0 and p_hit.colliderect(fin_rect):
            self._start_intro_2()
            return

        target_cam = self.px - 400.0 + self.pvx * 0.28
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

    def _spawn_boss_spike_volley(self, is_rage: bool = False):
        self.boss_spike_attacks += 1
        should_drop = (self.boss_spike_attacks % 2 == 0)
        has_drop_already = self.holding_spike or any(s.dropped or s.can_drop for s in self.boss_spikes)
        drop_this = should_drop and not has_drop_already

        self.boss_attack_anim = 0.65
        count = 2 if not is_rage else 3
        px = self.px + self.pw / 2.0

        for i in range(count):
            spread = (i - (count - 1) / 2.0) * 165.0
            tx = max(70.0, min(INTERNAL_WIDTH - 100.0, px + spread))
            flight_t = (0.78 if is_rage else 0.90) + i * 0.08
            can_drop_i = (drop_this and i == 0)
            self.boss_spikes.append(BossSpikeProjectile(
                self.boss_x - 36.0, self.boss_y + 10.0,
                tx, float(self.floor_y),
                flight_time=flight_t,
                can_drop=can_drop_i
            ))
        self.audio.play("throw")

    def _start_boss_stomp(self):
        if self.boss_stomp_state != "none":
            return
        self.boss_stomp_state = "windup"
        self.boss_stomp_timer = 0.0
        self.boss_attack_anim = 0.85

    def _update_boss_fight(self, dt: float):
        self.boss_t += dt
        floor_rect = pygame.Rect(0, self.floor_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - self.floor_y)
        self._move_player(dt, [floor_rect], speed=440.0, jump_force=690.0, clamp_x=(18.0, float(INTERNAL_WIDTH - 18)))

        if self.boss_hurt_timer > 0:
            self.boss_hurt_timer = max(0.0, self.boss_hurt_timer - dt)
        if self.boss_rage_timer > 0:
            self.boss_rage_timer = max(0.0, self.boss_rage_timer - dt)
        if self.boss_attack_anim > 0:
            self.boss_attack_anim = max(0.0, self.boss_attack_anim - dt)

        if self.boss_hurt_timer > 0:
            self.boss_eye_state = "hurt"
        elif self.boss_rage_timer > 0:
            self.boss_eye_state = "rage"
        elif self.boss_attack_anim > 0 or self.boss_stomp_state != "none":
            self.boss_eye_state = "attack"
        else:
            self.boss_eye_state = "idle"

        # Плавная непрерывная фаза — босс НЕ телепортируется при входе/выходе из ярости!
        in_rage = (self.boss_rage_timer > 0 and self.boss_hurt_timer <= 0)
        move_spd = 1.60 if in_rage else 0.90
        self.boss_phase += dt * move_spd
        self.boss_x = 880.0 + math.sin(self.boss_phase) * 200.0
        self.boss_y = float(self.floor_y) - 148.0 - self.boss_leg_lift * 60.0 + math.sin(self.boss_t * 3.0) * 8.0

        # Отложенный удар ногами в комбо ярости
        if self.rage_followup_stomp_cd > 0 and self.boss_hurt_timer <= 0:
            self.rage_followup_stomp_cd -= dt
            if self.rage_followup_stomp_cd <= 0:
                self._start_boss_stomp()

        if self.boss_stomp_state == "windup":
            self.boss_stomp_timer += dt
            dur = 0.48 if in_rage else 0.62
            self.boss_leg_lift = min(1.0, self.boss_stomp_timer / dur)
            if self.boss_stomp_timer >= dur:
                self.boss_stomp_state = "slam"
                self.boss_stomp_timer = 0.0
        elif self.boss_stomp_state == "slam":
            self.boss_stomp_timer += dt
            self.boss_leg_lift = max(0.0, 1.0 - self.boss_stomp_timer / 0.14)
            if self.boss_stomp_timer >= 0.14:
                self.boss_leg_lift = 0.0
                self.boss_stomp_state = "none"
                self.audio.play("stomp")
                self._trigger_shake(0.24, 9.0)
                self.stomp_waves.append(StompWave(self.boss_x - 50.0, float(self.floor_y), -1))
                self.stomp_waves.append(StompWave(self.boss_x + 50.0, float(self.floor_y), 1))
                for _ in range(18):
                    self.particles.append(Particle(
                        self.boss_x + random.uniform(-80, 80), float(self.floor_y),
                        random.uniform(-200, 200), random.uniform(-240, -60),
                        CLR_WHITE, 0.45, 6.0, gravity=580.0
                    ))

        if self.boss_hurt_timer <= 0:
            self.boss_attack_cd -= dt
            if self.boss_attack_cd <= 0:
                if in_rage:
                    # В ярости: шипы + удар ногами с честной паузой 0.65с!
                    self._spawn_boss_spike_volley(is_rage=True)
                    self.rage_followup_stomp_cd = 0.65
                    self.boss_attack_cd = 1.65
                else:
                    if self.boss_spike_attacks > 0 and random.random() < 0.28:
                        self._start_boss_stomp()
                        self.boss_attack_cd = 1.45
                    else:
                        self._spawn_boss_spike_volley(is_rage=False)
                        self.boss_attack_cd = 1.50

        p_rect = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        boss_rect = pygame.Rect(int(self.boss_x - 86), int(self.boss_y - 72), 172, 152)

        if self.boss_hurt_timer <= 0 and p_rect.colliderect(boss_rect):
            self._trigger_death()
            return

        kept_spikes: List[BossSpikeProjectile] = []
        for sp in self.boss_spikes:
            sp.update(dt)
            if not sp.alive:
                continue
            sr = sp.get_rect()
            if sp.dropped:
                if not self.holding_spike and p_rect.colliderect(sr.inflate(16, 16)):
                    self.holding_spike = True
                    self.audio.play("pickup")
                    continue
            else:
                # Голубой выпадающий шип не убивает при падении
                if not sp.can_drop and p_rect.colliderect(sr):
                    self._trigger_death()
                    return
            kept_spikes.append(sp)
        self.boss_spikes = kept_spikes

        kept_waves: List[StompWave] = []
        for w in self.stomp_waves:
            w.update(dt)
            if not w.alive:
                continue
            if p_rect.colliderect(w.get_rect()):
                self._trigger_death()
                return
            kept_waves.append(w)
        self.stomp_waves = kept_waves

        kept_thrown: List[PlayerThrownSpike] = []
        for ts in self.thrown_spikes:
            ts.update(dt)
            if not ts.alive:
                continue
            if ts.hits_boss(self.boss_x, self.boss_y, 96.0):
                self.boss_hp -= 1
                self.boss_hurt_timer = 0.55
                self.boss_rage_timer = 4.2
                self.boss_attack_cd = 0.85
                self.boss_stomp_state = "none"
                self.boss_leg_lift = 0.0
                self.rage_followup_stomp_cd = 0.0
                self.audio.play("boss_hurt")
                self._trigger_shake(0.28, 10.0)
                for _ in range(26):
                    ang = random.random() * math.pi * 2
                    spd = random.uniform(80, 320)
                    self.particles.append(Particle(
                        self.boss_x, self.boss_y,
                        math.cos(ang) * spd, math.sin(ang) * spd - 40.0,
                        random.choice([CLR_WHITE, CLR_RED, CLR_CYAN]),
                        0.55, 7.0, gravity=340.0
                    ))
                if self.boss_hp <= 0:
                    self._kill_boss()
                    return
                continue
            kept_thrown.append(ts)
        self.thrown_spikes = kept_thrown

    def _kill_boss(self):
        self.phase = "BOSS_DYING"
        self.boss_dying_timer = 0.0
        self.boss_spikes.clear()
        self.thrown_spikes.clear()
        self.stomp_waves.clear()
        self.holding_spike = False
        self.audio.stop_music()
        self.audio.play("boss_die")
        self._trigger_shake(0.60, 14.0)

        for _ in range(90):
            ang = random.random() * math.pi * 2
            spd = random.uniform(80.0, 520.0)
            self.particles.append(Particle(
                self.boss_x + random.uniform(-60, 60),
                self.boss_y + random.uniform(-50, 50),
                math.cos(ang) * spd, math.sin(ang) * spd - 80.0,
                random.choice([CLR_WHITE, CLR_INK, CLR_RED]),
                random.uniform(0.6, 1.4), random.uniform(7, 14), gravity=420.0
            ))

    def _update_death_anim(self, dt: float):
        self.death_timer += dt
        if not self.shattered and self.death_timer >= 1.0:
            self.shattered = True
            self.audio.play("shatter")
            self._trigger_shake(0.30, 11.0)
            self.death_shards = build_shatter_shards(
                self.player_sprite,
                INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                scale=2, cols=6, rows=8, life=3.0
            )
            for _ in range(30):
                ang = random.random() * math.pi * 2
                spd = random.uniform(80.0, 320.0)
                self.particles.append(Particle(
                    INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                    math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                    random.choice([CLR_RED, CLR_WHITE, CLR_CYAN]),
                    0.65, 6.0, gravity=460.0
                ))

        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    def draw(self):
        self.canvas.fill((0, 0, 0))

        ox, oy = 0, 0
        if self.shake_timer > 0.0:
            mag = self.shake_intensity
            ox = int(random.uniform(-mag, mag))
            oy = int(random.uniform(-mag, mag))

        if self.phase in ("INTRO_1", "INTRO_2", "OUTRO"):
            self._draw_cutscene(ox, oy)
        elif self.phase == "STAGE_CLEAR":
            self._draw_stage_clear(ox, oy)
        elif self.phase in ("TELEPORT_TO_BOSS", "BOSS_FIGHT", "BOSS_DYING"):
            self._draw_boss_arena(ox, oy)
        elif self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)

        win_w, win_h = self.screen.get_size()
        if win_w <= 0 or win_h <= 0:
            return
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
        sw = max(1, int(INTERNAL_WIDTH * scale))
        sh = max(1, int(INTERNAL_HEIGHT * scale))
        dx = (win_w - sw) // 2
        dy = (win_h - sh) // 2

        scaled = pygame.transform.scale(self.canvas, (sw, sh)) if (sw != INTERNAL_WIDTH or sh != INTERNAL_HEIGHT) else self.canvas
        if dx > 0 or dy > 0:
            self.screen.fill((0, 0, 0))
        self.screen.blit(scaled, (dx, dy))
        pygame.display.flip()

    def _draw_cutscene(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        shown = text[:self.cut_char]

        if style == "scary":
            jx = ox + int(random.uniform(-4, 4))
            jy = oy + int(random.uniform(-4, 4))
            font = self.font_huge if len(text) <= 28 else load_font(36, bold=True, mono=True)
            draw_text(self.canvas, font, shown, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)
        elif style == "thought":
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_THOUGHT,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))
        else:
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_player_with_ak(self, sx: int, sy: int):
        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (sx, sy))

        gun = self.ak47_img if self.facing_right else pygame.transform.flip(self.ak47_img, True, False)
        recoil = int((self.recoil_t / 0.07) * 5) if self.recoil_t > 0 else 0
        if self.facing_right:
            gx = sx + 10 - recoil
            gy = sy + 18
            mx = gx + gun.get_width()
        else:
            gx = sx - gun.get_width() + 28 + recoil
            gy = sy + 18
            mx = gx - 10

        self.canvas.blit(gun, (gx, gy))

        if self.muzzle_t > 0:
            my = gy + 4
            pygame.draw.rect(self.canvas, CLR_AMBER, (mx, my - 3, 12, 8))
            pygame.draw.rect(self.canvas, CLR_WHITE, (mx + 2, my - 1, 7, 4))

    def _draw_stage_clear(self, ox: int, oy: int):
        self.sky_bg.draw(self.canvas)
        cam_x = self.camera_x - ox
        cam_y = -oy

        for plat in self.level_data["platforms"]:
            r = pygame.Rect(int(plat.x - cam_x), int(plat.y - cam_y), plat.w, plat.h)
            if r.right >= -40 and r.left <= INTERNAL_WIDTH + 40:
                draw_three_stripe_platform(self.canvas, r)

        alive_mobs = sum(1 for m in self.mobs if m.alive)
        fx, fy = self.level_data["finish_pos"]
        fsx = int(fx - cam_x)
        fsy = int(fy - cam_y)
        if -80 <= fsx <= INTERNAL_WIDTH + 80:
            col = CLR_EMERALD if alive_mobs == 0 else (180, 194, 210)
            pygame.draw.rect(self.canvas, CLR_INK, (fsx - 24, fsy - 36, 48, 84), 4)
            portal_s = pygame.Surface((40, 76), pygame.SRCALPHA)
            portal_s.fill((*col, 150 if alive_mobs == 0 else 70))
            self.canvas.blit(portal_s, (fsx - 20, fsy - 32))
            if alive_mobs == 0:
                pulse = int(math.sin(time.time() * 7.0) * 4)
                pygame.draw.rect(self.canvas, CLR_WHITE, (fsx - 10, fsy - 16 + pulse, 20, 44), 2)

        for mob in self.mobs:
            if not mob.alive:
                continue
            msx = int(mob.x - cam_x)
            msy = int(mob.y - cam_y)
            if -70 <= msx <= INTERNAL_WIDTH + 70:
                msurf = self.mob_sprites[2] if mob.hurt_timer > 0 else self.mob_sprites[int(mob.walk_t) % 2]
                self.canvas.blit(msurf, (msx, msy))

        for sh in self.shards:
            sh.draw(self.canvas, cam_x, cam_y)
        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)
        for b in self.bullets:
            b.draw(self.canvas, cam_x, cam_y)

        self._draw_player_with_ak(int(self.px - cam_x), int(self.py - cam_y))

        killed = self.total_mobs - alive_mobs
        draw_text(self.canvas, self.font_mono, f"МОНСТРЫ: {killed} / {self.total_mobs}", CLR_WHITE, pos=(22, 16))

    def _draw_boss_arena(self, ox: int, oy: int):
        rage_tint = 1.0 if (self.phase == "BOSS_FIGHT" and self.boss_rage_timer > 0) else 0.0
        self.sky_bg.draw(self.canvas, rage_tint=rage_tint)

        floor_r = pygame.Rect(ox, self.floor_y + oy, INTERNAL_WIDTH, 42)
        draw_three_stripe_platform(self.canvas, floor_r)
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + 42 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        if self.phase in ("TELEPORT_TO_BOSS", "BOSS_FIGHT"):
            draw_giant_tripod_boss(
                self.canvas,
                self.boss_x + ox, self.boss_y + oy,
                float(self.floor_y + oy),
                self.boss_eye_state,
                (self.px + self.pw / 2.0, self.py + self.ph / 2.0),
                self.boss_t,
                leg_lift=self.boss_leg_lift,
                hurt_flash=self.boss_hurt_timer
            )

        for sp in self.boss_spikes:
            sp.draw(self.canvas)
        for ts in self.thrown_spikes:
            ts.draw(self.canvas)
        for w in self.stomp_waves:
            w.draw(self.canvas)

        if self.phase == "TELEPORT_TO_BOSS":
            prog = min(1.0, self.tp_timer / self.tp_duration)
            intensity = math.sin(prog * math.pi)
            bw = max(4, int(52 * intensity))
            col_s = pygame.Surface((bw + 16, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(col_s, (255, 255, 255, int(190 * intensity)), (8, 0, bw, INTERNAL_HEIGHT))
            cx = int(self.px + self.pw / 2.0)
            cy = int(self.py + self.ph / 2.0)
            self.canvas.blit(col_s, (cx - (bw + 16) // 2, 0))

            sp = self.player_sprite
            sw = max(2, int(sp.get_width() * max(0.1, prog)))
            sh = max(2, int(sp.get_height() * (1.0 + (1.0 - prog) * 0.8)))
            scaled = pygame.transform.scale(sp, (sw, sh))
            scaled.set_alpha(int(255 * prog))
            self.canvas.blit(scaled, scaled.get_rect(center=(cx, cy)))
        else:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            sx = int(self.px + ox)
            sy = int(self.py + oy)
            self.canvas.blit(sp, (sx, sy))

            if self.holding_spike:
                hx = sx + (int(self.pw) + 8 if self.facing_right else -8)
                hy = sy + 20
                pts = [(hx, hy - 14), (hx + 10, hy + 8), (hx - 10, hy + 8)]
                pygame.draw.polygon(self.canvas, CLR_CYAN, pts)
                pygame.draw.polygon(self.canvas, CLR_INK, pts, 3)

        for p in self.particles:
            p.draw(self.canvas, -ox, -oy)

        if self.phase == "BOSS_FIGHT":
            bar_w = 420
            bar_h = 20
            bx = INTERNAL_WIDTH // 2 - bar_w // 2
            by = 20
            pygame.draw.rect(self.canvas, CLR_INK, (bx - 3, by - 3, bar_w + 6, bar_h + 6))
            pygame.draw.rect(self.canvas, (28, 36, 48), (bx, by, bar_w, bar_h))
            fill = int(bar_w * max(0.0, self.boss_hp / self.boss_max_hp))
            if fill > 0:
                col = CLR_RED if self.boss_rage_timer > 0 else CLR_WHITE
                pygame.draw.rect(self.canvas, col, (bx, by, fill, bar_h))
            for i in range(1, self.boss_max_hp):
                dx = bx + int(i * (bar_w / self.boss_max_hp))
                pygame.draw.rect(self.canvas, CLR_INK, (dx, by, 3, bar_h))
            draw_text(self.canvas, self.font_mono, f"{self.boss_hp} / {self.boss_max_hp}",
                      CLR_WHITE, center=(INTERNAL_WIDTH // 2, by + bar_h + 15))

    def _draw_death_anim(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 3")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission3Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()