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
CLR_INK          = (10, 10, 14)
CLR_WHITE        = (252, 252, 254)
CLR_GRAY_HI      = (212, 216, 224)
CLR_GRAY         = (92, 96, 108)
CLR_GRAY_DARK    = (24, 24, 30)
CLR_TEXT_PRIMARY = (244, 246, 252)
CLR_CYAN         = (72, 218, 248)
CLR_AMBER        = (252, 198, 56)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНОВ (SPEEDY + ЧЁРНЫЙ НУАР)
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
    """Загружает nuarspeedy.png (Чёрный Нуар) или создаёт процедурный нуарный скин."""
    for cand in ("nuarspeedy.png", "Nuarspeedy.png", "nuarspeedy.jpg", "noir.png"):
        loaded = _load_sprite(cand)
        if loaded is not None:
            return loaded

    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_WHITE, (2, 1, 15, 22))
    pygame.draw.rect(small, CLR_BLACK, (3, 2, 13, 20))
    pygame.draw.rect(small, (38, 38, 46), (4, 3, 11, 4))
    # Пронзительные белые глаза Нуара
    pygame.draw.rect(small, CLR_WHITE, (6, 7, 3, 2))
    pygame.draw.rect(small, CLR_WHITE, (11, 7, 3, 2))
    pygame.draw.rect(small, (180, 184, 196), (4, 14, 11, 2))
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
              pos: Tuple[int, int] = None, shadow_col: Optional[Tuple[int, int, int]] = CLR_BLACK,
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
        rng = random.Random(1010)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.35
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.65 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.35
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.022, 0.09, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["checkpoint"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 880, 0.20, 0.22, True)))
        self.sfx["crumble"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 65, 0.14, 0.20, False)))
        self.sfx["death"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(300, 75, 0.22, 0.24, True)))
        self.sfx["tp_bw"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(220, 980, 0.50, 0.24, True)))
        self.sfx["morph"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 640, 0.65, 0.28, True, noise=True)))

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
            "sound10m.mp3", os.path.join("Assets", "sound10m.mp3"), os.path.join("Assets", "sounds", "sound10m.mp3"),
            "sound10m.ogg", "sound10m.wav",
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
# ЧАСТИЦЫ, ЧЁРНЫЙ МИР СО СВЕРЧКАМИ И ГЕНЕРАТОР ДОЛГОГО УРОВНЯ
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


