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
CLR_INK          = (12, 10, 18)
CLR_WHITE        = (252, 252, 254)
CLR_FLOOR_SUB    = (232, 234, 240)
CLR_TEXT_PRIMARY = (246, 248, 252)

CLR_RED          = (236, 40, 58)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (112, 14, 26)
CLR_GREEN        = (52, 218, 108)
CLR_PINK         = (255, 68, 184)
CLR_PINK_HI      = (255, 178, 224)
CLR_CYAN         = (72, 222, 248)
CLR_AMBER        = (252, 204, 58)
CLR_PURPLE       = (156, 62, 244)

PARTY_COLORS = [CLR_PINK, CLR_CYAN, CLR_AMBER, CLR_GREEN, CLR_PURPLE]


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
# АУДИО (party.mp3 + SFX)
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
        rng = random.Random(1313)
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
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["dash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 220, 0.12, 0.20, True)))
        self.sfx["pop"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 60, 0.12, 0.18, False, noise=True)))
        self.sfx["hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 65, 0.28, 0.30, True, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["teleport"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 1220, 0.52, 0.26, True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def start_party_music(self):
        if not self.enabled or self.music_playing:
            return
        p = find_file(
            "party.mp3",
            os.path.join("Assets", "party.mp3"),
            os.path.join("Assets", "sounds", "party.mp3"),
            os.path.join("sounds", "party.mp3"),
            "party.ogg", "party.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.86)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception as e:
                print(f"[Story13] Cannot play party.mp3: {e}")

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
# ВИЗУАЛ: ЧАСТИЦЫ, ОСКОЛКИ, ДИСКО-ШАР, СЕРДЕЧКИ И ПАДАЮЩИЕ МАЛЕНЬКИЕ БОМБЫ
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


_HEART_CACHE: Dict[int, pygame.Surface] = {}


def get_pixel_heart(scale: int = 3) -> pygame.Surface:
    if scale in _HEART_CACHE:
        return _HEART_CACHE[scale]
    rows = [
        "01100110",
        "11111111",
        "12111111",
        "11111111",
        "01111110",
        "00111100",
        "00011000",
    ]
    base = pygame.Surface((8, 7), pygame.SRCALPHA)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == "1":
                base.set_at((x, y), (*CLR_PINK, 255))
            elif ch == "2":
                base.set_at((x, y), (*CLR_WHITE, 255))
    scaled = pygame.transform.scale(base, (8 * scale, 7 * scale))
    _HEART_CACHE[scale] = scaled
    return scaled


def draw_disco_ball(surface: pygame.Surface, cx: int, cy: int, radius: int, t: float,
                    intensity: float = 1.0, tired: bool = False):
    ray_s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    ray_alpha = int(14 if tired else min(58, 28 * intensity))
    spin_spd = 0.25 if tired else (1.0 + (intensity - 1.0) * 0.9)
    for k in range(5):
        ang = math.sin(t * (1.2 + k * 0.25) * spin_spd + k * 1.4) * 1.15 + math.pi * 0.5
        col = PARTY_COLORS[k % len(PARTY_COLORS)]
        spread = 0.14
        p1 = (cx, cy)
        p2 = (cx + math.cos(ang - spread) * 900, cy + math.sin(ang - spread) * 900)
        p3 = (cx + math.cos(ang + spread) * 900, cy + math.sin(ang + spread) * 900)
        pygame.draw.polygon(ray_s, (*col, ray_alpha), [p1, p2, p3])
    surface.blit(ray_s, (0, 0))

    pygame.draw.line(surface, CLR_INK, (cx, 0), (cx, cy - radius), 4)
    pygame.draw.rect(surface, CLR_INK, (cx - 12, cy - radius - 8, 24, 10))
    pygame.draw.rect(surface, (160, 168, 184), (cx - 9, cy - radius - 6, 18, 6))

    ball = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
    bc = radius + 4
    pygame.draw.circle(ball, CLR_INK, (bc, bc), radius + 3)
    pygame.draw.circle(ball, (198, 206, 222), (bc, bc), radius)

    rows = 7
    tile_h = (radius * 2) // rows
    for ry in range(rows):
        y0 = bc - radius + ry * tile_h
        dy = (y0 + tile_h * 0.5) - bc
        if abs(dy) >= radius - 2:
            continue
        half_w = math.sqrt(max(0.0, radius * radius - dy * dy))
        cols = max(3, int((half_w * 2) / 14))
        for rx in range(cols):
            phase = (rx / cols) * math.pi * 2.0 + t * (0.45 if tired else 2.2 * spin_spd)
            x_norm = math.cos(phase)
            if x_norm <= -0.15:
                continue
            tx = bc + math.sin(phase) * (half_w - 6)
            tw = max(4, int(13 * (0.4 + 0.6 * max(0.0, x_norm))))
            tile_r = pygame.Rect(int(tx - tw // 2), int(y0 + 1), tw, max(3, tile_h - 2))
            sparkle = (not tired) and (int(t * 7.0 * spin_spd + ry * 3 + rx * 5) % 9 == 0)
            if sparkle:
                fcol = PARTY_COLORS[(rx + ry) % len(PARTY_COLORS)]
            else:
                shade = int((145 if tired else 170) + 82 * max(0.0, x_norm))
                fcol = (min(255, shade), min(255, shade), min(255, shade + 12))
            pygame.draw.rect(ball, fcol, tile_r)
            pygame.draw.rect(ball, (72, 78, 96), tile_r, 1)

    pygame.draw.circle(ball, CLR_INK, (bc, bc), radius + 2, 4)
    surface.blit(ball, (cx - bc, cy - bc))


class FallingBomb:
    """Маленькая летящая с неба бомба."""
    def __init__(self, x: float, y: float, vx: float, vy: float, floor_y: int, radius: int = 16):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.floor_y = floor_y
        self.radius = radius
        self.alive = True
        self.age = 0.0
        self.tint = random.choice([CLR_RED, CLR_PINK, CLR_AMBER])

    def update(self, dt: float) -> bool:
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y + self.radius >= self.floor_y:
            self.alive = False
            return True  # ударилась о пол -> взрыв
        return False

    def get_hitbox(self) -> pygame.Rect:
        r = max(8, self.radius - 3)
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def predict_land_x(self) -> float:
        if self.vy <= 1.0:
            return self.x
        rem_t = max(0.0, (self.floor_y - self.radius - self.y) / self.vy)
        return self.x + self.vx * rem_t

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        r = self.radius

        # Тень / лёгкий маркер места падения на полу
        lx = int(self.predict_land_x())
        if 0 <= lx <= INTERNAL_WIDTH:
            prog = max(0.0, min(1.0, (self.y + 40.0) / max(1.0, self.floor_y + 40.0)))
            sh_w = int(8 + prog * (r * 2.1))
            sh_s = pygame.Surface((sh_w + 4, 8), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_s, (236, 40, 58, int(35 + prog * 115)), (2, 1, sh_w, 6))
            surface.blit(sh_s, (lx - (sh_w + 4) // 2, self.floor_y - 4))

        # Корпус маленькой бомбы
        pygame.draw.circle(surface, CLR_INK, (ix, iy), r + 3)
        pygame.draw.circle(surface, (42, 44, 56), (ix, iy), r)
        pygame.draw.circle(surface, (96, 102, 118), (ix - r // 3, iy - r // 3), max(3, r // 3))
        pygame.draw.circle(surface, self.tint, (ix, iy + 2), max(3, r // 4))

        # Короткий фитиль с искрой сверху
        pygame.draw.line(surface, (186, 134, 72), (ix, iy - r), (ix + 5, iy - r - 8), 3)
        sr = 4 + int(math.sin(self.age * 32.0) * 1.5)
        pygame.draw.circle(surface, CLR_AMBER, (ix + 6, iy - r - 9), sr)
        pygame.draw.circle(surface, CLR_WHITE, (ix + 6, iy - r - 9), max(1, sr // 2))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 13-Й МИССИИ
# ==============================================================================
class Mission13Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)

        self.floor_y = 590
        self.disco_y = 128.0
        self.scene_t = 0.0

        # Фазы:
        # INTRO -> WAVE_1 -> MSG_1 -> WAVE_2 -> MSG_2 -> WAVE_3 -> OUTRO_MSG -> TELEPORT_OUT
        # + DEATH_ANIM
        self.phase = "INTRO"
        self.retry_wave = "WAVE_1"
        self.audio.start_party_music()

        self.text_lines: List[Tuple[str, Tuple[int, int, int]]] = []
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = None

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
        self.dash_cd = 0.0
        self.dash_dur = 0.0
        self.is_dashing = False
        self.dash_trails: List[Dict[str, Any]] = []

        self.hp = 3
        self.max_hp = 3
        self.invuln_t = 0.0

        # Волны бомб
        self.wave_timer = 0.0
        self.wave_duration = 11.0
        self.spawn_cd = 0.0
        self.bombs: List[FallingBomb] = []
        self.hearts: List[Dict[str, Any]] = []

        # Телепорт в конце
        self.tp_timer = 0.0
        self.tp_duration = 1.05

        # Смерть
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        self._start_intro()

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
    def _start_text_block(self, phase: str, lines: List[Tuple[str, Tuple[int, int, int]]], next_fn):
        self.phase = phase
        self.text_lines = lines
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = next_fn

    def _start_intro(self):
        self._start_text_block("INTRO", [
            ("Молодец! Но я хочу тебя развеселить!!! Уклоняйся или СдОхНи!! <3 <3 <3 xD xD", CLR_PINK),
        ], lambda: self._start_wave("WAVE_1", 11.0))

    def _start_wave(self, wave_name: str, duration: float):
        self.phase = wave_name
        self.retry_wave = wave_name
        self.wave_timer = 0.0
        self.wave_duration = duration
        self.spawn_cd = 0.25
        self.bombs.clear()
        self.hp = self.max_hp
        self.invuln_t = 0.0
        self.is_dashing = False
        self.dash_cd = 0.0
        self.dash_trails.clear()
        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.on_ground = True
        self.audio.start_party_music()

    def _start_msg_1(self):
        self.bombs.clear()
        self._spawn_hearts(10)
        self._start_text_block("MSG_1", [
            ("С кАжДыМ рАзОм я Лублу тибя всо больше!!! <3", CLR_PINK),
        ], lambda: self._start_wave("WAVE_2", 12.0))

    def _start_msg_2(self):
        self.bombs.clear()
        self._start_text_block("MSG_2", [
            ("вСе ВыжиВшие в ИзмЕреНияХ тАкиЕ груСтНые... (((", CLR_PURPLE),
            ("а Ты Веселый", CLR_RED),
        ], lambda: self._start_wave("WAVE_3", 13.0))

    def _start_outro_msg(self):
        self.bombs.clear()
        self.audio.fadeout_music(2600)
        self._start_text_block("OUTRO_MSG", [
            ("Ой ой ой, а чтО этО мы ТакиЕ грустные ???)", CLR_PINK),
            ("фууух... я устала.", CLR_INK),
            ("ладна, адыхай <3", CLR_PINK),
        ], self._start_teleport_out)

    def _start_teleport_out(self):
        self.phase = "TELEPORT_OUT"
        self.tp_timer = 0.0
        self.audio.play("teleport")
        self._trigger_shake(0.24, 6.0)
        cx = self.px + self.pw / 2.0
        cy = self.py + self.ph / 2.0
        for _ in range(40):
            self.particles.append(Particle(
                cx + random.uniform(-22, 22), cy + random.uniform(-28, 28),
                random.uniform(-120, 120), random.uniform(-340, -80),
                random.choice([CLR_CYAN, CLR_PINK, CLR_WHITE]), 0.72, 6.0
            ))

    def _spawn_hearts(self, count: int):
        for _ in range(count):
            self.hearts.append({
                "x": random.uniform(220, INTERNAL_WIDTH - 220),
                "y": random.uniform(120, 260),
                "vx": random.uniform(-65, 65),
                "vy": random.uniform(-110, -45),
                "life": random.uniform(1.2, 2.2),
                "sc": random.choice([2, 3, 4]),
            })

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self.bombs.clear()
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

                if self.phase in ("INTRO", "MSG_1", "MSG_2", "OUTRO_MSG") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_text()
                elif self.phase in ("WAVE_1", "WAVE_2", "WAVE_3") and event.key in (pygame.K_q, pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self._try_dash()
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    dur = 11.0 if self.retry_wave == "WAVE_1" else (12.0 if self.retry_wave == "WAVE_2" else 13.0)
                    self._start_wave(self.retry_wave, dur)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO", "MSG_1", "MSG_2", "OUTRO_MSG"):
                    self._advance_text()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        dur = 11.0 if self.retry_wave == "WAVE_1" else (12.0 if self.retry_wave == "WAVE_2" else 13.0)
                        self._start_wave(self.retry_wave, dur)

    def _advance_text(self):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt, _ = self.text_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.text_lines) and self.dlg_next_fn:
                self.dlg_next_fn()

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
        self.scene_t += dt
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.hearts = [h for h in self.hearts if self._tick_heart(h, dt)]

        if self.phase in ("INTRO", "MSG_1", "MSG_2", "OUTRO_MSG"):
            if self.phase == "OUTRO_MSG" and self.dlg_idx >= 1:
                self.disco_y += (186.0 - self.disco_y) * min(1.0, dt * 1.8)
            self._update_text(dt)
        elif self.phase in ("WAVE_1", "WAVE_2", "WAVE_3"):
            self._update_wave(dt)
        elif self.phase == "TELEPORT_OUT":
            self.tp_timer += dt
            if random.random() < 0.55:
                self.particles.append(Particle(
                    self.px + self.pw / 2.0 + random.uniform(-16, 16),
                    self.py + self.ph / 2.0 + random.uniform(-20, 20),
                    random.uniform(-60, 60), random.uniform(-320, -110),
                    random.choice([CLR_CYAN, CLR_PINK, CLR_WHITE]), 0.45, 5.0
                ))
            if self.tp_timer >= self.tp_duration:
                self.completed = True
                self.running = False
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _tick_heart(self, h: Dict[str, Any], dt: float) -> bool:
        h["x"] += h["vx"] * dt
        h["y"] += h["vy"] * dt
        h["vy"] += 110.0 * dt
        h["life"] -= dt
        return h["life"] > 0

    def _update_text(self, dt: float):
        if self.dlg_idx >= len(self.text_lines):
            return
        txt, _ = self.text_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.032:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.dlg_pause += dt
            wait = 2.0 if len(txt) > 45 else 1.45
            if self.dlg_pause >= wait:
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
            self.coyote = 0.12
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if jump_held:
            self.jump_buf = 0.12
        else:
            self.jump_buf = max(0.0, self.jump_buf - dt)

        if self.jump_buf > 0.0 and self.coyote > 0.0 and not self.is_dashing:
            self.pvy = -660.0
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        if not self.is_dashing:
            self.pvy += BASE_GRAVITY * dt
        else:
            self.pvy = 0.0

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

    def _spawn_wave_bombs(self):
        pcx = self.px + self.pw / 2.0
        if self.phase == "WAVE_1":
            # Первая атака: умеренный темп
            bx = random.uniform(70.0, INTERNAL_WIDTH - 70.0)
            if random.random() < 0.35:
                bx = max(60.0, min(INTERNAL_WIDTH - 60.0, pcx + random.uniform(-120, 120)))
            self.bombs.append(FallingBomb(bx, -30.0, random.uniform(-25, 25), random.uniform(330, 410), self.floor_y, radius=16))
            self.spawn_cd = random.uniform(0.42, 0.58)
        elif self.phase == "WAVE_2":
            # Интенсивнее!
            cnt = 2 if random.random() < 0.45 else 1
            for i in range(cnt):
                bx = random.uniform(60.0, INTERNAL_WIDTH - 60.0)
                if i == 0 and random.random() < 0.45:
                    bx = max(60.0, min(INTERNAL_WIDTH - 60.0, pcx + random.uniform(-100, 100)))
                self.bombs.append(FallingBomb(bx, -30.0 - i * 45, random.uniform(-65, 65), random.uniform(470, 560), self.floor_y, radius=15))
            self.spawn_cd = random.uniform(0.24, 0.34)
        else:
            # Очень быстрая атака!
            cnt = 2 if random.random() < 0.65 else 1
            for i in range(cnt):
                bx = random.uniform(50.0, INTERNAL_WIDTH - 50.0)
                if i == 0 and random.random() < 0.5:
                    bx = max(50.0, min(INTERNAL_WIDTH - 50.0, pcx + random.uniform(-90, 90)))
                self.bombs.append(FallingBomb(bx, -30.0 - i * 40, random.uniform(-110, 110), random.uniform(640, 780), self.floor_y, radius=15))
            self.spawn_cd = random.uniform(0.15, 0.22)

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
        if self.spawn_cd <= 0.0 and self.wave_timer < self.wave_duration - 1.1:
            self._spawn_wave_bombs()

        p_hit = pygame.Rect(int(self.px + 6), int(self.py + 6), int(self.pw - 12), int(self.ph - 8))
        kept: List[FallingBomb] = []
        for b in self.bombs:
            landed = b.update(dt)
            if p_hit.colliderect(b.get_hitbox()):
                self._damage_player()
                self._explode_small(b.x, b.y, b.tint)
                if self.phase == "DEATH_ANIM":
                    return
                continue
            if landed:
                self.audio.play("pop")
                self._explode_small(b.x, float(self.floor_y) - 6.0, b.tint)
                # Небольшой радиус взрыва при ударе о пол
                blast = pygame.Rect(int(b.x - 24), int(self.floor_y - 30), 48, 32)
                if p_hit.colliderect(blast):
                    self._damage_player()
                    if self.phase == "DEATH_ANIM":
                        return
                continue
            kept.append(b)
        self.bombs = kept

        if self.wave_timer >= self.wave_duration and len(self.bombs) == 0:
            if self.phase == "WAVE_1":
                self._start_msg_1()
            elif self.phase == "WAVE_2":
                self._start_msg_2()
            else:
                self._start_outro_msg()

    def _explode_small(self, x: float, y: float, tint: Tuple[int, int, int]):
        for _ in range(10):
            ang = random.uniform(-math.pi, 0.0)
            spd = random.uniform(70, 240)
            self.particles.append(Particle(
                x, y, math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([tint, CLR_AMBER, CLR_WHITE, CLR_INK]),
                random.uniform(0.24, 0.42), 5.0, gravity=440.0
            ))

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
                    random.choice([CLR_RED, CLR_PINK, CLR_WHITE]), 0.65, 6.0, gravity=460.0
                ))
        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_WHITE)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)
        else:
            self._draw_scene(ox, oy)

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

    def _draw_scene(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)

        if self.phase == "WAVE_3":
            disco_int = 1.9
        elif self.phase == "WAVE_2":
            disco_int = 1.4
        else:
            disco_int = 1.0
        is_tired = (self.phase == "OUTRO_MSG" and self.dlg_idx >= 1) or self.phase == "TELEPORT_OUT"

        draw_disco_ball(self.canvas, INTERNAL_WIDTH // 2 + ox, int(self.disco_y + oy), 62,
                        self.scene_t, intensity=disco_int, tired=is_tired)

        # Пол арены (та же белая сцена из 12 миссии)
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, CLR_FLOOR_SUB, (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        # Летящие сердечки
        for h in self.hearts:
            hs = get_pixel_heart(h["sc"])
            hs.set_alpha(int(min(255, (h["life"] / 1.2) * 255)))
            self.canvas.blit(hs, (int(h["x"]), int(h["y"])))
            hs.set_alpha(255)

        # Падающие маленькие бомбы
        for b in self.bombs:
            b.draw(self.canvas)

        # Шлейф Dash
        for t in self.dash_trails:
            a = int(180 * (t["life"] / t["max_life"]))
            ts = pygame.Surface((26, 34), pygame.SRCALPHA)
            ts.fill((*CLR_CYAN, a))
            self.canvas.blit(ts, (int(t["x"] - 13), int(t["y"] - 17)))

        # Speedy (или телепортация в конце)
        if self.phase == "TELEPORT_OUT":
            p = min(1.0, self.tp_timer / self.tp_duration)
            env = math.sin(p * math.pi)
            bw = max(4, int(56 * env))
            cx = int(self.px + self.pw / 2.0 + ox)
            cy = int(self.py + self.ph / 2.0 + oy)
            col_s = pygame.Surface((bw + 24, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(col_s, (*CLR_PINK, int(115 * env)), (6, 0, bw + 12, INTERNAL_HEIGHT))
            pygame.draw.rect(col_s, (*CLR_WHITE, int(220 * env)), (12, 0, bw, INTERNAL_HEIGHT))
            self.canvas.blit(col_s, (cx - (bw + 24) // 2, 0))

            ratio = max(0.04, 1.0 - p)
            sp = self.player_sprite
            sw = max(2, int(sp.get_width() * ratio))
            sh = max(2, int(sp.get_height() * (1.0 + p * 0.9)))
            sc = pygame.transform.scale(sp, (sw, sh))
            sc.set_alpha(int(255 * ratio))
            self.canvas.blit(sc, sc.get_rect(center=(cx, cy)))
        elif self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        for p in self.particles:
            p.draw(self.canvas)

        # Реплики на фоне
        if self.phase in ("INTRO", "MSG_1", "MSG_2", "OUTRO_MSG") and self.dlg_idx < len(self.text_lines):
            txt, col = self.text_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 140)
            lh = self.font_head.get_height() + 8
            base_y = 282
            for i, ln in enumerate(lines):
                draw_text(self.canvas, self.font_head, ln, col,
                          center=(INTERNAL_WIDTH // 2 + ox, base_y + i * lh))

        # Минималистичные 3 ячейки HP во время волн
        if self.phase in ("WAVE_1", "WAVE_2", "WAVE_3"):
            for i in range(self.max_hp):
                hr = pygame.Rect(24 + i * 32, 20, 24, 18)
                pygame.draw.rect(self.canvas, CLR_INK, hr)
                pygame.draw.rect(self.canvas, CLR_PINK if i < self.hp else (210, 210, 220), hr.inflate(-4, -4))

        # Плавное затухание в конце телепортации
        if self.phase == "TELEPORT_OUT" and self.tp_timer > 0.55:
            fade = int(min(255, ((self.tp_timer - 0.55) / 0.50) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, fade))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 13")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission13Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()