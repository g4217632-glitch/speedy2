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

# ==============================================================================
# БАЗОВЫЕ КОНСТАНТЫ И ПАЛИТРА
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_INK          = (12, 10, 22)
CLR_BG_BLACK     = (4, 6, 8)
CLR_PANEL        = (24, 28, 36)
CLR_PANEL_HI     = (56, 136, 88)
CLR_PANEL_LO     = (12, 18, 20)

CLR_TEXT_PRIMARY = (244, 248, 242)
CLR_TEXT_MUTED   = (168, 194, 176)

CLR_MATRIX_HI    = (170, 255, 190)
CLR_MATRIX       = (46, 224, 108)
CLR_MATRIX_DARK  = (14, 78, 38)

CLR_RED          = (240, 48, 64)
CLR_RED_HI       = (255, 156, 164)
CLR_RED_DARK     = (120, 14, 28)
CLR_AMBER        = (252, 196, 56)


# ==============================================================================
# ПОИСК РЕСУРСОВ И ЗАГРУЗКА СКИНА ИЗ СОХРАНЕНИЯ
# ==============================================================================
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)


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
    pygame.draw.rect(small, (72, 218, 248), (4, 3, 11, 18))
    pygame.draw.rect(small, (255, 255, 255), (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
    return pygame.transform.scale(small, (38, 48))


# ==============================================================================
# ШРИФТЫ И ПИКСЕЛЬНЫЙ UI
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
              center: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_INK,
              shadow_off: int = 2) -> pygame.Rect:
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
    return rect


def draw_pixel_box(surface: pygame.Surface, rect: pygame.Rect,
                   bg: Tuple[int, int, int] = CLR_PANEL,
                   outline: Tuple[int, int, int] = CLR_INK,
                   bevel_hi: Tuple[int, int, int] = CLR_PANEL_HI,
                   bevel_lo: Tuple[int, int, int] = CLR_PANEL_LO,
                   px: int = 3):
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
# СИНТЕЗАТОР ЗВУКОВ И МУЗЫКА МИССИИ (sound1m -> sound1b)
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

    def _make_wav(self, f0: float, f1: float, dur: float, vol: float = 0.25, square: bool = True) -> bytes:
        rate = 22050
        n = max(1, int(rate * dur))
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        phase = 0.0
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = 1.0 - t
            w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.025, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 65, 0.18, 0.26, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 640, 0.10, 0.20, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(150, 75, 0.06, 0.15, False)))
        self.sfx["laser"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(740, 140, 0.22, 0.22, True)))
        self.sfx["orb_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 1080, 0.28, 0.28, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.35, 0.30, True)))
        self.sfx["boss_die"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(420, 48, 0.70, 0.32, True)))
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
                print(f"[Story1] Cannot play {base_name}: {e}")

    def fadeout_music(self, ms: int = 1200):
        if self.enabled:
            try:
                pygame.mixer.music.fadeout(ms)
            except Exception:
                pass
        self.current_track = None

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.current_track = None


