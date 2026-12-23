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

CLR_INK          = (10, 8, 16)
CLR_BLACK        = (0, 0, 0)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_THOUGHT = (178, 224, 255)

CLR_RED          = (232, 34, 52)
CLR_RED_HI       = (255, 138, 148)
CLR_RED_DARK     = (104, 10, 22)
CLR_CRIMSON      = (165, 16, 32)

CLR_PARRY_GRAY   = (196, 204, 214)
CLR_PARRY_GLOW   = (226, 232, 240)
CLR_CYAN         = (72, 222, 248)
CLR_AMBER        = (252, 198, 56)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНА / СПРАЙТА БОССА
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


def load_optional_boss_sprite() -> Optional[pygame.Surface]:
    p = find_file(
        "boss6.png", "boss6.jpg", "komok.png", "shadow.png",
        "hidden.png", "face.png", "hidden_face.png", "boss.png",
    )
    if not p:
        return None
    try:
        img = pygame.image.load(p)
        try:
            img = img.convert_alpha()
        except Exception:
            img = img.convert()
        scale = min(230.0 / max(1, img.get_width()), 230.0 / max(1, img.get_height()))
        return pygame.transform.scale(img, (max(1, int(img.get_width() * scale)), max(1, int(img.get_height() * scale))))
    except Exception:
        return None


