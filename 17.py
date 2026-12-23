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
# КОНСТАНТЫ И КОРОЛЕВСКАЯ ЗОЛОТАЯ ПАЛИТРА
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_BLACK        = (0, 0, 0)
CLR_INK          = (28, 18, 14)
CLR_WHITE        = (255, 255, 255)
CLR_TEXT_PRIMARY = (250, 246, 236)

# Золотые Царские Покои
CLR_SKY_TOP      = (255, 236, 148)
CLR_SKY_MID      = (250, 198, 78)
CLR_SKY_BOT      = (216, 134, 34)

CLR_GOLD         = (255, 214, 58)
CLR_GOLD_HI      = (255, 248, 188)
CLR_GOLD_LO      = (184, 114, 22)
CLR_IVORY        = (252, 242, 212)
CLR_IVORY_SHADE  = (222, 196, 148)

CLR_CARPET       = (188, 28, 48)
CLR_CARPET_HI    = (232, 62, 82)
CLR_CARPET_LO    = (124, 14, 28)

CLR_CYAN         = (72, 222, 248)
CLR_RED          = (236, 40, 56)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (112, 14, 26)
CLR_ORANGE       = (255, 136, 36)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНОВ (SPEEDY И НУАР)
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

    loaded = _load_sprite(sprite_name)
    if loaded is not None:
        return loaded

    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_INK, (3, 2, 13, 20))
    pygame.draw.rect(small, CLR_CYAN, (4, 3, 11, 18))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_GOLD, (4, 14, 11, 2))
    return pygame.transform.scale(small, (38, 48))


