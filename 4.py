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

# ==============================================================================
# КОНСТАНТЫ И ПАЛИТРА
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_INK          = (12, 10, 18)
CLR_SKY          = (132, 208, 250)
CLR_DEEP_PURPLE  = (24, 6, 44)
CLR_WHITE        = (252, 254, 255)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_THOUGHT = (182, 226, 255)
CLR_TEXT_MUTED   = (176, 174, 204)

CLR_RED          = (238, 44, 66)
CLR_RED_HI       = (255, 152, 168)
CLR_RED_DARK     = (118, 14, 28)

CLR_GREEN        = (56, 232, 114)
CLR_GREEN_HI     = (176, 255, 198)
CLR_GREEN_DARK   = (20, 110, 52)

CLR_PINK         = (255, 68, 184)
CLR_PURPLE       = (156, 56, 248)
CLR_CYAN         = (72, 232, 252)
CLR_AMBER        = (255, 212, 68)


# ==============================================================================
# РЕСУРСЫ И ЗАГРУЗКА ЭКИПИРОВАННОГО СКИНА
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
            return pygame.transform.scale(surf, (44, 56))
        except Exception:
            pass

    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_INK, (3, 2, 13, 20))
    pygame.draw.rect(small, CLR_CYAN, (4, 3, 11, 18))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
    return pygame.transform.scale(small, (44, 56))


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
# АУДИО И ОПРЕДЕЛЕНИЕ ДЛИНЫ MP3
# ==============================================================================
class StoryAudio:
    def __init__(self):
        self.enabled = True
        self.sfx: Dict[str, pygame.mixer.Sound] = {}
        self.music_loaded = False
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
        rng = random.Random(404)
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

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 62, 0.18, 0.26, True)))
        self.sfx["crack"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 50, 0.26, 0.28, False, noise=True)))
        self.sfx["countdown"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 440, 0.12, 0.24, True)))
        self.sfx["go"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 1040, 0.28, 0.28, True)))
        self.sfx["bounce"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 740, 0.11, 0.20, False)))
        self.sfx["miss"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(220, 95, 0.16, 0.22, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.28, True, noise=True)))
        self.sfx["click"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(480, 680, 0.04, 0.14, True)))

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def find_track(self, names: List[str]) -> Optional[str]:
        cands: List[str] = []
        for nm in names:
            cands.extend([
                nm,
                os.path.join("Assets", nm),
                os.path.join("Assets", "sounds", nm),
                os.path.join("sounds", nm),
            ])
        return find_file(*cands)

    def get_track_duration(self, path: Optional[str], fallback: float = 55.0) -> float:
        if not path or not os.path.exists(path):
            return fallback
        try:
            snd = pygame.mixer.Sound(path)
            dur = float(snd.get_length())
            del snd
            if dur > 5.0:
                return dur
        except Exception:
            pass
        return fallback

    def play_track(self, path: Optional[str]) -> bool:
        self.music_loaded = False
        if not self.enabled or not path:
            return False
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.88)
            pygame.mixer.music.play(0)
            self.music_loaded = True
            return True
        except Exception as e:
            print(f"[Story4] Cannot play {path}: {e}")
            return False

    def fadeout_music(self, ms: int = 1200):
        if self.enabled:
            try:
                pygame.mixer.music.fadeout(ms)
            except Exception:
                pass

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.music_loaded = False