def load_space_bg() -> pygame.Surface:
    p = find_file("bg1.png", "bg1.jpg", "bg.png", "bg.jpg")
    if p:
        try:
            img = pygame.image.load(p).convert()
            return pygame.transform.scale(img, (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    for y in range(0, INTERNAL_HEIGHT, 8):
        k = y / INTERNAL_HEIGHT
        c = (int(10 + 18 * k), int(10 + 14 * k), int(24 + 42 * k))
        pygame.draw.rect(surf, c, (0, y, INTERNAL_WIDTH, 8))
    rng = random.Random(42)
    for _ in range(120):
        sx = rng.randint(0, INTERNAL_WIDTH // 4 - 1) * 4
        sy = rng.randint(0, INTERNAL_HEIGHT // 4 - 1) * 4
        sz = 4 if rng.random() > 0.7 else 2
        pygame.draw.rect(surf, (235, 242, 255), (sx, sy, sz, sz))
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


# ==============================================================================
# АУДИО (extremefight.mp3 + ЗВОНКИЙ PARRY + DASH + ТРЕЩИНА)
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
        rng = random.Random(606)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.3
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.65 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.35
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _make_parry_wav(self) -> bytes:
        """Звонкий металлический удар PARRY!"""
        rate = 22050
        dur = 0.28
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        for i in range(n):
            t = i / n
            env = (1.0 - t) ** 1.6
            w = (
                0.5 * math.sin(2 * math.pi * 880 * (i / rate)) +
                0.35 * math.sin(2 * math.pi * 1320 * (i / rate)) +
                0.25 * math.sin(2 * math.pi * 2110 * (i / rate))
            )
            val = int(max(-32767, min(32767, 0.35 * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(105, 58, 0.16, 0.25, True)))
        self.sfx["laugh"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 90, 0.55, 0.28, True, noise=True)))
        self.sfx["crack"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(190, 48, 0.36, 0.30, False, noise=True)))
        self.sfx["rip"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(120, 38, 0.65, 0.30, False, noise=True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["dash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 210, 0.12, 0.22, True)))
        self.sfx["laser"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(740, 140, 0.22, 0.22, True)))
        self.sfx["smash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(150, 40, 0.32, 0.32, False, noise=True)))
        self.sfx["throw"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(380, 780, 0.12, 0.20, True)))
        self.sfx["parry"] = pygame.mixer.Sound(io.BytesIO(self._make_parry_wav()))
        self.sfx["boss_hurt"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(340, 95, 0.28, 0.30, True)))
        self.sfx["player_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 75, 0.22, 0.28, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["boss_die"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(460, 36, 0.90, 0.34, True, noise=True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def start_boss_music(self):
        if not self.enabled or self.music_playing:
            return
        p = find_file(
            "extremefight.mp3",
            os.path.join("Assets", "extremefight.mp3"),
            os.path.join("Assets", "sounds", "extremefight.mp3"),
            os.path.join("sounds", "extremefight.mp3"),
            "extremefight.ogg", "extremefight.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.88)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception as e:
                print(f"[Story6] Cannot play extremefight.mp3: {e}")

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
# ЧАСТИЦЫ, ОСКОЛКИ И ГЕОМЕТРИЯ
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
    cw = max(2, bw // cols)
    ch = max(2, bh // rows)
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


def dist_point_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    lsq = dx * dx + dy * dy
    if lsq <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / lsq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


# ==============================================================================
# ВИЗУАЛ: КОСМОС WORLD JOURNEY, ЧЁРНЫЕ РУКИ, ЧЁРНЫЙ КОМОК (СКРЫТОЕ ЛИЦО), ЭКШЕН-ФОН
# ==============================================================================
def draw_space_platform(surface: pygame.Surface, rect: pygame.Rect):
    pygame.draw.rect(surface, (10, 12, 22), rect)
    inner = rect.inflate(-4, -4)
    if inner.w <= 0 or inner.h <= 0:
        return
    pygame.draw.rect(surface, (38, 46, 68), inner)
    pygame.draw.rect(surface, (118, 174, 214), (inner.x, inner.y, inner.w, 6))
    pygame.draw.rect(surface, (196, 236, 255), (inner.x, inner.y, inner.w, 2))
    for x in range(inner.x + 28, inner.right, 28):
        pygame.draw.line(surface, (22, 26, 42), (x, inner.y + 6), (x, inner.bottom), 2)


def draw_black_hand(surface: pygame.Surface, edge_x: int, cy: int, side: int):
    """ПОЛНОСТЬЮ чёрная рука, хватающая край белой стены (side=-1 левая, +1 правая)."""
    palm_w, palm_h = 54, 118
    if side < 0:
        palm = pygame.Rect(edge_x - 16, cy - palm_h // 2, palm_w, palm_h)
        for i, fy in enumerate((-44, -18, 8, 34)):
            pygame.draw.rect(surface, CLR_BLACK, (edge_x - 38, cy + fy - 9, 44, 18))
            pygame.draw.circle(surface, CLR_BLACK, (edge_x - 38, cy + fy), 9)
        pygame.draw.polygon(surface, CLR_BLACK, [
            (palm.right, palm.top + 16), (edge_x + 110, cy - 36),
            (edge_x + 110, cy + 36), (palm.right, palm.bottom - 16),
        ])
    else:
        palm = pygame.Rect(edge_x - palm_w + 16, cy - palm_h // 2, palm_w, palm_h)
        for i, fy in enumerate((-44, -18, 8, 34)):
            pygame.draw.rect(surface, CLR_BLACK, (edge_x - 6, cy + fy - 9, 44, 18))
            pygame.draw.circle(surface, CLR_BLACK, (edge_x + 38, cy + fy), 9)
        pygame.draw.polygon(surface, CLR_BLACK, [
            (palm.left, palm.top + 16), (edge_x - 110, cy - 36),
            (edge_x - 110, cy + 36), (palm.left, palm.bottom - 16),
        ])
    pygame.draw.rect(surface, CLR_BLACK, palm, border_radius=12)


_SCRIBBLE_FRAMES_CACHE: List[pygame.Surface] = []
_SCRIBBLE_FRAMES_HURT: List[pygame.Surface] = []


def _build_scribble_frame(seed: int, color: Tuple[int, int, int]) -> pygame.Surface:
    """Генерирует один кадр хаотичного каракульного комка из пересекающихся петель и штрихов."""
    rng = random.Random(seed)
    size = 290
    c = size // 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    for pass_idx, (num_nodes, r_out_min, r_out_max, width) in enumerate((
        (46, 78, 134, 3),
        (36, 52, 108, 3),
        (28, 20, 74, 4),
    )):
        anchors: List[Tuple[float, float]] = []
        ang = rng.uniform(0.0, math.pi * 2.0)
        for i in range(num_nodes):
            if i % 2 == 0:
                ang += rng.uniform(1.15, 2.75)
                rad = rng.uniform(r_out_min, r_out_max)
            else:
                ang += rng.uniform(1.8, 3.6)
                rad = rng.uniform(4.0, 48.0 if pass_idx == 0 else 32.0)
            px = c + math.cos(ang) * rad * rng.uniform(0.88, 1.12)
            py = c + math.sin(ang) * rad * rng.uniform(0.86, 1.10)
            anchors.append((px, py))

        poly: List[Tuple[int, int]] = []
        for i in range(1, len(anchors) - 1):
            p0 = ((anchors[i - 1][0] + anchors[i][0]) * 0.5, (anchors[i - 1][1] + anchors[i][1]) * 0.5)
            pc = anchors[i]
            p1 = ((anchors[i][0] + anchors[i + 1][0]) * 0.5, (anchors[i][1] + anchors[i + 1][1]) * 0.5)
            steps = 5
            for s in range(steps):
                u = s / steps
                iu = 1.0 - u
                bx = iu * iu * p0[0] + 2.0 * iu * u * pc[0] + u * u * p1[0]
                by = iu * iu * p0[1] + 2.0 * iu * u * pc[1] + u * u * p1[1]
                poly.append((int(bx), int(by)))

        if len(poly) >= 2:
            pygame.draw.lines(surf, color, False, poly, width)

    return surf


def _get_scribble_frames() -> Tuple[List[pygame.Surface], List[pygame.Surface]]:
    if not _SCRIBBLE_FRAMES_CACHE:
        for i in range(8):
            seed = 7770 + i * 313
            _SCRIBBLE_FRAMES_CACHE.append(_build_scribble_frame(seed, CLR_BLACK))
            _SCRIBBLE_FRAMES_HURT.append(_build_scribble_frame(seed, CLR_WHITE))
    return _SCRIBBLE_FRAMES_CACHE, _SCRIBBLE_FRAMES_HURT


def draw_hidden_face_boss(surface: pygame.Surface, cx: float, cy: float, t: float,
                          hurt_flash: float = 0.0, custom_sprite: Optional[pygame.Surface] = None,
                          rage_level: float = 0.0, anim_phase: Optional[float] = None):
    """Анимированный чёрный каракульный комок (скрытое лицо) без дёрганья и скачков."""
    frames_dark, frames_hurt = _get_scribble_frames()
    if anim_phase is not None:
        idx = int(anim_phase) % len(frames_dark)
    else:
        fps_anim = 11.0 + rage_level * 5.0
        idx = int(t * fps_anim) % len(frames_dark)
    frame = frames_hurt[idx] if hurt_flash > 0 else frames_dark[idx]

    # Тряска только в момент получения урона от PARRY
    if hurt_flash > 0:
        ix = int(round(cx + math.sin(t * 47.0) * 6.0))
        iy = int(round(cy + math.cos(t * 53.0) * 6.0))
    else:
        ix = int(round(cx))
        iy = int(round(cy))

    scale = 1.0 + math.sin(t * 5.5) * 0.035 + (0.08 if hurt_flash > 0 else 0.0)
    if abs(scale - 1.0) > 0.01:
        frame = pygame.transform.scale(
            frame,
            (max(1, int(frame.get_width() * scale)), max(1, int(frame.get_height() * scale)))
        )

    surface.blit(frame, frame.get_rect(center=(ix, iy)))


class ExtremeActionBackground:
    """Сверхдинамичный красный экшен-фон для боссфайта 6-й миссии."""
    def __init__(self):
        self.t = 0.0
        self.lines = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(0, INTERNAL_HEIGHT),
             "len": random.randint(120, 340), "spd": random.uniform(620, 1280), "h": random.choice([2, 3, 5])}
            for _ in range(32)
        ]
        self.embers = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(0, INTERNAL_HEIGHT),
             "vx": random.uniform(-160, -40), "vy": random.uniform(-220, -70), "sz": random.choice([3, 5, 7])}
            for _ in range(44)
        ]
        self.flash = 0.0

    def trigger_flash(self, amount: float = 0.7):
        self.flash = max(self.flash, amount)

    def update(self, dt: float, intensity: float = 1.0):
        self.t += dt * (1.0 + intensity * 0.6)
        self.flash = max(0.0, self.flash - dt * 3.5)
        for ln in self.lines:
            ln["x"] -= ln["spd"] * (0.9 + intensity * 0.5) * dt
            if ln["x"] + ln["len"] < 0:
                ln["x"] = INTERNAL_WIDTH + random.uniform(10, 180)
                ln["y"] = random.uniform(0, INTERNAL_HEIGHT)
        for em in self.embers:
            em["x"] += em["vx"] * (1.0 + intensity * 0.5) * dt
            em["y"] += em["vy"] * (1.0 + intensity * 0.5) * dt
            if em["y"] < -10:
                em["y"] = INTERNAL_HEIGHT + 10
                em["x"] = random.uniform(0, INTERNAL_WIDTH)
            if em["x"] < -10:
                em["x"] = INTERNAL_WIDTH + 10

    def draw(self, surface: pygame.Surface, red_blend: float = 1.0, intensity: float = 1.0):
        pulse = 0.5 + 0.5 * math.sin(self.t * 7.5)
        r_top = int(66 + 48 * pulse + 45 * self.flash)
        g_top = int(6 + 10 * self.flash)
        b_top = int(12 + 14 * pulse)

        r_bot = int(162 + 52 * pulse + 40 * self.flash)
        g_bot = int(14 + 14 * self.flash)
        b_bot = int(26 + 16 * pulse)

        step = 12
        for y in range(0, INTERNAL_HEIGHT, step):
            k = y / INTERNAL_HEIGHT
            tr = int(r_top + (r_bot - r_top) * k)
            tg = int(g_top + (g_bot - g_top) * k)
            tb = int(b_top + (b_bot - b_top) * k)
            c = (
                int(252 + (tr - 252) * red_blend),
                int(252 + (tg - 252) * red_blend),
                int(254 + (tb - 254) * red_blend),
            )
            pygame.draw.rect(surface, (min(255, c[0]), min(255, c[1]), min(255, c[2])), (0, y, INTERNAL_WIDTH, step))

        if red_blend < 0.25:
            return

        cx, cy = INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2 - 40
        for k in range(3):
            rad = int(((self.t * 360 + k * 280) % 980))
            pygame.draw.circle(surface, (235, 36, 56), (cx, cy), rad, 2)

        for ln in self.lines:
            ls = pygame.Surface((ln["len"], ln["h"]), pygame.SRCALPHA)
            ls.fill((255, 80, 96, int(72 * red_blend)))
            surface.blit(ls, (int(ln["x"]), int(ln["y"])))

        for em in self.embers:
            col = CLR_BLACK if em["sz"] >= 7 else CLR_RED_HI
            pygame.draw.rect(surface, col, (int(em["x"]), int(em["y"]), em["sz"], em["sz"]))

        wall_w = 24
        pygame.draw.rect(surface, CLR_BLACK, (0, 0, wall_w, INTERNAL_HEIGHT))
        pygame.draw.rect(surface, CLR_BLACK, (INTERNAL_WIDTH - wall_w, 0, wall_w, INTERNAL_HEIGHT))


# ==============================================================================
# АТАКИ БОССА (ЛУЧИ, ШИПЫ ПО ПЛАТФОРМЕ, ПРОЛОМ ПЛАТФОРМЫ, УДАРЫ ТЕКСТОМ + PARRY!)
# ==============================================================================
class BossBeamAttack:
    def __init__(self, start_pos: Tuple[float, float], target_pos: Tuple[float, float],
                 telegraph: float = 0.72, active: float = 0.34):
        self.sx, self.sy = start_pos
        self.tx, self.ty = target_pos
        self.telegraph = telegraph
        self.active = active
        self.timer = 0.0
        self.state = "telegraph"

    def _end_pt(self) -> Tuple[float, float]:
        dx, dy = self.tx - self.sx, self.ty - self.sy
        if abs(dx) < 1e-4 and abs(dy) < 1e-4:
            dy = 1.0
        sc = 1600.0 / max(1.0, math.hypot(dx, dy))
        return (self.sx + dx * sc, self.sy + dy * sc)

    def update(self, dt: float, boss_pos: Tuple[float, float], player_center: Tuple[float, float]) -> Optional[str]:
        self.sx, self.sy = boss_pos
        self.timer += dt
        if self.state == "telegraph":
            if self.timer < self.telegraph * 0.72:
                px, py = player_center
                dx, dy = px - self.tx, py - self.ty
                d = math.hypot(dx, dy)
                if d > 1.0:
                    step = min(d, 260.0 * dt)
                    self.tx += (dx / d) * step
                    self.ty += (dy / d) * step
            if self.timer >= self.telegraph:
                self.state = "active"
                self.timer = 0.0
                return "fired"
        elif self.state == "active":
            if self.timer >= self.active:
                self.state = "done"
        return None

    def hits_player(self, p_rect: pygame.Rect) -> bool:
        if self.state != "active":
            return False
        ex, ey = self._end_pt()
        return dist_point_to_segment(p_rect.centerx, p_rect.centery, self.sx, self.sy, ex, ey) <= 18.0

    def draw(self, surface: pygame.Surface):
        ex, ey = self._end_pt()
        if self.state == "telegraph":
            p = self.timer / max(0.01, self.telegraph)
            alpha = int(60 + 140 * p)
            bs = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.line(bs, (15, 10, 18, alpha), (int(self.sx), int(self.sy)), (int(ex), int(ey)), 8)
            pygame.draw.line(bs, (255, 80, 96, alpha), (int(self.sx), int(self.sy)), (int(ex), int(ey)), 3)
            surface.blit(bs, (0, 0))
        elif self.state == "active":
            pygame.draw.line(surface, CLR_BLACK, (int(self.sx), int(self.sy)), (int(ex), int(ey)), 26)
            pygame.draw.line(surface, CLR_RED, (int(self.sx), int(self.sy)), (int(ex), int(ey)), 14)
            pygame.draw.line(surface, CLR_WHITE, (int(self.sx), int(self.sy)), (int(ex), int(ey)), 5)


class FloorSpikeRunner:
    """Шип, мчащийся по платформе (может быть парируемым — со светящимся серым ореолом!)."""
    def __init__(self, x: float, floor_y: float, direction: int, parryable: bool = False):
        self.x = x
        self.y = floor_y - 22.0
        self.floor_y = floor_y
        self.vx = direction * (460.0 if parryable else 540.0)
        self.vy = 0.0
        self.parryable = parryable
        self.parried = False
        self.alive = True

    def parry_to_boss(self, boss_pos: Tuple[float, float]):
        self.parried = True
        self.parryable = False
        dx, dy = boss_pos[0] - self.x, boss_pos[1] - self.y
        d = max(1.0, math.hypot(dx, dy))
        self.vx = (dx / d) * 1200.0
        self.vy = (dy / d) * 1200.0

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-120 <= self.x <= INTERNAL_WIDTH + 120 and -120 <= self.y <= INTERNAL_HEIGHT + 120):
            self.alive = False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 16), int(self.y - 18), 32, 36)

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        if self.parryable:
            gs = pygame.Surface((76, 76), pygame.SRCALPHA)
            pygame.draw.circle(gs, (210, 216, 226, 95), (38, 38), 32)
            pygame.draw.circle(gs, (240, 244, 250, 145), (38, 38), 22, 3)
            surface.blit(gs, (ix - 38, iy - 38))
            col, edge = CLR_PARRY_GRAY, CLR_WHITE
        elif self.parried:
            col, edge = CLR_WHITE, CLR_PARRY_GLOW
        else:
            col, edge = CLR_BLACK, CLR_RED

        pts = [(ix - 18, iy + 20), (ix, iy - 22), (ix + 18, iy + 20)]
        pygame.draw.polygon(surface, col, pts)
        pygame.draw.polygon(surface, edge, pts, 3)


