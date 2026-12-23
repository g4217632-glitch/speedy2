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
CLR_INK          = (14, 16, 14)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (244, 246, 252)

CLR_RED          = (236, 38, 56)
CLR_RED_DARK     = (110, 12, 24)
CLR_CYAN         = (72, 222, 248)
CLR_PINK         = (255, 64, 186)
CLR_AMBER        = (252, 208, 68)
CLR_JUNGLE_TOP   = (64, 186, 78)
CLR_JUNGLE_HI    = (144, 234, 96)
CLR_JUNGLE_LO    = (32, 118, 52)
CLR_JUNGLE_DIRT  = (116, 78, 50)
CLR_JUNGLE_DARK  = (72, 46, 30)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНОВ / ФОНА ДЖУНГЛЕЙ (МИР 2)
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
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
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


def load_jungle_bg() -> pygame.Surface:
    """Берёт фон Джунглей (bg2.png / bg2.jpg) или тот же процедурный фон Мира 2 из main.py."""
    p = find_file("bg2.png", "bg2.jpg", os.path.join("Assets", "bg2.png"), os.path.join("Assets", "bg2.jpg"))
    if p:
        try:
            return pygame.transform.scale(pygame.image.load(p).convert(), (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    bands = [(14, 42, 34), (18, 62, 42), (26, 84, 48), (38, 108, 56)]
    for y in range(0, INTERNAL_HEIGHT, 8):
        t = y / INTERNAL_HEIGHT
        pos = t * (len(bands) - 1)
        i = min(len(bands) - 2, int(pos))
        f = pos - i
        c = tuple(int(bands[i][k] + (bands[i + 1][k] - bands[i][k]) * f) for k in range(3))
        pygame.draw.rect(surf, c, (0, y, INTERNAL_WIDTH, 8))
    rng = random.Random(102)
    for x in range(0, INTERNAL_WIDTH, 48):
        h = rng.randint(140, 280)
        pygame.draw.rect(surf, (14, 46, 30), (x + 16, INTERNAL_HEIGHT - h, 16, h))
        pygame.draw.rect(surf, (18, 58, 36), (x, INTERNAL_HEIGHT - h - 24, 48, 36))
    return surf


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
              pos: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_BLACK,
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


# ==============================================================================
# АУДИО (SFX + BREAKCORE-ГЛИТЧ)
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

    def _make_wav(self, f0: float, f1: float, dur: float, vol: float = 0.22,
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
        rng = random.Random(1111)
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

    def _make_breakcore_glitch_wav(self) -> bytes:
        """Короткий ломаный breakcore-статтер / Amen-подобный глитч-удар."""
        rate = 22050
        dur = 0.22
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        rng = random.Random(random.randint(1, 9999))
        f_base = rng.choice([90.0, 140.0, 260.0, 520.0])
        phase = 0.0
        slice_n = max(1, n // 4)
        for i in range(n):
            sub_t = (i % slice_n) / slice_n
            freq = f_base * (1.0 + (i // slice_n) * 0.45) * (1.0 - sub_t * 0.5)
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - sub_t) ** 1.6
            w = (1.0 if math.sin(phase) >= 0 else -1.0) * 0.5 + rng.uniform(-1.0, 1.0) * 0.5
            val = int(max(-32767, min(32767, 0.28 * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.022, 0.09, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["tp"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 1020, 0.48, 0.24, True)))
        self.sfx["portal_close"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(840, 70, 0.38, 0.28, True, noise=True)))
        self.sfx["crack"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(190, 46, 0.34, 0.30, False, noise=True)))
        self.sfx["laugh"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(290, 88, 0.55, 0.28, True, noise=True)))
        self.sfx["dissolve"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 110, 0.85, 0.26, False, noise=True)))
        for k in range(3):
            self.sfx[f"bc_{k}"] = pygame.mixer.Sound(io.BytesIO(self._make_breakcore_glitch_wav()))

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
            "sound11m.mp3", os.path.join("Assets", "sound11m.mp3"), os.path.join("Assets", "sounds", "sound11m.mp3"),
            "sound11m.ogg", "sound11m.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.84)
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
# ВИЗУАЛ ДЖУНГЛЕЙ (ПЛАТФОРМЫ МИРА 2), ЧАСТИЦЫ, ПОРТАЛ И АТОМЫ ФОНА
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


def draw_jungle_platform(surface: pygame.Surface, rect: pygame.Rect, crack_level: float = 0.0):
    """Платформа Джунглей (Мир 2 из main.py): трава с зубчиками, кирпичная земля, лианы + трещины."""
    r = pygame.Rect(rect)
    pygame.draw.rect(surface, CLR_INK, r)
    inner = r.inflate(-4, -4)
    if inner.w <= 0 or inner.h <= 0:
        return
    pygame.draw.rect(surface, CLR_JUNGLE_DIRT, inner)
    for y in range(inner.y + 10, inner.bottom, 10):
        pygame.draw.line(surface, CLR_JUNGLE_DARK, (inner.x, y), (inner.right, y), 2)
    for x in range(inner.x + 20, inner.right, 20):
        pygame.draw.line(surface, CLR_JUNGLE_DARK, (x, inner.y + 8), (x, inner.bottom), 2)

    # Зелёная трава сверху + цветы
    pygame.draw.rect(surface, CLR_JUNGLE_TOP, (inner.x, inner.y, inner.w, 8))
    pygame.draw.rect(surface, CLR_JUNGLE_HI, (inner.x, inner.y, inner.w, 3))
    for x in range(inner.x + 6, inner.right - 4, 14):
        pygame.draw.rect(surface, CLR_JUNGLE_LO, (x, inner.y + 8, 4, 4))
    for x in range(inner.x + 18, inner.right - 12, 54):
        pygame.draw.rect(surface, CLR_AMBER, (x, inner.y + 1, 4, 4))

    # Свисающие лианы снизу
    for x in range(inner.x + 22, inner.right - 18, 66):
        pygame.draw.rect(surface, CLR_JUNGLE_LO, (x, r.bottom, 4, 10))
        pygame.draw.rect(surface, CLR_JUNGLE_TOP, (x + 2, r.bottom + 8, 4, 8))

    # Трещины при разрушении уровня
    if crack_level > 0.01:
        n_cr = max(1, int(crack_level * 5))
        step = max(28, inner.w // (n_cr + 1))
        for i in range(1, n_cr + 1):
            cx = inner.x + i * step
            pts = [(cx, inner.y), (cx - 8, inner.y + inner.h // 2), (cx + 7, inner.bottom)]
            pygame.draw.lines(surface, CLR_BLACK, False, pts, 3)
            if crack_level > 0.55:
                pygame.draw.lines(surface, CLR_WHITE, False, pts, 1)


def draw_bw_teleport_beam(surface: pygame.Surface, cx: int, cy: int, progress: float, sprite: pygame.Surface):
    p = max(0.0, min(1.0, progress))
    env = math.sin(p * math.pi)
    bw = max(4, int(56 * env))
    col_s = pygame.Surface((bw + 24, INTERNAL_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(col_s, (16, 16, 20, int(185 * env)), (6, 0, bw + 12, INTERNAL_HEIGHT))
    pygame.draw.rect(col_s, (255, 255, 255, int(220 * env)), (12, 0, bw, INTERNAL_HEIGHT))
    iw = max(2, bw // 3)
    pygame.draw.rect(col_s, (0, 0, 0, int(190 * env)), (12 + (bw - iw) // 2, 0, iw, INTERNAL_HEIGHT))
    surface.blit(col_s, (cx - (bw + 24) // 2, 0))

    ratio = max(0.04, 1.0 - p)
    sw = max(2, int(sprite.get_width() * ratio))
    sh = max(2, int(sprite.get_height() * (1.0 + p * 0.9)))
    sc = pygame.transform.scale(sprite, (sw, sh))
    sc.set_alpha(int(255 * ratio))
    surface.blit(sc, sc.get_rect(center=(cx, cy)))


def generate_jungle_chase_level() -> Dict[str, Any]:
    """Уровень в Джунглях для динамичной погони за убегающим Нуаром."""
    rng = random.Random(11011)
    platforms: List[pygame.Rect] = []
    cur_x = 40
    cur_y = 500
    platforms.append(pygame.Rect(cur_x, cur_y, 380, 36))
    cur_x += 380

    for i in range(18):
        gap = rng.randint(82, 132)
        cur_x += gap
        dy = rng.choice([-50, -25, 0, 25, 50])
        cur_y = max(350, min(555, cur_y + dy))
        pw = rng.randint(200, 320)
        platforms.append(pygame.Rect(cur_x, cur_y, pw, 34))
        cur_x += pw

    # Финальная платформа с порталом Нуара
    cur_x += 88
    end_w = 340
    end_plat = pygame.Rect(cur_x, cur_y, end_w, 38)
    platforms.append(end_plat)
    portal_pos = (float(end_plat.right - 72), float(end_plat.top - 44))
    total_width = float(end_plat.right + 220)

    return {
        "start_pos": (110.0, 500.0 - 48.0),
        "noir_start_x": 360.0,
        "platforms": platforms,
        "portal_pos": portal_pos,
        "total_width": total_width,
    }


def compute_runner_y_on_platforms(x: float, platforms: List[pygame.Rect], h: float = 48.0) -> float:
    """Точно ведёт убегающего Нуара по платформам и по красивой дуге прыжка над разрывами."""
    for i, p in enumerate(platforms):
        if p.left - 8 <= x <= p.right + 8:
            return float(p.top) - h
        if i < len(platforms) - 1:
            nxt = platforms[i + 1]
            if p.right < x < nxt.left:
                span = max(1.0, float(nxt.left - p.right))
                u = (x - p.right) / span
                y_lin = p.top + (nxt.top - p.top) * u
                arc = 4.0 * u * (1.0 - u) * 76.0
                return float(y_lin - arc - h)
    return float(platforms[-1].top) - h


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 11-Й МИССИИ
# ==============================================================================
class Mission11Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.jungle_bg = load_jungle_bg()
        self.player_sprite = load_equipped_speedy_sprite()
        self.noir_sprite = load_noir_sprite()

        self.font_huge = load_font(52, bold=True, mono=True)
        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)

        # Фазы:
        # INTRO -> DARK_PORTAL_TP -> JUNGLE_CHASE -> NOIR_ESCAPE_PORTAL
        # -> CRACKING -> BREAKCORE -> BG_DISSOLVE -> WHITE_OUTRO
        self.phase = "INTRO"

        self.intro_lines = [
            "Теперь Speedy знает, из-за кого Измерения были разрушены.",
            "Нужно срочно идти за ним!",
        ]
        self.outro_lines = [
            ("Нравится?", "black"),
            ("АХАХХАХАХАХАХАХАХАХХА", "laugh"),
            ("Почему ты такой грустный?) Мне вот весело! Может, музыки?", "black"),
            ("АХАХХАХАХАХАХАХВАХПХАПХАПХ", "laugh"),
        ]

        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0

        # Сцена 1: Speedy стоит на конце Чёрного Мира и телепортируется за Нуаром
        self.tp_stage = "stand"  # stand -> walk -> beam
        self.tp_t = 0.0
        self.c1_px = 520.0
        self.c1_portal_x = 760.0
        self.c1_bugs = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(20, INTERNAL_HEIGHT - 20),
             "ph": random.uniform(0, 6.28), "sz": random.choice([2, 3])}
            for _ in range(52)
        ]

        # Сцена 2: Погоня в Джунглях
        self.level_data: Dict[str, Any] = {}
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
        self.respawn_pos = (110.0, 440.0)
        self.camera_x = 0.0

        self.noir_x = 360.0
        self.noir_y = 452.0
        self.noir_started = False
        self.noir_trail: List[Dict[str, Any]] = []
        self.noir_gone = False

        self.portal_scale = 1.0  # 1 -> 0 когда портал закрывается
        self.portal_tp_t = 0.0

        # Разрушение, breakcore и распад фона в атомы
        self.phase_timer = 0.0
        self.crack_level = 0.0
        self.bc_sound_t = 0.0
        self.bc_slices: List[Dict[str, Any]] = []
        self.bc_invert = False
        self.bg_atoms: List[Dict[str, Any]] = []
        self.leaves = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(0, INTERNAL_HEIGHT),
             "ph": random.uniform(0, 6.28)}
            for _ in range(28)
        ]

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    def _trigger_shake(self, dur: float, intensity: float):
        self.shake_timer = max(self.shake_timer, dur)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _start_dark_portal_tp(self):
        self.phase = "DARK_PORTAL_TP"
        self.tp_stage = "stand"
        self.tp_t = 0.0
        self.c1_px = 540.0
        self.c1_portal_x = 760.0

    def _start_jungle_chase(self):
        self.phase = "JUNGLE_CHASE"
        self.level_data = generate_jungle_chase_level()
        sx, sy = self.level_data["start_pos"]
        self.px = sx
        self.py = sy
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.13
        self.jump_buf = 0.0
        self.respawn_pos = (sx, sy)
        self.camera_x = 0.0

        self.noir_x = self.level_data["noir_start_x"]
        self.noir_y = compute_runner_y_on_platforms(self.noir_x, self.level_data["platforms"])
        self.noir_started = False
        self.noir_gone = False
        self.noir_trail.clear()
        self.portal_scale = 1.0
        self.crack_level = 0.0
        self.particles.clear()
        self.audio.start_music()

    def _start_noir_escape_portal(self):
        self.phase = "NOIR_ESCAPE_PORTAL"
        self.portal_tp_t = 0.0
        self.audio.play("tp")
        self._trigger_shake(0.22, 6.0)

    def _start_cracking(self):
        self.phase = "CRACKING"
        self.phase_timer = 0.0
        self.crack_level = 0.0
        self.audio.stop_music()
        self.audio.play("crack")
        self._trigger_shake(0.65, 8.0)

    def _start_breakcore(self):
        self.phase = "BREAKCORE"
        self.phase_timer = 0.0
        self.bc_sound_t = 0.0
        self.bc_slices.clear()
        self.bc_invert = False

    def _start_bg_dissolve(self):
        self.phase = "BG_DISSOLVE"
        self.phase_timer = 0.0
        self.audio.play("dissolve")
        self._trigger_shake(0.45, 10.0)

        # Захватываем текущий фон Джунглей в сетку атомов, чтобы он реально рассыпался в атомы в белый фон!
        self.bg_atoms = []
        step = 20
        bg_off = int(-self.camera_x * 0.20) % INTERNAL_WIDTH
        snap = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        snap.blit(self.jungle_bg, (bg_off, 0))
        snap.blit(self.jungle_bg, (bg_off - INTERNAL_WIDTH if bg_off > 0 else bg_off + INTERNAL_WIDTH, 0))

        rng = random.Random(1199)
        for y in range(0, INTERNAL_HEIGHT, step):
            for x in range(0, INTERNAL_WIDTH, step):
                col = snap.get_at((min(INTERNAL_WIDTH - 1, x + step // 2), min(INTERNAL_HEIGHT - 1, y + step // 2)))
                self.bg_atoms.append({
                    "x": float(x),
                    "y": float(y),
                    "vx": rng.uniform(-240.0, 240.0),
                    "vy": rng.uniform(-340.0, -40.0),
                    "col": (col.r, col.g, col.b),
                    "thresh": rng.uniform(0.0, 0.72),
                    "detached": False,
                    "life": 1.0,
                    "sz": step,
                })

    def _start_white_outro(self):
        self.phase = "WHITE_OUTRO"
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.px = INTERNAL_WIDTH / 2.0 - self.pw / 2.0
        self.py = 590.0 - self.ph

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
                if self.phase == "INTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_intro()
                elif self.phase == "WHITE_OUTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._try_advance_outro()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "INTRO":
                    self._advance_intro()
                elif self.phase == "WHITE_OUTRO":
                    self._try_advance_outro()

    def _advance_intro(self):
        if self.dlg_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.intro_lines):
                self._start_dark_portal_tp()

    def _try_advance_outro(self):
        if self.dlg_idx >= len(self.outro_lines):
            return
        txt, style = self.outro_lines[self.dlg_idx]
        if style == "laugh" and self.dlg_char < len(txt):
            return
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.outro_lines):
                self.completed = True
                self.running = False

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase == "INTRO":
            self._update_intro(dt)
        elif self.phase == "DARK_PORTAL_TP":
            self._update_dark_portal_tp(dt)
        elif self.phase == "JUNGLE_CHASE":
            self._update_jungle_chase(dt)
        elif self.phase == "NOIR_ESCAPE_PORTAL":
            self._update_noir_escape_portal(dt)
        elif self.phase == "CRACKING":
            self._update_cracking(dt)
        elif self.phase == "BREAKCORE":
            self._update_breakcore(dt)
        elif self.phase == "BG_DISSOLVE":
            self._update_bg_dissolve(dt)
        elif self.phase == "WHITE_OUTRO":
            self._update_white_outro(dt)

    def _update_intro(self, dt: float):
        if self.dlg_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.032:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.dlg_pause += dt
            if self.dlg_pause >= 1.6:
                self._advance_intro()

    def _update_dark_portal_tp(self, dt: float):
        self.tp_t += dt
        for b in self.c1_bugs:
            b["ph"] += dt * 2.4
        if self.tp_stage == "stand":
            if self.tp_t >= 0.65:
                self.tp_stage = "walk"
                self.tp_t = 0.0
        elif self.tp_stage == "walk":
            self.c1_px += 260.0 * dt
            if self.c1_px >= self.c1_portal_x - 19.0:
                self.c1_px = self.c1_portal_x - 19.0
                self.tp_stage = "beam"
                self.tp_t = 0.0
                self.audio.play("tp")
                self._trigger_shake(0.22, 6.0)
        elif self.tp_stage == "beam":
            if self.tp_t >= 0.85:
                self._start_jungle_chase()

    def _move_player_on_jungle(self, dt: float):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * (BASE_SPEED * 1.28)
        rate = BASE_ACCEL * 1.3 if move_axis != 0 else BASE_ACCEL * 1.6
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
            self.pvy = -BASE_JUMP * 1.05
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
                    self.respawn_pos = (max(float(plat.left) + 20.0, self.px - 20.0), float(plat.top) - self.ph)
                    if not was_ground:
                        self.audio.play("land")
                elif self.pvy < 0:
                    self.py = float(plat.bottom)
                    self.pvy = 0.0
                pr.y = int(self.py)

        if self.py > 900.0:
            self.px, self.py = self.respawn_pos
            self.pvx, self.pvy = 0.0, 0.0

    def _update_jungle_chase(self, dt: float):
        for lf in self.leaves:
            lf["ph"] += dt * 3.0
            lf["x"] = (lf["x"] + (math.sin(lf["ph"]) * 24.0 - 16.0) * dt) % INTERNAL_WIDTH
            lf["y"] = (lf["y"] + 28.0 * dt) % INTERNAL_HEIGHT

        self._move_player_on_jungle(dt)

        # Нуар убегает вперёд по платформам — Speedy НЕ может его поймать!
        portal_x = self.level_data["portal_pos"][0]
        if self.px > 140.0:
            self.noir_started = True

        if self.noir_started and not self.noir_gone:
            gap = self.noir_x - self.px
            # Резиновое убегание: всегда остаётся недосягаемым впереди, но в поле зрения
            if gap < 220.0:
                noir_spd = BASE_SPEED * 1.68
            elif gap > 500.0:
                noir_spd = BASE_SPEED * 0.72
            else:
                noir_spd = BASE_SPEED * 1.28

            # Перед самым порталом чуть притормаживает, если игрок ещё далеко, чтобы игрок увидел телепорт
            if self.noir_x > portal_x - 120.0 and (portal_x - self.px) > 740.0:
                noir_spd = min(noir_spd, 40.0)

            self.noir_x = min(portal_x, self.noir_x + noir_spd * dt)
            self.noir_y = compute_runner_y_on_platforms(self.noir_x, self.level_data["platforms"])

            if random.random() < 0.45:
                self.noir_trail.append({"x": self.noir_x, "y": self.noir_y, "life": 0.18})

            if self.noir_x >= portal_x - 4.0 and (portal_x - self.px) <= 740.0:
                self._start_noir_escape_portal()
                return

        self.noir_trail = [t for t in self.noir_trail if self._tick_trail(t, dt)]

        target_cam = self.px - 360.0 + self.pvx * 0.28
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.5)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

    def _tick_trail(self, t: Dict[str, Any], dt: float) -> bool:
        t["life"] -= dt
        return t["life"] > 0

    def _update_noir_escape_portal(self, dt: float):
        self._move_player_on_jungle(dt)
        self.portal_tp_t += dt

        # 0..0.75: Нуар телепортируется; 0.75..1.35: портал с треском закрывается!
        if self.portal_tp_t >= 0.75 and not self.noir_gone:
            self.noir_gone = True
            self.audio.play("portal_close")
            self._trigger_shake(0.28, 8.0)
            px, py = self.level_data["portal_pos"]
            for _ in range(34):
                ang = random.random() * math.pi * 2
                spd = random.uniform(80, 320)
                self.particles.append(Particle(
                    px, py, math.cos(ang) * spd, math.sin(ang) * spd,
                    random.choice([CLR_WHITE, CLR_BLACK, (140, 140, 155)]), 0.55, 5.0
                ))

        if self.noir_gone:
            self.portal_scale = max(0.0, 1.0 - (self.portal_tp_t - 0.75) / 0.55)

        target_cam = self.level_data["portal_pos"][0] - INTERNAL_WIDTH * 0.72
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 4.0)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

        if self.portal_tp_t >= 1.45:
            self._start_cracking()

    def _update_cracking(self, dt: float):
        self.phase_timer += dt
        self.crack_level = min(1.0, self.phase_timer / 1.15)
        self._trigger_shake(0.10, 3.0 + self.crack_level * 6.0)
        if random.random() < 0.45:
            p = random.choice(self.level_data["platforms"][-4:])
            self.particles.append(Particle(
                random.uniform(p.left, p.right), float(p.bottom),
                random.uniform(-60, 60), random.uniform(40, 140),
                random.choice([CLR_JUNGLE_DIRT, CLR_JUNGLE_TOP, CLR_BLACK]),
                0.55, 6.0, gravity=480.0
            ))
        if self.phase_timer >= 1.25:
            self._start_breakcore()

    def _update_breakcore(self, dt: float):
        self.phase_timer += dt
        self.bc_sound_t -= dt
        if self.bc_sound_t <= 0:
            self.bc_sound_t = random.choice([0.07, 0.11, 0.14, 0.06, 0.18])
            self.audio.play(f"bc_{random.randrange(3)}")
            self.bc_invert = (random.random() < 0.35)
            self._trigger_shake(0.10, random.uniform(8.0, 18.0))
            self.bc_slices = [
                {
                    "y": random.randint(0, INTERNAL_HEIGHT - 40),
                    "h": random.choice([12, 24, 40, 68]),
                    "dx": random.randint(-95, 95),
                    "tint": random.choice([None, (255, 40, 120, 95), (60, 240, 255, 85), (255, 255, 255, 130), (0, 0, 0, 150)]),
                }
                for _ in range(random.randint(8, 16))
            ]

        if self.phase_timer >= 2.25:
            self._start_bg_dissolve()

    def _update_bg_dissolve(self, dt: float):
        self.phase_timer += dt
        prog = min(1.0, self.phase_timer / 1.55)
        for a in self.bg_atoms:
            if not a["detached"] and prog >= a["thresh"]:
                a["detached"] = True
            if a["detached"]:
                a["x"] += a["vx"] * dt
                a["y"] += a["vy"] * dt
                a["life"] -= dt * 1.35
        if self.phase_timer >= 2.05:
            self._start_white_outro()

    def _update_white_outro(self, dt: float):
        if self.dlg_idx >= len(self.outro_lines):
            return
        txt, style = self.outro_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            delay = 0.022 if style == "laugh" else 0.036
            if self.dlg_timer >= delay:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if style == "laugh":
                    if self.dlg_char == 1:
                        self.audio.play("laugh")
                    self._trigger_shake(0.14, 11.0)
                elif self.dlg_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "laugh":
                self._trigger_shake(0.10, 12.0)
            self.dlg_pause += dt
            wait = 1.55 if style == "laugh" else 1.75
            if self.dlg_pause >= wait:
                self._try_advance_outro()

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_BLACK)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "INTRO":
            self._draw_intro()
        elif self.phase == "DARK_PORTAL_TP":
            self._draw_dark_portal_tp(ox, oy)
        elif self.phase in ("JUNGLE_CHASE", "NOIR_ESCAPE_PORTAL", "CRACKING", "BREAKCORE"):
            self._draw_jungle_scene(ox, oy)
        elif self.phase == "BG_DISSOLVE":
            self._draw_bg_dissolve(ox, oy)
        elif self.phase == "WHITE_OUTRO":
            self._draw_white_outro(ox, oy)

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

    def _draw_intro(self):
        self.canvas.fill(CLR_BLACK)
        if self.dlg_idx >= len(self.intro_lines):
            return
        shown = self.intro_lines[self.dlg_idx][:self.dlg_char]
        lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 160)
        lh = self.font_head.get_height() + 10
        sy = INTERNAL_HEIGHT // 2 - (len(lines) * lh) // 2
        for i, ln in enumerate(lines):
            draw_text(self.canvas, self.font_head, ln, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, sy + i * lh + lh // 2))

    def _draw_dark_portal_tp(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        for b in self.c1_bugs:
            a = int(16 + (0.5 + 0.5 * math.sin(b["ph"])) ** 2 * 78)
            bs = pygame.Surface((b["sz"], b["sz"]), pygame.SRCALPHA)
            bs.fill((255, 255, 255, a))
            self.canvas.blit(bs, (int(b["x"]), int(b["y"])))

        # Конец уровня Чёрного Мира (финишная платформа + портал)
        plat = pygame.Rect(420 + ox, 480 + oy, 440, 34)
        pygame.draw.rect(self.canvas, CLR_WHITE, plat, 2)
        pygame.draw.rect(self.canvas, (20, 20, 26), plat.inflate(-4, -4))
        pygame.draw.rect(self.canvas, CLR_WHITE, (plat.x + 2, plat.y + 2, plat.w - 4, 4))

        px = int(self.c1_portal_x + ox)
        py = 480 - 44 + oy
        pygame.draw.rect(self.canvas, CLR_WHITE, (px - 24, py - 38, 48, 82), 3)
        ps = pygame.Surface((40, 74), pygame.SRCALPHA)
        ps.fill((255, 255, 255, 85))
        self.canvas.blit(ps, (px - 20, py - 34))

        sy = 480 - 48 + oy
        if self.tp_stage in ("stand", "walk"):
            self.canvas.blit(self.player_sprite, (int(self.c1_px + ox), sy))
        else:
            draw_bw_teleport_beam(self.canvas, int(self.c1_px + 19 + ox), sy + 24, self.tp_t / 0.85, self.player_sprite)

    def _draw_jungle_scene(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        cam_y = -oy

        bg_off = int(-cam_x * 0.20) % INTERNAL_WIDTH
        self.canvas.blit(self.jungle_bg, (bg_off, 0))
        self.canvas.blit(self.jungle_bg, (bg_off - INTERNAL_WIDTH if bg_off > 0 else bg_off + INTERNAL_WIDTH, 0))

        for lf in self.leaves:
            pygame.draw.rect(self.canvas, CLR_JUNGLE_HI, (int(lf["x"]), int(lf["y"]), 4, 4))

        # Платформы Джунглей (с трещинами на этапе CRACKING / BREAKCORE)
        for plat in self.level_data["platforms"]:
            r = pygame.Rect(int(plat.x - cam_x), int(plat.y - cam_y), plat.w, plat.h)
            if self.phase in ("CRACKING", "BREAKCORE"):
                r.x += int(math.sin(time.time() * 62.0 + plat.x) * (4 if self.phase == "CRACKING" else 12))
            if r.right >= -60 and r.left <= INTERNAL_WIDTH + 60:
                draw_jungle_platform(self.canvas, r, crack_level=self.crack_level)

        # Портал Нуара в конце уровня
        port_x, port_y = self.level_data["portal_pos"]
        psx, psy = int(port_x - cam_x), int(port_y - cam_y)
        if self.portal_scale > 0.02 and -100 <= psx <= INTERNAL_WIDTH + 100:
            pw = max(2, int(48 * self.portal_scale))
            ph = max(4, int(86 * self.portal_scale))
            pr = pygame.Rect(psx - pw // 2, psy - ph // 2, pw, ph)
            pygame.draw.rect(self.canvas, CLR_BLACK, pr.inflate(8, 8))
            pygame.draw.rect(self.canvas, CLR_WHITE, pr, 3)
            inner = pygame.Surface((max(1, pw - 6), max(1, ph - 6)), pygame.SRCALPHA)
            inner.fill((255, 255, 255, 115))
            self.canvas.blit(inner, (pr.x + 3, pr.y + 3))

        # Шлейф и сам убегающий Нуар
        for tr in self.noir_trail:
            ts = self.noir_sprite.copy()
            ts.set_alpha(int(120 * (tr["life"] / 0.18)))
            self.canvas.blit(ts, (int(tr["x"] - cam_x), int(tr["y"] - cam_y)))

        if not self.noir_gone:
            nsx, nsy = int(self.noir_x - cam_x), int(self.noir_y - cam_y)
            if self.phase == "NOIR_ESCAPE_PORTAL":
                draw_bw_teleport_beam(self.canvas, nsx + 19, nsy + 24, min(1.0, self.portal_tp_t / 0.75), self.noir_sprite)
            elif -80 <= nsx <= INTERNAL_WIDTH + 80:
                self.canvas.blit(self.noir_sprite, (nsx, nsy))

        # Игрок Speedy
        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        self.canvas.blit(sp, (int(self.px - cam_x), int(self.py - cam_y)))

        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)

        # BREAKCORE-глитч поверх сцены: рваные сдвиги полос, цветовые вспышки и стробо-инверсия!
        if self.phase == "BREAKCORE":
            snap = self.canvas.copy()
            if self.bc_invert:
                inv = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
                inv.fill(CLR_WHITE)
                inv.blit(snap, (0, 0), special_flags=pygame.BLEND_SUB)
                self.canvas.blit(inv, (0, 0))
            for sl in self.bc_slices:
                y, h, dx = sl["y"], sl["h"], sl["dx"]
                self.canvas.blit(snap, (dx, y), (0, y, INTERNAL_WIDTH, h))
                if sl["tint"] is not None:
                    ts = pygame.Surface((INTERNAL_WIDTH, h), pygame.SRCALPHA)
                    ts.fill(sl["tint"])
                    self.canvas.blit(ts, (0, y))

    def _draw_bg_dissolve(self, ox: int, oy: int):
        # За рассыпающимися атомами фона Джунглей открывается ЧИСТО БЕЛЫЙ ФОН!
        self.canvas.fill(CLR_WHITE)
        pygame.draw.rect(self.canvas, CLR_INK, (0, 590 + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (232, 234, 240), (0, 596 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        for a in self.bg_atoms:
            if a["life"] <= 0.04:
                continue
            sz = max(2, int(a["sz"] * max(0.25, a["life"])))
            pygame.draw.rect(self.canvas, a["col"], (int(a["x"] + ox), int(a["y"] + oy), sz, sz))

        self.canvas.blit(self.player_sprite, (int(INTERNAL_WIDTH / 2 - 19 + ox), int(590 - 48 + oy)))

    def _draw_white_outro(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)
        pygame.draw.rect(self.canvas, CLR_INK, (0, 590 + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (232, 234, 240), (0, 596 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

        if self.dlg_idx < len(self.outro_lines):
            txt, style = self.outro_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            if style == "laugh":
                # Во весь экран!
                f_big = load_font(54, bold=True, mono=True)
                for row in range(0, INTERNAL_HEIGHT, 64):
                    jx = ox + int(random.uniform(-10, 10))
                    jy = oy + int(random.uniform(-6, 6))
                    shift = (row // 64 * 4) % max(1, len(shown))
                    row_txt = (shown[shift:] + shown[:shift]) if shown else ""
                    col = CLR_RED if (row // 64) % 2 == 0 else CLR_BLACK
                    draw_text(self.canvas, f_big, row_txt, col, pos=(-20 + jx, row + jy), shadow_col=None)
            else:
                lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 160)
                lh = self.font_head.get_height() + 8
                sy = 190 - (len(lines) * lh) // 2
                for i, ln in enumerate(lines):
                    draw_text(self.canvas, self.font_head, ln, CLR_BLACK,
                              center=(INTERNAL_WIDTH // 2, sy + i * lh + lh // 2), shadow_col=None)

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 11")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission11Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()