class BlackFirefliesBackground:
    """Полностью чёрный фон с едва блестящими белыми сверчками."""
    def __init__(self):
        self.bugs: List[Dict[str, Any]] = []
        for _ in range(72):
            self.bugs.append({
                "x": random.uniform(0, INTERNAL_WIDTH),
                "y": random.uniform(16, INTERNAL_HEIGHT - 16),
                "vx": random.uniform(-16.0, 16.0),
                "vy": random.uniform(-10.0, 10.0),
                "phase": random.uniform(0.0, math.pi * 2.0),
                "freq": random.uniform(1.2, 3.4),
                "sz": random.choice([2, 2, 3]),
                "depth": random.uniform(0.10, 0.32),
            })

    def update(self, dt: float):
        for b in self.bugs:
            b["phase"] += dt * b["freq"]
            b["x"] = (b["x"] + b["vx"] * dt) % INTERNAL_WIDTH
            b["y"] = (b["y"] + (b["vy"] + math.sin(b["phase"]) * 6.0) * dt) % INTERNAL_HEIGHT

    def draw(self, surface: pygame.Surface, cam_x: float = 0.0):
        surface.fill(CLR_BLACK)
        for b in self.bugs:
            # Едва заметное мягкое мерцание
            glow = 0.5 + 0.5 * math.sin(b["phase"])
            a = int(14 + (glow ** 2.2) * 86)
            if a < 18:
                continue
            sx = int((b["x"] - cam_x * b["depth"]) % INTERNAL_WIDTH)
            sy = int(b["y"])
            sz = b["sz"]
            bs = pygame.Surface((sz + 4, sz + 4), pygame.SRCALPHA)
            bs.fill((255, 255, 255, a // 3))
            pygame.draw.rect(bs, (255, 255, 255, a), (2, 2, sz, sz))
            surface.blit(bs, (sx - 2, sy - 2))


def draw_dark_platform(surface: pygame.Surface, rect: pygame.Rect, p_type: str, touch_t: float = 0.0):
    """Минималистичная чёрно-белая платформа Чёрного Мира."""
    r = pygame.Rect(rect)
    if p_type == "crumble":
        edge = CLR_WHITE if int(touch_t * 14) % 2 == 0 else CLR_GRAY
        pygame.draw.rect(surface, edge, r, 2)
        pygame.draw.rect(surface, (18, 18, 24), r.inflate(-4, -4))
        if touch_t > 0.05:
            cx = r.centerx
            pygame.draw.line(surface, CLR_WHITE, (cx, r.top), (cx + 5, r.bottom), 2)
    elif p_type == "finish":
        pygame.draw.rect(surface, CLR_WHITE, r, 2)
        pygame.draw.rect(surface, (20, 20, 26), r.inflate(-4, -4))
        pygame.draw.rect(surface, CLR_WHITE, (r.x + 2, r.y + 2, r.w - 4, 4))
    else:
        pygame.draw.rect(surface, CLR_GRAY if p_type == "normal" else CLR_WHITE, r, 1)
        pygame.draw.rect(surface, (14, 14, 18), r.inflate(-2, -2))
        pygame.draw.rect(surface, CLR_GRAY_HI if p_type == "normal" else CLR_WHITE, (r.x + 1, r.y + 1, r.w - 2, 3))


def draw_dark_spikes(surface: pygame.Surface, rect: pygame.Rect):
    tooth_w = 14
    count = max(1, rect.w // tooth_w)
    step = rect.w / count
    for i in range(count):
        x0 = rect.x + int(i * step)
        x1 = rect.x + int((i + 1) * step)
        xm = (x0 + x1) // 2
        pts = [(x0, rect.bottom), (x1, rect.bottom), (xm, rect.top)]
        pygame.draw.polygon(surface, (24, 24, 30), pts)
        pygame.draw.polygon(surface, CLR_WHITE, pts, 2)


def draw_bw_aura(surface: pygame.Surface, cx: int, cy: int, t: float, intensity: float = 1.0):
    """Чёрно-белая пульсирующая аура клона и Нуара."""
    for k in range(3):
        rad = int((34 + k * 14 + math.sin(t * 9.0 + k) * 6) * intensity)
        if rad <= 4:
            continue
        col = (255, 255, 255, int((155 - k * 38) * intensity)) if k % 2 == 0 else (20, 20, 24, int(190 * intensity))
        s = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(s, col, (rad + 6, rad + 6), rad, 4 if k == 0 else 3)
        surface.blit(s, (cx - rad - 6, cy - rad - 6))


def draw_bw_teleport_beam(surface: pygame.Surface, cx: int, cy: int, progress: float,
                          sprite_from: pygame.Surface, sprite_to: Optional[pygame.Surface] = None):
    """Чёрно-белая анимация телепортации (или превращения клона в Нуара)."""
    p = max(0.0, min(1.0, progress))
    beam_env = math.sin(p * math.pi)
    bw = max(4, int(58 * beam_env))
    col_s = pygame.Surface((bw + 24, INTERNAL_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(col_s, (16, 16, 20, int(185 * beam_env)), (6, 0, bw + 12, INTERNAL_HEIGHT))
    pygame.draw.rect(col_s, (255, 255, 255, int(215 * beam_env)), (12, 0, bw, INTERNAL_HEIGHT))
    inner_w = max(2, bw // 3)
    pygame.draw.rect(col_s, (0, 0, 0, int(190 * beam_env)), (12 + (bw - inner_w) // 2, 0, inner_w, INTERNAL_HEIGHT))
    surface.blit(col_s, (cx - (bw + 24) // 2, 0))

    if sprite_to is None:
        # Исчезновение в телепорте
        ratio = max(0.04, 1.0 - p)
        sw = max(2, int(sprite_from.get_width() * ratio))
        sh = max(2, int(sprite_from.get_height() * (1.0 + p * 0.9)))
        sc = pygame.transform.scale(sprite_from, (sw, sh))
        sc.set_alpha(int(255 * ratio))
        surface.blit(sc, sc.get_rect(center=(cx, cy)))
    else:
        # Первая половина: клон сжимается; вторая половина: проявляется Нуар!
        if p < 0.5:
            u = 1.0 - (p / 0.5)
            sp = sprite_from
        else:
            u = (p - 0.5) / 0.5
            sp = sprite_to
        u = max(0.05, min(1.0, u))
        sw = max(2, int(sp.get_width() * u))
        sh = max(2, int(sp.get_height() * (1.0 + (1.0 - u) * 0.85)))
        sc = pygame.transform.scale(sp, (sw, sh))
        sc.set_alpha(int(255 * u))
        surface.blit(sc, sc.get_rect(center=(cx, cy)))


def generate_long_dark_level() -> Dict[str, Any]:
    """Долгий уровень в Чёрном Мире; последние 4 платформы после триггера спокойные."""
    rng = random.Random(101010)
    platforms: List[Dict[str, Any]] = []
    hazards: List[pygame.Rect] = []
    checkpoints: List[Tuple[float, float]] = []

    cur_x = 60.0
    cur_y = 500.0
    platforms.append({"rect": [cur_x, cur_y, 200.0, 30.0], "type": "safe"})
    start_pos = (cur_x + 55.0, cur_y - 48.0)
    cur_x += 200.0

    # Основная долгая часть уровня (30 платформ + чекпоинты каждые 8 платформ)
    main_count = 30
    for i in range(main_count):
        if i in (7, 15, 23):
            cur_x += 82.0
            chk_w = 130.0
            platforms.append({"rect": [cur_x, cur_y, chk_w, 30.0], "type": "safe"})
            checkpoints.append((cur_x + chk_w / 2.0, cur_y - 42.0))
            cur_x += chk_w
            continue

        sec = rng.choice(["normal", "normal", "spiked", "crumble", "step"])
        if sec == "crumble":
            cur_x += rng.uniform(72.0, 96.0)
            cur_y = max(350.0, min(555.0, cur_y + rng.uniform(-35.0, 30.0)))
            pw = 88.0
            platforms.append({
                "rect": [cur_x, cur_y, pw, 24.0],
                "type": "crumble",
                "touch_timer": 0.0,
                "crumbled": False,
                "regen_timer": 0.0,
            })
            cur_x += pw
        elif sec == "spiked":
            cur_x += rng.uniform(76.0, 108.0)
            cur_y = max(360.0, min(550.0, cur_y + rng.uniform(-35.0, 35.0)))
            pw = rng.uniform(185.0, 245.0)
            platforms.append({"rect": [cur_x, cur_y, pw, 28.0], "type": "normal"})
            sw = rng.uniform(34.0, 54.0)
            hazards.append(pygame.Rect(int(cur_x + pw * 0.5 - sw * 0.5), int(cur_y - 18.0), int(sw), 18))
            cur_x += pw
        elif sec == "step":
            cur_x += rng.uniform(70.0, 98.0)
            cur_y = max(330.0, min(560.0, cur_y + rng.choice([-55.0, 45.0])))
            pw = rng.uniform(115.0, 155.0)
            platforms.append({"rect": [cur_x, cur_y, pw, 26.0], "type": "normal"})
            cur_x += pw
        else:
            cur_x += rng.uniform(76.0, 120.0)
            cur_y = max(350.0, min(555.0, cur_y + rng.uniform(-45.0, 45.0)))
            pw = rng.uniform(140.0, 220.0)
            platforms.append({"rect": [cur_x, cur_y, pw, 28.0], "type": "normal"})
            cur_x += pw

    # Платформа-триггер ровно за 4 платформы до финиша (сохраняем как чекпоинт)
    cur_x += 80.0
    cur_y = 480.0
    trigger_idx = len(platforms)
    platforms.append({"rect": [cur_x, cur_y, 170.0, 30.0], "type": "safe"})
    checkpoints.append((cur_x + 85.0, cur_y - 42.0))
    cur_x += 170.0

    # 3 спокойные платформы перед финишной
    for _ in range(3):
        cur_x += 82.0
        platforms.append({"rect": [cur_x, cur_y, 150.0, 28.0], "type": "normal"})
        cur_x += 150.0

    # 4-я (последняя) — финишная платформа, на которой клон превращается в Нуара и уходит!
    cur_x += 82.0
    end_w = 340.0
    platforms.append({"rect": [cur_x, cur_y, end_w, 34.0], "type": "finish"})
    noir_pos = (cur_x + 135.0, cur_y - 48.0)
    finish_pos = (cur_x + end_w - 65.0, cur_y - 46.0)
    total_width = cur_x + end_w + 260.0

    return {
        "start_pos": start_pos,
        "platforms": platforms,
        "hazards": hazards,
        "checkpoints": checkpoints,
        "trigger_plat_idx": trigger_idx,
        "noir_pos": noir_pos,
        "finish_pos": finish_pos,
        "total_width": total_width,
    }


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 10-Й МИССИИ
# ==============================================================================
class Mission10Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = BlackFirefliesBackground()
        self.player_sprite = load_equipped_speedy_sprite()
        self.noir_sprite = load_noir_sprite()

        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)

        # Фазы:
        # INTRO -> CLONE_DEPART -> DARK_PLAY -> NOIR_CUTSCENE -> DARK_FINAL_WALK -> FINISH_FADE
        self.phase = "INTRO"

        self.intro_lines = [
            "Поглотив всю силу душ в себя, Speedy выяснил, в чем дело.",
            "Его давний враг - Черный Нуар стал главным императором всех Измерений.",
            "После этого он возомнил себя Богом Измерений, получив сверхспособности.",
            "Нуар может без проблем проникать в разум любого жителя Измерений и управлять мыслями.",
            "Теперь, Speedy должен добраться до Королевского Измерения.",
        ]
        self.intro_idx = 0
        self.intro_char = 0
        self.intro_timer = 0.0
        self.intro_pause = 0.0

        # Катсцена 1 (сцена с клоном: чёрно-белая аура -> телепорт -> Speedy уходит вправо)
        self.scene_floor_y = 540
        self.depart_stage = "aura"  # aura -> tp -> walk_out
        self.depart_t = 0.0
        self.c1_px = 450.0
        self.c1_clone_x = 780.0
        self.fade_alpha = 0.0

        # Долгий уровень в Чёрном Мире
        self.level_data: Dict[str, Any] = {}
        self.active_checkpoints: List[bool] = []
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
        self.respawn_pos = (0.0, 0.0)
        self.dead = False
        self.respawn_t = 0.0
        self.camera_x = 0.0

        # Катсцена 2 (за 4 платформы до финиша: клон превращается в Нуара и телепортируется дальше)
        self.noir_cutscene_done = False
        self.noir_stage = "pan_to"  # pan_to -> morph -> hold -> tp_away -> pan_back
        self.noir_t = 0.0
        self.noir_visible_kind = "clone"  # clone / morph / noir / tp_away / gone
        self.cam_saved_x = 0.0
        self.cam_target_x = 0.0

        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    def _trigger_shake(self, dur: float, intensity: float):
        self.shake_timer = max(self.shake_timer, dur)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _start_clone_depart(self):
        self.phase = "CLONE_DEPART"
        self.depart_stage = "aura"
        self.depart_t = 0.0
        self.c1_px = 450.0
        self.c1_clone_x = 780.0
        self.fade_alpha = 0.0
        self.particles.clear()

    def _start_dark_world(self):
        self.phase = "DARK_PLAY"
        self.level_data = generate_long_dark_level()
        self.active_checkpoints = [False] * len(self.level_data["checkpoints"])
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
        self.dead = False
        self.respawn_t = 0.0
        self.camera_x = 0.0
        self.noir_cutscene_done = False
        self.noir_visible_kind = "clone"
        self.particles.clear()
        self.fade_alpha = 255.0
        self.audio.start_music()

    def _start_noir_cutscene(self):
        self.noir_cutscene_done = True
        self.phase = "NOIR_CUTSCENE"
        self.noir_stage = "pan_to"
        self.noir_t = 0.0
        self.noir_visible_kind = "clone"
        self.pvx = 0.0
        self.cam_saved_x = self.camera_x
        nx = self.level_data["noir_pos"][0]
        self.cam_target_x = max(0.0, min(self.level_data["total_width"] - INTERNAL_WIDTH, nx - INTERNAL_WIDTH * 0.62))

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
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "INTRO":
                    self._advance_intro()

    def _advance_intro(self):
        if self.intro_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.intro_idx]
        if self.intro_char < len(txt):
            self.intro_char = len(txt)
        else:
            self.intro_idx += 1
            self.intro_char = 0
            self.intro_timer = 0.0
            self.intro_pause = 0.0
            if self.intro_idx >= len(self.intro_lines):
                self._start_clone_depart()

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
        elif self.phase == "CLONE_DEPART":
            self._update_clone_depart(dt)
        elif self.phase in ("DARK_PLAY", "DARK_FINAL_WALK"):
            self.bg.update(dt)
            if self.fade_alpha > 0.0:
                self.fade_alpha = max(0.0, self.fade_alpha - 280.0 * dt)
            self._update_dark_play(dt)
        elif self.phase == "NOIR_CUTSCENE":
            self.bg.update(dt)
            self._update_noir_cutscene(dt)
        elif self.phase == "FINISH_FADE":
            self.bg.update(dt)
            self.fade_alpha = min(255.0, self.fade_alpha + 210.0 * dt)
            if self.fade_alpha >= 255.0:
                self.completed = True
                self.running = False

    def _update_intro(self, dt: float):
        if self.intro_idx >= len(self.intro_lines):
            return
        txt = self.intro_lines[self.intro_idx]
        if self.intro_char < len(txt):
            self.intro_timer += dt
            if self.intro_timer >= 0.032:
                self.intro_timer = 0.0
                self.intro_char += 1
                if self.intro_char % 2 == 0:
                    self.audio.play("type")
        else:
            self.intro_pause += dt
            if self.intro_pause >= 1.75:
                self._advance_intro()

    def _update_clone_depart(self, dt: float):
        self.depart_t += dt
        if self.depart_stage == "aura":
            if random.random() < 0.45:
                self.particles.append(Particle(
                    self.c1_clone_x + 19.0 + random.uniform(-22, 22),
                    self.scene_floor_y - random.uniform(4, 48),
                    random.uniform(-40, 40), random.uniform(-120, -30),
                    random.choice([CLR_WHITE, CLR_GRAY, (28, 28, 34)]),
                    0.55, 5.0
                ))
            if self.depart_t >= 1.35:
                self.depart_stage = "tp"
                self.depart_t = 0.0
                self.audio.play("tp_bw")
                self._trigger_shake(0.22, 6.0)
                for _ in range(36):
                    self.particles.append(Particle(
                        self.c1_clone_x + 19.0 + random.uniform(-16, 16),
                        self.scene_floor_y - 24.0 + random.uniform(-22, 22),
                        random.uniform(-140, 140), random.uniform(-340, -60),
                        random.choice([CLR_WHITE, CLR_GRAY_HI, (34, 34, 42)]),
                        0.70, 5.0
                    ))
        elif self.depart_stage == "tp":
            if self.depart_t >= 0.85:
                self.depart_stage = "walk_out"
                self.depart_t = 0.0
        elif self.depart_stage == "walk_out":
            if self.depart_t > 0.35:
                self.c1_px += 310.0 * dt
            if self.c1_px > INTERNAL_WIDTH + 60:
                self._start_dark_world()

    def _trigger_player_death(self):
        if self.dead:
            return
        self.dead = True
        self.respawn_t = 0.0
        self.audio.play("death")
        self._trigger_shake(0.18, 6.0)
        for _ in range(22):
            ang = random.random() * math.pi * 2
            spd = random.uniform(60, 220)
            self.particles.append(Particle(
                self.px + self.pw / 2.0, self.py + self.ph / 2.0,
                math.cos(ang) * spd, math.sin(ang) * spd - 40.0,
                random.choice([CLR_WHITE, CLR_GRAY]), 0.45, 5.0, gravity=420.0
            ))

    def _respawn_player(self):
        self.px, self.py = self.respawn_pos
        self.pvx = 0.0
        self.pvy = 0.0
        self.dead = False
        self.on_ground = True
        for plat in self.level_data["platforms"]:
            if plat.get("type") == "crumble":
                plat["crumbled"] = False
                plat["touch_timer"] = 0.0
                plat["regen_timer"] = 0.0

    def _update_dark_play(self, dt: float):
        if self.dead:
            self.respawn_t += dt
            if self.respawn_t >= 0.60:
                self._respawn_player()
            return

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        target_vx = move_axis * BASE_SPEED * 1.04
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
            self.pvy = -BASE_JUMP * 1.03
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px += self.pvx * dt

        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for plat in self.level_data["platforms"]:
            if plat.get("crumbled"):
                continue
            r = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr.colliderect(r):
                if self.pvx > 0:
                    self.px = float(r.left) - self.pw
                elif self.pvx < 0:
                    self.px = float(r.right)
                self.pvx = 0.0
                pr.x = int(self.px)

        self.py += self.pvy * dt
        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        was_ground = self.on_ground
        self.on_ground = False
        standing_idx = -1

        for idx, plat in enumerate(self.level_data["platforms"]):
            if plat.get("crumbled"):
                continue
            r = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr.colliderect(r):
                if self.pvy > 0:
                    self.py = float(r.top) - self.ph
                    self.pvy = 0.0
                    self.on_ground = True
                    standing_idx = idx
                    if not was_ground:
                        self.audio.play("land")
                elif self.pvy < 0:
                    self.py = float(r.bottom)
                    self.pvy = 0.0
                pr.y = int(self.py)

        if self.py > 920.0:
            self._trigger_player_death()
            return

        # Хрупкие платформы
        for plat in self.level_data["platforms"]:
            if plat.get("type") != "crumble":
                continue
            if plat.get("crumbled"):
                plat["regen_timer"] = plat.get("regen_timer", 0.0) + dt
                if plat["regen_timer"] >= 2.2:
                    plat["crumbled"] = False
                    plat["touch_timer"] = 0.0
                    plat["regen_timer"] = 0.0
                continue
            px, py, pw, ph = plat["rect"]
            touching = (
                self.px + self.pw > px + 2.0 and
                self.px < px + pw - 2.0 and
                abs((self.py + self.ph) - py) <= 6.0
            )
            if touching:
                plat["touch_timer"] = plat.get("touch_timer", 0.0) + dt
                if plat["touch_timer"] >= 1.1:
                    plat["crumbled"] = True
                    plat["regen_timer"] = 0.0
                    self.audio.play("crumble")
            else:
                plat["touch_timer"] = max(0.0, plat.get("touch_timer", 0.0) - dt * 0.6)

        # Шипы
        hit_r = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        for hz in self.level_data["hazards"]:
            if hit_r.colliderect(hz):
                self._trigger_player_death()
                return

        # Чекпоинты
        p_rect = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for idx, (cx, cy) in enumerate(self.level_data["checkpoints"]):
            if not self.active_checkpoints[idx]:
                if p_rect.colliderect(pygame.Rect(int(cx - 16), int(cy - 20), 40, 62)):
                    self.active_checkpoints[idx] = True
                    self.respawn_pos = (cx, cy - 8.0)
                    self.audio.play("checkpoint")

        target_cam = self.px - 400.0 + self.pvx * 0.28
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))

        # Триггер катсцены ровно за 4 платформы до финиша!
        if not self.noir_cutscene_done and standing_idx >= self.level_data["trigger_plat_idx"]:
            self._start_noir_cutscene()
            return

        # Финиш (после катсцены Speedy спокойно доходит до конца)
        if self.noir_cutscene_done:
            fx, fy = self.level_data["finish_pos"]
            if p_rect.colliderect(pygame.Rect(int(fx - 36), int(fy - 44), 72, 92)):
                self.phase = "FINISH_FADE"
                self.fade_alpha = 0.0
                self.audio.fadeout_music(1100)

    def _update_noir_cutscene(self, dt: float):
        self.noir_t += dt
        nx, ny = self.level_data["noir_pos"]

        if self.noir_stage == "pan_to":
            u = min(1.0, self.noir_t / 1.05)
            ease = 1.0 - (1.0 - u) ** 3
            self.camera_x = self.cam_saved_x + (self.cam_target_x - self.cam_saved_x) * ease
            if self.noir_t >= 1.15:
                self.noir_stage = "morph"
                self.noir_t = 0.0
                self.noir_visible_kind = "morph"
                self.audio.play("morph")
                self._trigger_shake(0.32, 7.0)
                for _ in range(42):
                    self.particles.append(Particle(
                        nx + 19.0 + random.uniform(-18, 18),
                        ny + 24.0 + random.uniform(-24, 24),
                        random.uniform(-150, 150), random.uniform(-280, -40),
                        random.choice([CLR_WHITE, CLR_GRAY, (28, 28, 34)]),
                        0.85, 6.0
                    ))

        elif self.noir_stage == "morph":
            if self.noir_t >= 1.15:
                self.noir_stage = "hold"
                self.noir_t = 0.0
                self.noir_visible_kind = "noir"

        elif self.noir_stage == "hold":
            if random.random() < 0.35:
                self.particles.append(Particle(
                    nx + 19.0 + random.uniform(-20, 20),
                    ny + random.uniform(4, 46),
                    random.uniform(-35, 35), random.uniform(-100, -25),
                    random.choice([CLR_WHITE, CLR_GRAY]), 0.55, 4.0
                ))
            if self.noir_t >= 1.05:
                self.noir_stage = "tp_away"
                self.noir_t = 0.0
                self.noir_visible_kind = "tp_away"
                self.audio.play("tp_bw")
                self._trigger_shake(0.24, 6.0)
                for _ in range(38):
                    self.particles.append(Particle(
                        nx + 19.0 + random.uniform(-16, 16),
                        ny + 24.0 + random.uniform(-20, 20),
                        random.uniform(40, 240), random.uniform(-320, -80),
                        random.choice([CLR_WHITE, CLR_GRAY_HI, (34, 34, 42)]),
                        0.75, 5.0
                    ))

        elif self.noir_stage == "tp_away":
            if self.noir_t >= 0.85:
                self.noir_stage = "pan_back"
                self.noir_t = 0.0
                self.noir_visible_kind = "gone"

        elif self.noir_stage == "pan_back":
            u = min(1.0, self.noir_t / 0.90)
            ease = 1.0 - (1.0 - u) ** 3
            self.camera_x = self.cam_target_x + (self.cam_saved_x - self.cam_target_x) * ease
            if self.noir_t >= 0.92:
                self.phase = "DARK_FINAL_WALK"

    # --------------------------------------------------------------------------
    # РЕНДЕРИНГ
    # --------------------------------------------------------------------------
    def draw(self):
        self.canvas.fill(CLR_BLACK)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "INTRO":
            self._draw_intro()
        elif self.phase == "CLONE_DEPART":
            self._draw_clone_depart(ox, oy)
        else:
            self._draw_dark_world(ox, oy)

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
        if self.intro_idx >= len(self.intro_lines):
            return
        shown = self.intro_lines[self.intro_idx][:self.intro_char]
        lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 160)
        lh = self.font_head.get_height() + 10
        sy = INTERNAL_HEIGHT // 2 - (len(lines) * lh) // 2
        for i, ln in enumerate(lines):
            draw_text(self.canvas, self.font_head, ln, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, sy + i * lh + lh // 2))

    def _draw_clone_depart(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        pygame.draw.line(self.canvas, (34, 34, 42), (0, self.scene_floor_y + oy), (INTERNAL_WIDTH, self.scene_floor_y + oy), 2)

        py = self.scene_floor_y - 48 + oy
        self.canvas.blit(self.player_sprite, (int(self.c1_px + ox), py))

        clone_sp = pygame.transform.flip(self.player_sprite, True, False)
        cx = int(self.c1_clone_x + 19 + ox)
        cy = int(py + 24)
        if self.depart_stage == "aura":
            draw_bw_aura(self.canvas, cx, cy, time.time(), intensity=min(1.2, 0.4 + self.depart_t * 0.7))
            self.canvas.blit(clone_sp, (int(self.c1_clone_x + ox), py))
        elif self.depart_stage == "tp":
            draw_bw_teleport_beam(self.canvas, cx, cy, self.depart_t / 0.85, clone_sp, None)

        for p in self.particles:
            p.draw(self.canvas)

    def _draw_dark_world(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        cam_y = -oy

        self.bg.draw(self.canvas, cam_x=cam_x)

        view_l = cam_x - 120
        view_r = cam_x + INTERNAL_WIDTH + 120

        # Платформы
        for plat in self.level_data["platforms"]:
            if plat.get("crumbled"):
                continue
            px, py, pw, ph = plat["rect"]
            if px + pw < view_l or px > view_r:
                continue
            r = pygame.Rect(int(px - cam_x), int(py - cam_y), int(pw), int(ph))
            draw_dark_platform(self.canvas, r, plat.get("type", "normal"), plat.get("touch_timer", 0.0))

        # Шипы
        for hz in self.level_data["hazards"]:
            if hz.right < view_l or hz.left > view_r:
                continue
            r = pygame.Rect(int(hz.x - cam_x), int(hz.y - cam_y), hz.w, hz.h)
            draw_dark_spikes(self.canvas, r)

        # Чекпоинты (бело-серые маячки)
        wave = int(time.time() * 6) % 2
        for idx, (cx, cy) in enumerate(self.level_data["checkpoints"]):
            if view_l <= cx <= view_r:
                sx, sy = int(cx - cam_x), int(cy - cam_y)
                act = self.active_checkpoints[idx]
                fcol = CLR_WHITE if act else (72, 74, 84)
                pygame.draw.rect(self.canvas, CLR_GRAY, (sx - 2, sy - 12, 4, 46))
                pygame.draw.rect(self.canvas, fcol, (sx + 2, sy - 10, 12, 10))
                pygame.draw.rect(self.canvas, fcol, (sx + 14, sy - 10 + (-2 if wave == 0 else 2), 10, 10))

        # Финишные врата в Королевское Измерение
        fx, fy = self.level_data["finish_pos"]
        if view_l <= fx <= view_r:
            fsx, fsy = int(fx - cam_x), int(fy - cam_y)
            pulse = int(math.sin(time.time() * 4.5) * 4)
            pygame.draw.rect(self.canvas, CLR_WHITE, (fsx - 24, fsy - 36, 48, 82), 3)
            gs = pygame.Surface((40, 74), pygame.SRCALPHA)
            gs.fill((255, 255, 255, 65 + pulse * 6))
            self.canvas.blit(gs, (fsx - 20, fsy - 32))

        # Клон -> Нуар на последней платформе
        nx, ny = self.level_data["noir_pos"]
        if self.noir_visible_kind != "gone" and view_l <= nx <= view_r:
            nsx, nsy = int(nx - cam_x), int(ny - cam_y)
            ncx, ncy = nsx + 19, nsy + 24
            clone_sp = pygame.transform.flip(self.player_sprite, True, False)
            noir_sp = pygame.transform.flip(self.noir_sprite, True, False)

            if self.noir_visible_kind == "clone":
                draw_bw_aura(self.canvas, ncx, ncy, time.time(), intensity=0.65)
                self.canvas.blit(clone_sp, (nsx, nsy))
            elif self.noir_visible_kind == "morph":
                draw_bw_teleport_beam(self.canvas, ncx, ncy, self.noir_t / 1.15, clone_sp, noir_sp)
            elif self.noir_visible_kind == "noir":
                draw_bw_aura(self.canvas, ncx, ncy, time.time(), intensity=1.15)
                self.canvas.blit(noir_sp, (nsx, nsy))
            elif self.noir_visible_kind == "tp_away":
                draw_bw_teleport_beam(self.canvas, ncx, ncy, self.noir_t / 0.85, noir_sp, None)

        # Игрок Speedy
        if not self.dead:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px - cam_x), int(self.py - cam_y)))

        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)

        if self.fade_alpha > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.fade_alpha)))
            self.canvas.blit(ov, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 10")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission10Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()