class TextAttack:
    """Атака текстом: надпись появляется, поворачивается и швыряется в игрока (может быть парируемой!)."""
    PHRASES = ["ТЫ - ТВАРЬ", "УБИЙЦА", "МОНСТР", "МРАЗЬ", "СДОХНИ", "ТВОЯ ВИНА", "НЕ СБЕЖИШЬ"]

    def __init__(self, x: float, y: float, font: pygame.font.Font, parryable: bool = False):
        self.text = random.choice(self.PHRASES)
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 0.0
        self.parryable = parryable
        self.parried = False
        self.state = "aim"
        self.timer = 0.0
        self.aim_dur = 0.62
        self.alive = True

        fg = CLR_PARRY_GLOW if parryable else CLR_WHITE
        bg_c = (74, 78, 86) if parryable else CLR_BLACK
        edge_c = CLR_PARRY_GRAY if parryable else CLR_RED
        ts = font.render(self.text, True, fg)
        pad_x, pad_y = 14, 8
        bw, bh = ts.get_width() + pad_x * 2, ts.get_height() + pad_y * 2
        surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
        pygame.draw.rect(surf, bg_c, (0, 0, bw, bh))
        pygame.draw.rect(surf, edge_c, (0, 0, bw, bh), 3)
        surf.blit(ts, (pad_x, pad_y))
        self.base_surf = surf
        self.half_len = bw * 0.42

    def parry_to_boss(self, boss_pos: Tuple[float, float]):
        self.parried = True
        self.parryable = False
        self.state = "throw"
        dx, dy = boss_pos[0] - self.x, boss_pos[1] - self.y
        d = max(1.0, math.hypot(dx, dy))
        self.angle = math.atan2(dy, dx)
        self.vx = (dx / d) * 1250.0
        self.vy = (dy / d) * 1250.0

    def update(self, dt: float, player_center: Tuple[float, float]) -> Optional[str]:
        self.timer += dt
        if self.state == "aim":
            dx = player_center[0] - self.x
            dy = player_center[1] - self.y
            target_ang = math.atan2(dy, dx)
            diff = (target_ang - self.angle + math.pi) % (2 * math.pi) - math.pi
            self.angle += diff * min(1.0, dt * 10.0)
            if self.timer >= self.aim_dur:
                self.state = "throw"
                spd = 610.0 if self.parryable else 690.0
                self.vx = math.cos(self.angle) * spd
                self.vy = math.sin(self.angle) * spd
                return "thrown"
        else:
            self.x += self.vx * dt
            self.y += self.vy * dt
            if not (-260 <= self.x <= INTERNAL_WIDTH + 260 and -260 <= self.y <= INTERNAL_HEIGHT + 260):
                self.alive = False
        return None

    def hits_point(self, px: float, py: float, radius: float = 22.0) -> bool:
        if self.state != "throw":
            return False
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        x1 = self.x - ca * self.half_len
        y1 = self.y - sa * self.half_len
        x2 = self.x + ca * self.half_len
        y2 = self.y + sa * self.half_len
        return dist_point_to_segment(px, py, x1, y1, x2, y2) <= radius

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        if self.parryable:
            rad = int(self.half_len + 18)
            gs = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (206, 212, 224, 72), (rad, rad), rad)
            pygame.draw.circle(gs, (235, 240, 248, 125), (rad, rad), rad - 6, 2)
            surface.blit(gs, (ix - rad, iy - rad))
        rot = pygame.transform.rotate(self.base_surf, -math.degrees(self.angle))
        surface.blit(rot, rot.get_rect(center=(ix, iy)))