def load_noir_sprite() -> pygame.Surface:
    for cand in ("nuarspeedy.png", "Nuarspeedy.png", "nuarspeedy.jpg", "noir.png"):
        loaded = _load_sprite(cand)
        if loaded is not None:
            return loaded

    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_WHITE, (2, 1, 15, 22))
    pygame.draw.rect(small, CLR_BLACK, (3, 2, 13, 20))
    pygame.draw.rect(small, (38, 38, 46), (4, 3, 11, 4))
    pygame.draw.rect(small, CLR_WHITE, (6, 7, 3, 2))
    pygame.draw.rect(small, CLR_WHITE, (11, 7, 3, 2))
    pygame.draw.rect(small, (180, 184, 196), (4, 14, 11, 2))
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
              color: Tuple[int, int, int], center: Tuple[int, int] = None,
              shadow_col: Optional[Tuple[int, int, int]] = CLR_INK, shadow_off: int = 2):
    txt_s = font.render(text, True, color)
    rect = txt_s.get_rect()
    if center is not None:
        rect.center = center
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
        rng = random.Random(1717)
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
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["helmet"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 1080, 0.16, 0.22, True)))
        self.sfx["launch"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(160, 620, 0.55, 0.28, False, noise=True)))
        self.sfx["illusion"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(420, 210, 0.14, 0.14, True)))
        self.sfx["hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 68, 0.22, 0.28, True, noise=True)))
        self.sfx["boom"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 32, 0.90, 0.38, False, noise=True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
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
            "sound17m.mp3", os.path.join("Assets", "sound17m.mp3"), os.path.join("Assets", "sounds", "sound17m.mp3"),
            "sound17m.ogg", "sound17m.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.84)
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
# ВИЗУАЛ: ЗОЛОТЫЕ ЗАМКИ, КОВРОВАЯ ДОРОЖКА, КОРАБЛИКИ (GEOMETRY DASH), ШЛЕМЫ
# ==============================================================================
def _build_castle_layer(width: int, height: int, seed: int, body_col: Tuple[int, int, int],
                        roof_col: Tuple[int, int, int], trim_col: Tuple[int, int, int],
                        win_col: Tuple[int, int, int], scale: float = 1.0) -> pygame.Surface:
    """Генерирует панораму ярких величественных королевских замков."""
    rng = random.Random(seed)
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    x = 20
    while x < width - 80:
        cw = int(rng.randint(150, 240) * scale)
        ch = int(rng.randint(140, 215) * scale)
        base_y = height
        top_y = base_y - ch

        # Главная стена замка
        pygame.draw.rect(surf, trim_col, (x - 3, top_y - 3, cw + 6, ch + 3))
        pygame.draw.rect(surf, body_col, (x, top_y, cw, ch))

        # Зубцы на стене
        batt_w = max(8, int(14 * scale))
        for bx in range(x, x + cw - batt_w + 1, batt_w * 2):
            pygame.draw.rect(surf, body_col, (bx, top_y - int(12 * scale), batt_w, int(12 * scale)))

        # Башни (левая, правая, центральный высокий шпиль)
        towers = [
            (x - int(10 * scale), int(38 * scale), int(ch * 1.18)),
            (x + cw - int(28 * scale), int(38 * scale), int(ch * 1.18)),
            (x + cw // 2 - int(26 * scale), int(52 * scale), int(ch * 1.48)),
        ]
        for tx, tw, th in towers:
            ty = base_y - th
            pygame.draw.rect(surf, trim_col, (tx - 2, ty - 2, tw + 4, th + 2))
            pygame.draw.rect(surf, body_col, (tx, ty, tw, th))
            # Остроконечная крыша
            roof_h = int(42 * scale)
            pts = [(tx - int(8 * scale), ty), (tx + tw // 2, ty - roof_h), (tx + tw + int(8 * scale), ty)]
            pygame.draw.polygon(surf, roof_col, pts)
            pygame.draw.polygon(surf, trim_col, pts, 2)
            # Флажок на шпиле
            flag_y = ty - roof_h - int(16 * scale)
            pygame.draw.line(surf, trim_col, (tx + tw // 2, ty - roof_h), (tx + tw // 2, flag_y), 2)
            pygame.draw.polygon(surf, CLR_CARPET, [
                (tx + tw // 2, flag_y),
                (tx + tw // 2 + int(22 * scale), flag_y + int(6 * scale)),
                (tx + tw // 2, flag_y + int(12 * scale)),
            ])
            # Арочное окно в башне
            ww, wh = max(6, int(12 * scale)), max(12, int(24 * scale))
            pygame.draw.rect(surf, win_col, (tx + tw // 2 - ww // 2, ty + int(22 * scale), ww, wh), border_radius=ww // 2)

        # Ряд арочных окон на стене замка
        win_cols = max(2, cw // int(46 * scale))
        step_x = cw // (win_cols + 1)
        for wi in range(1, win_cols + 1):
            wx = x + wi * step_x
            wy = top_y + int(34 * scale)
            pygame.draw.rect(surf, win_col, (wx - 7, wy, 14, 28), border_radius=7)
            pygame.draw.rect(surf, CLR_WHITE, (wx - 4, wy + 5, 4, 14))

        x += cw + int(rng.randint(70, 150) * scale)
    return surf


class RoyalGoldenBackground:
    def __init__(self):
        self.sky_surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        half_h = INTERNAL_HEIGHT // 2
        for y in range(0, INTERNAL_HEIGHT, 8):
            if y < half_h:
                k = y / half_h
                c = tuple(int(CLR_SKY_TOP[i] + (CLR_SKY_MID[i] - CLR_SKY_TOP[i]) * k) for i in range(3))
            else:
                k = (y - half_h) / (INTERNAL_HEIGHT - half_h)
                c = tuple(int(CLR_SKY_MID[i] + (CLR_SKY_BOT[i] - CLR_SKY_MID[i]) * k) for i in range(3))
            pygame.draw.rect(self.sky_surf, c, (0, y, INTERNAL_WIDTH, 8))

        self.far_castles = _build_castle_layer(
            INTERNAL_WIDTH, 420, 1701,
            body_col=(248, 224, 146), roof_col=(240, 176, 56),
            trim_col=(255, 246, 200), win_col=(255, 252, 228), scale=0.82
        )
        self.near_castles = _build_castle_layer(
            INTERNAL_WIDTH, 460, 1702,
            body_col=CLR_IVORY, roof_col=CLR_GOLD,
            trim_col=CLR_GOLD_LO, win_col=(255, 232, 128), scale=1.08
        )
        self.sparkles = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(20, INTERNAL_HEIGHT - 40),
             "ph": random.uniform(0, 6.28), "spd": random.uniform(18, 52), "sz": random.choice([3, 4, 5])}
            for _ in range(44)
        ]
        self.wind_lines = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(40, INTERNAL_HEIGHT - 60),
             "w": random.randint(90, 220), "spd": random.uniform(760, 1240)}
            for _ in range(18)
        ]

    def update(self, dt: float, chase_mode: bool = False):
        mul = 3.2 if chase_mode else 0.7
        for sp in self.sparkles:
            sp["ph"] += dt * 3.0
            sp["x"] = (sp["x"] - sp["spd"] * mul * dt) % INTERNAL_WIDTH
        if chase_mode:
            for wl in self.wind_lines:
                wl["x"] -= wl["spd"] * dt
                if wl["x"] + wl["w"] < 0:
                    wl["x"] = INTERNAL_WIDTH + random.uniform(20, 160)
                    wl["y"] = random.uniform(40, INTERNAL_HEIGHT - 60)

    def draw(self, surface: pygame.Surface, scroll_x: float = 0.0, chase_mode: bool = False):
        surface.blit(self.sky_surf, (0, 0))

        # Мягкие величественные лучи солнца сверху
        ray_s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        for rx in (180, 520, 880, 1140):
            pts = [(rx - 60, 0), (rx + 70, 0), (rx + 210, INTERNAL_HEIGHT), (rx + 10, INTERNAL_HEIGHT)]
            pygame.draw.polygon(ray_s, (255, 250, 210, 28), pts)
        surface.blit(ray_s, (0, 0))

        # Параллакс ярких замков
        far_off = int(-scroll_x * 0.14) % INTERNAL_WIDTH
        far_y = 260 if not chase_mode else 310
        surface.blit(self.far_castles, (far_off, far_y))
        surface.blit(self.far_castles, (far_off - INTERNAL_WIDTH if far_off > 0 else far_off + INTERNAL_WIDTH, far_y))

        near_off = int(-scroll_x * 0.30) % INTERNAL_WIDTH
        near_y = 215 if not chase_mode else 340
        surface.blit(self.near_castles, (near_off, near_y))
        surface.blit(self.near_castles, (near_off - INTERNAL_WIDTH if near_off > 0 else near_off + INTERNAL_WIDTH, near_y))

        # Парящие золотые искры
        for sp in self.sparkles:
            if math.sin(sp["ph"]) > -0.25:
                sz = sp["sz"]
                pygame.draw.rect(surface, CLR_WHITE, (int(sp["x"]), int(sp["y"]), sz, sz))

        if chase_mode:
            for wl in self.wind_lines:
                ws = pygame.Surface((wl["w"], 3), pygame.SRCALPHA)
                ws.fill((255, 252, 224, 95))
                surface.blit(ws, (int(wl["x"]), int(wl["y"])))


def draw_royal_carpet_floor(surface: pygame.Surface, rect: pygame.Rect, cam_x: float):
    """Ковровая дорожка на золотом мраморном постаменте."""
    r = pygame.Rect(int(rect.x - cam_x), rect.y, rect.w, rect.h)
    if r.right < -40 or r.left > INTERNAL_WIDTH + 40:
        return

    # Орнаментированное основание из светлого мрамора и золота
    pygame.draw.rect(surface, CLR_INK, r)
    pygame.draw.rect(surface, CLR_IVORY, (r.x + 3, r.y + 12, r.w - 6, r.h - 15))
    pygame.draw.rect(surface, CLR_IVORY_SHADE, (r.x + 3, r.bottom - 14, r.w - 6, 11))
    for bx in range(r.x + 48, r.right, 64):
        pygame.draw.line(surface, CLR_GOLD_LO, (bx, r.y + 14), (bx, r.bottom - 3), 2)

    # Пышная красная королевская ковровая дорожка с золотой каймой
    pygame.draw.rect(surface, CLR_GOLD_LO, (r.x + 2, r.y + 2, r.w - 4, 16))
    pygame.draw.rect(surface, CLR_CARPET, (r.x + 2, r.y + 5, r.w - 4, 10))
    pygame.draw.rect(surface, CLR_CARPET_HI, (r.x + 2, r.y + 5, r.w - 4, 3))
    pygame.draw.rect(surface, CLR_GOLD_HI, (r.x + 2, r.y + 2, r.w - 4, 3))
    pygame.draw.rect(surface, CLR_GOLD, (r.x + 2, r.y + 15, r.w - 4, 3))

    # Золотой ромбовый узор вдоль дорожки
    for gx in range(r.x + 20, r.right - 16, 36):
        pygame.draw.polygon(surface, CLR_GOLD_HI, [(gx, r.y + 7), (gx + 5, r.y + 10), (gx, r.y + 13), (gx - 5, r.y + 10)])


def draw_pilot_helmet(surface: pygame.Surface, cx: int, cy: int, is_noir: bool = False):
    """Шлем пилота поверх головы персонажа."""
    r = 16
    if is_noir:
        pygame.draw.circle(surface, CLR_WHITE, (cx, cy), r + 2, 2)
        pygame.draw.circle(surface, (18, 18, 24), (cx, cy), r)
        pygame.draw.rect(surface, CLR_WHITE, (cx - 2, cy - 6, 15, 9), border_radius=3)
    else:
        pygame.draw.circle(surface, CLR_INK, (cx, cy), r + 2)
        pygame.draw.circle(surface, CLR_IVORY, (cx, cy), r)
        pygame.draw.circle(surface, CLR_GOLD, (cx, cy), r, 3)
        pygame.draw.rect(surface, CLR_CYAN, (cx - 1, cy - 6, 14, 9), border_radius=3)
        pygame.draw.rect(surface, CLR_WHITE, (cx + 2, cy - 5, 7, 3))


def draw_gd_ship(surface: pygame.Surface, cx: float, cy: float, angle_deg: float,
                 pilot_sprite: Optional[pygame.Surface], is_noir: bool = False,
                 thrust: float = 0.0, with_helmet: bool = True):
    """Кораблик в стиле Geometry Dash с пилотом внутри и реактивным пламенем."""
    w, h = 104, 68
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    mx, my = 52, 42

    # Реактивное пламя сзади при тяге
    if thrust > 0.05:
        fl_len = int(14 + thrust * 24 + random.randint(0, 8))
        fl_col = CLR_WHITE if is_noir else CLR_ORANGE
        fl_in = CLR_CYAN if is_noir else CLR_GOLD_HI
        pygame.draw.polygon(surf, fl_col, [(20, my - 4), (20 - fl_len, my + 4), (20, my + 12)])
        pygame.draw.polygon(surf, fl_in, [(20, my), (20 - fl_len // 2, my + 4), (20, my + 8)])

    # Пилот сидит в открытой кабине сверху кораблика
    if pilot_sprite is not None:
        mini = pygame.transform.scale(pilot_sprite, (28, 34))
        surf.blit(mini, (mx - 14, my - 34))
        if with_helmet:
            draw_pilot_helmet(surf, mx, my - 24, is_noir=is_noir)

    # Классический изогнутый корпус кораблика Geometry Dash!
    if is_noir:
        hull_col, trim_col, edge_col, accent = (16, 16, 22), (82, 84, 96), CLR_WHITE, CLR_WHITE
    else:
        hull_col, trim_col, edge_col, accent = CLR_GOLD, CLR_GOLD_HI, CLR_INK, CLR_CYAN

    hull_pts = [
        (16, my - 10), (28, my - 2), (40, my - 4), (66, my - 4),
        (88, my + 2), (96, my + 8), (82, my + 16), (34, my + 16),
        (18, my + 10), (14, my + 2),
    ]
    pygame.draw.polygon(surf, edge_col, hull_pts)
    inner_pts = [
        (20, my - 5), (29, my + 1), (42, my - 1), (66, my - 1),
        (84, my + 4), (88, my + 8), (78, my + 13), (36, my + 13), (22, my + 8),
    ]
    pygame.draw.polygon(surf, hull_col, inner_pts)
    pygame.draw.line(surf, trim_col, (32, my + 2), (80, my + 5), 3)
    # Светящийся носовой узор
    pygame.draw.rect(surf, accent, (66, my + 4, 12, 5))
    # Сопло сзади
    pygame.draw.rect(surf, edge_col, (14, my - 4, 9, 16))
    pygame.draw.rect(surf, trim_col, (16, my - 2, 5, 12))

    rot = pygame.transform.rotate(surf, angle_deg)
    surface.blit(rot, rot.get_rect(center=(int(cx), int(cy))))


# ==============================================================================
# ИЛЛЮЗИИ НУАРА ВО ВРЕМЯ ПОГОНИ (ЧЁРНО-БЕЛЫЕ С ШИММЕРОМ)
# ==============================================================================
class IllusionObstacle:
    def __init__(self, kind: str, x: float, y: float, w: float, h: float,
                 vx: float, gap_y: float = 0.0, gap_h: float = 200.0):
        self.kind = kind  # "gate" | "diamond" | "phantom"
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.vx = vx
        self.gap_y = gap_y
        self.gap_h = gap_h
        self.age = 0.0
        self.alive = True
        self.base_y = y

    def update(self, dt: float):
        self.age += dt
        self.x += self.vx * dt
        if self.kind == "phantom":
            self.y = self.base_y + math.sin(self.age * 4.5) * 32.0
        elif self.kind == "diamond":
            self.y = self.base_y + math.sin(self.age * 3.2) * 18.0
        if self.x + self.w < -160:
            self.alive = False

    def hits_rect(self, r: pygame.Rect) -> bool:
        if self.kind == "gate":
            top_r = pygame.Rect(int(self.x), 0, int(self.w), max(0, int(self.gap_y - self.gap_h / 2)))
            bot_y = int(self.gap_y + self.gap_h / 2)
            bot_r = pygame.Rect(int(self.x), bot_y, int(self.w), max(0, INTERNAL_HEIGHT - bot_y))
            return r.colliderect(top_r) or r.colliderect(bot_r)
        elif self.kind == "diamond":
            d = math.hypot(r.centerx - self.x, r.centery - self.y)
            return d < (self.w * 0.44 + 14)
        else:
            pr = pygame.Rect(int(self.x - 36), int(self.y - 18), 72, 36)
            return r.colliderect(pr)

    def draw(self, surface: pygame.Surface, noir_sprite: pygame.Surface):
        jx = int(math.sin(self.age * 38.0) * 1.5)
        if self.kind == "gate":
            top_h = max(0, int(self.gap_y - self.gap_h / 2))
            bot_y = int(self.gap_y + self.gap_h / 2)
            bot_h = max(0, INTERNAL_HEIGHT - bot_y)
            for ry, rh in ((0, top_h), (bot_y, bot_h)):
                if rh <= 0:
                    continue
                gs = pygame.Surface((int(self.w) + 8, rh), pygame.SRCALPHA)
                gs.fill((14, 14, 20, 205))
                pygame.draw.rect(gs, (255, 255, 255, 235), (0, 0, int(self.w), rh), 3)
                for sy in range(18, rh, 28):
                    pygame.draw.line(gs, (220, 224, 236, 90), (4, sy), (int(self.w) - 4, sy), 2)
                surface.blit(gs, (int(self.x + jx), ry))
        elif self.kind == "diamond":
            ix, iy = int(self.x + jx), int(self.y)
            sz = int(self.w * 0.5)
            pts = [(ix, iy - sz), (ix + sz, iy), (ix, iy + sz), (ix - sz, iy)]
            pygame.draw.polygon(surface, (18, 18, 24), pts)
            pygame.draw.polygon(surface, CLR_WHITE, pts, 3)
            inner_pts = [(ix, iy - sz // 2), (ix + sz // 2, iy), (ix, iy + sz // 2), (ix - sz // 2, iy)]
            pygame.draw.polygon(surface, (180, 186, 204), inner_pts, 2)
        else:
            # Фантомный кораблик-иллюзия Нуара
            ph = pygame.Surface((104, 68), pygame.SRCALPHA)
            draw_gd_ship(ph, 52, 34, 0.0, noir_sprite, is_noir=True, thrust=0.7, with_helmet=True)
            ph.set_alpha(150 + int(math.sin(self.age * 20.0) * 45))
            surface.blit(ph, ph.get_rect(center=(int(self.x + jx), int(self.y))))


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

    def draw(self, surface: pygame.Surface, cam_x: float = 0.0):
        sz = max(2, int(self.size * (self.life / self.max_life)))
        pygame.draw.rect(surface, self.color, (int(self.x - cam_x - sz // 2), int(self.y - sz // 2), sz, sz))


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
# ГЛАВНЫЙ КЛАСС 17-Й МИССИИ
# ==============================================================================
class Mission17Runner:
    CHASE_DURATION = 40.0

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = RoyalGoldenBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.noir_sprite = load_noir_sprite()
        self.font_sub = load_font(22, bold=True, mono=False)

        # Фазы:
        # CARPET_WALK -> NOIR_LAUNCH -> SPEEDY_LAUNCH -> AIR_CHASE -> NOIR_MISTAKE -> BOTH_FALL
        # + DEATH_ANIM
        self.phase = "CARPET_WALK"
        self.fade_in = 255.0
        self.fade_out = 0.0
        self.scene_t = 0.0
        self.audio.start_music()

        # Уровень ковровой дорожки
        self.floor_y = 560
        self.carpet_rects = [pygame.Rect(-40, self.floor_y, 2120, 180)]
        self.pillar_xs = [220, 560, 900, 1240, 1580]
        self.launch_trigger_x = 1280.0
        self.speedy_ship_pos = (1650.0, float(self.floor_y - 26))
        self.noir_ship_pos = (1825.0, float(self.floor_y - 26))

        # Игрок Speedy (на дорожке)
        self.px = 180.0
        self.py = float(self.floor_y) - 48.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.camera_x = 0.0
        self.speedy_helmet = False
        self.noir_helmet = False

        # Состояние катсцен взлёта
        self.cut_t = 0.0
        self.noir_x = 1790.0
        self.noir_y = float(self.floor_y) - 48.0
        self.noir_ship_cur = [1825.0, float(self.floor_y - 26)]
        self.speedy_ship_cur = [1650.0, float(self.floor_y - 26)]
        self.noir_in_ship = False
        self.speedy_in_ship = False
        self.jump_start = (0.0, 0.0)

        # Состояние воздушной погони (~40 секунд)
        self.chase_timer = 0.0
        self.bg_scroll = 0.0
        self.ship_x = 240.0
        self.ship_y = INTERNAL_HEIGHT * 0.48
        self.ship_vy = 0.0
        self.ship_angle = 0.0
        self.thrusting = False
        self.hp = 4
        self.max_hp = 4
        self.invuln_t = 0.0

        self.chase_noir_x = 1000.0
        self.chase_noir_y = INTERNAL_HEIGHT * 0.46
        self.illusions: List[IllusionObstacle] = []
        self.spawn_cd = 1.1

        # Ошибка Нуара -> взрыв кораблика -> выпрыгивает -> оба падают за экран
        self.mistake_t = 0.0
        self.mistake_wall: Optional[IllusionObstacle] = None
        self.noir_exploded = False
        self.fall_noir = [0.0, 0.0, 0.0, 0.0]    # x, y, vx, vy
        self.fall_speedy = [0.0, 0.0, 0.0, 0.0]  # x, y, vx, vy

        # Смерть
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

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

    # --------------------------------------------------------------------------
    # ПЕРЕХОДЫ ФАЗ
    # --------------------------------------------------------------------------
    def _start_noir_launch(self):
        self.phase = "NOIR_LAUNCH"
        self.cut_t = 0.0
        self.noir_helmet = False
        self.noir_in_ship = False
        self.pvx = 0.0

    def _start_speedy_launch(self):
        self.phase = "SPEEDY_LAUNCH"
        self.cut_t = 0.0
        self.jump_start = (self.px, self.py)
        self.speedy_helmet = False
        self.speedy_in_ship = False
        self.audio.play("jump")

    def _start_air_chase(self):
        self.phase = "AIR_CHASE"
        self.chase_timer = 0.0
        self.ship_x = 240.0
        self.ship_y = INTERNAL_HEIGHT * 0.48
        self.ship_vy = 0.0
        self.ship_angle = 0.0
        self.chase_noir_x = 1000.0
        self.chase_noir_y = INTERNAL_HEIGHT * 0.46
        self.illusions.clear()
        self.spawn_cd = 1.0
        self.hp = self.max_hp
        self.invuln_t = 0.0
        self.particles.clear()
        self.audio.start_music()

    def _start_noir_mistake(self):
        self.phase = "NOIR_MISTAKE"
        self.mistake_t = 0.0
        self.noir_exploded = False
        self.illusions.clear()
        # Нуар ошибается и ставит иллюзию прямо перед собой!
        self.mistake_wall = IllusionObstacle("gate", self.chase_noir_x + 95.0, 0.0, 48.0, float(INTERNAL_HEIGHT), -120.0, gap_y=9999.0, gap_h=0.0)
        self.audio.play("illusion")
        self._trigger_shake(0.18, 6.0)

    def _trigger_death(self):
        self.audio.stop_music()
        self.phase = "DEATH_ANIM"
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards.clear()
        self.particles.clear()
        self.illusions.clear()
        self._trigger_shake(0.28, 10.0)

    # --------------------------------------------------------------------------
    # СОБЫТИЯ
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
                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_air_chase()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos()):
                        self.audio.play("click")
                        self._start_air_chase()

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        self.scene_t += dt
        if self.fade_in > 0:
            self.fade_in = max(0.0, self.fade_in - 280.0 * dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase == "CARPET_WALK":
            self.bg.update(dt, chase_mode=False)
            self._update_carpet_walk(dt)
        elif self.phase == "NOIR_LAUNCH":
            self.bg.update(dt, chase_mode=False)
            self._update_noir_launch(dt)
        elif self.phase == "SPEEDY_LAUNCH":
            self.bg.update(dt, chase_mode=False)
            self._update_speedy_launch(dt)
        elif self.phase == "AIR_CHASE":
            self.bg.update(dt, chase_mode=True)
            self._update_air_chase(dt)
        elif self.phase == "NOIR_MISTAKE":
            self.bg.update(dt, chase_mode=True)
            self._update_noir_mistake(dt)
        elif self.phase == "BOTH_FALL":
            self.bg.update(dt, chase_mode=False)
            self._update_both_fall(dt)
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_carpet_walk(self, dt: float):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * BASE_SPEED
        rate = BASE_ACCEL if move_axis != 0 else BASE_ACCEL * 1.5
        if move_axis != 0:
            self.facing_right = move_axis > 0
        if self.pvx < target_vx:
            self.pvx = min(target_vx, self.pvx + rate * dt)
        elif self.pvx > target_vx:
            self.pvx = max(target_vx, self.pvx - rate * dt)

        if jump_held and self.on_ground:
            self.pvy = -BASE_JUMP * 0.92
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px = max(30.0, self.px + self.pvx * dt)
        self.py += self.pvy * dt
        if self.py + 48.0 >= self.floor_y:
            if not self.on_ground:
                self.audio.play("land")
            self.py = float(self.floor_y) - 48.0
            self.pvy = 0.0
            self.on_ground = True

        target_cam = max(0.0, min(800.0, self.px - 360.0))
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)

        if self.px >= self.launch_trigger_x:
            self._start_noir_launch()

    def _update_noir_launch(self, dt: float):
        self.cut_t += dt
        target_cam = 760.0
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 3.5)

        if self.cut_t >= 0.45 and not self.noir_helmet:
            self.noir_helmet = True
            self.audio.play("helmet")
        if self.cut_t >= 0.95 and not self.noir_in_ship:
            self.noir_in_ship = True
            self.audio.play("launch")
            self._trigger_shake(0.35, 7.0)
        if self.noir_in_ship:
            self.noir_ship_cur[0] += 540.0 * dt
            self.noir_ship_cur[1] -= 310.0 * dt
            if random.random() < 0.6:
                self.particles.append(Particle(
                    self.noir_ship_cur[0] - 42, self.noir_ship_cur[1] + 6,
                    random.uniform(-160, -60), random.uniform(-40, 40),
                    random.choice([CLR_WHITE, (180, 184, 196)]), 0.35, 6.0
                ))
        if self.cut_t >= 2.0:
            self._start_speedy_launch()

    def _update_speedy_launch(self, dt: float):
        self.cut_t += dt
        if self.cut_t < 0.55:
            # Прыжок Speedy прямо в свой кораблик
            u = self.cut_t / 0.55
            sx, sy = self.jump_start
            tx, ty = self.speedy_ship_pos[0] - 19.0, self.speedy_ship_pos[1] - 48.0
            self.px = sx + (tx - sx) * u
            self.py = sy + (ty - sy) * u - math.sin(u * math.pi) * 140.0
        else:
            if not self.speedy_in_ship:
                self.speedy_in_ship = True
                self.speedy_helmet = True
                self.audio.play("helmet")
            if self.cut_t >= 1.05:
                if self.cut_t - dt < 1.05:
                    self.audio.play("launch")
                    self._trigger_shake(0.45, 9.0)
                self.speedy_ship_cur[0] += 600.0 * dt
                self.speedy_ship_cur[1] -= 320.0 * dt
                if random.random() < 0.65:
                    self.particles.append(Particle(
                        self.speedy_ship_cur[0] - 42, self.speedy_ship_cur[1] + 6,
                        random.uniform(-180, -60), random.uniform(-40, 40),
                        random.choice([CLR_GOLD, CLR_GOLD_HI, CLR_ORANGE]), 0.38, 6.0
                    ))
            if self.cut_t >= 2.15:
                self._start_air_chase()

    def _spawn_illusion(self):
        prog = self.chase_timer / self.CHASE_DURATION
        spd = -520.0 - prog * 180.0
        roll = random.random()
        if roll < 0.42:
            # Иллюзия-ворота с удобным проходом (классика GD ship!)
            gap_h = max(168.0, 218.0 - prog * 42.0)
            gap_y = random.uniform(160.0, INTERNAL_HEIGHT - 160.0)
            self.illusions.append(IllusionObstacle("gate", self.chase_noir_x - 30.0, 0.0, 46.0, float(INTERNAL_HEIGHT), spd, gap_y=gap_y, gap_h=gap_h))
            self.spawn_cd = max(1.05, 1.55 - prog * 0.42)
        elif roll < 0.74:
            # Ромб-иллюзия
            iy = random.uniform(110.0, INTERNAL_HEIGHT - 120.0)
            self.illusions.append(IllusionObstacle("diamond", self.chase_noir_x - 30.0, iy, 68.0, 68.0, spd * 1.10))
            self.spawn_cd = max(0.70, 1.10 - prog * 0.30)
        else:
            # Фантомный кораблик Нуара
            iy = max(120.0, min(INTERNAL_HEIGHT - 120.0, self.ship_y + random.uniform(-90, 90)))
            self.illusions.append(IllusionObstacle("phantom", self.chase_noir_x - 20.0, iy, 96.0, 56.0, spd * 1.05))
            self.spawn_cd = max(0.82, 1.22 - prog * 0.32)
        self.audio.play("illusion")

    def _update_air_chase(self, dt: float):
        self.chase_timer += dt
        self.bg_scroll += 680.0 * dt
        if self.invuln_t > 0:
            self.invuln_t = max(0.0, self.invuln_t - dt)

        # Управление корабликом как в Geometry Dash (зажать — вверх, отпустить — вниз)
        keys = pygame.key.get_pressed()
        self.thrusting = (
            keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP] or
            pygame.mouse.get_pressed()[0]
        )
        accel = -1580.0 if self.thrusting else 1380.0
        self.ship_vy = max(-520.0, min(520.0, self.ship_vy + accel * dt))
        self.ship_y += self.ship_vy * dt

        if self.ship_y < 52.0:
            self.ship_y = 52.0
            self.ship_vy = max(0.0, self.ship_vy)
        elif self.ship_y > INTERNAL_HEIGHT - 64.0:
            self.ship_y = float(INTERNAL_HEIGHT - 64.0)
            self.ship_vy = min(0.0, self.ship_vy)

        target_ang = max(-28.0, min(28.0, -self.ship_vy * 0.055))
        self.ship_angle += (target_ang - self.ship_angle) * min(1.0, dt * 12.0)

        # Выхлоп обоих корабликов
        if random.random() < 0.55:
            self.particles.append(Particle(
                self.ship_x - 42, self.ship_y + 6,
                random.uniform(-240, -120), random.uniform(-35, 35),
                random.choice([CLR_GOLD, CLR_GOLD_HI, CLR_ORANGE]), 0.30, 5.0
            ))
        self.chase_noir_y = INTERNAL_HEIGHT * 0.46 + math.sin(self.chase_timer * 2.2) * 145.0
        if random.random() < 0.55:
            self.particles.append(Particle(
                self.chase_noir_x - 42, self.chase_noir_y + 6,
                random.uniform(-240, -120), random.uniform(-35, 35),
                random.choice([CLR_WHITE, (180, 184, 196)]), 0.30, 5.0
            ))

        # Спавн иллюзий Нуара
        if self.chase_timer < self.CHASE_DURATION - 2.2:
            self.spawn_cd -= dt
            if self.spawn_cd <= 0.0:
                self._spawn_illusion()

        s_rect = pygame.Rect(int(self.ship_x - 28), int(self.ship_y - 16), 56, 32)
        kept: List[IllusionObstacle] = []
        for ob in self.illusions:
            ob.update(dt)
            if not ob.alive:
                continue
            if self.invuln_t <= 0 and ob.hits_rect(s_rect):
                self.hp -= 1
                self.invuln_t = 1.05
                self.audio.play("hit")
                self._trigger_shake(0.24, 9.0)
                if self.hp <= 0:
                    self._trigger_death()
                    return
            kept.append(ob)
        self.illusions = kept

        if self.chase_timer >= self.CHASE_DURATION:
            self._start_noir_mistake()

    def _update_noir_mistake(self, dt: float):
        self.mistake_t += dt
        self.bg_scroll += 680.0 * dt
        self.ship_y += (INTERNAL_HEIGHT * 0.50 - self.ship_y) * min(1.0, dt * 4.0)
        self.ship_angle *= 0.90

        if self.mistake_wall is not None and not self.noir_exploded:
            self.mistake_wall.x += self.mistake_wall.vx * dt
            if self.mistake_wall.x <= self.chase_noir_x + 36.0:
                # Нуар врезается в собственную иллюзию и взрывает кораблик!
                self.noir_exploded = True
                self.mistake_wall = None
                self.audio.play("boom")
                self.audio.fadeout_music(1400)
                self._trigger_shake(0.75, 18.0)

                for _ in range(95):
                    ang = random.random() * math.pi * 2
                    spd = random.uniform(110, 620)
                    self.particles.append(Particle(
                        self.chase_noir_x, self.chase_noir_y,
                        math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                        random.choice([CLR_ORANGE, CLR_GOLD, CLR_WHITE, CLR_BLACK]),
                        random.uniform(0.6, 1.4), random.uniform(7, 15), gravity=380.0
                    ))

                # Оба персонажа выпрыгивают / срываются и падают за экран!
                self.fall_noir = [self.chase_noir_x, self.chase_noir_y - 24.0, -45.0, -290.0]
                self.fall_speedy = [self.ship_x, self.ship_y - 10.0, 55.0, -180.0]
                self.phase = "BOTH_FALL"

    def _update_both_fall(self, dt: float):
        self.mistake_t += dt
        for ch in (self.fall_noir, self.fall_speedy):
            ch[3] += 940.0 * dt
            ch[0] += ch[2] * dt
            ch[1] += ch[3] * dt

        if self.fall_noir[1] > INTERNAL_HEIGHT + 90 and self.fall_speedy[1] > INTERNAL_HEIGHT + 90:
            self.fade_out = min(255.0, self.fade_out + 240.0 * dt)
            if self.fade_out >= 255.0:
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
                    random.choice([CLR_GOLD, CLR_RED, CLR_WHITE]), 0.65, 6.0, gravity=460.0
                ))
        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_SKY_TOP)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)
        elif self.phase in ("CARPET_WALK", "NOIR_LAUNCH", "SPEEDY_LAUNCH"):
            self._draw_carpet_scene(ox, oy)
        else:
            self._draw_chase_scene(ox, oy)

        if self.fade_in > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 246, 200, int(self.fade_in)))
            self.canvas.blit(ov, (0, 0))
        if self.fade_out > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.fade_out)))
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

    def _draw_carpet_scene(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        self.bg.draw(self.canvas, scroll_x=cam_x, chase_mode=False)

        # Королевские колонны вдоль ковровой дорожки
        for px in self.pillar_xs:
            sx = int(px - cam_x)
            if -80 <= sx <= INTERNAL_WIDTH + 80:
                pygame.draw.rect(self.canvas, CLR_GOLD_LO, (sx - 18, self.floor_y - 210 + oy, 36, 210))
                pygame.draw.rect(self.canvas, CLR_IVORY, (sx - 14, self.floor_y - 208 + oy, 28, 208))
                pygame.draw.rect(self.canvas, CLR_GOLD, (sx - 24, self.floor_y - 220 + oy, 48, 16))
                # Мягкий огонёк-факел на вершине колонны
                fl = 10 + int(math.sin(self.scene_t * 10.0 + px) * 3)
                pygame.draw.circle(self.canvas, CLR_ORANGE, (sx, self.floor_y - 230 + oy), fl)
                pygame.draw.circle(self.canvas, CLR_GOLD_HI, (sx, self.floor_y - 232 + oy), max(3, fl // 2))

        for cr in self.carpet_rects:
            draw_royal_carpet_floor(self.canvas, pygame.Rect(cr.x, cr.y + oy, cr.w, cr.h), cam_x)

        # Кораблик Нуара + Нуар
        if not self.noir_in_ship:
            draw_gd_ship(self.canvas, self.noir_ship_cur[0] - cam_x, self.noir_ship_cur[1] + oy, 0.0, None, is_noir=True, thrust=0.0)
            nsx, nsy = int(self.noir_x - cam_x), int(self.noir_y + oy)
            self.canvas.blit(pygame.transform.flip(self.noir_sprite, True, False), (nsx, nsy))
            if self.noir_helmet:
                draw_pilot_helmet(self.canvas, nsx + 19, nsy + 12, is_noir=True)
        else:
            draw_gd_ship(self.canvas, self.noir_ship_cur[0] - cam_x, self.noir_ship_cur[1] + oy, 28.0, self.noir_sprite, is_noir=True, thrust=1.0, with_helmet=True)

        # Кораблик Speedy + Speedy
        if not self.speedy_in_ship:
            draw_gd_ship(self.canvas, self.speedy_ship_cur[0] - cam_x, self.speedy_ship_cur[1] + oy, 0.0, None, is_noir=False, thrust=0.0)
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px - cam_x), int(self.py + oy)))
        else:
            thr = 1.0 if (self.phase == "SPEEDY_LAUNCH" and self.cut_t >= 1.05) else 0.0
            ang = 28.0 if thr > 0 else 0.0
            draw_gd_ship(self.canvas, self.speedy_ship_cur[0] - cam_x, self.speedy_ship_cur[1] + oy, ang, self.player_sprite, is_noir=False, thrust=thr, with_helmet=True)

        for p in self.particles:
            p.draw(self.canvas, cam_x=cam_x)

    def _draw_chase_scene(self, ox: int, oy: int):
        self.bg.draw(self.canvas, scroll_x=self.bg_scroll - ox, chase_mode=(self.phase != "BOTH_FALL"))

        for ob in self.illusions:
            ob.draw(self.canvas, self.noir_sprite)
        if self.mistake_wall is not None:
            self.mistake_wall.draw(self.canvas, self.noir_sprite)

        for p in self.particles:
            p.draw(self.canvas)

        if self.phase in ("AIR_CHASE", "NOIR_MISTAKE"):
            # Нуар летит впереди на чёрном кораблике
            n_ang = -math.cos(self.chase_timer * 2.2) * 14.0
            draw_gd_ship(self.canvas, self.chase_noir_x + ox, self.chase_noir_y + oy, n_ang, self.noir_sprite, is_noir=True, thrust=0.85, with_helmet=True)

            # Speedy летит следом
            if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
                draw_gd_ship(self.canvas, self.ship_x + ox, self.ship_y + oy, self.ship_angle, self.player_sprite, is_noir=False, thrust=1.0 if self.thrusting else 0.25, with_helmet=True)

            # Минималистичные индикаторы прочности кораблика Speedy
            for i in range(self.max_hp):
                hr = pygame.Rect(24 + i * 32, 20, 24, 18)
                pygame.draw.rect(self.canvas, CLR_INK, hr)
                pygame.draw.rect(self.canvas, CLR_GOLD if i < self.hp else (90, 62, 32), hr.inflate(-4, -4))
        else:
            # BOTH_FALL: оба выпрыгнули и выпадают за экран!
            n_rot = pygame.transform.rotate(self.noir_sprite, self.mistake_t * 260.0)
            self.canvas.blit(n_rot, n_rot.get_rect(center=(int(self.fall_noir[0] + ox), int(self.fall_noir[1] + oy))))
            s_rot = pygame.transform.rotate(self.player_sprite, -self.mistake_t * 220.0)
            self.canvas.blit(s_rot, s_rot.get_rect(center=(int(self.fall_speedy[0] + ox), int(self.fall_speedy[1] + oy))))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 17")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission17Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()