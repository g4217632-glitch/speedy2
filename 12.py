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
except Exception:
    BASE_SPEED = 340.0
    BASE_ACCEL = 2200.0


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
CLR_GREEN_HI     = (176, 255, 198)
CLR_GREEN_DARK   = (20, 108, 52)
CLR_PINK         = (255, 68, 184)
CLR_CYAN         = (72, 222, 248)
CLR_AMBER        = (252, 204, 58)
CLR_PURPLE       = (156, 62, 244)

PARTY_COLORS = [CLR_PINK, CLR_CYAN, CLR_AMBER, CLR_GREEN, CLR_PURPLE]

QTE_KEYS = [
    (pygame.K_q, "Q"),
    (pygame.K_e, "E"),
    (pygame.K_r, "R"),
    (pygame.K_f, "F"),
    (pygame.K_w, "W"),
    (pygame.K_a, "A"),
    (pygame.K_s, "S"),
    (pygame.K_d, "D"),
    (pygame.K_SPACE, "SPACE"),
]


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
        rng = random.Random(1212)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.3
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.70 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.30
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 660, 0.024, 0.10, True)))
        self.sfx["drop_in"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 140, 0.20, 0.24, True)))
        self.sfx["qte_ok"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(560, 960, 0.12, 0.24, True)))
        self.sfx["bomb_ok"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 1180, 0.32, 0.28, True)))
        self.sfx["boom"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(220, 32, 0.75, 0.36, False, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["tick"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(880, 760, 0.05, 0.18, True)))
        self.sfx["win"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(523, 1320, 0.55, 0.28, True)))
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
                print(f"[Story12] Cannot play party.mp3: {e}")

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
# ЧАСТИЦЫ, ОСКОЛКИ, ДИСКО-ШАР И БОМБА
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