class ParryOrbAttack:
    """Летящий в игрока сгусток (серо-светящийся при parryable=True)."""
    def __init__(self, x: float, y: float, target_pos: Tuple[float, float], parryable: bool = True):
        self.x = x
        self.y = y
        dx = target_pos[0] - x
        dy = target_pos[1] - y
        d = max(1.0, math.hypot(dx, dy))
        spd = 520.0 if parryable else 620.0
        self.vx = (dx / d) * spd
        self.vy = (dy / d) * spd
        self.parryable = parryable
        self.parried = False
        self.alive = True

    def parry_to_boss(self, boss_pos: Tuple[float, float]):
        self.parried = True
        self.parryable = False
        dx, dy = boss_pos[0] - self.x, boss_pos[1] - self.y
        d = max(1.0, math.hypot(dx, dy))
        self.vx = (dx / d) * 1300.0
        self.vy = (dy / d) * 1300.0

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-120 <= self.x <= INTERNAL_WIDTH + 120 and -120 <= self.y <= INTERNAL_HEIGHT + 120):
            self.alive = False

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.x), int(self.y)
        if self.parryable:
            gs = pygame.Surface((76, 76), pygame.SRCALPHA)
            pygame.draw.circle(gs, (208, 214, 226, 95), (38, 38), 32)
            pygame.draw.circle(gs, (242, 246, 252, 155), (38, 38), 22, 3)
            surface.blit(gs, (ix - 38, iy - 38))
            pygame.draw.circle(surface, CLR_PARRY_GRAY, (ix, iy), 15)
            pygame.draw.circle(surface, CLR_WHITE, (ix - 3, iy - 3), 6)
        elif self.parried:
            pygame.draw.circle(surface, CLR_WHITE, (ix, iy), 18)
            pygame.draw.circle(surface, CLR_PARRY_GRAY, (ix, iy), 10)
        else:
            pygame.draw.circle(surface, CLR_BLACK, (ix, iy), 16)
            pygame.draw.circle(surface, CLR_RED, (ix, iy), 11)


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 6-Й МИССИИ
# ==============================================================================
class Mission6Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.space_bg = load_space_bg()
        self.action_bg = ExtremeActionBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.boss_custom_sprite = load_optional_boss_sprite()

        self.font_mega = load_font(62, bold=True, mono=True)
        self.font_huge = load_font(44, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)
        self.font_atk  = load_font(26, bold=True, mono=True)

        self.phase = "INTRO"
        self.retry_target = "BOSS_FIGHT"

        self.cutscene_lines: List[Tuple[str, str]] = []
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = None

        self.loop_run = 1
        self.loop_platforms: List[pygame.Rect] = []
        self.loop_end_x = 2400.0
        self.camera_x = 0.0
        self.white_flash_t = 0.0

        self.white_lines = [
            ("Тебе нравится?", "black"),
            ("Наверное, нет.", "black"),
            ("Я верну тебя на Родину.", "black"),
            ("Н О  Д О Х Л Ы М .", "scary"),
            ("АХАХХАХАХХАХАХАХАХАХАХАХХХАХАХАХАХАХАХАХАХАХ", "laugh"),
        ]
        self.white_idx = 0
        self.white_char = 0
        self.white_timer = 0.0
        self.white_pause = 0.0

        self.crack_t = 0.0
        self.wall_open = 0.0
        self.boss_intro_t = 0.0
        self.boss_intro_char = 0
        self.boss_intro_text = "Н А Ч Н Е М  В Е С Е Л Ь Е!"
        self.red_blend = 0.0

        self.px = 140.0
        self.py = 440.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 34.0
        self.ph = 44.0
        self.facing_right = True
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buf = 0.0

        self.dash_cd = 0.0
        self.dash_dur = 0.0
        self.is_dashing = False
        self.dash_trails: List[Dict[str, Any]] = []

        self.parry_window = 0.0
        self.parry_cd = 0.0
        self.parry_flash_t = 0.0
        self.parry_popup_t = 0.0
        self.hitstop_t = 0.0

        self.player_hp = 3
        self.player_max_hp = 3
        self.invuln_t = 0.0

        self.floor_y = 590
        self.arena_segments: List[Dict[str, Any]] = []

        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 240.0
        self.boss_move_amp = 340.0
        self.boss_move_phase = 0.0
        self.boss_bob_phase = 0.0
        self.boss_anim_phase = 0.0
        self.boss_hp = 10
        self.boss_max_hp = 10
        self.boss_t = 0.0
        self.boss_hurt_t = 0.0
        self.attack_cd = 0.75
        self.attack_count = 0

        self.beams: List[BossBeamAttack] = []
        self.floor_spikes: List[FloorSpikeRunner] = []
        self.text_attacks: List[TextAttack] = []
        self.orbs: List[ParryOrbAttack] = []

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.victory_timer = 0.0

        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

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

    def _start_intro(self):
        self.audio.stop_music()
        self.phase = "INTRO"
        self.cutscene_lines = [
            ("О Н  Н Е  Т Р О Г А Л  Т Е Б Я.", "scary"),
            ("О Н  Б Ы Л  О Б Ы Ч Н Ы М  Д О Б Р Ы М  Д И Д Ж Е Е М", "scary"),
            ("К А К А Я  Ж Е  Т Ы  А М О Р А Л Ь Н А Я  М Р А З Ь.", "scary"),
            ("Я не делал этого... Оно... как-то.. не по моей воле.", "thought"),
            ("Б О Л Ь Н О Й  У Б Л Ю Д О К", "scary"),
            ("У Х О Д И  И  Н Е  В О З В Р А Щ А Й С Я.", "scary"),
            ("Я не могу... Эти миры... Они уже часть меня...", "thought"),
            ("Х О Р О Ш О.  И Г Р А Е М  П О  Т В О Е М У.", "scary"),
        ]
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = self._start_world_loop

    def _build_loop_platforms(self, seed: int, start_x: float = 40.0) -> Tuple[List[pygame.Rect], float]:
        rng = random.Random(seed)
        plats: List[pygame.Rect] = []
        cur_x = start_x
        cur_y = 500
        plats.append(pygame.Rect(int(cur_x), cur_y, 260, 32))
        cur_x += 260
        for _ in range(9):
            gap = rng.randint(75, 118)
            cur_x += gap
            cur_y = max(380, min(550, cur_y + rng.choice([-45, -20, 0, 20, 45])))
            pw = rng.randint(150, 240)
            plats.append(pygame.Rect(int(cur_x), cur_y, pw, 30))
            cur_x += pw
        plats.append(pygame.Rect(int(cur_x + 70), cur_y, 320, 34))
        end_x = cur_x + 220
        return plats, float(end_x)

    def _start_world_loop(self):
        self.phase = "WORLD_LOOP"
        self.loop_run = 1
        self.loop_platforms, self.loop_end_x = self._build_loop_platforms(seed=601, start_x=40.0)
        self.px = 100.0
        self.py = 440.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.camera_x = 0.0

    def _start_white_flash(self):
        self.phase = "WHITE_FLASH"
        self.white_flash_t = 0.0
        self._trigger_shake(0.35, 7.0)

    def _start_white_scene(self):
        self.phase = "WHITE_SCENE"
        self.white_idx = 0
        self.white_char = 0
        self.white_timer = 0.0
        self.white_pause = 0.0
        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0

    def _start_crack_open(self):
        self.phase = "CRACK_OPEN"
        self.crack_t = 0.0
        self.wall_open = 0.0
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 240.0
        self.audio.play("crack")
        self._trigger_shake(0.45, 8.0)

    def _start_boss_intro(self):
        self.phase = "BOSS_INTRO"
        self.boss_intro_t = 0.0
        self.boss_intro_char = 0
        self.red_blend = 0.0
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 240.0

    def _init_arena_segments(self):
        self.arena_segments = []
        n = 8
        seg_w = INTERNAL_WIDTH // n
        for i in range(n):
            self.arena_segments.append({
                "rect": pygame.Rect(i * seg_w, self.floor_y, seg_w, 36),
                "state": "solid",
                "timer": 0.0,
            })

    def _start_boss_fight(self, from_restart: bool = False):
        self.phase = "BOSS_FIGHT"
        self.retry_target = "BOSS_FIGHT"
        self._init_arena_segments()
        self.red_blend = 1.0

        self.px = 180.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.14
        self.jump_buf = 0.0

        self.dash_cd = 0.0
        self.dash_dur = 0.0
        self.is_dashing = False
        self.dash_trails.clear()

        self.parry_window = 0.0
        self.parry_cd = 0.0
        self.parry_flash_t = 0.0
        self.parry_popup_t = 0.0
        self.hitstop_t = 0.0

        self.player_hp = self.player_max_hp
        self.invuln_t = 0.0

        self.boss_hp = self.boss_max_hp
        if from_restart:
            self.boss_x = INTERNAL_WIDTH / 2.0 + 130.0
            self.boss_y = 210.0

        rel_x = max(-1.0, min(1.0, (self.boss_x - INTERNAL_WIDTH / 2.0) / self.boss_move_amp))
        self.boss_move_phase = math.asin(rel_x)
        rel_y = max(-1.0, min(1.0, (self.boss_y - 172.0) / 26.0))
        self.boss_bob_phase = math.asin(rel_y)
        self.boss_t = 0.0
        self.boss_hurt_t = 0.0
        self.attack_count = 0
        self.attack_cd = 0.45

        self.beams.clear()
        self.floor_spikes.clear()
        self.text_attacks.clear()
        self.orbs.clear()
        self.particles.clear()

        self.audio.start_boss_music()
        self.action_bg.trigger_flash(1.0)
        self._trigger_shake(0.35, 10.0)
        self._launch_opening_combo()

    def _launch_opening_combo(self):
        pc = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
        self.beams.append(BossBeamAttack((self.boss_x, self.boss_y), pc, telegraph=0.80, active=0.32))
        self.floor_spikes.append(FloorSpikeRunner(INTERNAL_WIDTH - 40.0, float(self.floor_y), -1, parryable=False))
        self.text_attacks.append(TextAttack(self.boss_x - 160.0, 240.0, self.font_atk, parryable=False))

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self._trigger_shake(0.28, 10.0)

    def _kill_boss(self):
        self.phase = "VICTORY"
        self.victory_timer = 0.0
        self.beams.clear()
        self.floor_spikes.clear()
        self.text_attacks.clear()
        self.orbs.clear()
        self.audio.fadeout_music(1800)
        self.audio.play("boss_die")
        self._trigger_shake(0.85, 18.0)
        for _ in range(130):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 620)
            self.particles.append(Particle(
                self.boss_x + random.uniform(-60, 60),
                self.boss_y + random.uniform(-60, 60),
                math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                random.choice([CLR_BLACK, CLR_RED, CLR_WHITE, CLR_PARRY_GRAY]),
                random.uniform(0.7, 1.8), random.uniform(7, 15), gravity=320.0
            ))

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

                if self.phase == "BOSS_FIGHT":
                    if event.key in (pygame.K_q, pygame.K_LSHIFT, pygame.K_RSHIFT):
                        self._try_dash()
                    elif event.key == pygame.K_f:
                        self._try_start_parry()

                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_boss_fight(from_restart=True)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase == "INTRO":
                    self._advance_intro()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_boss_fight(from_restart=True)

    def _advance_intro(self):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, _ = self.cutscene_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_char = len(text)
        else:
            self.cut_idx += 1
            self.cut_char = 0
            self.cut_timer = 0.0
            self.cut_pause = 0.0
            if self.cut_idx >= len(self.cutscene_lines) and self.cut_next_fn:
                self.cut_next_fn()

    def _try_dash(self):
        if self.is_dashing or self.dash_cd > 0.0:
            return
        self.is_dashing = True
        self.dash_dur = 0.15
        self.dash_cd = 0.90
        self.pvx = 760.0 if self.facing_right else -760.0
        self.pvy = 0.0
        self.audio.play("dash")
        self._trigger_shake(0.08, 3.5)
        for i in range(4):
            self.dash_trails.append({
                "x": self.px + self.pw / 2.0 + ((-12 if self.facing_right else 12) * (i + 1)),
                "y": self.py + self.ph / 2.0,
                "life": 0.22,
                "max_life": 0.22,
            })

    def _try_start_parry(self):
        if self.parry_cd > 0.0 or self.parry_window > 0.0:
            return
        self.parry_window = 0.20
        self.parry_cd = 0.36
        self.parry_flash_t = 0.16

    def update(self, dt: float):
        if self.hitstop_t > 0.0:
            self.hitstop_t = max(0.0, self.hitstop_t - dt)
            return

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase == "INTRO":
            self._update_intro(dt)
        elif self.phase == "WORLD_LOOP":
            self._update_world_loop(dt)
        elif self.phase == "WHITE_FLASH":
            self.white_flash_t += dt
            if self.white_flash_t >= 1.15:
                self._start_white_scene()
        elif self.phase == "WHITE_SCENE":
            self._update_white_scene(dt)
        elif self.phase == "CRACK_OPEN":
            self._update_crack_open(dt)
        elif self.phase == "BOSS_INTRO":
            self._update_boss_intro(dt)
        elif self.phase == "BOSS_FIGHT":
            self._update_boss_fight(dt)
        elif self.phase == "VICTORY":
            self.victory_timer += dt
            self.action_bg.update(dt, intensity=0.2)
            if self.victory_timer >= 2.8:
                self.completed = True
                self.running = False
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_intro(self, dt: float):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_timer += dt
            ch = text[self.cut_char]
            delay = (0.095 if ch != " " else 0.045) if style == "scary" else 0.032
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style == "scary":
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.14, 3.5 + min(6.0, self.cut_char * 0.16))
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.cut_pause += dt
            if self.cut_pause >= (1.25 if style == "scary" else 1.55):
                self._advance_intro()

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

        if not self.is_dashing:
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

        if self.jump_buf > 0.0 and self.coyote > 0.0 and not self.is_dashing:
            self.pvy = -jump_force
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        if not self.is_dashing:
            self.pvy += BASE_GRAVITY * dt
        else:
            self.pvy = 0.0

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

    def _update_world_loop(self, dt: float):
        self._move_player(dt, self.loop_platforms)

        if self.py > 860.0:
            first = self.loop_platforms[0]
            self.px = float(first.left) + 50.0
            self.py = float(first.top) - self.ph - 4.0
            self.pvx = 0.0
            self.pvy = 0.0

        target_cam = self.px - 380.0 + self.pvx * 0.25
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)
        self.camera_x = max(0.0, self.camera_x)

        if self.px >= self.loop_end_x:
            if self.loop_run == 1:
                self.loop_run = 2
                self.loop_platforms, self.loop_end_x = self._build_loop_platforms(seed=999, start_x=40.0)
                first = self.loop_platforms[0]
                self.px = float(first.left) + 50.0
                self.py = float(first.top) - self.ph
                self.camera_x = 0.0
                self._trigger_shake(0.18, 5.0)
            else:
                self._start_white_flash()

    def _update_white_scene(self, dt: float):
        if self.white_idx >= len(self.white_lines):
            self._start_crack_open()
            return
        text, style = self.white_lines[self.white_idx]
        if self.white_char < len(text):
            self.white_timer += dt
            ch = text[self.white_char]
            if style == "scary":
                delay = 0.16 if ch != " " else 0.08
            elif style == "laugh":
                delay = 0.018
            else:
                delay = 0.042
            if self.white_timer >= delay:
                self.white_timer = 0.0
                self.white_char += 1
                if style == "scary" and ch != " ":
                    self.audio.play("scary_char")
                    self._trigger_shake(0.18, 6.0)
                elif style == "laugh":
                    if self.white_char == 1:
                        self.audio.play("laugh")
                    self._trigger_shake(0.15, 11.0)
                elif self.white_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "laugh":
                self._trigger_shake(0.12, 12.0)
            self.white_pause += dt
            wait = 1.45 if style == "laugh" else (1.35 if style == "scary" else 1.25)
            if self.white_pause >= wait:
                self.white_idx += 1
                self.white_char = 0
                self.white_timer = 0.0
                self.white_pause = 0.0
                if self.white_idx >= len(self.white_lines):
                    self._start_crack_open()

    def _update_crack_open(self, dt: float):
        self.crack_t += dt
        self.boss_t += dt
        self.boss_anim_phase += dt * 11.0
        if self.crack_t >= 0.85:
            if self.wall_open == 0.0:
                self.audio.play("rip")
            self.wall_open = min(1.0, (self.crack_t - 0.85) / 1.35)
            self._trigger_shake(0.10, 5.0 * (1.0 - self.wall_open * 0.4))
            if self.wall_open >= 1.0 and self.crack_t >= 2.5:
                self._start_boss_intro()

    def _update_boss_intro(self, dt: float):
        self.boss_t += dt
        self.boss_anim_phase += dt * 11.0
        self.boss_intro_t += dt
        target_x = INTERNAL_WIDTH / 2.0 + 130.0
        target_y = 210.0
        self.boss_x += (target_x - self.boss_x) * min(1.0, dt * 3.5)
        self.boss_y += (target_y - self.boss_y) * min(1.0, dt * 3.5)

        if self.boss_intro_char < len(self.boss_intro_text):
            target_c = int(self.boss_intro_t / 0.075)
            if target_c > self.boss_intro_char:
                self.boss_intro_char = min(len(self.boss_intro_text), target_c)
                ch = self.boss_intro_text[self.boss_intro_char - 1]
                if ch != " ":
                    self.audio.play("scary_char")
                    self._trigger_shake(0.14, 5.0)
        else:
            self.red_blend = min(1.0, self.red_blend + dt * 1.4)
            self._trigger_shake(0.12, 8.0)
            if self.red_blend >= 1.0:
                self._start_boss_fight(from_restart=False)

    def _damage_player(self):
        if self.invuln_t > 0.0 or self.is_dashing:
            return
        self.player_hp -= 1
        self.invuln_t = 0.90
        self.audio.play("player_hit")
        self._trigger_shake(0.24, 9.0)
        for _ in range(18):
            ang = random.random() * math.pi * 2
            spd = random.uniform(70, 260)
            self.particles.append(Particle(
                self.px + self.pw / 2.0, self.py + self.ph / 2.0,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_RED, CLR_WHITE]), 0.40, 5.0
            ))
        if self.player_hp <= 0:
            self._trigger_death()

    def _perform_parry_success(self, obj, kind: str):
        obj.parry_to_boss((self.boss_x, self.boss_y))
        self.parry_window = 0.0
        self.parry_cd = 0.0
        self.parry_popup_t = 0.55
        self.hitstop_t = 0.075
        self.audio.play("parry")
        self.action_bg.trigger_flash(0.9)
        self._trigger_shake(0.18, 8.0)
        for _ in range(26):
            ang = random.random() * math.pi * 2
            spd = random.uniform(120, 420)
            self.particles.append(Particle(
                self.px + self.pw / 2.0, self.py + self.ph / 2.0,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_WHITE, CLR_PARRY_GLOW, CLR_PARRY_GRAY]),
                0.42, 6.0
            ))

    def _spawn_boss_attack(self):
        self.attack_count += 1
        is_parry_turn = (self.attack_count % 2 == 0)
        pc = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
        rage = (self.boss_max_hp - self.boss_hp) / float(self.boss_max_hp)

        if is_parry_turn:
            kind = random.choice(["text", "spike", "orb"])
            if kind == "text":
                tx = max(140.0, min(INTERNAL_WIDTH - 140.0, self.boss_x + random.uniform(-160, 160)))
                self.text_attacks.append(TextAttack(tx, random.uniform(160.0, 290.0), self.font_atk, parryable=True))
            elif kind == "spike":
                side = -1 if self.boss_x > self.px else 1
                sx = (INTERNAL_WIDTH - 40.0) if side < 0 else 40.0
                self.floor_spikes.append(FloorSpikeRunner(sx, float(self.floor_y), side, parryable=True))
            else:
                self.orbs.append(ParryOrbAttack(self.boss_x, self.boss_y + 20.0, pc, parryable=True))

            if rage > 0.35:
                self.beams.append(BossBeamAttack((self.boss_x, self.boss_y), (pc[0] + random.choice([-150, 150]), float(self.floor_y)), telegraph=0.78))
        else:
            roll = random.choice(["beam_combo", "spike_wave", "platform_smash", "text_barrage"])
            if roll == "beam_combo":
                cnt = 2 if rage < 0.5 else 3
                for i in range(cnt):
                    off = (i - (cnt - 1) / 2.0) * 165.0
                    self.beams.append(BossBeamAttack(
                        (self.boss_x, self.boss_y),
                        (max(60.0, min(INTERNAL_WIDTH - 60.0, pc[0] + off)), float(self.floor_y)),
                        telegraph=max(0.56, 0.74 - rage * 0.14),
                        active=0.32
                    ))
            elif roll == "spike_wave":
                self.floor_spikes.append(FloorSpikeRunner(30.0, float(self.floor_y), 1, parryable=False))
                self.floor_spikes.append(FloorSpikeRunner(INTERNAL_WIDTH - 30.0, float(self.floor_y), -1, parryable=False))
                self.audio.play("throw")
            elif roll == "platform_smash":
                solid_segs = [s for s in self.arena_segments if s["state"] == "solid"]
                if len(solid_segs) >= 4:
                    solid_segs.sort(key=lambda s: abs(s["rect"].centerx - pc[0]))
                    for s in solid_segs[:(2 if rage > 0.45 else 1)]:
                        s["state"] = "warn"
                        s["timer"] = 0.72
                self.text_attacks.append(TextAttack(self.boss_x, 210.0, self.font_atk, parryable=False))
            else:
                for dx in (-140.0, 140.0):
                    self.text_attacks.append(TextAttack(
                        max(150.0, min(INTERNAL_WIDTH - 150.0, self.boss_x + dx)),
                        random.uniform(160.0, 270.0),
                        self.font_atk, parryable=False
                    ))

    def _update_boss_fight(self, dt: float):
        self.boss_t += dt
        rage = (self.boss_max_hp - self.boss_hp) / float(self.boss_max_hp)
        self.action_bg.update(dt, intensity=1.0 + rage)

        if self.boss_hurt_t > 0:
            self.boss_hurt_t = max(0.0, self.boss_hurt_t - dt)
        if self.invuln_t > 0:
            self.invuln_t = max(0.0, self.invuln_t - dt)
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
        if self.is_dashing:
            self.dash_dur -= dt
            if self.dash_dur <= 0:
                self.is_dashing = False
        self.dash_trails = [t for t in self.dash_trails if self._tick_trail(t, dt)]

        if self.parry_window > 0:
            self.parry_window = max(0.0, self.parry_window - dt)
        if self.parry_cd > 0:
            self.parry_cd = max(0.0, self.parry_cd - dt)
        if self.parry_flash_t > 0:
            self.parry_flash_t = max(0.0, self.parry_flash_t - dt)
        if self.parry_popup_t > 0:
            self.parry_popup_t = max(0.0, self.parry_popup_t - dt)

        solid_rects: List[pygame.Rect] = []
        for seg in self.arena_segments:
            if seg["state"] == "solid":
                solid_rects.append(seg["rect"])
            elif seg["state"] == "warn":
                solid_rects.append(seg["rect"])
                seg["timer"] -= dt
                if seg["timer"] <= 0:
                    seg["state"] = "broken"
                    seg["timer"] = 4.2
                    self.audio.play("smash")
                    self._trigger_shake(0.22, 9.0)
                    r = seg["rect"]
                    for _ in range(18):
                        self.particles.append(Particle(
                            random.uniform(r.left, r.right), r.top + 10,
                            random.uniform(-160, 160), random.uniform(-260, -40),
                            random.choice([CLR_WHITE, CLR_BLACK, CLR_RED]),
                            0.65, 8.0, gravity=620.0
                        ))
            elif seg["state"] == "broken":
                seg["timer"] -= dt
                if seg["timer"] <= 0:
                    seg["state"] = "solid"
                    seg["timer"] = 0.0

        self._move_player(dt, solid_rects, speed=460.0, jump_force=700.0, clamp_x=(26.0, float(INTERNAL_WIDTH - 26)))

        if self.py > INTERNAL_HEIGHT + 40:
            self._damage_player()
            if self.phase != "BOSS_FIGHT":
                return
            safe = next((s["rect"] for s in self.arena_segments if s["state"] == "solid"), pygame.Rect(160, self.floor_y, 160, 36))
            self.px = float(safe.centerx) - self.pw / 2.0
            self.py = float(self.floor_y) - 180.0
            self.pvy = -120.0

        # Плавное накопление фаз движения и кадров — НИКАКИХ телепортов при смене HP/rage!
        self.boss_move_phase += dt * (1.1 + rage * 0.7)
        self.boss_bob_phase += dt * 2.6
        self.boss_anim_phase += dt * (11.0 + rage * 6.0)
        target_bx = INTERNAL_WIDTH / 2.0 + math.sin(self.boss_move_phase) * self.boss_move_amp
        target_by = 172.0 + math.sin(self.boss_bob_phase) * 26.0
        self.boss_x += (target_bx - self.boss_x) * min(1.0, dt * 8.0)
        self.boss_y += (target_by - self.boss_y) * min(1.0, dt * 8.0)

        self.attack_cd -= dt
        if self.attack_cd <= 0:
            self._spawn_boss_attack()
            self.attack_cd = max(0.85, 1.38 - rage * 0.42)

        p_rect = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        pc = p_rect.center
        parry_zone = p_rect.inflate(92, 92)
        boss_rect = pygame.Rect(int(self.boss_x - 86), int(self.boss_y - 82), 172, 164)

        kept_beams: List[BossBeamAttack] = []
        for b in self.beams:
            if b.update(dt, (self.boss_x, self.boss_y), pc) == "fired":
                self.audio.play("laser")
                self._trigger_shake(0.12, 5.0)
            if b.hits_player(p_rect):
                self._damage_player()
                if self.phase != "BOSS_FIGHT":
                    return
            if b.state != "done":
                kept_beams.append(b)
        self.beams = kept_beams

        kept_spikes: List[FloorSpikeRunner] = []
        for sp in self.floor_spikes:
            sp.update(dt)
            if not sp.alive:
                continue
            sr = sp.get_rect()
            if sp.parried:
                if sr.colliderect(boss_rect):
                    self._hit_boss_with_parry()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            else:
                if sp.parryable and self.parry_window > 0.0 and parry_zone.colliderect(sr):
                    self._perform_parry_success(sp, "spike")
                elif p_rect.colliderect(sr):
                    self._damage_player()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            kept_spikes.append(sp)
        self.floor_spikes = kept_spikes

        kept_texts: List[TextAttack] = []
        for ta in self.text_attacks:
            if ta.update(dt, pc) == "thrown":
                self.audio.play("throw")
            if not ta.alive:
                continue
            if ta.parried:
                if math.hypot(ta.x - self.boss_x, ta.y - self.boss_y) <= 105.0:
                    self._hit_boss_with_parry()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            else:
                if ta.parryable and self.parry_window > 0.0 and ta.hits_point(pc[0], pc[1], radius=68.0):
                    self._perform_parry_success(ta, "text")
                elif ta.hits_point(pc[0], pc[1], radius=22.0):
                    self._damage_player()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            kept_texts.append(ta)
        self.text_attacks = kept_texts

        kept_orbs: List[ParryOrbAttack] = []
        for orb in self.orbs:
            orb.update(dt)
            if not orb.alive:
                continue
            if orb.parried:
                if math.hypot(orb.x - self.boss_x, orb.y - self.boss_y) <= 95.0:
                    self._hit_boss_with_parry()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            else:
                d_pl = math.hypot(orb.x - pc[0], orb.y - pc[1])
                if orb.parryable and self.parry_window > 0.0 and d_pl <= 78.0:
                    self._perform_parry_success(orb, "orb")
                elif d_pl <= 24.0:
                    self._damage_player()
                    if self.phase != "BOSS_FIGHT":
                        return
                    continue
            kept_orbs.append(orb)
        self.orbs = kept_orbs

    def _hit_boss_with_parry(self):
        self.boss_hp -= 1
        self.boss_hurt_t = 0.28
        self.audio.play("boss_hurt")
        self.action_bg.trigger_flash(0.85)
        self._trigger_shake(0.28, 11.0)
        for _ in range(30):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 360)
            self.particles.append(Particle(
                self.boss_x, self.boss_y,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_BLACK, CLR_WHITE, CLR_RED]),
                0.55, 7.0
            ))
        if self.boss_hp <= 0:
            self._kill_boss()

    def _tick_trail(self, t: Dict[str, Any], dt: float) -> bool:
        t["life"] -= dt
        return t["life"] > 0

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
                    random.choice([CLR_RED, CLR_WHITE, CLR_BLACK]),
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

        if self.phase == "INTRO":
            self._draw_intro(ox, oy)
        elif self.phase in ("WORLD_LOOP", "WHITE_FLASH"):
            self._draw_world_loop(ox, oy)
        elif self.phase == "WHITE_SCENE":
            self._draw_white_scene(ox, oy)
        elif self.phase == "CRACK_OPEN":
            self._draw_crack_open(ox, oy)
        elif self.phase == "BOSS_INTRO":
            self._draw_boss_intro(ox, oy)
        elif self.phase in ("BOSS_FIGHT", "VICTORY"):
            self._draw_boss_fight(ox, oy)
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

    def _draw_intro(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        shown = text[:self.cut_char]
        if style == "scary":
            jx = ox + int(random.uniform(-3, 3))
            jy = oy + int(random.uniform(-3, 3))
            f = self.font_huge if len(text) <= 28 else load_font(30, bold=True, mono=True)
            draw_text(self.canvas, f, shown, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)
        elif style == "thought":
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_THOUGHT,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))
        else:
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_world_loop(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        bg_off = int(-cam_x * 0.2) % INTERNAL_WIDTH
        self.canvas.blit(self.space_bg, (bg_off, 0))
        self.canvas.blit(self.space_bg, (bg_off - INTERNAL_WIDTH if bg_off > 0 else bg_off + INTERNAL_WIDTH, 0))

        for plat in self.loop_platforms:
            r = pygame.Rect(int(plat.x - cam_x), int(plat.y + oy), plat.w, plat.h)
            if r.right >= -40 and r.left <= INTERNAL_WIDTH + 40:
                draw_space_platform(self.canvas, r)

        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (int(self.px - cam_x), int(self.py + oy)))

        pygame.draw.rect(self.canvas, (22, 20, 38), (0, 0, INTERNAL_WIDTH, 46))
        pygame.draw.rect(self.canvas, CLR_INK, (0, 44, INTERNAL_WIDTH, 2))
        prog = max(0.0, min(1.0, self.px / max(1.0, self.loop_end_x)))
        bw = 260
        bx = INTERNAL_WIDTH // 2 - bw // 2
        pygame.draw.rect(self.canvas, CLR_INK, (bx - 2, 13, bw + 4, 20))
        pygame.draw.rect(self.canvas, (18, 16, 30), (bx, 15, bw, 16))
        pygame.draw.rect(self.canvas, CLR_AMBER, (bx, 15, int(bw * prog), 16))
        draw_text(self.canvas, self.font_mono, f"{int(prog * 100)}%", CLR_AMBER, pos=(bx + bw + 12, 13))

        if self.phase == "WHITE_FLASH":
            a = int(min(255, (self.white_flash_t / 0.85) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((252, 252, 254, a))
            self.canvas.blit(ov, (0, 0))

    def _draw_white_scene(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (232, 234, 240), (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

        if self.white_idx < len(self.white_lines):
            text, style = self.white_lines[self.white_idx]
            shown = text[:self.white_char]
            if style == "laugh":
                f_big = load_font(54, bold=True, mono=True)
                for row in range(0, INTERNAL_HEIGHT, 64):
                    jx = ox + int(random.uniform(-10, 10))
                    jy = oy + int(random.uniform(-6, 6))
                    shift = (row // 64 * 5) % max(1, len(shown))
                    row_txt = (shown[shift:] + shown[:shift]) if shown else ""
                    col = CLR_RED if (row // 64) % 2 == 0 else CLR_BLACK
                    draw_text(self.canvas, f_big, row_txt, col, pos=(-20 + jx, row + jy), shadow_col=None)
            elif style == "scary":
                jx = ox + int(random.uniform(-4, 4))
                jy = oy + int(random.uniform(-4, 4))
                draw_text(self.canvas, self.font_huge, shown, CLR_RED,
                          center=(INTERNAL_WIDTH // 2 + jx, 190 + jy), shadow_col=CLR_RED_DARK, shadow_off=3)
            else:
                draw_text(self.canvas, self.font_head, shown, CLR_BLACK,
                          center=(INTERNAL_WIDTH // 2, 190), shadow_col=None)

    def _draw_crack_open(self, ox: int, oy: int):
        self.canvas.fill((242, 240, 245))
        draw_hidden_face_boss(
            self.canvas, self.boss_x + ox, self.boss_y + oy, self.boss_t,
            custom_sprite=self.boss_custom_sprite, anim_phase=self.boss_anim_phase
        )

        gap_half = int(self.wall_open * (INTERNAL_WIDTH * 0.46))
        left_edge = INTERNAL_WIDTH // 2 - gap_half
        right_edge = INTERNAL_WIDTH // 2 + gap_half

        pygame.draw.rect(self.canvas, CLR_WHITE, (0, 0, max(0, left_edge), INTERNAL_HEIGHT))
        pygame.draw.rect(self.canvas, CLR_WHITE, (right_edge, 0, max(0, INTERNAL_WIDTH - right_edge), INTERNAL_HEIGHT))

        if self.wall_open <= 0.01:
            crack_len = int(min(1.0, self.crack_t / 0.75) * INTERNAL_HEIGHT)
            pts = []
            for y in range(0, crack_len + 1, 36):
                dx = (-14 if (y // 36) % 2 == 0 else 16)
                pts.append((INTERNAL_WIDTH // 2 + dx + ox, y + oy))
            if len(pts) >= 2:
                pygame.draw.lines(self.canvas, CLR_BLACK, False, pts, 7)
        else:
            pygame.draw.line(self.canvas, CLR_BLACK, (left_edge, 0), (left_edge, INTERNAL_HEIGHT), 6)
            pygame.draw.line(self.canvas, CLR_BLACK, (right_edge, 0), (right_edge, INTERNAL_HEIGHT), 6)
            draw_black_hand(self.canvas, left_edge + ox, INTERNAL_HEIGHT // 2 - 40 + oy, side=-1)
            draw_black_hand(self.canvas, right_edge + ox, INTERNAL_HEIGHT // 2 - 40 + oy, side=1)

        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (232, 234, 240), (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

    def _draw_boss_intro(self, ox: int, oy: int):
        self.action_bg.draw(self.canvas, red_blend=self.red_blend, intensity=0.6)
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (230 - int(180 * self.red_blend), 230 - int(205 * self.red_blend), 235 - int(205 * self.red_blend)),
                         (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

        draw_hidden_face_boss(
            self.canvas, self.boss_x + ox, self.boss_y + oy, self.boss_t,
            custom_sprite=self.boss_custom_sprite, anim_phase=self.boss_anim_phase
        )

        shown = self.boss_intro_text[:self.boss_intro_char]
        jx = ox + int(random.uniform(-3, 3))
        jy = oy + int(random.uniform(-3, 3))
        draw_text(self.canvas, self.font_head, shown, CLR_RED if self.red_blend < 0.6 else CLR_WHITE,
                  right_x=int(self.boss_x - 135) + jx, top_y=int(self.boss_y - 16) + jy,
                  shadow_col=CLR_BLACK, shadow_off=3)

    def _draw_boss_fight(self, ox: int, oy: int):
        rage = (self.boss_max_hp - self.boss_hp) / float(self.boss_max_hp)
        self.action_bg.draw(self.canvas, red_blend=1.0, intensity=1.0 + rage)

        for seg in self.arena_segments:
            st = seg["state"]
            if st == "broken":
                continue
            r = pygame.Rect(seg["rect"].x + ox, seg["rect"].y + oy, seg["rect"].w, seg["rect"].h)
            if st == "warn":
                blink = int(time.time() * 24) % 2 == 0
                bg = CLR_RED if blink else (90, 18, 28)
                jx = int(math.sin(time.time() * 60.0) * 3)
                r.x += jx
                pygame.draw.rect(self.canvas, CLR_BLACK, r)
                pygame.draw.rect(self.canvas, bg, r.inflate(-6, -6))
                hand_y = int(r.top - 220 * (seg["timer"] / 0.72))
                pygame.draw.rect(self.canvas, CLR_BLACK, (r.centerx - 36, hand_y - 70, 72, 70))
            else:
                pygame.draw.rect(self.canvas, CLR_BLACK, r)
                pygame.draw.rect(self.canvas, (38, 18, 28), r.inflate(-4, -4))
                pygame.draw.rect(self.canvas, CLR_WHITE, (r.x + 2, r.y + 2, r.w - 4, 5))

        if self.phase == "BOSS_FIGHT":
            draw_hidden_face_boss(
                self.canvas, self.boss_x + ox, self.boss_y + oy,
                self.boss_t, hurt_flash=self.boss_hurt_t,
                custom_sprite=self.boss_custom_sprite, rage_level=rage,
                anim_phase=self.boss_anim_phase
            )

        for b in self.beams:
            b.draw(self.canvas)
        for sp in self.floor_spikes:
            sp.draw(self.canvas)
        for orb in self.orbs:
            orb.draw(self.canvas)
        for ta in self.text_attacks:
            ta.draw(self.canvas)

        for t in self.dash_trails:
            a = int(190 * (t["life"] / t["max_life"]))
            ts = pygame.Surface((26, 34), pygame.SRCALPHA)
            ts.fill((*CLR_CYAN, a))
            self.canvas.blit(ts, (int(t["x"] - 13), int(t["y"] - 17)))

        if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        if self.parry_flash_t > 0:
            cx, cy = int(self.px + self.pw / 2.0 + ox), int(self.py + self.ph / 2.0 + oy)
            rs = pygame.Surface((96, 96), pygame.SRCALPHA)
            pygame.draw.circle(rs, (*CLR_PARRY_GLOW, 175), (48, 48), 40, 4)
            self.canvas.blit(rs, (cx - 48, cy - 48))

        if self.parry_popup_t > 0:
            draw_text(self.canvas, self.font_head, "PARRY!", CLR_WHITE,
                      center=(int(self.px + self.pw / 2.0), int(self.py - 24)))

        for p in self.particles:
            p.draw(self.canvas)

        if self.phase == "BOSS_FIGHT":
            bw, bh = 460, 20
            bx = INTERNAL_WIDTH // 2 - bw // 2
            by = 18
            pygame.draw.rect(self.canvas, CLR_BLACK, (bx - 3, by - 3, bw + 6, bh + 6))
            pygame.draw.rect(self.canvas, (30, 8, 16), (bx, by, bw, bh))
            fill = int(bw * max(0.0, self.boss_hp / self.boss_max_hp))
            if fill > 0:
                pygame.draw.rect(self.canvas, CLR_WHITE if self.boss_hurt_t > 0 else CLR_BLACK, (bx, by, fill, bh))
                pygame.draw.rect(self.canvas, CLR_RED, (bx, by, fill, 5))
            for i in range(1, self.boss_max_hp):
                dx = bx + int(i * (bw / self.boss_max_hp))
                pygame.draw.rect(self.canvas, CLR_RED_DARK, (dx, by, 2, bh))
            draw_text(self.canvas, self.font_mono, f"PARRY: {self.boss_max_hp - self.boss_hp} / {self.boss_max_hp}",
                      CLR_WHITE, center=(INTERNAL_WIDTH // 2, by + bh + 16))

            for i in range(self.player_max_hp):
                hr = pygame.Rect(24 + i * 32, 18, 24, 18)
                pygame.draw.rect(self.canvas, CLR_BLACK, hr)
                pygame.draw.rect(self.canvas, CLR_RED_HI if i < self.player_hp else (46, 14, 22), hr.inflate(-4, -4))

            d_ready = self.dash_cd <= 0
            draw_text(self.canvas, self.font_mono, "[Q] DASH" if d_ready else f"[Q] {self.dash_cd:.1f}",
                      CLR_CYAN if d_ready else (140, 120, 130), pos=(24, 46))
            draw_text(self.canvas, self.font_mono, "[F] PARRY",
                      CLR_PARRY_GLOW if self.parry_cd <= 0 else (140, 120, 130), pos=(148, 46))

        if self.phase == "VICTORY" and self.victory_timer > 1.3:
            fade = int(min(255, ((self.victory_timer - 1.3) / 1.4) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, fade))
            self.canvas.blit(ov, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 6")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission6Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()