# ==============================================================================
# ЧАСТИЦЫ И РАСПАД СПРАЙТА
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
    cw = max(2, bw // cols)
    ch = max(2, bh // rows)
    shards: List[SpriteShard] = []
    sx = cx - bw / 2.0
    sy = cy - bh / 2.0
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
# МЕГА-ДИНАМИЧНЫЙ ДИСКО-ФОН:
# ФИОЛЕТОВО-РОЗОВЫЙ ГРАДИЕНТ + 3D-ОБЪЕКТЫ ПОД БИТ + 2D-ОБЪЕКТЫ ПО УГЛАМ
# ==============================================================================
def _build_3d_shapes() -> List[Tuple[List[Tuple[float, float, float]], List[Tuple[int, int]]]]:
    shapes = []

    # 0. 3D Куб + вложенный куб (тессеракт)
    verts_cube = []
    for sc in (1.0, 0.5):
        for x in (-sc, sc):
            for y in (-sc, sc):
                for z in (-sc, sc):
                    verts_cube.append((x, y, z))
    edges_cube = [
        (0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7),
        (8, 9), (8, 10), (8, 12), (9, 11), (9, 13), (10, 11), (10, 14), (11, 15), (12, 13), (12, 14), (13, 15), (14, 15),
        (0, 8), (1, 9), (2, 10), (3, 11), (4, 12), (5, 13), (6, 14), (7, 15),
    ]
    shapes.append((verts_cube, edges_cube))

    # 1. 3D Октаэдр (кристалл)
    verts_oct = [(1.3, 0, 0), (-1.3, 0, 0), (0, 1.4, 0), (0, -1.4, 0), (0, 0, 1.3), (0, 0, -1.3)]
    edges_oct = [
        (0, 2), (0, 3), (0, 4), (0, 5),
        (1, 2), (1, 3), (1, 4), (1, 5),
        (2, 4), (2, 5), (3, 4), (3, 5),
    ]
    shapes.append((verts_oct, edges_oct))

    # 2. 3D Шестиугольная призма
    verts_pr = []
    edges_pr = []
    for y in (-0.95, 0.95):
        for i in range(6):
            a = i * math.pi / 3.0
            verts_pr.append((math.cos(a) * 1.15, y, math.sin(a) * 1.15))
    for i in range(6):
        ni = (i + 1) % 6
        edges_pr.append((i, ni))
        edges_pr.append((6 + i, 6 + ni))
        edges_pr.append((i, 6 + i))
    shapes.append((verts_pr, edges_pr))

    # 3. 3D Пирамида-звезда
    verts_star = [(0, -1.5, 0), (0, 1.5, 0)]
    edges_star = []
    for i in range(8):
        a = i * math.pi / 4.0
        r = 1.35 if i % 2 == 0 else 0.55
        verts_star.append((math.cos(a) * r, 0.0, math.sin(a) * r))
    for i in range(8):
        idx = 2 + i
        nidx = 2 + ((i + 1) % 8)
        edges_star.append((0, idx))
        edges_star.append((1, idx))
        edges_star.append((idx, nidx))
    shapes.append((verts_star, edges_star))

    return shapes


class DiscoBackground:
    def __init__(self, alt_palette: bool = False):
        self.alt_palette = alt_palette
        self.shapes_3d = _build_3d_shapes()
        self.t = 0.0
        self.rot_x = 0.0
        self.rot_y = 0.0
        self.rot_z = 0.0
        self.beat_pulse = 0.0
        self.shape_idx = 0
        self.beat_counter = 0

        # 2D-объекты, выскакивающие по 4 углам
        self.corner_pops: List[Dict[str, Any]] = []
        self.eq_bars = [0.2] * 24
        self.grid_scroll = 0.0

    def trigger_beat(self, strong: bool = False):
        self.beat_pulse = 1.0 if strong else 0.72
        self.beat_counter += 1
        if self.beat_counter % 8 == 0:
            self.shape_idx = (self.shape_idx + 1) % len(self.shapes_3d)

        # Выскакивают 2D-объекты из углов экрана!
        corners = [0, 1, 2, 3]
        chosen = random.sample(corners, k=2 if strong else 1)
        for c in chosen:
            self.corner_pops.append({
                "corner": c,
                "kind": random.choice(["star", "bolt", "note", "tri", "ring", "cross"]),
                "life": 0.48,
                "max_life": 0.48,
                "angle": random.uniform(0, 360),
                "spin": random.uniform(-240, 240),
                "col": random.choice([CLR_PINK, CLR_CYAN, CLR_AMBER, CLR_WHITE, CLR_GREEN_HI]),
                "size": random.randint(28, 48),
            })

        for i in range(len(self.eq_bars)):
            self.eq_bars[i] = random.uniform(0.45, 1.0) if strong else random.uniform(0.25, 0.85)

    def update(self, dt: float):
        self.t += dt
        self.beat_pulse = max(0.0, self.beat_pulse - dt * 3.2)
        rot_boost = 1.0 + self.beat_pulse * 1.8
        self.rot_x += dt * 1.1 * rot_boost
        self.rot_y += dt * 1.6 * rot_boost
        self.rot_z += dt * 0.7 * rot_boost
        self.grid_scroll = (self.grid_scroll + dt * (240.0 + self.beat_pulse * 220.0)) % 64.0

        for i in range(len(self.eq_bars)):
            self.eq_bars[i] = max(0.10, self.eq_bars[i] - dt * 2.4)

        kept = []
        for cp in self.corner_pops:
            cp["life"] -= dt
            cp["angle"] += cp["spin"] * dt
            if cp["life"] > 0:
                kept.append(cp)
        self.corner_pops = kept

    def _draw_gradient(self, surface: pygame.Surface, dim: float = 1.0):
        # Меняющийся фиолетово-розовый градиент с оттенками под бит
        s1 = 0.5 + 0.5 * math.sin(self.t * 1.3)
        s2 = 0.5 + 0.5 * math.cos(self.t * 0.9)
        p = self.beat_pulse * 28.0

        if not self.alt_palette:
            top = (
                int(min(255, (42 + 62 * s1 + p) * dim)),
                int(min(255, (10 + 18 * s2) * dim)),
                int(min(255, (92 + 64 * (1.0 - s1) + p) * dim)),
            )
            mid = (
                int(min(255, (124 + 86 * s2 + p) * dim)),
                int(min(255, (24 + 28 * s1) * dim)),
                int(min(255, (148 + 56 * s1 + p * 0.5) * dim)),
            )
            bot = (
                int(min(255, (186 + 54 * s1 + p) * dim)),
                int(min(255, (32 + 44 * s2) * dim)),
                int(min(255, (124 + 78 * s2) * dim)),
            )
        else:
            # Для Better Off Alone: фиолетово-розово-маджентовый с более глубоким неоном
            top = (
                int(min(255, (30 + 78 * s2 + p) * dim)),
                int(min(255, (12 + 28 * s1) * dim)),
                int(min(255, (108 + 72 * s1 + p) * dim)),
            )
            mid = (
                int(min(255, (148 + 74 * s1 + p) * dim)),
                int(min(255, (20 + 36 * s2) * dim)),
                int(min(255, (162 + 48 * s2) * dim)),
            )
            bot = (
                int(min(255, (210 + 36 * s2 + p) * dim)),
                int(min(255, (36 + 52 * s1) * dim)),
                int(min(255, (152 + 60 * s1) * dim)),
            )

        step = 10
        half_h = INTERNAL_HEIGHT // 2
        for y in range(0, INTERNAL_HEIGHT, step):
            if y < half_h:
                k = y / max(1, half_h)
                c = (
                    int(top[0] + (mid[0] - top[0]) * k),
                    int(top[1] + (mid[1] - top[1]) * k),
                    int(top[2] + (mid[2] - top[2]) * k),
                )
            else:
                k = (y - half_h) / max(1, INTERNAL_HEIGHT - half_h)
                c = (
                    int(mid[0] + (bot[0] - mid[0]) * k),
                    int(mid[1] + (bot[1] - mid[1]) * k),
                    int(mid[2] + (bot[2] - mid[2]) * k),
                )
            pygame.draw.rect(surface, c, (0, y, INTERNAL_WIDTH, step))

    def _project_3d(self, v: Tuple[float, float, float], cx: float, cy: float, scale: float) -> Tuple[int, int]:
        x, y, z = v
        # Вращение по X
        cyx, syx = math.cos(self.rot_x), math.sin(self.rot_x)
        y, z = y * cyx - z * syx, y * syx + z * cyx
        # Вращение по Y
        cyy, syy = math.cos(self.rot_y), math.sin(self.rot_y)
        x, z = x * cyy + z * syy, -x * syy + z * cyy
        # Вращение по Z
        cyz, syz = math.cos(self.rot_z), math.sin(self.rot_z)
        x, y = x * cyz - y * syz, x * syz + y * cyz

        dist = 4.2
        f = scale / max(0.6, dist + z)
        return (int(cx + x * f), int(cy + y * f))

    def _draw_3d_objects(self, surface: pygame.Surface, dim: float = 1.0):
        pulse_sc = 1.0 + self.beat_pulse * 0.34
        cx, cy = INTERNAL_WIDTH * 0.54, INTERNAL_HEIGHT * 0.44

        # Главный крупный 3D-объект в центре
        verts, edges = self.shapes_3d[self.shape_idx]
        proj = [self._project_3d(v, cx, cy, 430.0 * pulse_sc) for v in verts]
        edge_col = (
            int(min(255, (255 if self.beat_pulse > 0.45 else 245) * dim)),
            int(min(255, (140 + 110 * self.beat_pulse) * dim)),
            int(min(255, 255 * dim)),
        )
        glow_col = (int(120 * dim), int(235 * dim), int(255 * dim))
        for a, b in edges:
            pygame.draw.line(surface, glow_col, proj[a], proj[b], 5)
            pygame.draw.line(surface, edge_col, proj[a], proj[b], 2)
        for px, py in proj:
            pygame.draw.rect(surface, (int(255 * dim), int(255 * dim), int(255 * dim)), (px - 3, py - 3, 6, 6))

        # Два спутниковых 3D-объекта по бокам
        sec_idx = (self.shape_idx + 1) % len(self.shapes_3d)
        sv, se = self.shapes_3d[sec_idx]
        for side, ox, oy in ((-1, INTERNAL_WIDTH * 0.22, 230.0), (1, INTERNAL_WIDTH * 0.84, 260.0)):
            sproj = [self._project_3d(v, ox, oy + math.sin(self.t * 2.5 + side) * 26.0, 170.0 * pulse_sc) for v in sv]
            scol = (int(255 * dim), int(92 * dim), int(210 * dim))
            for a, b in se:
                pygame.draw.line(surface, scol, sproj[a], sproj[b], 2)

    def _draw_2d_corner_pops(self, surface: pygame.Surface, dim: float = 1.0):
        for cp in self.corner_pops:
            prog = 1.0 - cp["life"] / cp["max_life"]
            # Пружинистый вылет из угла
            ease = math.sin(min(1.0, prog) * math.pi)
            dist = 32.0 + ease * 88.0
            c = cp["corner"]
            if c == 0:
                x, y = dist, dist
            elif c == 1:
                x, y = INTERNAL_WIDTH - dist, dist
            elif c == 2:
                x, y = dist, INTERNAL_HEIGHT - dist
            else:
                x, y = INTERNAL_WIDTH - dist, INTERNAL_HEIGHT - dist

            sz = max(6, int(cp["size"] * (0.4 + 0.8 * ease)))
            col = (int(cp["col"][0] * dim), int(cp["col"][1] * dim), int(cp["col"][2] * dim))
            ix, iy = int(x), int(y)
            kind = cp["kind"]
            ang = math.radians(cp["angle"])

            if kind == "star":
                pts = []
                for k in range(10):
                    a = ang + k * (math.pi / 5.0)
                    r = sz if k % 2 == 0 else sz * 0.45
                    pts.append((ix + math.cos(a) * r, iy + math.sin(a) * r))
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, CLR_INK, pts, 2)
            elif kind == "tri":
                pts = [(ix + math.cos(ang + k * 2.094) * sz, iy + math.sin(ang + k * 2.094) * sz) for k in range(3)]
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, CLR_INK, pts, 2)
            elif kind == "ring":
                pygame.draw.circle(surface, CLR_INK, (ix, iy), sz + 2, 6)
                pygame.draw.circle(surface, col, (ix, iy), sz, 4)
            elif kind == "bolt":
                pts = [
                    (ix - sz // 4, iy - sz),
                    (ix + sz // 2, iy - sz // 4),
                    (ix + sz // 10, iy - sz // 8),
                    (ix + sz // 3, iy + sz),
                    (ix - sz // 2, iy + sz // 6),
                    (ix - sz // 10, iy + sz // 10),
                ]
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, CLR_INK, pts, 2)
            elif kind == "note":
                pygame.draw.circle(surface, col, (ix - sz // 3, iy + sz // 3), max(5, sz // 3))
                pygame.draw.line(surface, col, (ix - sz // 6, iy + sz // 3), (ix - sz // 6, iy - sz // 2), 5)
                pygame.draw.line(surface, col, (ix - sz // 6, iy - sz // 2), (ix + sz // 2, iy - sz // 3), 5)
            else:  # cross
                pygame.draw.line(surface, col, (ix - sz, iy), (ix + sz, iy), 6)
                pygame.draw.line(surface, col, (ix, iy - sz), (ix, iy + sz), 6)

    def draw(self, surface: pygame.Surface, dim: float = 1.0):
        self._draw_gradient(surface, dim)

        # Эквалайзер и бегущая ретровейв-сетка внизу
        grid_y0 = 490
        grid_col = (int(255 * dim), int(120 * dim), int(220 * dim))
        for i in range(6):
            gy = grid_y0 + int((i ** 1.55) * 18)
            if gy < INTERNAL_HEIGHT:
                pygame.draw.line(surface, grid_col, (0, gy), (INTERNAL_WIDTH, gy), 2)
        for gx in range(-64, INTERNAL_WIDTH + 128, 64):
            top_x = gx - int(self.grid_scroll)
            bot_x = int(INTERNAL_WIDTH / 2 + (top_x - INTERNAL_WIDTH / 2) * 1.9)
            pygame.draw.line(surface, grid_col, (top_x, grid_y0), (bot_x, INTERNAL_HEIGHT), 1)

        # Столбики эквалайзера
        bw = INTERNAL_WIDTH // len(self.eq_bars)
        for i, h_val in enumerate(self.eq_bars):
            bh = int(h_val * 130 * dim)
            if bh > 2:
                eq_s = pygame.Surface((bw - 6, bh), pygame.SRCALPHA)
                eq_s.fill((255, 220, 255, 58))
                surface.blit(eq_s, (i * bw + 3, grid_y0 - bh))

        self._draw_3d_objects(surface, dim)
        self._draw_2d_corner_pops(surface, dim)


# ==============================================================================
# ПИКСЕЛЬНЫЙ ЗЕЛЁНЫЙ БАТУТ И РИТМ-НОТА
# ==============================================================================
class TrampolineNote:
    def __init__(self, hit_time: float):
        self.hit_time = hit_time
        self.judged = False
        self.hit_ok = False
        self.compress_t = 0.0

    def update(self, dt: float):
        if self.compress_t > 0:
            self.compress_t = max(0.0, self.compress_t - dt * 5.0)


def draw_pixel_trampoline(surface: pygame.Surface, cx: int, floor_y: int,
                          compress: float = 0.0, ring_prog: Optional[float] = None,
                          hit_ok: bool = False):
    """Зелёный пиксельный батут снизу."""
    w = 96
    h = 26
    squish = int(compress * 10)
    top_y = floor_y - h + squish

    # Ножки и пиксельная пружина
    pygame.draw.rect(surface, CLR_INK, (cx - w // 2 + 6, floor_y - 14, 12, 14))
    pygame.draw.rect(surface, CLR_INK, (cx + w // 2 - 18, floor_y - 14, 12, 14))
    pygame.draw.rect(surface, (140, 160, 152), (cx - w // 2 + 8, floor_y - 12, 8, 12))
    pygame.draw.rect(surface, (140, 160, 152), (cx + w // 2 - 16, floor_y - 12, 8, 12))

    # Центральная пружина
    pygame.draw.rect(surface, CLR_INK, (cx - 10, top_y + 12, 20, max(4, floor_y - (top_y + 12))))
    for sy in range(top_y + 14, floor_y - 2, 6):
        pygame.draw.rect(surface, CLR_GREEN_HI, (cx - 7, sy, 14, 3))

    # Зелёная упругая подушка батута (16-бит пиксель-арт)
    pad = pygame.Rect(cx - w // 2, top_y, w, 18)
    pygame.draw.rect(surface, CLR_INK, pad)
    pygame.draw.rect(surface, CLR_GREEN_HI if hit_ok else CLR_GREEN, pad.inflate(-6, -6))
    pygame.draw.rect(surface, CLR_WHITE if hit_ok else CLR_GREEN_HI, (pad.x + 5, pad.y + 3, pad.w - 10, 4))
    pygame.draw.rect(surface, CLR_GREEN_DARK, (pad.x + 5, pad.bottom - 6, pad.w - 10, 3))

    # Ритм-кольцо тайминга вокруг батута, сжимающееся к моменту удара
    if ring_prog is not None and 0.0 <= ring_prog <= 1.0:
        rad = int(18 + (1.0 - ring_prog) * 62)
        alpha = int(60 + 180 * ring_prog)
        ring_s = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
        col = (*CLR_GREEN_HI, alpha) if ring_prog > 0.72 else (*CLR_WHITE, alpha)
        pygame.draw.circle(ring_s, col, (rad + 6, rad + 6), rad, 3)
        surface.blit(ring_s, (cx - rad - 6, top_y - rad - 6))


def draw_three_stripe_platform(surface: pygame.Surface, rect: pygame.Rect, crack_prog: float = 0.0):
    r = pygame.Rect(rect)
    outline = 2
    stripe_h = max(4, (r.h - outline * 4) // 3)
    total_h = stripe_h * 3 + outline * 4
    pygame.draw.rect(surface, CLR_INK, (r.x, r.y, r.w, total_h))
    for i in range(3):
        sy = r.y + outline + i * (stripe_h + outline)
        pygame.draw.rect(surface, CLR_WHITE, (r.x + outline, sy, r.w - outline * 2, stripe_h))

    if crack_prog > 0.0:
        cx = r.centerx
        steps = max(1, int(crack_prog * 7))
        pts = [(cx, r.top)]
        for k in range(1, steps + 1):
            px = cx + (-12 if k % 2 == 1 else 14)
            py = r.top + int((k / 7.0) * total_h)
            pts.append((px, py))
        if len(pts) >= 2:
            pygame.draw.lines(surface, CLR_INK, False, pts, 4)


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 4-Й МИССИИ
# ==============================================================================
class Mission4Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_mega = load_font(68, bold=True, mono=True)
        self.font_huge = load_font(48, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        # Фазы:
        # INTRO_1 -> FALL_CUTSCENE -> INTRO_2 -> RHYTHM_1 -> RHYTHM_OUTRO_1
        # -> INTERMISSION -> RHYTHM_2 -> RHYTHM_OUTRO_2 -> DONE
        # + DEATH_ANIM
        self.phase = "INTRO_1"
        self.retry_track = 1  # 1 = Trillium, 2 = BetterOffAlone

        # Катсцены
        self.cutscene_lines: List[Tuple[str, str]] = []
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = None

        # Катсцена падения
        self.fall_stage = "stand"  # stand -> crack -> fall
        self.fall_timer = 0.0
        self.fall_px = INTERNAL_WIDTH / 2.0
        self.fall_py = 590.0 - 56.0
        self.fall_vy = 0.0
        self.fall_rot = 0.0
        self.fall_stripes = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(20, INTERNAL_HEIGHT - 20),
             "w": random.randint(90, 260), "h": random.choice([2, 3, 4]), "spd": random.uniform(22, 55)}
            for _ in range(28)
        ]
        self.fall_debris: List[Particle] = []

        # Ритм-геймплей
        self.disco_bg = DiscoBackground(alt_palette=False)
        self.rhythm_track_num = 1
        self.song_time = 0.0
        self.song_duration = 55.0
        self.bpm = 175.0
        self.beat_interval = 60.0 / 175.0
        self.last_beat_idx = -1
        self.music_started = False
        self.notes: List[TrampolineNote] = []
        self.next_note_idx = 0

        self.player_x = 240.0
        self.top_y = 135.0
        self.floor_y = 600.0
        self.bounce_y = self.floor_y - 78.0
        self.player_y = self.top_y
        self.player_rot = 0.0
        self.scroll_speed = 680.0

        self.hp = 6
        self.max_hp = 6
        self.combo = 0
        self.perfect_streak = 0
        self.judge_text = ""
        self.judge_color = CLR_GREEN_HI
        self.judge_timer = 0.0
        self.miss_flash = 0.0
        self.rhythm_outro_timer = 0.0
        self.outro_start_y = self.top_y

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        # Смерть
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

    # --------------------------------------------------------------------------
    # ФАЗЫ И КАТСЦЕНЫ
    # --------------------------------------------------------------------------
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
            ("Speedy, наконец одержав победу, начал думать, как убрать всю эту дурь из головы.", "normal"),
            ("Т Ы  Н Е  У Б Е Р Е Ш Ь  М Е Н Я", "scary"),
            ("ОСТОРОЖНО!", "warn"),
        ], self._start_fall_cutscene)

    def _start_fall_cutscene(self):
        self.phase = "FALL_CUTSCENE"
        self.fall_stage = "stand"
        self.fall_timer = 0.0
        self.fall_px = INTERNAL_WIDTH / 2.0 - self.player_sprite.get_width() / 2.0
        self.fall_py = 590.0 - self.player_sprite.get_height()
        self.fall_vy = 0.0
        self.fall_rot = 0.0
        self.fall_debris.clear()

    def _start_intro_2(self):
        self._start_cutscene("INTRO_2", [
            ("Кажется, я понимаю к чему все идет. Готовься!", "thought"),
            ("3", "count"),
            ("2", "count"),
            ("1", "count"),
            ("ДИСКАЧ!!!!!", "disco"),
        ], lambda: self._start_rhythm(1))

    def _start_intermission(self):
        self.audio.stop_music()
        self._start_cutscene("INTERMISSION", [
            ("Это было весело.", "thought"),
            ("Х А Х.  Я  Д У М А Л  Т Ы  С Д О Х Н Е Ш Ь  О Т  Э П И Л Е П С И И.", "scary"),
            ("Но я думаю, это не все (будь готов)", "normal"),
        ], lambda: self._start_rhythm(2))

    def _generate_beat_notes(self, duration: float, bpm: float, seed: int) -> List[TrampolineNote]:
        """Генерирует батуты строго по битам трека на всю его длину."""
        beat = 60.0 / bpm
        rng = random.Random(seed)
        notes: List[TrampolineNote] = []
        # Старт с небольшого разгона (~2.0с) и окончание за 2.6с до конца для плавного завершения
        t = beat * 4.0
        end_t = max(t + 8.0, duration - 2.6)
        step_idx = 0
        while t < end_t:
            notes.append(TrampolineNote(t))
            step_idx += 1
            # Основной ритм: отскок каждые 2 бита; периодически драйвовые 1-битные вставки или 4-битный пролёт
            if step_idx % 16 in (12, 13):
                t += beat * 1.0
            elif step_idx % 24 == 0 and rng.random() < 0.5:
                t += beat * 4.0
            else:
                t += beat * 2.0
        return notes

    def _start_rhythm(self, track_num: int):
        self.rhythm_track_num = track_num
        self.retry_track = track_num
        self.phase = "RHYTHM_1" if track_num == 1 else "RHYTHM_2"
        self.disco_bg = DiscoBackground(alt_palette=(track_num == 2))

        if track_num == 1:
            path = self.audio.find_track(["trillium.mp3", "Trillium.mp3", "S3RL - Trillium.mp3", "s3rl - trillium.mp3"])
            self.bpm = 175.0
            self.scroll_speed = 700.0
        else:
            path = self.audio.find_track(["BetterOffAlone.mp3", "betteroffalone.mp3", "Better Off Alone.mp3", "better off alone.mp3"])
            self.bpm = 137.0
            self.scroll_speed = 640.0

        self.beat_interval = 60.0 / self.bpm
        self.song_duration = self.audio.get_track_duration(path, fallback=55.0)
        self.notes = self._generate_beat_notes(self.song_duration, self.bpm, seed=400 + track_num * 91)
        self.next_note_idx = 0

        self.song_time = 0.0
        self.last_beat_idx = -1
        self.player_y = self.top_y
        self.player_rot = 0.0
        self.hp = self.max_hp
        self.combo = 0
        self.perfect_streak = 0
        self.judge_text = ""
        self.judge_timer = 0.0
        self.miss_flash = 0.0
        self.particles.clear()

        self.music_started = self.audio.play_track(path)

    def _start_rhythm_outro(self):
        self.phase = "RHYTHM_OUTRO_1" if self.rhythm_track_num == 1 else "RHYTHM_OUTRO_2"
        self.rhythm_outro_timer = 0.0
        self.outro_start_y = self.player_y
        self.audio.fadeout_music(1800)

    def _trigger_death(self):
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

                if self.phase in ("INTRO_1", "INTRO_2", "INTERMISSION") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._try_skip_cutscene_line()
                elif self.phase in ("RHYTHM_1", "RHYTHM_2") and event.key == pygame.K_SPACE:
                    self._handle_rhythm_click()
                elif self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_rhythm(self.retry_track)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO_1", "INTRO_2", "INTERMISSION"):
                    self._try_skip_cutscene_line()
                elif self.phase in ("RHYTHM_1", "RHYTHM_2"):
                    self._handle_rhythm_click()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_rhythm(self.retry_track)

    def _try_skip_cutscene_line(self):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if style in ("scary", "count", "disco"):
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
        else:
            _, style = self.cutscene_lines[self.cut_idx]
            if style == "count":
                self.cut_char = len(self.cutscene_lines[self.cut_idx][0])
                self.audio.play("countdown")
                self._trigger_shake(0.14, 5.0)
            elif style == "disco":
                self.cut_char = len(self.cutscene_lines[self.cut_idx][0])
                self.audio.play("go")
                self._trigger_shake(0.35, 12.0)
            elif style == "warn":
                self.cut_char = len(self.cutscene_lines[self.cut_idx][0])
                self.audio.play("scary_char")
                self._trigger_shake(0.24, 9.0)

    def _handle_rhythm_click(self):
        """Проверка попадания в тайминг зелёного батута по ЛКМ."""
        if self.next_note_idx >= len(self.notes):
            return

        # Ищем ближайший ещё не оценённый батут
        best_idx = -1
        best_diff = 999.0
        for i in range(self.next_note_idx, min(len(self.notes), self.next_note_idx + 3)):
            n = self.notes[i]
            if n.judged:
                continue
            d = abs(n.hit_time - self.song_time)
            if d < best_diff:
                best_diff = d
                best_idx = i

        if best_idx < 0:
            return

        # Если нажал слишком рано (до батута ещё далеко) — игнорируем, чтобы случайный мисклик не ломал всё
        if best_diff > 0.26:
            return

        note = self.notes[best_idx]
        note.judged = True

        if best_diff <= 0.10:
            self._register_hit(note, "PERFECT!", CLR_GREEN_HI, perfect=True)
        elif best_diff <= 0.18:
            self._register_hit(note, "GOOD", CLR_CYAN, perfect=False)
        else:
            self._register_miss(note)

        while self.next_note_idx < len(self.notes) and self.notes[self.next_note_idx].judged:
            self.next_note_idx += 1

    def _register_hit(self, note: TrampolineNote, label: str, color: Tuple[int, int, int], perfect: bool):
        note.hit_ok = True
        note.compress_t = 1.0
        self.combo += 1
        if perfect:
            self.perfect_streak += 1
            if self.perfect_streak >= 8 and self.hp < self.max_hp:
                self.hp += 1
                self.perfect_streak = 0
        self.judge_text = label
        self.judge_color = color
        self.judge_timer = 0.42
        self.audio.play("bounce")
        self._trigger_shake(0.10, 4.0 if perfect else 2.5)
        self.disco_bg.trigger_beat(strong=perfect)

        for _ in range(18 if perfect else 10):
            ang = random.uniform(-math.pi, 0.0)
            spd = random.uniform(120.0, 380.0)
            self.particles.append(Particle(
                self.player_x + 22.0, self.floor_y - 20.0,
                math.cos(ang) * spd, math.sin(ang) * spd - 40.0,
                random.choice([CLR_GREEN, CLR_GREEN_HI, CLR_PINK, CLR_WHITE]),
                0.45, 6.0, gravity=460.0
            ))

    def _register_miss(self, note: TrampolineNote):
        note.hit_ok = False
        self.combo = 0
        self.perfect_streak = 0
        self.hp -= 1
        self.judge_text = "MISS"
        self.judge_color = CLR_RED
        self.judge_timer = 0.45
        self.miss_flash = 0.30
        self.audio.play("miss")
        self._trigger_shake(0.16, 7.0)
        if self.hp <= 0:
            self._trigger_death()

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase in ("INTRO_1", "INTRO_2", "INTERMISSION"):
            self._update_cutscene(dt)
        elif self.phase == "FALL_CUTSCENE":
            self._update_fall_cutscene(dt)
        elif self.phase in ("RHYTHM_1", "RHYTHM_2"):
            self._update_rhythm(dt)
        elif self.phase in ("RHYTHM_OUTRO_1", "RHYTHM_OUTRO_2"):
            self._update_rhythm_outro(dt)
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_cutscene(self, dt: float):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_timer += dt
            ch = text[self.cut_char]
            if style == "scary":
                delay = 0.14 if ch != " " else 0.07
            else:
                delay = 0.035
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style == "scary":
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.16, 4.0 + min(7.0, self.cut_char * 0.22))
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "scary":
                self._trigger_shake(0.10, 8.0)
            self.cut_pause += dt
            if style == "count":
                wait_t = 0.72
            elif style == "disco":
                wait_t = 0.95
            elif style == "warn":
                wait_t = 0.85
            elif style == "scary":
                wait_t = 1.4
            else:
                wait_t = 1.65
            if self.cut_pause >= wait_t:
                self._next_cutscene_line()

    def _update_fall_cutscene(self, dt: float):
        self.fall_timer += dt
        self.fall_debris = [p for p in self.fall_debris if p.update(dt)]

        if self.fall_stage == "stand":
            for s in self.fall_stripes:
                s["x"] -= s["spd"] * dt
                if s["x"] + s["w"] < 0:
                    s["x"] = INTERNAL_WIDTH + 30
            if self.fall_timer >= 1.1:
                self.fall_stage = "crack"
                self.fall_timer = 0.0
                self.audio.play("crack")
                self._trigger_shake(0.9, 6.0)

        elif self.fall_stage == "crack":
            if self.fall_timer >= 0.95:
                self.fall_stage = "fall"
                self.fall_timer = 0.0
                self.fall_vy = 180.0
                self.audio.play("crack")
                self._trigger_shake(0.35, 10.0)
                # Куски разломанного пола
                for _ in range(24):
                    self.fall_debris.append(Particle(
                        INTERNAL_WIDTH / 2.0 + random.uniform(-140, 140),
                        595.0,
                        random.uniform(-160, 160),
                        random.uniform(-340, -120),
                        random.choice([CLR_WHITE, CLR_INK]),
                        2.5, random.uniform(8, 16), gravity=-240.0
                    ))

        elif self.fall_stage == "fall":
            # Speedy летит вниз (камера сопровождает его падение, ветер и осколки несутся вверх)
            target_y = INTERNAL_HEIGHT * 0.48
            self.fall_py += (target_y - self.fall_py) * min(1.0, dt * 3.5)
            self.fall_rot += dt * 165.0

            # Белые полоски улетают вверх и постепенно исчезают
            for s in self.fall_stripes:
                s["y"] -= 520.0 * dt
                if s["y"] < -20:
                    s["y"] = INTERNAL_HEIGHT + random.uniform(10, 80)
                    s["x"] = random.uniform(0, INTERNAL_WIDTH)

            if random.random() < 0.35:
                self.fall_debris.append(Particle(
                    random.uniform(0, INTERNAL_WIDTH), INTERNAL_HEIGHT + 10,
                    0.0, random.uniform(-900, -550),
                    (200, 160, 255), 0.7, 3.0
                ))

            # Через 3.8с фон уже стал тёмно-фиолетовым -> чёрный экран
            if self.fall_timer >= 3.8:
                self._start_intro_2()

    def _update_rhythm(self, dt: float):
        # Синхронизируем song_time с реальным аудиопотоком
        self.song_time += dt
        if self.music_started and pygame.mixer.music.get_busy():
            pos_ms = pygame.mixer.music.get_pos()
            if pos_ms >= 0:
                music_t = pos_ms / 1000.0
                if abs(music_t - self.song_time) > 0.08:
                    self.song_time += (music_t - self.song_time) * min(1.0, dt * 10.0)

        # Пульсация фона в такт BPM
        cur_beat = int(self.song_time / self.beat_interval)
        if cur_beat > self.last_beat_idx:
            self.last_beat_idx = cur_beat
            self.disco_bg.trigger_beat(strong=(cur_beat % 4 == 0))

        self.disco_bg.update(dt)

        if self.judge_timer > 0:
            self.judge_timer = max(0.0, self.judge_timer - dt)
        if self.miss_flash > 0:
            self.miss_flash = max(0.0, self.miss_flash - dt)

        for n in self.notes:
            n.update(dt)

        # Проверяем пропущенные батуты (позже +0.18с от бита)
        while self.next_note_idx < len(self.notes):
            n = self.notes[self.next_note_idx]
            if n.judged:
                self.next_note_idx += 1
                continue
            if self.song_time > n.hit_time + 0.18:
                n.judged = True
                self._register_miss(n)
                self.next_note_idx += 1
                if self.phase == "DEATH_ANIM":
                    return
            else:
                break

        # Траектория Speedy: стартует в левом верхнем углу (top_y),
        # стремительно падает к каждому батуту к моменту его бита и отскакивает на ту же высоту!
        self._update_speedy_bounce_arc()

        # Проверка завершения трека (по длине файла или когда музыка закончилась)
        music_ended = (self.music_started and self.song_time > 2.5 and not pygame.mixer.music.get_busy())
        notes_done = (self.next_note_idx >= len(self.notes) and self.song_time >= self.song_duration - 2.0)
        if music_ended or notes_done or self.song_time >= self.song_duration:
            self._start_rhythm_outro()

    def _update_speedy_bounce_arc(self):
        if not self.notes:
            self.player_y = self.top_y
            return

        # Находим соседние батуты вокруг текущего song_time
        prev_t = 0.0
        next_t = self.notes[0].hit_time
        prev_idx = -1
        for i, n in enumerate(self.notes):
            if n.hit_time <= self.song_time:
                prev_t = n.hit_time
                prev_idx = i
            else:
                next_t = n.hit_time
                break
        else:
            # После последнего батута — поднимаемся вверх на исходную высоту
            dt_after = self.song_time - prev_t
            u = min(1.0, dt_after / max(0.25, self.beat_interval))
            self.player_y = self.bounce_y - (self.bounce_y - self.top_y) * (1.0 - (1.0 - u) ** 2)
            self.player_rot = u * 360.0
            return

        if prev_idx < 0:
            # До первого батута: ждём наверху, затем стремительно пикируем вниз прямо на 1-й батут
            lead = max(0.25, self.beat_interval * 1.4)
            rem = next_t - self.song_time
            if rem >= lead:
                self.player_y = self.top_y + math.sin(self.song_time * 6.0) * 6.0
                self.player_rot = 0.0
            else:
                u = 1.0 - (rem / lead)  # 0 -> 1
                self.player_y = self.top_y + (self.bounce_y - self.top_y) * (u * u)
                self.player_rot = u * 25.0
        else:
            # Между двумя батутами: симметричная быстрая парабола от bounce_y вверх до top_y и обратно к bounce_y!
            span = max(0.15, next_t - prev_t)
            u = max(0.0, min(1.0, (self.song_time - prev_t) / span))  # 0 у prev батута, 0.5 на вершине top_y, 1 у next батута
            arc = 4.0 * u * (1.0 - u)  # 0 -> 1 -> 0
            # Если прошлый батут был промахом — чуть ниже вершина
            peak_y = self.top_y if self.notes[prev_idx].hit_ok else (self.top_y + 110.0)
            self.player_y = self.bounce_y - (self.bounce_y - peak_y) * arc
            self.player_rot = u * 360.0 if self.notes[prev_idx].hit_ok else math.sin(u * math.pi) * -35.0

    def _update_rhythm_outro(self, dt: float):
        """Плавное завершение с анимацией после окончания трека."""
        self.rhythm_outro_timer += dt
        self.disco_bg.update(dt)
        prog = min(1.0, self.rhythm_outro_timer / 2.2)

        # Speedy плавно взлетает вверх в свете диско-искр
        self.player_y = self.outro_start_y - (prog ** 1.6) * 260.0
        self.player_rot += dt * 180.0 * (1.0 - prog * 0.6)

        if random.random() < 0.4 * (1.0 - prog):
            self.particles.append(Particle(
                self.player_x + 22.0 + random.uniform(-16, 16),
                self.player_y + 28.0,
                random.uniform(-90, 90), random.uniform(40, 180),
                random.choice([CLR_PINK, CLR_CYAN, CLR_GREEN_HI, CLR_WHITE]),
                0.65, 6.0
            ))

        if self.rhythm_outro_timer >= 2.2:
            if self.phase == "RHYTHM_OUTRO_1":
                self._start_intermission()
            else:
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
                    random.choice([CLR_RED, CLR_PINK, CLR_WHITE]),
                    0.65, 6.0, gravity=460.0
                ))

        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill((0, 0, 0))

        ox, oy = 0, 0
        if self.shake_timer > 0.0:
            mag = self.shake_intensity
            ox = int(random.uniform(-mag, mag))
            oy = int(random.uniform(-mag, mag))

        if self.phase in ("INTRO_1", "INTRO_2", "INTERMISSION"):
            self._draw_cutscene(ox, oy)
        elif self.phase == "FALL_CUTSCENE":
            self._draw_fall_cutscene(ox, oy)
        elif self.phase in ("RHYTHM_1", "RHYTHM_2", "RHYTHM_OUTRO_1", "RHYTHM_OUTRO_2"):
            self._draw_rhythm(ox, oy)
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
            font = self.font_huge if len(text) <= 28 else load_font(30, bold=True, mono=True)
            draw_text(self.canvas, font, shown, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)
        elif style == "warn":
            draw_text(self.canvas, self.font_huge, shown, CLR_AMBER,
                      center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy))
        elif style == "count":
            draw_text(self.canvas, self.font_mega, shown, CLR_PINK,
                      center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy))
        elif style == "disco":
            col = CLR_PINK if int(time.time() * 18) % 2 == 0 else CLR_CYAN
            draw_text(self.canvas, self.font_mega, shown, col,
                      center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy),
                      shadow_col=CLR_PURPLE, shadow_off=5)
        elif style == "thought":
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_THOUGHT,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))
        else:
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_fall_cutscene(self, ox: int, oy: int):
        # Плавный переход фона от небесно-голубого к тёмно-фиолетовому во время падения
        if self.fall_stage == "fall":
            k = min(1.0, self.fall_timer / 3.4)
            bg_col = (
                int(CLR_SKY[0] + (CLR_DEEP_PURPLE[0] - CLR_SKY[0]) * k),
                int(CLR_SKY[1] + (CLR_DEEP_PURPLE[1] - CLR_SKY[1]) * k),
                int(CLR_SKY[2] + (CLR_DEEP_PURPLE[2] - CLR_SKY[2]) * k),
            )
            stripe_fade = max(0.0, 1.0 - k * 1.15)
        else:
            bg_col = CLR_SKY
            stripe_fade = 1.0

        self.canvas.fill(bg_col)

        # Белые полосочки (исчезают по мере падения)
        if stripe_fade > 0.02:
            for s in self.fall_stripes:
                a = int(42 * stripe_fade)
                surf = pygame.Surface((s["w"], s["h"]), pygame.SRCALPHA)
                surf.fill((255, 255, 255, a))
                self.canvas.blit(surf, (int(s["x"]), int(s["y"])))

        # Пол арены (стоит, трескается, потом разламывается)
        if self.fall_stage in ("stand", "crack"):
            crack_p = (self.fall_timer / 0.95) if self.fall_stage == "crack" else 0.0
            draw_three_stripe_platform(self.canvas, pygame.Rect(ox, 590 + oy, INTERNAL_WIDTH, 42), crack_prog=crack_p)
            pygame.draw.rect(self.canvas, CLR_INK, (0, 632 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
            self.canvas.blit(self.player_sprite, (int(self.fall_px + ox), int(self.fall_py + oy)))
        else:
            for p in self.fall_debris:
                p.draw(self.canvas)
            rot_sp = pygame.transform.rotate(self.player_sprite, self.fall_rot)
            self.canvas.blit(rot_sp, rot_sp.get_rect(center=(int(INTERNAL_WIDTH / 2 + ox), int(self.fall_py + oy))))

            # Мягкое затемнение в чёрный экран в конце падения
            if self.fall_timer > 3.1:
                fade = int(min(255, ((self.fall_timer - 3.1) / 0.7) * 255))
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((0, 0, 0, fade))
                self.canvas.blit(ov, (0, 0))

    def _draw_rhythm(self, ox: int, oy: int):
        is_outro = self.phase in ("RHYTHM_OUTRO_1", "RHYTHM_OUTRO_2")
        dim = max(0.0, 1.0 - self.rhythm_outro_timer / 2.1) if is_outro else 1.0

        self.disco_bg.draw(self.canvas, dim=dim)

        # Нижняя диско-полоса, по которой бегут зелёные батуты
        line_col = (int(255 * dim), int(120 * dim), int(230 * dim))
        pygame.draw.rect(self.canvas, CLR_INK, (0, int(self.floor_y + oy), INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, line_col, (0, int(self.floor_y + 2 + oy), INTERNAL_WIDTH, 2))

        # Зелёная зона тайминга под Speedy
        if not is_outro:
            tz_x = int(self.player_x + 22 + ox)
            pygame.draw.line(self.canvas, (255, 255, 255), (tz_x, int(self.floor_y - 34 + oy)), (tz_x, int(self.floor_y + 10 + oy)), 2)

        # Зелёные пиксельные батуты
        if not is_outro:
            for n in self.notes:
                dt_note = n.hit_time - self.song_time
                nx = int(self.player_x + 22.0 + dt_note * self.scroll_speed + ox)
                if -120 <= nx <= INTERNAL_WIDTH + 120:
                    ring_p = None
                    if not n.judged and -0.15 <= dt_note <= 0.55:
                        ring_p = max(0.0, min(1.0, 1.0 - dt_note / 0.55))
                    draw_pixel_trampoline(
                        self.canvas, nx, int(self.floor_y + oy),
                        compress=n.compress_t, ring_prog=ring_p, hit_ok=n.hit_ok
                    )

        # Частицы
        for p in self.particles:
            p.draw(self.canvas)

        # Speedy (слева, прыгает на батутах и взмывает вверх)
        sp_rot = pygame.transform.rotate(self.player_sprite, -self.player_rot)
        cx = int(self.player_x + 22.0 + ox)
        cy = int(self.player_y + 28.0 + oy)
        self.canvas.blit(sp_rot, sp_rot.get_rect(center=(cx, cy)))

        # Вспышка оценки тайминга (PERFECT / GOOD / MISS)
        if self.judge_timer > 0 and not is_outro:
            draw_text(self.canvas, self.font_head, self.judge_text, self.judge_color,
                      center=(int(self.player_x + 22), int(self.floor_y - 86)))

        # Лёгкая красная рамка при промахе
        if self.miss_flash > 0:
            mf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            mf.fill((240, 30, 60, int(110 * (self.miss_flash / 0.30))))
            self.canvas.blit(mf, (0, 0))

        # Минималистичный HUD: HP + Combo + полоска прогресса трека
        if not is_outro:
            for i in range(self.max_hp):
                hr = pygame.Rect(24 + i * 28, 20, 22, 16)
                pygame.draw.rect(self.canvas, CLR_INK, hr)
                col = CLR_GREEN if i < self.hp else (46, 26, 64)
                pygame.draw.rect(self.canvas, col, hr.inflate(-4, -4))

            if self.combo >= 2:
                draw_text(self.canvas, self.font_head, f"x{self.combo}", CLR_AMBER,
                          right_x=INTERNAL_WIDTH - 28, top_y=16)

            prog = max(0.0, min(1.0, self.song_time / max(1.0, self.song_duration)))
            pygame.draw.rect(self.canvas, CLR_INK, (0, INTERNAL_HEIGHT - 8, INTERNAL_WIDTH, 8))
            pygame.draw.rect(self.canvas, CLR_GREEN, (0, INTERNAL_HEIGHT - 6, int(INTERNAL_WIDTH * prog), 4))
        else:
            # Плавное затухание в чёрный экран
            fade = int(min(255, (self.rhythm_outro_timer / 2.1) * 255))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 4")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission4Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()