# ==============================================================================
# ФОН МАТРИЦЫ
# ==============================================================================
class MatrixBackground:
    GLYPHS = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+<>?@")

    def __init__(self):
        self.font_sm = load_font(16, bold=True, mono=True)
        self.font_lg = load_font(22, bold=True, mono=True)
        self.glyph_cache_green: Dict[str, pygame.Surface] = {}
        self.glyph_cache_hi: Dict[str, pygame.Surface] = {}
        self.glyph_cache_red: Dict[str, pygame.Surface] = {}
        for g in self.GLYPHS:
            self.glyph_cache_green[g] = self.font_sm.render(g, False, CLR_MATRIX)
            self.glyph_cache_hi[g] = self.font_sm.render(g, False, CLR_MATRIX_HI)
            self.glyph_cache_red[g] = self.font_lg.render(g, False, CLR_RED)

        self.columns: List[Dict[str, Any]] = []
        for x in range(0, INTERNAL_WIDTH, 24):
            self.columns.append({
                "x": x,
                "y": random.uniform(-600, INTERNAL_HEIGHT),
                "speed": random.uniform(160.0, 360.0),
                "len": random.randint(8, 18),
                "chars": [random.choice(self.GLYPHS) for _ in range(20)],
                "swap_t": random.uniform(0.0, 0.2),
            })

        self.grid_scroll = 0.0
        self.pulse_t = 0.0
        self.glitch_bars: List[Dict[str, Any]] = []
        self.bg_sparks: List[Dict[str, Any]] = [
            {
                "x": random.uniform(0, INTERNAL_WIDTH),
                "y": random.uniform(0, INTERNAL_HEIGHT),
                "vx": random.uniform(-220, 220),
                "vy": random.uniform(-220, 220),
                "sz": random.choice([4, 6, 8]),
            }
            for _ in range(42)
        ]

    def update(self, dt: float, hyper_mode: bool = False):
        speed_mul = 2.6 if hyper_mode else 1.0
        self.pulse_t += dt * (7.5 if hyper_mode else 2.0)
        self.grid_scroll = (self.grid_scroll + dt * (380.0 if hyper_mode else 40.0)) % 64.0

        for col in self.columns:
            col["y"] += col["speed"] * speed_mul * dt
            col["swap_t"] -= dt
            if col["swap_t"] <= 0:
                col["swap_t"] = 0.05 if hyper_mode else 0.14
                idx = random.randrange(len(col["chars"]))
                col["chars"][idx] = random.choice(self.GLYPHS)
            if col["y"] - col["len"] * 20 > INTERNAL_HEIGHT:
                col["y"] = random.uniform(-240, -20)
                col["speed"] = random.uniform(190.0, 420.0)

        if hyper_mode:
            if random.random() < 0.35:
                self.glitch_bars.append({
                    "y": random.randint(0, INTERNAL_HEIGHT - 16),
                    "h": random.choice([4, 8, 12, 20]),
                    "life": random.uniform(0.06, 0.16),
                    "col": random.choice([(45, 220, 110, 75), (240, 45, 70, 85), (180, 255, 200, 60)]),
                })
            kept = []
            for gb in self.glitch_bars:
                gb["life"] -= dt
                if gb["life"] > 0:
                    kept.append(gb)
            self.glitch_bars = kept

            for sp in self.bg_sparks:
                sp["x"] += sp["vx"] * 2.2 * dt
                sp["y"] += sp["vy"] * 2.2 * dt
                if sp["x"] < 0:
                    sp["x"] += INTERNAL_WIDTH
                elif sp["x"] >= INTERNAL_WIDTH:
                    sp["x"] -= INTERNAL_WIDTH
                if sp["y"] < 0:
                    sp["y"] += INTERNAL_HEIGHT
                elif sp["y"] >= INTERNAL_HEIGHT:
                    sp["y"] -= INTERNAL_HEIGHT
        else:
            self.glitch_bars.clear()

    def draw(self, surface: pygame.Surface, hyper_mode: bool = False, boss_pos: Tuple[float, float] = (640.0, 160.0), alert: float = 0.0):
        if hyper_mode:
            r_bg = int(10 + 18 * (0.5 + 0.5 * math.sin(self.pulse_t)) + 26 * alert)
            g_bg = int(6 + 10 * (0.5 + 0.5 * math.cos(self.pulse_t * 1.3)))
            b_bg = int(16 + 16 * (0.5 + 0.5 * math.sin(self.pulse_t * 0.7)))
            surface.fill((min(65, r_bg), min(45, g_bg), min(55, b_bg)))

            bx, by = int(boss_pos[0]), int(boss_pos[1])
            for k in range(4):
                rad = int(((self.pulse_t * 95.0 + k * 210) % 900))
                ring_col = (200, 42, 68) if (k % 2 == 0 or alert > 0.3) else (36, 175, 92)
                rect = pygame.Rect(bx - rad, by - rad // 2, rad * 2, rad)
                pygame.draw.rect(surface, ring_col, rect, 2)

            step = 64
            off_x = int(self.grid_scroll)
            line_col_g = (18, 68, 42)
            line_col_r = (72, 20, 32)
            for gx in range(-step, INTERNAL_WIDTH + step, step):
                pygame.draw.line(surface, line_col_g, (gx - off_x, 0), (gx - off_x, INTERNAL_HEIGHT), 1)
            for gy in range(0, INTERNAL_HEIGHT, step):
                c = line_col_r if ((gy // step) % 2 == 0) else line_col_g
                pygame.draw.line(surface, c, (0, gy), (INTERNAL_WIDTH, gy), 1)

            for idx, sp in enumerate(self.bg_sparks):
                col = CLR_RED if idx % 3 == 0 else CLR_MATRIX
                pygame.draw.rect(surface, col, (int(sp["x"]), int(sp["y"]), sp["sz"], sp["sz"]))
        else:
            surface.fill(CLR_BG_BLACK)

        for idx, col in enumerate(self.columns):
            cx = col["x"]
            head_y = col["y"]
            n_chars = col["len"]
            for i in range(n_chars):
                cy = int(head_y - i * 20)
                if -24 <= cy <= INTERNAL_HEIGHT:
                    ch = col["chars"][i % len(col["chars"])]
                    if i == 0:
                        surf = self.glyph_cache_hi[ch]
                    elif hyper_mode and (idx + i) % 5 == 0:
                        surf = self.glyph_cache_red[ch]
                    else:
                        surf = self.glyph_cache_green[ch]
                        alpha = max(35, 255 - int((i / n_chars) * 215))
                        surf.set_alpha(alpha)
                    surface.blit(surf, (cx, cy))
                    if i > 0 and not (hyper_mode and (idx + i) % 5 == 0):
                        surf.set_alpha(255)

        if hyper_mode:
            for gb in self.glitch_bars:
                s = pygame.Surface((INTERNAL_WIDTH, gb["h"]), pygame.SRCALPHA)
                s.fill(gb["col"])
                surface.blit(s, (0, gb["y"]))


# ==============================================================================
# ЭФФЕКТЫ: ЧАСТИЦЫ, ОСКОЛКИ РАСПАДА SPEEDY, МОНСТР И ЛУЧИ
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

    def update(self, dt: float):
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.rot_spd * dt

    def draw(self, surface: pygame.Surface):
        if -100 <= self.y <= INTERNAL_HEIGHT + 100:
            rot = pygame.transform.rotate(self.img, self.angle)
            surface.blit(rot, rot.get_rect(center=(int(self.x), int(self.y))))


def build_shatter_shards(sprite: pygame.Surface, cx: float, cy: float, scale: int = 2) -> List[SpriteShard]:
    big = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale))
    bw, bh = big.get_size()
    cols, rows = 6, 8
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
            dx = px - cx
            dy = py - cy
            ang = math.atan2(dy, dx) + random.uniform(-0.5, 0.5)
            spd = random.uniform(140.0, 460.0)
            shards.append(SpriteShard(
                sub, px, py,
                math.cos(ang) * spd,
                math.sin(ang) * spd - random.uniform(60.0, 240.0),
                random.uniform(-420.0, 420.0)
            ))
    return shards


def draw_monster(surface: pygame.Surface, cx: float, cy: float, scale: float = 1.0,
                 t: float = 0.0, hurt_flash: float = 0.0, charging: float = 0.0):
    ix, iy = int(cx), int(cy)
    w = int(84 * scale)
    h = int(96 * scale)
    body_col = (255, 255, 255) if hurt_flash > 0 else (18, 8, 20)
    edge_col = CLR_RED_HI if (hurt_flash > 0 or charging > 0.6) else CLR_RED
    glow_col = CLR_MATRIX if hurt_flash > 0 else (160, 18, 44)

    for k in range(6):
        ang = t * 4.5 + k * (math.pi / 3)
        tx = ix + int(math.cos(ang) * (w * 0.58))
        ty = iy + int(math.sin(ang) * (h * 0.52))
        sz = max(6, int(14 * scale))
        pygame.draw.rect(surface, glow_col, (tx - sz // 2, ty - sz // 2, sz, sz))

    body_r = pygame.Rect(ix - w // 2, iy - h // 2, w, h)
    pygame.draw.rect(surface, edge_col, body_r.inflate(6, 6))
    pygame.draw.rect(surface, body_col, body_r)

    if hurt_flash <= 0:
        rng = random.Random(int(t * 7))
        for _ in range(3):
            gy = rng.randint(body_r.top + 6, body_r.bottom - 10)
            gw = rng.randint(w // 3, w - 8)
            gx = rng.randint(body_r.left + 4, body_r.right - gw - 4)
            pygame.draw.rect(surface, (46, 14, 30), (gx, gy, gw, max(3, int(4 * scale))))

    if charging > 0.05:
        cr = int(16 + charging * 28)
        cs = pygame.Surface((cr * 2 + 8, cr * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(cs, (255, 70, 90, int(65 + 110 * charging)), (cr + 4, cr + 4), cr)
        surface.blit(cs, (ix - cr - 4, iy + int(18 * scale) - cr - 4))

    ew = max(8, int(14 * scale))
    eh = max(6, int(10 * scale))
    eye_y = iy - int(12 * scale)
    eye_dx = int(16 * scale)
    eye_col = (255, 255, 255) if (charging > 0.72 and int(t * 20) % 2 == 0) else CLR_RED
    pygame.draw.rect(surface, eye_col, (ix - eye_dx - ew // 2, eye_y, ew, eh))
    pygame.draw.rect(surface, eye_col, (ix + eye_dx - ew // 2, eye_y, ew, eh))
    pygame.draw.rect(surface, (255, 230, 180), (ix - eye_dx - 2, eye_y + 2, max(3, ew // 3), max(3, eh // 2)))
    pygame.draw.rect(surface, (255, 230, 180), (ix + eye_dx - 2, eye_y + 2, max(3, ew // 3), max(3, eh // 2)))

    mouth_w = int(44 * scale)
    mouth_h = int(18 * scale)
    mouth_y = iy + int(16 * scale)
    pygame.draw.rect(surface, CLR_RED_DARK, (ix - mouth_w // 2, mouth_y, mouth_w, mouth_h))
    teeth_n = 5
    tw = max(4, mouth_w // (teeth_n * 2))
    for i in range(teeth_n):
        tx = ix - mouth_w // 2 + i * tw * 2 + 2
        pygame.draw.rect(surface, CLR_TEXT_PRIMARY, (tx, mouth_y, tw, max(4, mouth_h // 2)))
        pygame.draw.rect(surface, CLR_TEXT_PRIMARY, (tx + tw // 2, mouth_y + mouth_h // 2, tw, max(4, mouth_h // 2)))


def draw_matrix_platform(surface: pygame.Surface, rect: pygame.Rect, is_boss_floor: bool = False):
    pygame.draw.rect(surface, CLR_INK, rect)
    inner = rect.inflate(-4, -4)
    pygame.draw.rect(surface, (10, 22, 16), inner)
    cap_h = 8 if is_boss_floor else 6
    pygame.draw.rect(surface, CLR_MATRIX, (inner.x, inner.y, inner.w, cap_h))
    pygame.draw.rect(surface, CLR_MATRIX_HI, (inner.x, inner.y, inner.w, 2))
    step = 48
    for x in range(inner.x + step, inner.right, step):
        pygame.draw.line(surface, CLR_MATRIX_DARK, (x, inner.y + cap_h), (x, inner.bottom), 2)
    pygame.draw.line(surface, CLR_MATRIX_DARK, (inner.x, inner.y + cap_h + 12), (inner.right, inner.y + cap_h + 12), 1)


def dist_point_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x2 - x1
    dy = y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


# ==============================================================================
# ПРЕСЛЕДУЮЩИЕ ЛУЧИ БОССА И ЗЕЛЁНЫЕ ШАРИКИ
# ==============================================================================
class TrackingBeam:
    """Луч босса: наводится со смещением на пол, фиксируется перед ударом и бьёт ровно до пола."""
    def __init__(self, start_pos: Tuple[float, float], target_x: float, floor_y: float,
                 telegraph_dur: float = 1.10, active_dur: float = 0.42,
                 track_speed: float = 290.0, spawn_orb_after: bool = False,
                 offset_x: float = 0.0):
        self.sx, self.sy = start_pos
        self.floor_y = float(floor_y)
        self.tx = max(60.0, min(INTERNAL_WIDTH - 60.0, float(target_x)))
        self.ty = self.floor_y
        self.offset_x = offset_x
        self.telegraph_dur = telegraph_dur
        self.active_dur = active_dur
        self.timer = 0.0
        self.track_speed = track_speed
        self.spawn_orb_after = spawn_orb_after
        self.orb_spawned = False
        self.state = "telegraph"

    def update(self, dt: float, boss_pos: Tuple[float, float], player_center: Tuple[float, float]):
        self.sx, self.sy = boss_pos
        self.timer += dt

        if self.state == "telegraph":
            if self.timer < self.telegraph_dur * 0.70:
                desired_x = max(60.0, min(INTERNAL_WIDTH - 60.0, player_center[0] + self.offset_x))
                dx = desired_x - self.tx
                if abs(dx) > 1.0:
                    step = min(abs(dx), self.track_speed * dt)
                    self.tx += math.copysign(step, dx)
            if self.timer >= self.telegraph_dur:
                self.state = "active"
                self.timer = 0.0
                return "fired"
        elif self.state == "active":
            if self.timer >= self.active_dur:
                self.state = "done"
                return "finished"
        return None

    def hits_player(self, player_rect: pygame.Rect) -> bool:
        if self.state != "active":
            return False
        cx, cy = player_rect.center
        return dist_point_to_segment(cx, cy, self.sx, self.sy, self.tx, self.ty) <= 13.0

    def get_floor_impact_x(self, _floor_y: float) -> float:
        return self.tx

    def draw(self, surface: pygame.Surface):
        ix, iy = int(self.tx), int(self.ty)
        if self.state == "telegraph":
            prog = self.timer / max(0.01, self.telegraph_dur)
            blink = (prog > 0.70 and int(self.timer * 24) % 2 == 0)
            alpha = 200 if blink else int(55 + 95 * prog)
            bs = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            col = (255, 130, 140, alpha) if blink else (240, 60, 72, alpha)
            pygame.draw.line(bs, col, (int(self.sx), int(self.sy)), (ix, iy), 8 if blink else 4)
            pygame.draw.ellipse(bs, (255, 140, 140, alpha), (ix - 18, iy - 6, 36, 12), 2)
            surface.blit(bs, (0, 0))
        elif self.state == "active":
            pygame.draw.line(surface, CLR_RED, (int(self.sx), int(self.sy)), (ix, iy), 24)
            pygame.draw.line(surface, CLR_RED_HI, (int(self.sx), int(self.sy)), (ix, iy), 13)
            pygame.draw.line(surface, (255, 255, 255), (int(self.sx), int(self.sy)), (ix, iy), 5)
            pygame.draw.ellipse(surface, CLR_RED, (ix - 24, iy - 8, 48, 16))
            pygame.draw.ellipse(surface, (255, 255, 255), (ix - 14, iy - 5, 28, 10))


class GreenOrb:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.base_y = y
        self.age = 0.0
        self.triggered = False
        self.beam_timer = 0.0
        self.beam_duration = 0.42

    def update(self, dt: float) -> bool:
        self.age += dt
        if not self.triggered:
            self.y = self.base_y + math.sin(self.age * 5.0) * 7.0
            return True
        self.beam_timer += dt
        return self.beam_timer < self.beam_duration

    def draw(self, surface: pygame.Surface, boss_pos: Tuple[float, float]):
        ix, iy = int(self.x), int(self.y)
        if not self.triggered:
            pulse = 18 + int(math.sin(self.age * 8.0) * 4)
            aura = pygame.Surface((pulse * 2 + 12, pulse * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(aura, (46, 224, 108, 70), (pulse + 6, pulse + 6), pulse + 4)
            surface.blit(aura, (ix - pulse - 6, iy - pulse - 6))
            pygame.draw.circle(surface, CLR_INK, (ix, iy), 16)
            pygame.draw.circle(surface, CLR_MATRIX, (ix, iy), 13)
            pygame.draw.circle(surface, CLR_MATRIX_HI, (ix - 3, iy - 3), 5)
        else:
            bx, by = int(boss_pos[0]), int(boss_pos[1])
            ratio = max(0.0, 1.0 - self.beam_timer / self.beam_duration)
            w_outer = max(4, int(26 * ratio))
            w_inner = max(2, int(10 * ratio))
            pygame.draw.line(surface, CLR_MATRIX, (ix, iy), (bx, by), w_outer)
            pygame.draw.line(surface, CLR_MATRIX_HI, (ix, iy), (bx, by), w_inner)
            pygame.draw.line(surface, (255, 255, 255), (ix, iy), (bx, by), max(1, w_inner // 2))
            pygame.draw.circle(surface, CLR_MATRIX_HI, (ix, iy), max(4, int(18 * ratio)))


# ==============================================================================
# ОСНОВНОЙ КЛАСС 1-Й МИССИИ
# ==============================================================================
class Mission1Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = MatrixBackground()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_huge = load_font(56, bold=True, mono=True)
        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        self.phase = "INTRO_1"
        self.retry_target = "CHASE"

        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.particles: List[Particle] = []

        self.intro1_lines = [
            "После ухода с лабиринта, Speedy попал в какой то странный мир...",
            "Он даже не успел оклематься, как на него напал какой-то монстр.",
        ]
        self.intro_line_idx = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0

        self.intro2_subphase = 0
        self.intro2_text_1 = "Ты почти убежал, да?"
        self.intro2_text_2 = "С Д О Х Н И"

        self.px = 240.0
        self.py = 420.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 38.0
        self.ph = 48.0
        self.facing_right = True
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.player_trail: List[Dict[str, Any]] = []

        self.chase_timer = 0.0
        self.chase_duration = 20.0
        self.camera_x = 0.0
        self.chase_platforms: List[pygame.Rect] = []
        self.next_plat_x = 0.0
        self.last_plat_y = 500
        self.chaser_x = -80.0
        self.chaser_y = 440.0

        self.floor_y = 590
        self.fence_w = 34
        self.fence_h = 260
        self.fences_intact = True
        self.fence_shards: List[Particle] = []

        self.boss_hp = 5
        self.boss_max_hp = 5
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 148.0
        self.boss_t = 0.0
        self.boss_phase = 0.0  # непрерывная фаза — босс НЕ тпхается при смене скорости!
        self.boss_hurt_timer = 0.0
        self.attack_cooldown = 1.0
        self.beams_since_orb = 0
        self.beams: List[TrackingBeam] = []
        self.orbs: List[GreenOrb] = []

        self.death_timer = 0.0
        self.shattered = False
        self.shards: List[SpriteShard] = []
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

    def _start_intro_1(self):
        self.audio.stop_music()
        self.phase = "INTRO_1"
        self.intro_line_idx = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0

    def _start_chase(self):
        self.phase = "CHASE"
        self.retry_target = "CHASE"
        self.chase_timer = 0.0
        self.particles.clear()
        self.player_trail.clear()

        self.px = 360.0
        self.py = 440.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.14
        self.jump_buf = 0.0
        self.camera_x = 0.0

        self.chaser_x = 70.0
        self.chaser_y = 430.0

        self.chase_platforms = [pygame.Rect(0, 500, 900, 44)]
        self.next_plat_x = 900.0
        self.last_plat_y = 500
        self._extend_chase_platforms()

        self.audio.play_music("sound1m")

    def _extend_chase_platforms(self):
        while self.next_plat_x < self.camera_x + INTERNAL_WIDTH + 1400:
            gap = random.randint(95, 165)
            pw = random.randint(340, 580)
            dy = random.choice([-65, -35, 0, 0, 35, 65])
            py = max(340, min(585, self.last_plat_y + dy))
            px = int(self.next_plat_x + gap)
            self.chase_platforms.append(pygame.Rect(px, py, pw, 42))
            self.next_plat_x = float(px + pw)
            self.last_plat_y = py

    def _start_intro_2(self):
        self.audio.stop_music()
        self.phase = "INTRO_2"
        self.intro2_subphase = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    def _start_boss_fight(self):
        self.phase = "BOSS_FIGHT"
        self.retry_target = "BOSS_FIGHT"
        self.particles.clear()
        self.player_trail.clear()
        self.beams.clear()
        self.orbs.clear()
        self.fence_shards.clear()

        self.fences_intact = True
        self.boss_hp = self.boss_max_hp
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 148.0
        self.boss_t = 0.0
        self.boss_phase = 0.0
        self.boss_hurt_timer = 0.0
        self.attack_cooldown = 1.0
        self.beams_since_orb = 0

        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.14
        self.jump_buf = 0.0

        self.audio.play_music("sound1b")

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.shards.clear()
        self.particles.clear()
        self._trigger_shake(0.28, 10.0)

    def _trigger_victory_walk(self):
        self.phase = "VICTORY_WALK"
        self.fences_intact = False
        self.beams.clear()
        self.orbs.clear()
        self.audio.fadeout_music(1400)
        self.audio.play("boss_die")
        self._trigger_shake(0.55, 14.0)

        for _ in range(70):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90.0, 520.0)
            self.particles.append(Particle(
                self.boss_x, self.boss_y,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_RED, CLR_MATRIX, CLR_MATRIX_HI, (255, 255, 255)]),
                random.uniform(0.5, 1.2), random.uniform(6, 12), gravity=260.0
            ))

        for fx in (0, INTERNAL_WIDTH - self.fence_w):
            for fy in range(self.floor_y - self.fence_h, self.floor_y, 24):
                self.fence_shards.append(Particle(
                    fx + self.fence_w / 2.0, fy + 12.0,
                    random.uniform(-160.0, 160.0), random.uniform(-220.0, -40.0),
                    random.choice([CLR_MATRIX, CLR_MATRIX_HI, CLR_MATRIX_DARK]),
                    1.5, 12.0, gravity=720.0
                ))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_F11, pygame.K_f):
                    is_fs = bool(self.screen.get_flags() & pygame.FULLSCREEN)
                    if is_fs:
                        self.screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)
                    else:
                        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    return

                if self.phase == "INTRO_1" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_intro_1()

                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self._restart_from_death()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase == "INTRO_1":
                    self._advance_intro_1()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self._restart_from_death()

    def _advance_intro_1(self):
        cur_text = self.intro1_lines[self.intro_line_idx]
        if self.intro_char_idx < len(cur_text):
            self.intro_char_idx = len(cur_text)
        else:
            self.intro_line_idx += 1
            self.intro_char_idx = 0
            self.intro_pause_timer = 0.0
            if self.intro_line_idx >= len(self.intro1_lines):
                self._start_chase()

    def _restart_from_death(self):
        self.audio.play("click")
        if self.retry_target == "BOSS_FIGHT":
            self._start_boss_fight()
        else:
            self._start_chase()

    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.fence_shards = [p for p in self.fence_shards if p.update(dt)]

        if self.phase == "INTRO_1":
            self._update_intro_1(dt)
        elif self.phase == "CHASE":
            self.bg.update(dt, hyper_mode=False)
            self._update_chase(dt)
        elif self.phase == "INTRO_2":
            self._update_intro_2(dt)
        elif self.phase == "BOSS_FIGHT":
            self.bg.update(dt, hyper_mode=True)
            self._update_boss_fight(dt)
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)
        elif self.phase == "VICTORY_WALK":
            self.bg.update(dt, hyper_mode=False)
            self._update_victory_walk(dt)

    def _update_intro_1(self, dt: float):
        cur_text = self.intro1_lines[self.intro_line_idx]
        if self.intro_char_idx < len(cur_text):
            self.intro_timer += dt
            if self.intro_timer >= 0.036:
                self.intro_timer = 0.0
                self.intro_char_idx += 1
                if self.intro_char_idx % 2 == 0:
                    self.audio.play("type")
        else:
            self.intro_pause_timer += dt
            if self.intro_pause_timer >= 1.7:
                self._advance_intro_1()

    def _update_intro_2(self, dt: float):
        if self.intro2_subphase == 0:
            if self.intro_char_idx < len(self.intro2_text_1):
                self.intro_timer += dt
                if self.intro_timer >= 0.045:
                    self.intro_timer = 0.0
                    self.intro_char_idx += 1
                    if self.intro_char_idx % 2 == 0:
                        self.audio.play("type")
            else:
                self.intro_pause_timer += dt
                if self.intro_pause_timer >= 1.25:
                    self.intro2_subphase = 1
                    self.intro_char_idx = 0
                    self.intro_timer = 0.0
                    self.intro_pause_timer = 0.0
        else:
            if self.intro_char_idx < len(self.intro2_text_2):
                self.intro_timer += dt
                char_delay = 0.24 if self.intro2_text_2[self.intro_char_idx] != " " else 0.14
                if self.intro_timer >= char_delay:
                    self.intro_timer = 0.0
                    ch = self.intro2_text_2[self.intro_char_idx]
                    self.intro_char_idx += 1
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.22, 4.0 + self.intro_char_idx * 0.8)
            else:
                self._trigger_shake(0.10, 10.0)
                self.intro_pause_timer += dt
                if self.intro_pause_timer >= 1.2:
                    self._start_boss_fight()

    def _move_player_physics(self, dt: float, move_axis: float, jump_held: bool,
                             speed: float, accel: float, jump_force: float,
                             platforms: List[pygame.Rect], clamp_bounds: Optional[Tuple[float, float]] = None):
        target_vx = move_axis * speed
        rate = accel if move_axis != 0 else accel * 1.4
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
            self.pvy = -jump_force
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += 1750.0 * dt
        self.px += self.pvx * dt

        if clamp_bounds is not None:
            min_x, max_x = clamp_bounds
            if self.px < min_x:
                self.px = min_x
                self.pvx = 0.0
            elif self.px + self.pw > max_x:
                self.px = max_x - self.pw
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

    def _update_chase(self, dt: float):
        self.chase_timer += dt

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        self._move_player_physics(
            dt, move_axis, jump_held,
            speed=640.0, accel=3800.0, jump_force=720.0,
            platforms=self.chase_platforms,
            clamp_bounds=(self.camera_x - 20.0, self.next_plat_x)
        )

        if abs(self.pvx) > 360.0 and random.random() < 0.45:
            self.player_trail.append({
                "x": self.px + self.pw / 2.0,
                "y": self.py + self.ph / 2.0,
                "life": 0.16,
            })
        self.player_trail = [t for t in self.player_trail if self._tick_trail(t, dt)]

        target_cam = max(0.0, self.px - 420.0)
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 8.0)
        self._extend_chase_platforms()
        self.chase_platforms = [p for p in self.chase_platforms if p.right > self.camera_x - 400]

        gap = self.px - self.chaser_x
        if gap > 270.0:
            chaser_vx = 690.0
        elif gap < 150.0:
            chaser_vx = 560.0
        else:
            chaser_vx = 605.0
        if self.pvx <= 40.0:
            chaser_vx = 630.0
        self.chaser_x += chaser_vx * dt
        target_cy = self.py + self.ph / 2.0 - 14.0 + math.sin(self.chase_timer * 7.0) * 18.0
        self.chaser_y += (target_cy - self.chaser_y) * min(1.0, dt * 5.0)

        if random.random() < 0.5:
            self.particles.append(Particle(
                self.chaser_x - 24.0, self.chaser_y + random.uniform(-35, 35),
                random.uniform(-120, -40), random.uniform(-40, 40),
                random.choice([CLR_RED, CLR_MATRIX]), 0.35, 6.0
            ))

        p_rect = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        m_rect = pygame.Rect(int(self.chaser_x - 36), int(self.chaser_y - 42), 72, 84)
        if self.py > INTERNAL_HEIGHT + 70 or p_rect.colliderect(m_rect):
            self._trigger_death()
            return

        if self.chase_timer >= self.chase_duration:
            self._start_intro_2()

    def _tick_trail(self, t: Dict[str, Any], dt: float) -> bool:
        t["life"] -= dt
        return t["life"] > 0

    def _update_boss_fight(self, dt: float):
        self.boss_t += dt
        if self.boss_hurt_timer > 0:
            self.boss_hurt_timer = max(0.0, self.boss_hurt_timer - dt)

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        floor_rect = pygame.Rect(0, self.floor_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - self.floor_y)
        min_x = float(self.fence_w) if self.fences_intact else -80.0
        max_x = float(INTERNAL_WIDTH - self.fence_w) if self.fences_intact else float(INTERNAL_WIDTH + 80)

        self._move_player_physics(
            dt, move_axis, jump_held,
            speed=500.0, accel=3400.0, jump_force=700.0,
            platforms=[floor_rect],
            clamp_bounds=(min_x, max_x)
        )

        # Плавная непрерывная фаза движения — босс НЕ телепортируется при смене HP/скорости!
        boss_speed = 1.15 + (self.boss_max_hp - self.boss_hp) * 0.22
        self.boss_phase += dt * boss_speed
        self.boss_x = INTERNAL_WIDTH / 2.0 + math.sin(self.boss_phase) * 340.0
        self.boss_y = 148.0 + math.sin(self.boss_t * 3.2) * 20.0

        # Кулдаун тикает ТОЛЬКО когда прошлый залп закончился!
        if len(self.beams) == 0:
            self.attack_cooldown -= dt
            if self.attack_cooldown <= 0:
                num_beams = 1 if self.boss_hp >= 4 else (2 if self.boss_hp >= 2 else 3)
                self.beams_since_orb += 1
                active_orbs = len([o for o in self.orbs if not o.triggered])
                should_spawn_orb = (active_orbs == 0 and self.beams_since_orb >= 2) or (active_orbs == 0 and self.boss_hp == self.boss_max_hp)

                for i in range(num_beams):
                    offset_x = (i - (num_beams - 1) / 2.0) * 200.0
                    start_tx = max(60.0, min(INTERNAL_WIDTH - 60.0, self.px + self.pw / 2.0 + offset_x))
                    self.beams.append(TrackingBeam(
                        (self.boss_x, self.boss_y + 20.0),
                        start_tx,
                        float(self.floor_y),
                        telegraph_dur=max(0.85, 1.15 - (self.boss_max_hp - self.boss_hp) * 0.05),
                        active_dur=0.40,
                        track_speed=260.0 + (self.boss_max_hp - self.boss_hp) * 24.0,
                        spawn_orb_after=(should_spawn_orb and i == 0),
                        offset_x=offset_x,
                    ))
                if should_spawn_orb:
                    self.beams_since_orb = 0

                self.attack_cooldown = max(0.65, 1.05 - (self.boss_max_hp - self.boss_hp) * 0.07)

        p_rect = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        kept_beams: List[TrackingBeam] = []
        for b in self.beams:
            ev = b.update(dt, (self.boss_x, self.boss_y + 20.0), p_rect.center)
            if ev == "fired":
                self.audio.play("laser")
                self._trigger_shake(0.14, 5.0)
                ix = b.get_floor_impact_x(float(self.floor_y))
                for _ in range(10):
                    self.particles.append(Particle(
                        ix, float(self.floor_y),
                        random.uniform(-160, 160), random.uniform(-220, -40),
                        random.choice([CLR_RED, CLR_RED_HI]), 0.35, 5.0, gravity=480.0
                    ))
            elif ev == "finished":
                if b.spawn_orb_after and not b.orb_spawned and len([o for o in self.orbs if not o.triggered]) < 2:
                    b.orb_spawned = True
                    ox = random.uniform(110.0, INTERNAL_WIDTH - 110.0)
                    for _ in range(8):
                        if abs(ox - (self.px + self.pw / 2.0)) >= 160.0:
                            break
                        ox = random.uniform(110.0, INTERNAL_WIDTH - 110.0)
                    oy = float(self.floor_y) - random.choice([38.0, 108.0])
                    self.orbs.append(GreenOrb(ox, oy))

            if b.hits_player(p_rect):
                self._trigger_death()
                return

            if b.state != "done":
                kept_beams.append(b)
        self.beams = kept_beams

        kept_orbs: List[GreenOrb] = []
        for orb in self.orbs:
            alive = orb.update(dt)
            if not orb.triggered:
                orb_rect = pygame.Rect(int(orb.x - 20), int(orb.y - 20), 40, 40)
                if p_rect.colliderect(orb_rect):
                    orb.triggered = True
                    self.boss_hp -= 1
                    self.boss_hurt_timer = 0.25
                    self.audio.play("orb_hit")
                    self._trigger_shake(0.24, 9.0)
                    for _ in range(22):
                        ang = random.random() * math.pi * 2
                        spd = random.uniform(70, 260)
                        self.particles.append(Particle(
                            self.boss_x, self.boss_y,
                            math.cos(ang) * spd, math.sin(ang) * spd,
                            random.choice([CLR_MATRIX, CLR_MATRIX_HI, (255, 255, 255)]),
                            0.45, 6.0
                        ))
                    if self.boss_hp <= 0:
                        self._trigger_victory_walk()
                        return
            if alive:
                kept_orbs.append(orb)
        self.orbs = kept_orbs

    def _update_death_anim(self, dt: float):
        self.death_timer += dt
        if not self.shattered and self.death_timer >= 1.0:
            self.shattered = True
            self.audio.play("shatter")
            self._trigger_shake(0.30, 11.0)
            self.shards = build_shatter_shards(self.player_sprite, INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0, scale=2)
            for _ in range(32):
                ang = random.random() * math.pi * 2
                spd = random.uniform(80.0, 320.0)
                self.particles.append(Particle(
                    INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                    math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                    random.choice([CLR_RED, CLR_MATRIX, (255, 255, 255)]),
                    0.65, 6.0, gravity=460.0
                ))

        if self.shattered:
            for sh in self.shards:
                sh.update(dt)
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    def _update_victory_walk(self, dt: float):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        floor_rect = pygame.Rect(0, self.floor_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - self.floor_y)
        self._move_player_physics(
            dt, move_axis, jump_held,
            speed=460.0, accel=3000.0, jump_force=680.0,
            platforms=[floor_rect],
            clamp_bounds=None
        )

        if self.px > INTERNAL_WIDTH + 20 or self.px + self.pw < -20:
            self.completed = True
            self.running = False

    def draw(self):
        self.canvas.fill((0, 0, 0))

        ox, oy = 0, 0
        if self.shake_timer > 0.0:
            mag = self.shake_intensity
            ox = int(random.uniform(-mag, mag))
            oy = int(random.uniform(-mag, mag))

        if self.phase == "INTRO_1":
            self._draw_intro_1()
        elif self.phase == "CHASE":
            self._draw_chase(ox, oy)
        elif self.phase == "INTRO_2":
            self._draw_intro_2(ox, oy)
        elif self.phase in ("BOSS_FIGHT", "VICTORY_WALK"):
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

    def _draw_intro_1(self):
        self.canvas.fill((0, 0, 0))
        cur_text = self.intro1_lines[self.intro_line_idx][:self.intro_char_idx]
        draw_text(self.canvas, self.font_sub, cur_text, CLR_TEXT_PRIMARY,
                  center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_chase(self, ox: int, oy: int):
        self.bg.draw(self.canvas, hyper_mode=False)

        cam_x = self.camera_x - ox
        cam_y = -oy

        for plat in self.chase_platforms:
            r = pygame.Rect(int(plat.x - cam_x), int(plat.y - cam_y), plat.w, plat.h)
            if r.right >= -40 and r.left <= INTERNAL_WIDTH + 40:
                draw_matrix_platform(self.canvas, r, is_boss_floor=False)

        for tr in self.player_trail:
            s = pygame.Surface((int(self.pw), int(self.ph)), pygame.SRCALPHA)
            s.fill((46, 224, 108, int(180 * (tr["life"] / 0.16))))
            self.canvas.blit(s, (int(tr["x"] - self.pw / 2 - cam_x), int(tr["y"] - self.ph / 2 - cam_y)))

        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (int(self.px - cam_x), int(self.py - cam_y)))

        draw_monster(self.canvas, self.chaser_x - cam_x, self.chaser_y - cam_y, scale=1.05, t=time.time())

        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)

        blink_col = CLR_RED_HI if int(time.time() * 10) % 2 == 0 else CLR_RED
        j_x = int(math.sin(time.time() * 40.0) * 2)
        draw_text(self.canvas, self.font_huge, "БЕГИ.", blink_col,
                  center=(INTERNAL_WIDTH // 2 + j_x, 58))

    def _draw_intro_2(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
        if self.intro2_subphase == 0:
            txt = self.intro2_text_1[:self.intro_char_idx]
            draw_text(self.canvas, self.font_head, txt, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy))
        else:
            txt = self.intro2_text_2[:self.intro_char_idx]
            jx = ox + int(random.uniform(-4, 4))
            jy = oy + int(random.uniform(-4, 4))
            draw_text(self.canvas, self.font_huge, txt, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)

    def _draw_boss_arena(self, ox: int, oy: int):
        alert = 1.0 if any(b.state == "active" for b in self.beams) else 0.0
        self.bg.draw(self.canvas, hyper_mode=(self.phase == "BOSS_FIGHT"),
                     boss_pos=(self.boss_x, self.boss_y), alert=alert)

        arena_surf = self.canvas

        floor_r = pygame.Rect(ox, self.floor_y + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT - self.floor_y + 20)
        draw_matrix_platform(arena_surf, floor_r, is_boss_floor=True)

        if self.fences_intact:
            for fx in (0, INTERNAL_WIDTH - self.fence_w):
                fr = pygame.Rect(fx + ox, self.floor_y - self.fence_h + oy, self.fence_w, self.fence_h)
                pygame.draw.rect(arena_surf, CLR_INK, fr)
                pygame.draw.rect(arena_surf, (20, 44, 30), fr.inflate(-4, -4))
                for py in range(fr.top + 8, fr.bottom - 8, 22):
                    pygame.draw.rect(arena_surf, CLR_MATRIX, (fr.x + 6, py, fr.w - 12, 8))
                pygame.draw.rect(arena_surf, CLR_MATRIX_HI, (fr.x + 4, fr.y + 4, 4, fr.h - 8))
        else:
            for p in self.fence_shards:
                p.draw(arena_surf, -ox, -oy)

        for b in self.beams:
            b.draw(arena_surf)

        for orb in self.orbs:
            orb.draw(arena_surf, (self.boss_x + ox, self.boss_y + oy))

        if self.phase == "BOSS_FIGHT":
            chg = max((b.timer / max(0.01, b.telegraph_dur) for b in self.beams if b.state == "telegraph"), default=0.0)
            draw_monster(arena_surf, self.boss_x + ox, self.boss_y + oy, scale=1.35,
                         t=self.boss_t, hurt_flash=self.boss_hurt_timer, charging=chg)

        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        arena_surf.blit(sp, (int(self.px + ox), int(self.py + oy)))

        for p in self.particles:
            p.draw(arena_surf, -ox, -oy)

        if self.phase == "BOSS_FIGHT":
            bar_w = 420
            bar_h = 22
            bx = INTERNAL_WIDTH // 2 - bar_w // 2
            by = 22
            pygame.draw.rect(arena_surf, CLR_INK, (bx - 3, by - 3, bar_w + 6, bar_h + 6))
            pygame.draw.rect(arena_surf, (24, 10, 16), (bx, by, bar_w, bar_h))
            fill = int(bar_w * max(0.0, self.boss_hp / self.boss_max_hp))
            if fill > 0:
                pygame.draw.rect(arena_surf, CLR_RED, (bx, by, fill, bar_h))
                pygame.draw.rect(arena_surf, CLR_RED_HI, (bx, by, fill, 6))
            for i in range(1, self.boss_max_hp):
                dx = bx + int(i * (bar_w / self.boss_max_hp))
                pygame.draw.rect(arena_surf, CLR_INK, (dx, by, 3, bar_h))
            draw_text(arena_surf, self.font_mono, f"{self.boss_hp}/{self.boss_max_hp}",
                      CLR_TEXT_PRIMARY, center=(INTERNAL_WIDTH // 2, by + bar_h + 16))

    def _draw_death_anim(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
        if not self.shattered:
            jx = ox + int(math.sin(self.death_timer * 65.0) * (3 + self.death_timer * 6))
            jy = oy + int(math.cos(self.death_timer * 55.0) * 2)
            big = pygame.transform.scale(self.player_sprite, (self.player_sprite.get_width() * 2, self.player_sprite.get_height() * 2))
            self.canvas.blit(big, big.get_rect(center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 - 40 + jy)))
        else:
            for sh in self.shards:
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 1")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission1Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()