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

CLR_INK          = (12, 6, 12)
CLR_BLACK        = (0, 0, 0)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_THOUGHT = (176, 224, 252)

CLR_RED          = (236, 40, 56)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (112, 12, 24)
CLR_LAVA         = (255, 102, 42)
CLR_AMBER        = (252, 204, 64)
CLR_CYAN         = (72, 218, 248)


# ==============================================================================
# РЕСУРСЫ, СКИН И ФОН ИЗ ДОП. УРОВНЕЙ (WORLD 4)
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


def load_hell_bg() -> pygame.Surface:
    """Берёт фон из Доп. Уровней (bg4.png / bg4.jpg) или тот же процедурный inferno-фон."""
    p = find_file("bg4.png", "bg4.jpg", os.path.join("Assets", "bg4.png"), os.path.join("Assets", "bg4.jpg"))
    if p:
        try:
            img = pygame.image.load(p).convert()
            return pygame.transform.scale(img, (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass

    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    bands = [(24, 8, 18), (44, 12, 22), (76, 18, 24), (116, 32, 26)]
    step_h = 8
    num_steps = max(1, (INTERNAL_HEIGHT + step_h - 1) // step_h)
    for i in range(num_steps):
        t = i / max(1, num_steps - 1)
        pos = t * (len(bands) - 1)
        idx = min(len(bands) - 2, int(pos))
        frac = pos - idx
        c0, c1 = bands[idx], bands[idx + 1]
        col = (
            int(c0[0] + (c1[0] - c0[0]) * frac),
            int(c0[1] + (c1[1] - c0[1]) * frac),
            int(c0[2] + (c1[2] - c0[2]) * frac),
        )
        pygame.draw.rect(surf, col, (0, i * step_h, INTERNAL_WIDTH, step_h))

    rng = random.Random(666)
    for x in range(0, INTERNAL_WIDTH, 64):
        h = rng.randint(100, 240)
        pygame.draw.rect(surf, (22, 8, 14), (x, INTERNAL_HEIGHT - h, 64, h))
        pygame.draw.rect(surf, (220, 72, 34), (x + 28, INTERNAL_HEIGHT - h + 20, 4, h - 20))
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
              center: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_INK,
              shadow_off: int = 2, max_width: int = None) -> pygame.Rect:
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
# АНИМИРОВАННАЯ ЧЁРНАЯ МАСКА-КЛУБОК НА ЛИЦЕ SPEEDY (ПО ПРИЛОЖЕННОЙ КАРТИНКЕ)
# ==============================================================================
_FACE_SCRIBBLE_FRAMES: List[pygame.Surface] = []


def _build_face_scribble_frame(seed: int) -> pygame.Surface:
    """Строит один кадр толстого чёрного перепутанного клубка (как на прикреплённом рисунке)."""
    rng = random.Random(seed)
    sz = 96
    cx, cy = 46.0, 48.0
    surf = pygame.Surface((sz, sz), pygame.SRCALPHA)

    # 1. Плотная запутанная сердцевина из толстых округлых петель
    anchors: List[Tuple[float, float]] = []
    ang = rng.uniform(0.0, math.pi * 2.0)
    for i in range(28):
        if i % 2 == 0:
            ang += rng.uniform(1.05, 2.35)
            rad = rng.uniform(24.0, 42.0)
        else:
            ang += rng.uniform(1.7, 3.3)
            rad = rng.uniform(4.0, 18.0)
        px = cx + math.cos(ang) * rad * rng.uniform(0.86, 1.12)
        py = cy + math.sin(ang) * rad * rng.uniform(0.84, 1.10)
        anchors.append((px, py))

    poly: List[Tuple[int, int]] = []
    for i in range(1, len(anchors) - 1):
        p0 = ((anchors[i - 1][0] + anchors[i][0]) * 0.5, (anchors[i - 1][1] + anchors[i][1]) * 0.5)
        pc = anchors[i]
        p1 = ((anchors[i][0] + anchors[i + 1][0]) * 0.5, (anchors[i][1] + anchors[i + 1][1]) * 0.5)
        for s in range(5):
            u = s / 5.0
            iu = 1.0 - u
            bx = iu * iu * p0[0] + 2.0 * iu * u * pc[0] + u * u * p1[0]
            by = iu * iu * p0[1] + 2.0 * iu * u * pc[1] + u * u * p1[1]
            poly.append((int(bx), int(by)))
    if len(poly) >= 2:
        pygame.draw.lines(surf, CLR_BLACK, False, poly, 6)

    # 2. Характерные толстые резкие диагональные штрихи вправо-вверх и петля влево
    for _ in range(4):
        sx = cx + rng.uniform(-16.0, 6.0)
        sy = cy + rng.uniform(4.0, 22.0)
        ex = cx + rng.uniform(18.0, 38.0)
        ey = cy + rng.uniform(-34.0, -8.0)
        pygame.draw.line(surf, CLR_BLACK, (sx, sy), (ex, ey), 5)

    # Короткая боковая петля влево
    lx = cx - rng.uniform(26.0, 38.0)
    ly = cy + rng.uniform(-10.0, 8.0)
    pygame.draw.ellipse(surf, CLR_BLACK, (int(lx), int(ly), 36, 20), 5)

    # Плотный чёрный узел по центру, перекрывающий глаза
    pygame.draw.ellipse(surf, CLR_BLACK, (int(cx - 14), int(cy - 16), 28, 30))

    return pygame.transform.scale(surf, (38, 36))


def get_face_scribble_frames() -> List[pygame.Surface]:
    if not _FACE_SCRIBBLE_FRAMES:
        for i in range(8):
            _FACE_SCRIBBLE_FRAMES.append(_build_face_scribble_frame(8800 + i * 257))
    return _FACE_SCRIBBLE_FRAMES


# ==============================================================================
# АУДИО (SFX + ОПЦИОНАЛЬНАЯ МУЗЫКА)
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
        rng = random.Random(808)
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
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(104, 54, 0.18, 0.26, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["ak_shot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 70, 0.09, 0.24, True, noise=True)))
        self.sfx["mob_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 180, 0.07, 0.20, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.32, 0.28, True, noise=True)))
        self.sfx["collapse"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 36, 0.78, 0.34, False, noise=True)))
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
            "sound8m.mp3", os.path.join("Assets", "sound8m.mp3"), os.path.join("Assets", "sounds", "sound8m.mp3"),
            "sound8m.ogg", "sound8m.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.82)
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
# ВИЗУАЛ: AK-47, АДСКИЕ ПЛАТФОРМЫ, ДЕМОНЫ, ЧАСТИЦЫ, КЛОЧЬЯ
# ==============================================================================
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


def draw_hell_platform(surface: pygame.Surface, rect: pygame.Rect, crack: bool = False):
    """Платформа в стиле Мира 4 (Доп. Уровни): обсидиан с лавовым верхом."""
    r = pygame.Rect(rect)
    pygame.draw.rect(surface, CLR_INK, r)
    inner = r.inflate(-4, -4)
    if inner.w <= 0 or inner.h <= 0:
        return
    pygame.draw.rect(surface, (40, 26, 38), inner)
    pygame.draw.rect(surface, (182, 46, 58), (inner.x, inner.y, inner.w, 6))
    pygame.draw.rect(surface, (255, 142, 58), (inner.x, inner.y, inner.w, 2))
    for x in range(inner.x + 28, inner.right, 28):
        pygame.draw.line(surface, (20, 12, 22), (x, inner.y + 6), (x, inner.bottom), 2)
    for x in range(inner.x + 14, inner.right - 8, 42):
        pygame.draw.rect(surface, CLR_LAVA, (x, inner.y + 12, 4, 4))
    if crack:
        for cx in (inner.x + inner.w // 3, inner.x + (inner.w * 2) // 3):
            pygame.draw.lines(surface, CLR_BLACK, False, [(cx, inner.y), (cx - 6, inner.y + 10), (cx + 5, inner.bottom)], 3)


def build_demon_surface(walk_frame: int = 0, hurt: bool = False) -> pygame.Surface:
    """Пиксельный демон с рогами, хвостом и светящимися глазами (48x52)."""
    s = pygame.Surface((24, 26), pygame.SRCALPHA)
    body = CLR_WHITE if hurt else (188, 36, 52)
    shade = CLR_RED_HI if hurt else (112, 18, 32)
    horn = CLR_AMBER if not hurt else CLR_WHITE

    # Рога
    pygame.draw.rect(s, CLR_INK, (4, 1, 4, 5))
    pygame.draw.rect(s, CLR_INK, (16, 1, 4, 5))
    pygame.draw.rect(s, horn, (5, 2, 2, 4))
    pygame.draw.rect(s, horn, (17, 2, 2, 4))

    # Голова и туловище
    pygame.draw.rect(s, CLR_INK, (4, 5, 16, 13))
    pygame.draw.rect(s, body, (5, 6, 14, 11))
    pygame.draw.rect(s, shade, (5, 14, 14, 3))

    # Хвостик сбоку
    pygame.draw.rect(s, CLR_INK, (19, 12, 4, 3))
    pygame.draw.rect(s, CLR_LAVA, (21, 10, 2, 2))

    # Ноги (анимация шага)
    dy1 = -1 if walk_frame == 0 else 1
    dy2 = 1 if walk_frame == 0 else -1
    for lx, dy in ((6, dy1), (14, dy2)):
        pygame.draw.rect(s, CLR_INK, (lx, 17, 4, 8 + dy))
        pygame.draw.rect(s, body, (lx + 1, 17, 2, 6 + dy))

    # Светящиеся глаза и оскал
    pygame.draw.rect(s, CLR_AMBER if not hurt else CLR_RED, (7, 9, 3, 3))
    pygame.draw.rect(s, CLR_AMBER if not hurt else CLR_RED, (14, 9, 3, 3))
    pygame.draw.rect(s, CLR_INK, (8, 13, 8, 2))
    pygame.draw.rect(s, CLR_WHITE, (9, 13, 2, 1))
    pygame.draw.rect(s, CLR_WHITE, (13, 13, 2, 1))

    return pygame.transform.scale(s, (48, 52))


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
    def __init__(self, img: pygame.Surface, x: float, y: float, vx: float, vy: float, rot_spd: float, life: float = 1.5):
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
                         scale: int = 1, cols: int = 5, rows: int = 5, life: float = 1.4) -> List[SpriteShard]:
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
            ang = math.atan2(py - cy, px - cx) + random.uniform(-0.5, 0.5)
            spd = random.uniform(130.0, 420.0)
            shards.append(SpriteShard(sub, px, py, math.cos(ang) * spd, math.sin(ang) * spd - random.uniform(70, 220), random.uniform(-460, 460), life=life))
    return shards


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


class DemonMob:
    def __init__(self, plat_rect: pygame.Rect, spawn_x: float):
        self.w = 48.0
        self.h = 52.0
        self.x = spawn_x
        self.y = float(plat_rect.top) - self.h
        self.min_x = float(plat_rect.left) + 6.0
        self.max_x = float(plat_rect.right) - self.w - 6.0
        self.vx = random.choice([-1.0, 1.0]) * random.uniform(90.0, 140.0)
        self.hp = 3
        self.hurt_timer = 0.0
        self.walk_t = random.uniform(0.0, 2.0)
        self.alive = True

    def update(self, dt: float):
        if not self.alive:
            return
        self.walk_t += dt * 7.5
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


def generate_hell_level() -> Dict[str, Any]:
    """Генерирует уровень в Аду с платформами и демонами (по принципу 3-й миссии)."""
    rng = random.Random(80808)
    platforms: List[pygame.Rect] = []
    demons: List[DemonMob] = []

    start_plat = pygame.Rect(40, 500, 240, 32)
    platforms.append(start_plat)
    cur_x = start_plat.right
    cur_y = 500

    for i in range(10):
        gap = rng.randint(78, 120)
        cur_x += gap
        dy = rng.choice([-55, -30, 0, 30, 55])
        cur_y = max(350, min(555, cur_y + dy))
        pw = rng.randint(220, 340)
        plat = pygame.Rect(cur_x, cur_y, pw, 32)
        platforms.append(plat)

        if i % 3 == 1 and pw >= 260:
            demons.append(DemonMob(plat, plat.left + 32.0))
            demons.append(DemonMob(plat, plat.right - 90.0))
        else:
            demons.append(DemonMob(plat, plat.centerx - 24.0))

        cur_x = plat.right

    return {
        "start_pos": (start_plat.left + 60.0, float(start_plat.top) - 48.0),
        "platforms": platforms,
        "demons": demons,
        "total_width": float(cur_x + 180),
    }


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 8-Й МИССИИ
# ==============================================================================
class Mission8Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.hell_bg = load_hell_bg()
        self.player_sprite = load_equipped_speedy_sprite()
        self.face_frames = get_face_scribble_frames()
        self.ak47_img = create_ak47_surface()
        self.demon_sprites = [
            build_demon_surface(0, False),
            build_demon_surface(1, False),
            build_demon_surface(0, True),
        ]

        self.font_huge = load_font(46, bold=True, mono=True)
        self.font_sub  = load_font(21, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        # Фазы: INTRO -> WHITE_FLASH -> HELL_FIGHT -> FLOOR_BREAK -> FALL_OUT -> OUTRO
        # + DEATH_ANIM
        self.phase = "INTRO"

        self.intro_lines: List[Tuple[str, str]] = [
            ("Я... победил его?", "thought"),
            ("Т Ы  Е Г О  У Б И Л.", "scary"),
            ("Я не могу контроллировать себя... Что то внутри меня заставляет их убивать...", "thought"),
            ("Т Ы  П О П Р О С Т У  В Р Е Ш Ь  С Е Б Е.", "scary"),
            ("В  А Д У  О С Т А Л И С Ь  Ч Е Р Т И.", "scary"),
            ("Нет! Я не пойду в ад.", "thought"),
            ("Я  У Б Ь Ю  И Х  В С Е Х.", "scary"),
            ("Я не могу их убить... Я не такой!", "thought"),
            ("В С Е Х  Д О  Е Д И Н О Г О", "scary"),
            ("Я не такой!", "thought"),
            ("С Р А В Н Ю  И Х  С  З Е М Л Е Й", "scary"),
        ]
        self.outro_lines: List[Tuple[str, str]] = [
            ("А Л Ч Н А Я  М Р А З Ь", "scary"),
            ("Как... Зачем я их убил?", "thought"),
            ("О Н И  Т А К И Е  Ж Е  Б Е З Д У Ш Н Ы Е  К А К  И  Т Ы", "scary"),
        ]

        self.cutscene_lines = self.intro_lines
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = self._start_white_flash

        self.white_flash_t = 0.0
        self.phase_timer = 0.0

        # Игрок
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
        self.demons: List[DemonMob] = []
        self.total_demons = 0
        self.bullets: List[Bullet] = []
        self.camera_x = 0.0
        self.platforms_broken = False

        # Атмосферные искры Ада
        self.embers = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(0, INTERNAL_HEIGHT),
             "vy": random.uniform(-65, -25), "sz": random.choice([2, 4, 4])}
            for _ in range(36)
        ]

        self.particles: List[Particle] = []
        self.shards: List[SpriteShard] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        # Смерть во время зачистки (если упал или демон задел)
        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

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
    def _start_white_flash(self):
        self.phase = "WHITE_FLASH"
        self.white_flash_t = 0.0
        self._trigger_shake(0.45, 10.0)

    def _start_hell_fight(self):
        self.phase = "HELL_FIGHT"
        self.level_data = generate_hell_level()
        self.demons = self.level_data["demons"]
        self.total_demons = len(self.demons)
        self.bullets.clear()
        self.particles.clear()
        self.shards.clear()
        self.platforms_broken = False

        sx, sy = self.level_data["start_pos"]
        self.px = sx
        self.py = sy
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.13
        self.jump_buf = 0.0
        self.shoot_cd = 0.0
        self.recoil_t = 0.0
        self.muzzle_t = 0.0
        self.camera_x = 0.0

        self.audio.start_music()

    def _start_floor_break(self):
        self.phase = "FLOOR_BREAK"
        self.phase_timer = 0.0
        self.audio.play("collapse")
        self._trigger_shake(0.55, 12.0)

    def _start_fall_out(self):
        self.phase = "FALL_OUT"
        self.phase_timer = 0.0
        self.platforms_broken = True
        self.pvy = 140.0
        self.audio.stop_music()
        self.audio.play("collapse")
        self._trigger_shake(0.45, 14.0)

        for plat in self.level_data["platforms"]:
            for _ in range(8):
                self.particles.append(Particle(
                    random.uniform(plat.left, plat.right),
                    random.uniform(plat.top, plat.bottom),
                    random.uniform(-160, 160), random.uniform(-140, 40),
                    random.choice([(40, 26, 38), (182, 46, 58), CLR_LAVA, CLR_INK]),
                    1.4, random.uniform(10, 20), gravity=780.0
                ))

    def _start_outro(self):
        self.audio.stop_music()
        self.phase = "OUTRO"
        self.cutscene_lines = self.outro_lines
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        self.cut_next_fn = self._finish_mission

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

                if self.phase in ("INTRO", "OUTRO") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._try_skip_cutscene()

                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    self._start_hell_fight()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase in ("INTRO", "OUTRO"):
                    self._try_skip_cutscene()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        self._start_hell_fight()

    def _try_skip_cutscene(self):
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
        if self.cut_idx >= len(self.cutscene_lines) and self.cut_next_fn:
            self.cut_next_fn()

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.shards = [s for s in self.shards if s.update(dt)]

        for em in self.embers:
            em["y"] += em["vy"] * dt
            if em["y"] < -8:
                em["y"] = INTERNAL_HEIGHT + 8
                em["x"] = random.uniform(0, INTERNAL_WIDTH)

        if self.phase in ("INTRO", "OUTRO"):
            self._update_cutscene(dt)
        elif self.phase == "WHITE_FLASH":
            self.white_flash_t += dt
            if self.white_flash_t >= 0.85:
                self._start_hell_fight()
        elif self.phase == "HELL_FIGHT":
            self._update_hell_fight(dt)
        elif self.phase == "FLOOR_BREAK":
            self.phase_timer += dt
            if self.phase_timer >= 0.55:
                self._start_fall_out()
        elif self.phase == "FALL_OUT":
            self.phase_timer += dt
            self.pvy += BASE_GRAVITY * dt
            self.py += self.pvy * dt
            if self.py > INTERNAL_HEIGHT + 120 or self.phase_timer >= 1.6:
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
            delay = (0.105 if ch != " " else 0.05) if style == "scary" else 0.032
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style == "scary":
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.15, 3.5 + min(6.0, self.cut_char * 0.16))
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "scary":
                self._trigger_shake(0.10, 7.5)
            self.cut_pause += dt
            wait = 1.25 if style == "scary" else 1.45
            if self.cut_pause >= wait:
                self._next_cutscene_line()

    def _update_hell_fight(self, dt: float):
        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.recoil_t > 0:
            self.recoil_t = max(0.0, self.recoil_t - dt)
        if self.muzzle_t > 0:
            self.muzzle_t = max(0.0, self.muzzle_t - dt)

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * BASE_SPEED * 1.05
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
            self.pvy = -BASE_JUMP * 1.04
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px += self.pvx * dt

        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for plat in self.level_data["platforms"]:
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
        for plat in self.level_data["platforms"]:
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

        if self.py > 900.0:
            self._trigger_death()
            return

        # Стрельба из AK-47 (по принципу 3-й миссии)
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

        # Пули -> демоны (3 выстрела -> распад в клочья)
        kept_b: List[Bullet] = []
        for b in self.bullets:
            if not b.update(dt):
                continue
            br = b.get_rect()
            hit = False
            for dm in self.demons:
                if not dm.alive:
                    continue
                if br.colliderect(dm.get_rect()):
                    hit = True
                    dm.hp -= 1
                    dm.hurt_timer = 0.12
                    if dm.hp <= 0:
                        dm.alive = False
                        self.audio.play("shatter")
                        self._trigger_shake(0.14, 5.0)
                        self.shards.extend(build_shatter_shards(
                            self.demon_sprites[0], dm.x + dm.w / 2.0, dm.y + dm.h / 2.0
                        ))
                        for _ in range(18):
                            ang = random.random() * math.pi * 2
                            spd = random.uniform(70, 260)
                            self.particles.append(Particle(
                                dm.x + dm.w / 2.0, dm.y + dm.h / 2.0,
                                math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                                random.choice([CLR_RED, CLR_LAVA, CLR_INK]),
                                0.50, 6.0, gravity=480.0
                            ))
                    else:
                        self.audio.play("mob_hit")
                        for _ in range(6):
                            self.particles.append(Particle(
                                b.x, b.y,
                                random.uniform(-120, 120), random.uniform(-120, 40),
                                random.choice([CLR_LAVA, CLR_RED_HI]), 0.25, 4.0
                            ))
                    break
            if not hit:
                kept_b.append(b)
        self.bullets = kept_b

        p_hit = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        alive_cnt = 0
        for dm in self.demons:
            if not dm.alive:
                continue
            alive_cnt += 1
            dm.update(dt)
            if p_hit.colliderect(dm.get_rect()):
                self._trigger_death()
                return

        if alive_cnt == 0:
            self._start_floor_break()
            return

        target_cam = self.px - 400.0 + self.pvx * 0.28
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

    def _update_death_anim(self, dt: float):
        self.death_timer += dt
        if not self.shattered and self.death_timer >= 1.0:
            self.shattered = True
            self.audio.play("shatter")
            self._trigger_shake(0.30, 11.0)
            self.death_shards = build_shatter_shards(
                self.player_sprite, INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                scale=2, cols=6, rows=8, life=3.0
            )
            for _ in range(30):
                ang = random.random() * math.pi * 2
                spd = random.uniform(80.0, 320.0)
                self.particles.append(Particle(
                    INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0 - 40.0,
                    math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                    random.choice([CLR_RED, CLR_LAVA, CLR_WHITE]),
                    0.65, 6.0, gravity=460.0
                ))

        if self.shattered:
            self.death_shards = [s for s in self.death_shards if s.update(dt)]
            self.restart_hovered = self.restart_btn_rect.collidepoint(self._get_logical_mouse_pos())

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_BLACK)

        ox, oy = 0, 0
        if self.shake_timer > 0.0:
            mag = self.shake_intensity
            ox = int(random.uniform(-mag, mag))
            oy = int(random.uniform(-mag, mag))

        if self.phase in ("INTRO", "OUTRO"):
            self._draw_cutscene(ox, oy)
        elif self.phase == "WHITE_FLASH":
            self._draw_white_flash()
        elif self.phase in ("HELL_FIGHT", "FLOOR_BREAK", "FALL_OUT"):
            self._draw_hell_world(ox, oy)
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
            self.screen.fill(CLR_BLACK)
        self.screen.blit(scaled, (dx, dy))
        pygame.display.flip()

    def _draw_cutscene(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        shown = text[:self.cut_char]

        if style == "scary":
            jx = ox + int(random.uniform(-3, 3))
            jy = oy + int(random.uniform(-3, 3))
            font = self.font_huge if len(text) <= 28 else load_font(30, bold=True, mono=True)
            draw_text(self.canvas, font, shown, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4, max_width=INTERNAL_WIDTH - 80)
        else:
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_THOUGHT,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2),
                      max_width=INTERNAL_WIDTH - 100)

    def _draw_white_flash(self):
        # Экран резко белеет перед появлением в Аду
        k = min(1.0, self.white_flash_t / 0.45)
        v = int(255 * k) if self.white_flash_t < 0.55 else int(255 * (1.0 - (self.white_flash_t - 0.55) / 0.30))
        v = max(0, min(255, v))
        self.canvas.fill((v, v, v))

    def _draw_player_with_mask_and_ak(self, sx: int, sy: int):
        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (sx, sy))

        # Анимированная чёрная фигура-клубок прямо на лице Speedy
        fidx = int(time.time() * 14.0) % len(self.face_frames)
        mask = self.face_frames[fidx]
        jx = int(math.sin(time.time() * 48.0) * 1.5)
        jy = int(math.cos(time.time() * 42.0) * 1.5)
        self.canvas.blit(mask, mask.get_rect(center=(sx + 19 + jx, sy + 14 + jy)))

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

    def _draw_hell_world(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        cam_y = -oy

        bg_off = int(-cam_x * 0.20) % INTERNAL_WIDTH
        self.canvas.blit(self.hell_bg, (bg_off, 0))
        self.canvas.blit(self.hell_bg, (bg_off - INTERNAL_WIDTH if bg_off > 0 else bg_off + INTERNAL_WIDTH, 0))

        for em in self.embers:
            pygame.draw.rect(self.canvas, CLR_LAVA, (int(em["x"]), int(em["y"]), em["sz"], em["sz"]))

        if not self.platforms_broken:
            is_cracking = (self.phase == "FLOOR_BREAK")
            for plat in self.level_data["platforms"]:
                r = pygame.Rect(int(plat.x - cam_x), int(plat.y - cam_y), plat.w, plat.h)
                if is_cracking:
                    r.x += int(math.sin(time.time() * 65.0 + plat.x) * 3)
                if r.right >= -40 and r.left <= INTERNAL_WIDTH + 40:
                    draw_hell_platform(self.canvas, r, crack=is_cracking)

        for dm in self.demons:
            if not dm.alive:
                continue
            dsx = int(dm.x - cam_x)
            dsy = int(dm.y - cam_y)
            if -70 <= dsx <= INTERNAL_WIDTH + 70:
                dsurf = self.demon_sprites[2] if dm.hurt_timer > 0 else self.demon_sprites[int(dm.walk_t) % 2]
                self.canvas.blit(dsurf, (dsx, dsy))

        for sh in self.shards:
            sh.draw(self.canvas, cam_x, cam_y)
        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)
        for b in self.bullets:
            b.draw(self.canvas, cam_x, cam_y)

        self._draw_player_with_mask_and_ak(int(self.px - cam_x), int(self.py - cam_y))

        alive_cnt = sum(1 for d in self.demons if d.alive)
        killed = self.total_demons - alive_cnt
        draw_text(self.canvas, self.font_mono, f"ДЕМОНЫ: {killed} / {self.total_demons}", CLR_RED_HI, pos=(22, 16))

        if self.phase == "FALL_OUT":
            fade = int(min(255, (self.phase_timer / 1.35) * 255))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 8")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission8Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()