def draw_disco_ball(surface: pygame.Surface, cx: int, cy: int, radius: int, t: float):
    """Спускающийся диско-шар с вращающимися зеркальными гранями и цветными лучами."""
    if cy < -radius - 20:
        return

    ray_s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    for k in range(5):
        ang = math.sin(t * (1.2 + k * 0.25) + k * 1.4) * 1.15 + math.pi * 0.5
        col = PARTY_COLORS[k % len(PARTY_COLORS)]
        spread = 0.14
        p1 = (cx, cy)
        p2 = (cx + math.cos(ang - spread) * 900, cy + math.sin(ang - spread) * 900)
        p3 = (cx + math.cos(ang + spread) * 900, cy + math.sin(ang + spread) * 900)
        pygame.draw.polygon(ray_s, (*col, 32), [p1, p2, p3])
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
            phase = (rx / cols) * math.pi * 2.0 + t * 2.2
            x_norm = math.cos(phase)
            if x_norm <= -0.15:
                continue
            tx = bc + math.sin(phase) * (half_w - 6)
            tw = max(4, int(13 * (0.4 + 0.6 * max(0.0, x_norm))))
            tile_r = pygame.Rect(int(tx - tw // 2), int(y0 + 1), tw, max(3, tile_h - 2))
            sparkle = (int(t * 7.0 + ry * 3 + rx * 5) % 9 == 0)
            if sparkle:
                fcol = PARTY_COLORS[(rx + ry) % len(PARTY_COLORS)]
            else:
                shade = int(170 + 82 * max(0.0, x_norm))
                fcol = (shade, shade, min(255, shade + 12))
            pygame.draw.rect(ball, fcol, tile_r)
            pygame.draw.rect(ball, (72, 78, 96), tile_r, 1)

    pygame.draw.circle(ball, CLR_INK, (bc, bc), radius + 2, 4)
    surface.blit(ball, (cx - bc, cy - bc))


class Bomb:
    def __init__(self, x: float, floor_y: int):
        self.x = x
        self.floor_y = floor_y
        self.defused = False
        self.qte_done = 0
        self.pop_t = 0.0
        self.radius = 38

    def get_click_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 54), int(self.floor_y - 102), 108, 102)

    def draw(self, surface: pygame.Surface, t: float, highlighted: bool = False, active: bool = False):
        sc = min(1.0, self.pop_t / 0.25) if self.pop_t < 0.25 else 1.0
        r = max(6, int(self.radius * sc))
        cx = int(self.x)
        cy = self.floor_y - r - 2

        if highlighted or active:
            rad = r + 14 + int(math.sin(t * 10.0) * 3)
            hs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            hcol = CLR_CYAN if active else CLR_AMBER
            pygame.draw.circle(hs, (*hcol, 95), (rad + 4, rad + 4), rad, 4)
            surface.blit(hs, (cx - rad - 4, cy - rad - 4))

        pygame.draw.rect(surface, CLR_INK, (cx - r + 6, self.floor_y - 10, 14, 10))
        pygame.draw.rect(surface, CLR_INK, (cx + r - 20, self.floor_y - 10, 14, 10))

        pygame.draw.circle(surface, CLR_INK, (cx, cy), r + 4)
        pygame.draw.circle(surface, (42, 44, 56), (cx, cy), r)
        pygame.draw.circle(surface, (78, 82, 98), (cx - r // 3, cy - r // 3), max(4, r // 3))
        pygame.draw.circle(surface, (164, 170, 188), (cx - r // 3 - 2, cy - r // 3 - 2), max(2, r // 7))

        pygame.draw.rect(surface, CLR_INK, (cx - 10, cy - r - 10, 20, 12))
        pygame.draw.rect(surface, (96, 102, 118), (cx - 7, cy - r - 8, 14, 8))
        if not self.defused:
            fpts = [(cx, cy - r - 10), (cx + 8, cy - r - 20), (cx + 16, cy - r - 16)]
            pygame.draw.lines(surface, (186, 134, 72), False, fpts, 4)
            sr = 6 + int(math.sin(t * 28.0) * 2)
            pygame.draw.circle(surface, CLR_AMBER, (cx + 17, cy - r - 16), sr)
            pygame.draw.circle(surface, CLR_WHITE, (cx + 17, cy - r - 16), max(2, sr // 2))

        blink = (int(t * 8.0) % 2 == 0)
        led_col = CLR_GREEN if self.defused else (CLR_RED if blink else CLR_RED_DARK)
        pygame.draw.circle(surface, CLR_INK, (cx, cy - 2), 11)
        pygame.draw.circle(surface, led_col, (cx, cy - 2), 8)
        if self.defused:
            pygame.draw.circle(surface, CLR_GREEN_HI, (cx - 2, cy - 4), 3)

        for i in range(3):
            lx = cx - 18 + i * 18
            ly = cy + 16
            lcol = CLR_GREEN if (self.defused or i < self.qte_done) else (24, 24, 30)
            pygame.draw.rect(surface, CLR_INK, (lx - 6, ly - 5, 12, 10))
            pygame.draw.rect(surface, lcol, (lx - 4, ly - 3, 8, 6))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 12-Й МИССИИ
# ==============================================================================
class Mission12Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_huge = load_font(52, bold=True, mono=True)
        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)
        self.font_mono = load_font(24, bold=True, mono=True)

        self.floor_y = 590

        self.phase = "INTRO_FUN"
        self.audio.start_party_music()

        self.text_lines: List[Tuple[str, Tuple[int, int, int]]] = []
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = None

        self.disco_y = -110.0
        self.disco_target_y = 128.0
        self.scene_t = 0.0

        # Игрок Speedy (между левой и средней бомбой)
        self.px = 450.0 - 19.0
        self.py = float(self.floor_y) - 48.0
        self.pvx = 0.0
        self.facing_right = True

        self.bombs: List[Bomb] = []
        self.time_left = 30.0
        self.last_sec_beep = 10
        self.active_bomb_idx: Optional[int] = None
        self.hovered_bomb_idx: Optional[int] = None

        self.qte_key_code = pygame.K_e
        self.qte_key_label = "E"
        self.qte_cursor = 0.0
        self.qte_speed = 0.95
        self.qte_zone_start = 0.50
        self.qte_zone_end = 0.78
        self.qte_flash_t = 0.0

        self.explosion_t = 0.0
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False
        self.victory_t = 0.0

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        self._start_intro_fun()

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

    def _start_intro_fun(self):
        self._start_text_block("INTRO_FUN", [
            ("Как весело!!!", CLR_PINK),
        ], self._start_disco_drop)

    def _start_disco_drop(self):
        self.phase = "DISCO_DROP"
        self.disco_y = -110.0
        self.audio.play("drop_in")

    def _start_intro_warn(self):
        self._start_text_block("INTRO_WARN", [
            ("Ну что, весело тебе?", CLR_BLACK),
            ("Тогда пойдем на крайние меры.", CLR_RED),
        ], self._start_bombs_appear)

    def _start_bombs_appear(self):
        self.phase = "BOMBS_APPEAR"
        self.bombs = [
            Bomb(260.0, self.floor_y),
            Bomb(640.0, self.floor_y),
            Bomb(1020.0, self.floor_y),
        ]
        self.audio.play("drop_in")
        self._trigger_shake(0.28, 8.0)

    def _start_intro_rules(self):
        self._start_text_block("INTRO_RULES", [
            ("Тебе нужно обезвредить три бомбы за тридцать секунд! Удачи!!! xD xD xD", CLR_BLACK),
        ], self._start_defuse_game)

    def _start_defuse_game(self):
        self.phase = "DEFUSE_GAME"
        self.audio.start_party_music()
        self.bombs = [
            Bomb(260.0, self.floor_y),
            Bomb(640.0, self.floor_y),
            Bomb(1020.0, self.floor_y),
        ]
        for b in self.bombs:
            b.pop_t = 0.30
        self.time_left = 30.0
        self.last_sec_beep = 10
        self.active_bomb_idx = None
        self.px = 450.0 - 19.0
        self.pvx = 0.0
        self.facing_right = True
        self.particles.clear()
        self.qte_flash_t = 0.0

    def _begin_bomb_qte(self, bomb_idx: int):
        b = self.bombs[bomb_idx]
        if b.defused:
            return
        self.active_bomb_idx = bomb_idx
        if self.px + 19.0 <= b.x:
            self.px = max(20.0, b.x - b.radius - 46.0)
            self.facing_right = True
        else:
            self.px = min(INTERNAL_WIDTH - 58.0, b.x + b.radius + 8.0)
            self.facing_right = False
        self.pvx = 0.0
        self._roll_next_qte(b.qte_done)

    def _roll_next_qte(self, step: int):
        key_code, label = random.choice(QTE_KEYS)
        self.qte_key_code = key_code
        self.qte_key_label = label
        self.qte_cursor = 0.0
        self.qte_speed = 0.92 + step * 0.16
        zone_w = 0.28 - step * 0.04
        self.qte_zone_start = random.uniform(0.42, 0.90 - zone_w)
        self.qte_zone_end = self.qte_zone_start + zone_w

    def _trigger_explosion(self, cx: float, cy: float):
        self.phase = "EXPLOSION"
        self.explosion_t = 0.0
        self.active_bomb_idx = None
        self.audio.stop_music()
        self.audio.play("boom")
        self._trigger_shake(0.65, 18.0)
        for _ in range(95):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 620)
            self.particles.append(Particle(
                cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 100.0,
                random.choice([CLR_RED, CLR_AMBER, CLR_WHITE, CLR_INK]),
                random.uniform(0.6, 1.3), random.uniform(8, 16), gravity=420.0
            ))

    def _trigger_death(self):
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()

    def _trigger_victory(self):
        self.phase = "VICTORY"
        self.victory_t = 0.0
        self.active_bomb_idx = None
        self.audio.fadeout_music(1400)
        self.audio.play("win")
        for _ in range(80):
            ang = random.uniform(-math.pi, 0.0)
            spd = random.uniform(100, 460)
            self.particles.append(Particle(
                random.uniform(200, INTERNAL_WIDTH - 200), self.floor_y - 40,
                math.cos(ang) * spd, math.sin(ang) * spd - 80.0,
                random.choice(PARTY_COLORS + [CLR_WHITE]),
                random.uniform(1.0, 2.0), random.uniform(5, 9), gravity=320.0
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

                if self.phase in ("INTRO_FUN", "INTRO_WARN", "INTRO_RULES") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_text()
                elif self.phase == "DEFUSE_GAME":
                    if self.active_bomb_idx is not None:
                        self._handle_qte_keypress(event.key)
                    elif event.key in (pygame.K_e, pygame.K_f, pygame.K_SPACE, pygame.K_RETURN):
                        idx = self._find_nearest_armed_bomb(max_dist=115.0)
                        if idx is not None:
                            self._begin_bomb_qte(idx)
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_defuse_game()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO_FUN", "INTRO_WARN", "INTRO_RULES"):
                    self._advance_text()
                elif self.phase == "DEFUSE_GAME" and self.active_bomb_idx is None:
                    for idx, b in enumerate(self.bombs):
                        if not b.defused and b.get_click_rect().collidepoint(mpos):
                            self._begin_bomb_qte(idx)
                            break
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_defuse_game()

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

    def _find_nearest_armed_bomb(self, max_dist: float) -> Optional[int]:
        pcx = self.px + 19.0
        best_i = None
        best_d = max_dist
        for i, b in enumerate(self.bombs):
            if b.defused:
                continue
            d = abs(b.x - pcx)
            if d <= best_d:
                best_d = d
                best_i = i
        return best_i

    def _handle_qte_keypress(self, key: int):
        b = self.bombs[self.active_bomb_idx]  # type: ignore[index]
        in_zone = (self.qte_zone_start <= self.qte_cursor <= self.qte_zone_end)
        if key == self.qte_key_code and in_zone:
            b.qte_done += 1
            self.qte_flash_t = 0.18
            for _ in range(14):
                ang = random.random() * math.pi * 2
                spd = random.uniform(70, 240)
                self.particles.append(Particle(
                    b.x, self.floor_y - 54.0, math.cos(ang) * spd, math.sin(ang) * spd,
                    random.choice([CLR_GREEN, CLR_GREEN_HI, CLR_WHITE]), 0.42, 5.0
                ))
            if b.qte_done >= 3:
                b.defused = True
                self.active_bomb_idx = None
                self.audio.play("bomb_ok")
                self._trigger_shake(0.14, 5.0)
                if all(bm.defused for bm in self.bombs):
                    self._trigger_victory()
            else:
                self.audio.play("qte_ok")
                self._roll_next_qte(b.qte_done)
        else:
            self._trigger_explosion(b.x, self.floor_y - 44.0)

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        self.scene_t += dt
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0
        if self.qte_flash_t > 0.0:
            self.qte_flash_t = max(0.0, self.qte_flash_t - dt)

        self.particles = [p for p in self.particles if p.update(dt)]
        for b in self.bombs:
            b.pop_t += dt

        if self.phase in ("INTRO_FUN", "INTRO_WARN", "INTRO_RULES"):
            self._update_text(dt)
        elif self.phase == "DISCO_DROP":
            self.disco_y += (self.disco_target_y - self.disco_y) * min(1.0, dt * 4.5)
            if abs(self.disco_y - self.disco_target_y) < 3.0:
                self.disco_y = self.disco_target_y
                self._start_intro_warn()
        elif self.phase == "BOMBS_APPEAR":
            if self.bombs and self.bombs[0].pop_t >= 0.65:
                self._start_intro_rules()
        elif self.phase == "DEFUSE_GAME":
            self._update_defuse_game(dt)
        elif self.phase == "EXPLOSION":
            self.explosion_t += dt
            if self.explosion_t >= 0.85:
                self._trigger_death()
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)
        elif self.phase == "VICTORY":
            self.victory_t += dt
            if self.victory_t >= 2.2:
                self.completed = True
                self.running = False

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
            if self.dlg_pause >= (2.1 if len(txt) > 45 else 1.45):
                self._advance_text()

    def _update_defuse_game(self, dt: float):
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 10.0 and int(self.time_left) < self.last_sec_beep:
            self.last_sec_beep = int(self.time_left)
            if self.time_left > 0.0:
                self.audio.play("tick")

        if self.time_left <= 0.0:
            bomb = next((b for b in self.bombs if not b.defused), self.bombs[1])
            self._trigger_explosion(bomb.x, self.floor_y - 44.0)
            return

        if self.active_bomb_idx is None:
            keys = pygame.key.get_pressed()
            move_axis = 0.0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                move_axis -= 1.0
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                move_axis += 1.0
            target_vx = move_axis * BASE_SPEED * 1.15
            rate = BASE_ACCEL if move_axis != 0 else BASE_ACCEL * 1.6
            if move_axis != 0:
                self.facing_right = move_axis > 0
            if self.pvx < target_vx:
                self.pvx = min(target_vx, self.pvx + rate * dt)
            elif self.pvx > target_vx:
                self.pvx = max(target_vx, self.pvx - rate * dt)
            self.px = max(40.0, min(INTERNAL_WIDTH - 78.0, self.px + self.pvx * dt))

            mpos = self._get_logical_mouse_pos()
            self.hovered_bomb_idx = None
            for idx, b in enumerate(self.bombs):
                if not b.defused and b.get_click_rect().collidepoint(mpos):
                    self.hovered_bomb_idx = idx
                    break
        else:
            self.qte_cursor += self.qte_speed * dt
            if self.qte_cursor > 1.0:
                b = self.bombs[self.active_bomb_idx]
                self._trigger_explosion(b.x, self.floor_y - 44.0)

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
                    random.choice([CLR_RED, CLR_AMBER, CLR_WHITE]), 0.65, 6.0, gravity=460.0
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
            self._draw_white_party_scene(ox, oy)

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

    def _draw_qte_widget(self, bomb: Bomb, ox: int, oy: int):
        bw, bh = 230, 26
        bx = int(bomb.x - bw // 2 + ox)
        by = int(self.floor_y - 178 + oy)

        key_w = 104 if len(self.qte_key_label) > 1 else 62
        key_r = pygame.Rect(int(bomb.x - key_w // 2 + ox), by - 58, key_w, 46)
        k_bg = CLR_GREEN if self.qte_flash_t > 0 else CLR_INK
        pygame.draw.rect(self.canvas, k_bg, key_r)
        pygame.draw.rect(self.canvas, CLR_WHITE, key_r.inflate(-6, -6), 2)
        draw_text(self.canvas, self.font_mono, self.qte_key_label, CLR_WHITE, center=key_r.center)

        pygame.draw.rect(self.canvas, CLR_INK, (bx - 3, by - 3, bw + 6, bh + 6))
        pygame.draw.rect(self.canvas, (34, 34, 44), (bx, by, bw, bh))

        zx = bx + int(self.qte_zone_start * bw)
        zw = max(12, int((self.qte_zone_end - self.qte_zone_start) * bw))
        pygame.draw.rect(self.canvas, CLR_GREEN, (zx, by, zw, bh))
        pygame.draw.rect(self.canvas, CLR_GREEN_HI, (zx, by, zw, 6))

        cx = bx + int(min(1.0, self.qte_cursor) * bw)
        pygame.draw.rect(self.canvas, CLR_INK, (cx - 5, by - 5, 10, bh + 10))
        pygame.draw.rect(self.canvas, CLR_WHITE, (cx - 3, by - 3, 6, bh + 6))

    def _draw_white_party_scene(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)

        draw_disco_ball(self.canvas, INTERNAL_WIDTH // 2 + ox, int(self.disco_y + oy), 62, self.scene_t)

        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, CLR_FLOOR_SUB, (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        near_idx = self._find_nearest_armed_bomb(115.0) if (self.phase == "DEFUSE_GAME" and self.active_bomb_idx is None) else None
        for idx, b in enumerate(self.bombs):
            is_act = (self.active_bomb_idx == idx)
            is_hi = (self.hovered_bomb_idx == idx or near_idx == idx) and not b.defused
            b.draw(self.canvas, self.scene_t, highlighted=is_hi, active=is_act)

        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        if self.phase == "DEFUSE_GAME" and self.active_bomb_idx is not None:
            self._draw_qte_widget(self.bombs[self.active_bomb_idx], ox, oy)

        for p in self.particles:
            p.draw(self.canvas)

        if self.phase in ("INTRO_FUN", "INTRO_WARN", "INTRO_RULES") and self.dlg_idx < len(self.text_lines):
            txt, col = self.text_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 140)
            lh = self.font_head.get_height() + 8
            base_y = 268
            for i, ln in enumerate(lines):
                draw_text(self.canvas, self.font_head, ln, col,
                          center=(INTERNAL_WIDTH // 2 + ox, base_y + i * lh))

        if self.phase == "DEFUSE_GAME":
            t_col = CLR_RED if (self.time_left <= 10.0 and int(self.scene_t * 10) % 2 == 0) else CLR_INK
            draw_text(self.canvas, self.font_huge, f"{self.time_left:04.1f}", t_col,
                      center=(INTERNAL_WIDTH // 2, 245))

        if self.phase == "EXPLOSION":
            k = max(0.0, 1.0 - self.explosion_t / 0.55)
            if k > 0:
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((255, 160, 80, int(230 * k)))
                self.canvas.blit(ov, (0, 0))

        if self.phase == "VICTORY" and self.victory_t > 1.0:
            fade = int(min(255, ((self.victory_t - 1.0) / 1.2) * 255))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 12")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission12Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()