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

CLR_BLACK        = (0, 0, 0)
CLR_INK          = (12, 10, 18)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_COPY    = (216, 224, 242)
CLR_TEXT_THOUGHT = (176, 224, 252)

CLR_RED          = (236, 42, 58)
CLR_RED_HI       = (255, 148, 158)
CLR_RED_DARK     = (110, 14, 24)
CLR_LAVA         = (255, 102, 42)
CLR_TEAR         = (98, 206, 255)
CLR_TEAR_HI      = (210, 244, 255)

CLR_BG_MATRIX    = (4, 6, 8)
CLR_MATRIX       = (46, 224, 108)
CLR_MATRIX_HI    = (170, 255, 190)
CLR_MATRIX_DARK  = (14, 78, 38)

CLR_SKY          = (132, 208, 250)
CLR_GREEN        = (56, 232, 114)
CLR_GREEN_HI     = (176, 255, 198)
CLR_GREEN_DARK   = (20, 110, 52)
CLR_PINK         = (255, 68, 184)
CLR_PURPLE       = (156, 56, 248)
CLR_CYAN         = (72, 222, 248)
CLR_AMBER        = (252, 204, 64)

GLYPHS = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+<>?@")

# Классические 6 цветов душ из Undertale
UNDERTALE_SOUL_COLORS = [
    (66, 252, 255),   # Терпение (голубой)
    (255, 160, 64),   # Храбрость (оранжевый)
    (52, 104, 255),   # Порядочность (синий)
    (213, 53, 217),   # Настойчивость (фиолетовый)
    (46, 216, 72),    # Доброта (зелёный)
    (255, 238, 56),   # Справедливость (жёлтый)
]

# Восходящие ноты при появлении каждой души
SOUL_CHIME_FREQS = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНОВ (6 ДРУГИХ БЕЗ nuarspeedy.png)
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


def _load_sprite_by_name(sprite_name: str, size: Tuple[int, int] = (38, 48)) -> Optional[pygame.Surface]:
    img_path = find_file(sprite_name, os.path.join("Assets", sprite_name))
    if not img_path:
        return None
    try:
        surf = pygame.image.load(img_path)
        try:
            surf = surf.convert_alpha()
        except Exception:
            surf = surf.convert()
        return pygame.transform.scale(surf, size)
    except Exception:
        return None


def _make_procedural_speedy(body_col: Tuple[int, int, int], size: Tuple[int, int] = (38, 48)) -> pygame.Surface:
    small = pygame.Surface((19, 24), pygame.SRCALPHA)
    pygame.draw.rect(small, CLR_INK, (3, 2, 13, 20))
    pygame.draw.rect(small, body_col, (4, 3, 11, 18))
    hi = (min(255, body_col[0] + 65), min(255, body_col[1] + 65), min(255, body_col[2] + 65))
    pygame.draw.rect(small, hi, (4, 3, 11, 3))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_AMBER, (4, 14, 11, 2))
    return pygame.transform.scale(small, size)


def load_equipped_and_other_skins() -> Tuple[pygame.Surface, List[pygame.Surface]]:
    """Возвращает (текущий скин Speedy, ровно 6 других скинов без nuarspeedy.png)."""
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
    unlocked_chars = [c for c in all_parsed if not c.get("code")]
    unlocked_low = {x.lower() for x in unlocked_codes}
    for cc in code_chars:
        if cc["name"].lower() in unlocked_low:
            unlocked_chars.append(cc)
    if "spidey" in unlocked_low and not any(c["name"] == "Spidey" for c in unlocked_chars):
        unlocked_chars.append({"name": "Spidey", "sprite": "spidey.png", "code": ""})

    equipped_name = "personash.png"
    if 0 <= selected_idx < len(unlocked_chars) and unlocked_chars[selected_idx].get("sprite"):
        equipped_name = unlocked_chars[selected_idx]["sprite"]

    equipped_surf = _load_sprite_by_name(equipped_name) or _make_procedural_speedy(CLR_CYAN)

    other_surfs: List[pygame.Surface] = []
    used_files = {os.path.basename(equipped_name).lower(), "nuarspeedy.png"}

    for ch in all_parsed:
        sp_name = ch.get("sprite", "").strip()
        if not sp_name:
            continue
        base_low = os.path.basename(sp_name).lower()
        if "nuarspeedy" in base_low or base_low in used_files:
            continue
        loaded = _load_sprite_by_name(sp_name)
        if loaded is not None:
            other_surfs.append(loaded)
            used_files.add(base_low)
        if len(other_surfs) >= 6:
            break

    if len(other_surfs) < 6:
        for extra in ("personash.png", "spidey.png"):
            if extra.lower() in used_files:
                continue
            loaded = _load_sprite_by_name(extra)
            if loaded is not None:
                other_surfs.append(loaded)
                used_files.add(extra.lower())
            if len(other_surfs) >= 6:
                break

    idx_col = 0
    while len(other_surfs) < 6:
        other_surfs.append(_make_procedural_speedy(UNDERTALE_SOUL_COLORS[idx_col % 6]))
        idx_col += 1

    return equipped_surf, other_surfs[:6]


def load_hell_bg() -> pygame.Surface:
    p = find_file("bg4.png", "bg4.jpg", os.path.join("Assets", "bg4.png"), os.path.join("Assets", "bg4.jpg"))
    if p:
        try:
            return pygame.transform.scale(pygame.image.load(p).convert(), (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    bands = [(24, 8, 18), (44, 12, 22), (76, 18, 24), (116, 32, 26)]
    for y in range(0, INTERNAL_HEIGHT, 8):
        t = y / INTERNAL_HEIGHT
        pos = t * (len(bands) - 1)
        i = min(len(bands) - 2, int(pos))
        f = pos - i
        c = tuple(int(bands[i][k] + (bands[i + 1][k] - bands[i][k]) * f) for k in range(3))
        pygame.draw.rect(surf, c, (0, y, INTERNAL_WIDTH, 8))
    rng = random.Random(666)
    for x in range(0, INTERNAL_WIDTH, 64):
        h = rng.randint(100, 240)
        pygame.draw.rect(surf, (22, 8, 14), (x, INTERNAL_HEIGHT - h, 64, h))
        pygame.draw.rect(surf, (220, 72, 34), (x + 28, INTERNAL_HEIGHT - h + 20, 4, h - 20))
    return surf


def load_space_bg() -> pygame.Surface:
    """Фон Мира 1 (World Journey) — 1-в-1 как в story/6.py и main.py."""
    p = find_file("bg1.png", "bg1.jpg", "bg.png", "bg.jpg")
    if p:
        try:
            return pygame.transform.scale(pygame.image.load(p).convert(), (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        except Exception:
            pass
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    bands = [(10, 10, 24), (16, 16, 38), (22, 20, 52), (28, 24, 66)]
    for y in range(0, INTERNAL_HEIGHT, 8):
        t = y / INTERNAL_HEIGHT
        pos = t * (len(bands) - 1)
        i = min(len(bands) - 2, int(pos))
        f = pos - i
        c = tuple(int(bands[i][k] + (bands[i + 1][k] - bands[i][k]) * f) for k in range(3))
        pygame.draw.rect(surf, c, (0, y, INTERNAL_WIDTH, 8))
    rng = random.Random(42)
    for _ in range(115):
        sx = rng.randint(0, INTERNAL_WIDTH // 4 - 1) * 4
        sy = rng.randint(0, INTERNAL_HEIGHT // 4 - 1) * 4
        sz = 4 if rng.random() > 0.7 else 2
        col = rng.choice([(255, 255, 245), (176, 224, 255), (255, 224, 168)])
        pygame.draw.rect(surf, col, (sx, sy, sz, sz))
    planet_rows = [
        "000000001100",
        "000011110100",
        "000122211000",
        "001221111100",
        "001211112100",
        "011111122110",
        "110111111011",
        "100011110000",
    ]
    pw, ph = len(planet_rows[0]), len(planet_rows)
    ps = pygame.Surface((pw, ph), pygame.SRCALPHA)
    for y, row in enumerate(planet_rows):
        for x, ch in enumerate(row):
            if ch == "1":
                ps.set_at((x, y), (68, 92, 152, 255))
            elif ch == "2":
                ps.set_at((x, y), (118, 174, 222, 255))
    surf.blit(pygame.transform.scale(ps, (pw * 10, ph * 10)), (940, 86))
    return surf


# ==============================================================================
# ШРИФТЫ И ОТРИСОВКА РЕПЛИК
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
    if not words:
        return []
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


def draw_wrapped_above(surface: pygame.Surface, font: pygame.font.Font, text: str,
                       color: Tuple[int, int, int], anchor_x: int, bottom_y: int, max_w: int = 460):
    lines = wrap_text(text, font, max_w)
    if not lines:
        return
    lh = font.get_height() + 6
    start_y = bottom_y - len(lines) * lh
    for i, ln in enumerate(lines):
        cx = max(max_w // 2 + 24, min(INTERNAL_WIDTH - max_w // 2 - 24, anchor_x))
        draw_text(surface, font, ln, color, center=(cx, start_y + i * lh))


# ==============================================================================
# АУДИО (stupididiot.mp3 -> finale.mp3 + UNDERTALE-АККОРДЫ ДУШ)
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
        rng = random.Random(909)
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

    def _make_chord_wav(self, freqs: List[float], dur: float = 0.9, vol: float = 0.22, square: bool = False) -> bytes:
        rate = 22050
        n = max(1, int(rate * dur))
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        for i in range(n):
            t = i / n
            env = min(1.0, t * 22.0) * ((1.0 - t) ** 1.35)
            s = i / rate
            if square:
                w = sum(1.0 if math.sin(2.0 * math.pi * f * s) >= 0 else -1.0 for f in freqs) / max(1, len(freqs))
            else:
                w = sum(math.sin(2.0 * math.pi * f * s) for f in freqs) / max(1, len(freqs))
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.022, 0.09, True)))
        self.sfx["type_copy"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(310, 270, 0.026, 0.10, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 52, 0.18, 0.26, False, noise=True)))
        self.sfx["soul_charge"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 960, 0.36, 0.22, True)))
        self.sfx["soul_fuse"] = pygame.mixer.Sound(io.BytesIO(self._make_chord_wav([261.63, 392.0, 523.25, 783.99, 1046.5], 1.4, 0.32)))
        self.sfx["vow"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 52, 0.48, 0.28, True)))
        for idx, fq in enumerate(SOUL_CHIME_FREQS):
            self.sfx[f"soul_{idx}"] = pygame.mixer.Sound(
                io.BytesIO(self._make_chord_wav([fq, fq * 1.5], 0.38, 0.20, square=True))
            )

    def play(self, name: str):
        if self.enabled and name in self.sfx:
            try:
                self.sfx[name].play()
            except Exception:
                pass

    def play_music(self, base_name: str, loop: bool = True, vol: float = 0.85):
        if not self.enabled or self.current_track == base_name:
            return
        self.stop_music()
        candidates = []
        for ext in (".mp3", ".ogg", ".wav"):
            fn = base_name + ext
            candidates.extend([
                fn,
                os.path.join("Assets", fn),
                os.path.join("Assets", "sounds", fn),
                os.path.join("sounds", fn),
            ])
        p = find_file(*candidates)
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(vol)
                pygame.mixer.music.play(-1 if loop else 0)
                self.current_track = base_name
            except Exception as e:
                print(f"[Story9] Cannot play {base_name}: {e}")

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
# СПРАЙТЫ УБИТЫХ БОССОВ (1-В-1 ИЗ story/1, 3, 5, 6, 7 — РЫДАЮЩИЕ И В АТОМЫ)
# ==============================================================================
def build_weeping_boss_surface(kind: str) -> Tuple[pygame.Surface, List[Tuple[int, int]], bool]:
    sz = 340
    c = sz // 2
    s = pygame.Surface((sz, sz), pygame.SRCALPHA)

    if kind == "matrix_monster":
        sc = 1.32
        w, h = int(84 * sc), int(96 * sc)
        ix, iy = c, c
        for k in range(6):
            ang = k * (math.pi / 3.0) + 0.35
            tx = ix + int(math.cos(ang) * (w * 0.58))
            ty = iy + int(math.sin(ang) * (h * 0.52))
            bsz = max(6, int(14 * sc))
            pygame.draw.rect(s, (160, 18, 44), (tx - bsz // 2, ty - bsz // 2, bsz, bsz))

        body_r = pygame.Rect(ix - w // 2, iy - h // 2, w, h)
        pygame.draw.rect(s, CLR_RED, body_r.inflate(6, 6))
        pygame.draw.rect(s, (18, 8, 20), body_r)

        rng = random.Random(101)
        for _ in range(4):
            gy = rng.randint(body_r.top + 8, body_r.bottom - 12)
            gw = rng.randint(w // 3, w - 10)
            gx = rng.randint(body_r.left + 4, body_r.right - gw - 4)
            pygame.draw.rect(s, (46, 14, 30), (gx, gy, gw, max(3, int(4 * sc))))

        ew, eh = int(14 * sc), int(10 * sc)
        eye_y = iy - int(12 * sc)
        eye_dx = int(16 * sc)
        pygame.draw.rect(s, CLR_RED, (ix - eye_dx - ew // 2, eye_y, ew, eh))
        pygame.draw.rect(s, CLR_RED, (ix + eye_dx - ew // 2, eye_y, ew, eh))
        pygame.draw.rect(s, (255, 230, 180), (ix - eye_dx - 2, eye_y + 3, max(3, ew // 3), max(3, eh // 2)))
        pygame.draw.rect(s, (255, 230, 180), (ix + eye_dx - 2, eye_y + 3, max(3, ew // 3), max(3, eh // 2)))
        pygame.draw.polygon(s, (18, 8, 20), [
            (ix - eye_dx - ew // 2 - 2, eye_y - 2),
            (ix - eye_dx + ew // 2 + 2, eye_y - 2),
            (ix - eye_dx - ew // 2 - 2, eye_y + eh // 2),
        ])
        pygame.draw.polygon(s, (18, 8, 20), [
            (ix + eye_dx - ew // 2 - 2, eye_y - 2),
            (ix + eye_dx + ew // 2 + 2, eye_y - 2),
            (ix + eye_dx + ew // 2 + 2, eye_y + eh // 2),
        ])

        mw, mh = int(44 * sc), int(18 * sc)
        my = iy + int(16 * sc)
        pygame.draw.rect(s, CLR_RED_DARK, (ix - mw // 2, my, mw, mh))
        teeth_n = 5
        tw = max(4, mw // (teeth_n * 2))
        for i in range(teeth_n):
            tx = ix - mw // 2 + i * tw * 2 + 2
            pygame.draw.rect(s, CLR_TEXT_PRIMARY, (tx, my, tw, max(4, mh // 2)))
            pygame.draw.rect(s, CLR_TEXT_PRIMARY, (tx + tw // 2, my + mh // 2, tw, max(4, mh // 2)))

        return s, [(ix - eye_dx, eye_y + eh), (ix + eye_dx, eye_y + eh)], False

    if kind == "labyrinth_boss":
        sc = 0.68
        ix, iy = c, c - 26
        floor_y = c + 102
        body_col = CLR_WHITE
        shade_col = (218, 226, 236)

        for lx_off in (-66, 0, 66):
            top_x = ix + int(lx_off * 0.72 * sc)
            top_y = iy + int(58 * sc)
            knee_x = ix + int(lx_off * sc)
            pygame.draw.line(s, CLR_INK, (top_x, top_y), (knee_x, floor_y - 8), int(24 * sc))
            pygame.draw.line(s, body_col, (top_x, top_y), (knee_x, floor_y - 8), int(16 * sc))
            fw, fh = int(40 * sc), int(18 * sc)
            foot_r = pygame.Rect(knee_x - fw // 2, floor_y - fh, fw, fh)
            pygame.draw.rect(s, CLR_INK, foot_r)
            pygame.draw.rect(s, body_col, foot_r.inflate(-4, -4))

        lumps = [
            (0, 0, 96, 80),
            (-56, 14, 52, 48),
            (58, 10, 54, 48),
            (-34, -44, 48, 40),
            (38, -40, 50, 40),
            (0, 36, 76, 44),
        ]
        for dx, dy, rx, ry in lumps:
            lx, ly = ix + int(dx * sc), iy + int(dy * sc)
            srx, sry = int(rx * sc), int(ry * sc)
            pygame.draw.ellipse(s, CLR_INK, (lx - srx - 4, ly - sry - 4, (srx + 4) * 2, (sry + 4) * 2))
        for dx, dy, rx, ry in lumps:
            lx, ly = ix + int(dx * sc), iy + int(dy * sc)
            srx, sry = int(rx * sc), int(ry * sc)
            pygame.draw.ellipse(s, body_col, (lx - srx, ly - sry, srx * 2, sry * 2))

        pygame.draw.ellipse(s, shade_col, (ix - int(76 * sc), iy + int(34 * sc), int(152 * sc), int(36 * sc)))

        le = (ix - int(34 * sc), iy - int(10 * sc))
        re = (ix + int(34 * sc), iy - int(10 * sc))
        for (ex, ey), sign in ((le, 1), (re, -1)):
            p1 = (ex - int(16 * sc) * sign, ey - int(14 * sc))
            p2 = (ex + int(12 * sc) * sign, ey)
            p3 = (ex - int(16 * sc) * sign, ey + int(14 * sc))
            pygame.draw.lines(s, CLR_INK, False, [p1, p2, p3], 5)
            pygame.draw.rect(s, CLR_CYAN, (ex - int(10 * sc) * sign, ey + int(14 * sc), 5, 9))

        return s, [(le[0], le[1] + 10), (re[0], re[1] + 10)], False

    if kind == "disc_dj":
        sc = 0.86
        rad = int(112 * sc)
        ix, iy = c, c + 12

        pygame.draw.circle(s, CLR_INK, (ix, iy), rad + 6)
        pygame.draw.circle(s, (188, 196, 224), (ix, iy), rad)

        for k in range(6):
            a0 = k * (math.pi / 3.0) + 0.25
            a1 = a0 + 0.36
            p1 = (ix + math.cos(a0) * (rad - 4), iy + math.sin(a0) * (rad - 4))
            p2 = (ix + math.cos(a1) * (rad - 4), iy + math.sin(a1) * (rad - 4))
            scol = CLR_PINK if k % 2 == 0 else CLR_CYAN
            pygame.draw.polygon(s, scol, [(ix, iy), p1, p2])

        for r_ring in (int(rad * 0.84), int(rad * 0.68), int(rad * 0.52)):
            pygame.draw.circle(s, (78, 66, 118), (ix, iy), r_ring, 2)

        pygame.draw.circle(s, CLR_INK, (ix, iy), int(rad * 0.64) + 3)
        pygame.draw.circle(s, (236, 232, 250), (ix, iy), int(rad * 0.64))

        eye_dx = int(28 * sc)
        eye_y = iy - int(14 * sc)
        er = int(15 * sc)
        le, re = (ix - eye_dx, eye_y), (ix + eye_dx, eye_y)
        for (ex, ey), sign in ((le, -1), (re, 1)):
            pygame.draw.circle(s, CLR_INK, (ex, ey), er + 3)
            pygame.draw.circle(s, CLR_WHITE, (ex, ey), er)
            pygame.draw.circle(s, CLR_PURPLE, (ex, ey + 2), max(3, er // 2))
            pygame.draw.circle(s, CLR_WHITE, (ex - 3, ey - 2), max(2, er // 4))
            pygame.draw.line(s, CLR_INK, (ex + sign * 16, ey - 10), (ex - sign * 14, ey - 22), 5)

        mw, mh = int(44 * sc), int(18 * sc)
        pygame.draw.arc(s, CLR_INK, (ix - mw // 2, iy + int(16 * sc), mw, mh), 0.15, math.pi - 0.15, 5)

        band_r = rad + int(14 * sc)
        band_rect = pygame.Rect(ix - band_r, iy - band_r, band_r * 2, band_r * 2)
        pygame.draw.arc(s, CLR_INK, band_rect, 0.05, math.pi - 0.05, int(20 * sc))
        pygame.draw.arc(s, CLR_PURPLE, band_rect.inflate(-6, -6), 0.08, math.pi - 0.08, int(11 * sc))
        pygame.draw.arc(s, CLR_CYAN, band_rect.inflate(-10, -10), 0.14, math.pi - 0.14, max(2, int(4 * sc)))

        cup_w, cup_h = int(34 * sc), int(76 * sc)
        for side in (-1, 1):
            cx_cup = ix + side * (rad + int(8 * sc))
            cup_r = pygame.Rect(cx_cup - cup_w // 2, iy - cup_h // 2, cup_w, cup_h)
            pygame.draw.rect(s, CLR_INK, cup_r)
            pygame.draw.rect(s, (46, 38, 72), cup_r.inflate(-6, -6))
            pygame.draw.rect(s, CLR_CYAN, (cup_r.centerx - 4, cup_r.y + 10, 8, cup_r.h - 20))

        return s, [(le[0], le[1] + er), (re[0], re[1] + er)], False

    if kind == "hidden_knot":
        rng = random.Random(7770)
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
                for st in range(5):
                    u = st / 5.0
                    iu = 1.0 - u
                    bx = iu * iu * p0[0] + 2.0 * iu * u * pc[0] + u * u * p1[0]
                    by = iu * iu * p0[1] + 2.0 * iu * u * pc[1] + u * u * p1[1]
                    poly.append((int(bx), int(by)))
            if len(poly) >= 2:
                pygame.draw.lines(s, CLR_BLACK, False, poly, width)

        return s, [(c - 22, c - 6), (c + 22, c - 6)], True

    f = load_font(15, bold=True, mono=True)
    rng = random.Random(7772)
    sc = 0.66
    step = 18.0
    ix, iy = c, c + 30

    for dy in range(-4, 5):
        for dx in range(-3, 4):
            if (dx / 3.4) ** 2 + (dy / 4.2) ** 2 <= 1.0:
                px = ix + int(dx * step * sc)
                py = iy + int((-118 + dy * step) * sc)
                col = CLR_MATRIX_HI if rng.random() < 0.25 else CLR_MATRIX
                s.blit(f.render(rng.choice(GLYPHS), True, col), (px - 5, py - 8))

    for dy in range(-5, 6):
        half_w = 5.0 - abs(dy - 0.5) * 0.45
        for dx in range(-5, 6):
            if abs(dx) <= half_w:
                px = ix + int(dx * step * sc)
                py = iy + int((dy * step) * sc)
                col = CLR_MATRIX_HI if rng.random() < 0.2 else CLR_MATRIX
                s.blit(f.render(rng.choice(GLYPHS), True, col), (px - 5, py - 8))

    for side in (-1.0, 1.0):
        for dy in range(0, 8):
            for dx in range(-1, 2):
                px = ix + int((side * (126 + dy * 4.5) + dx * step) * sc)
                py = iy + int((-28 + dy * step) * sc)
                col = CLR_MATRIX_HI if rng.random() < 0.2 else CLR_MATRIX
                s.blit(f.render(rng.choice(GLYPHS), True, col), (px - 5, py - 8))

    hx = ix
    hy = iy - int(120 * sc)
    pygame.draw.rect(s, CLR_RED, (hx - 20, hy - 4, 13, 8))
    pygame.draw.rect(s, CLR_RED, (hx + 7, hy - 4, 13, 8))
    return s, [(hx - 14, hy + 6), (hx + 14, hy + 6)], False


class DissolvingBoss:
    def __init__(self, kind: str):
        self.surf, self.eyes, self.light_backdrop = build_weeping_boss_surface(kind)
        self.atoms: List[Dict[str, Any]] = []
        self.tears: List[Dict[str, Any]] = []
        self.timer = 0.0
        self.tear_acc = 0.0
        self.half_w = self.surf.get_width() // 2
        self.half_h = self.surf.get_height() // 2

        rng = random.Random(hash(kind) & 0xFFFF)
        w, h = self.surf.get_size()
        step = 4
        for y in range(0, h, step):
            for x in range(0, w, step):
                col = self.surf.get_at((x, y))
                if col.a > 80:
                    norm_y = y / max(1, h)
                    thresh = rng.uniform(0.0, 0.85) + (1.0 - norm_y) * 0.18
                    self.atoms.append({
                        "x": float(x - self.half_w),
                        "y": float(y - self.half_h),
                        "vx": rng.uniform(-55.0, 55.0),
                        "vy": rng.uniform(-95.0, -25.0),
                        "col": (col.r, col.g, col.b),
                        "thresh": thresh,
                        "detached": False,
                        "life": 1.0,
                        "sz": rng.choice([3, 4, 4]),
                    })

    def update(self, dt: float) -> bool:
        self.timer += dt
        dissolve = max(0.0, min(1.0, (self.timer - 2.3) / 3.4))

        if self.timer < 4.5:
            self.tear_acc += dt
            if self.tear_acc >= 0.09:
                self.tear_acc = 0.0
                for ex, ey in self.eyes:
                    self.tears.append({
                        "x": float(ex - self.half_w) + random.uniform(-4, 4),
                        "y": float(ey - self.half_h),
                        "vy": random.uniform(75, 130),
                        "life": 1.15,
                    })

        self.tears = [tr for tr in self.tears if self._tick_tear(tr, dt)]

        any_visible = False
        for a in self.atoms:
            if not a["detached"] and dissolve >= a["thresh"]:
                a["detached"] = True
            if a["detached"]:
                a["x"] += a["vx"] * dt
                a["y"] += a["vy"] * dt
                a["life"] -= dt * 0.42
            if a["life"] > 0.02:
                any_visible = True

        return self.timer < 6.4 and (self.timer < 3.0 or any_visible)

    def _tick_tear(self, tr: Dict[str, Any], dt: float) -> bool:
        tr["y"] += tr["vy"] * dt
        tr["life"] -= dt
        return tr["life"] > 0

    def draw(self, surface: pygame.Surface, cx: int, cy: int):
        fade_in = min(1.0, self.timer / 0.75)
        sob_y = int(math.sin(self.timer * 10.0) * 3.0) if self.timer < 4.2 else 0
        sob_x = int(math.sin(self.timer * 26.0) * 1.5) if 0.7 < self.timer < 3.8 else 0

        if self.light_backdrop:
            fade_out = max(0.0, 1.0 - max(0.0, (self.timer - 2.8) / 3.0))
            bg_a = int(235 * fade_in * fade_out)
            if bg_a > 4:
                rad = 165
                gs = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
                pygame.draw.circle(gs, (238, 238, 244, int(bg_a * 0.35)), (rad, rad), rad)
                pygame.draw.circle(gs, (246, 246, 250, int(bg_a * 0.72)), (rad, rad), int(rad * 0.78))
                pygame.draw.circle(gs, (252, 252, 254, bg_a), (rad, rad), int(rad * 0.56))
                surface.blit(gs, (cx - rad, cy - rad))

        for a in self.atoms:
            if a["life"] <= 0.02:
                continue
            ak = fade_in * max(0.0, min(1.0, a["life"]))
            if self.light_backdrop:
                sz = a["sz"]
                ps = pygame.Surface((sz, sz), pygame.SRCALPHA)
                ps.fill((a["col"][0], a["col"][1], a["col"][2], int(255 * ak)))
                surface.blit(ps, (int(cx + sob_x + a["x"]), int(cy + sob_y + a["y"])))
            else:
                c = (int(a["col"][0] * ak), int(a["col"][1] * ak), int(a["col"][2] * ak))
                sz = a["sz"]
                pygame.draw.rect(surface, c, (int(cx + sob_x + a["x"]), int(cy + sob_y + a["y"]), sz, sz))

        for tr in self.tears:
            ak = fade_in * max(0.0, min(1.0, tr["life"] / 1.15))
            tc = (int(CLR_TEAR[0] * ak), int(CLR_TEAR[1] * ak), int(CLR_TEAR[2] * ak))
            pygame.draw.rect(surface, tc, (int(cx + tr["x"]), int(cy + sob_y + tr["y"]), 5, 10))


# ==============================================================================
# АУТЕНТИЧНЫЕ СЦЕНЫ 4 МИРОВ
# ==============================================================================
def _draw_matrix_platform(surface: pygame.Surface, r: pygame.Rect, ruined: bool = False):
    pygame.draw.rect(surface, CLR_INK, r)
    inner = r.inflate(-4, -4)
    pygame.draw.rect(surface, (10, 22, 16) if not ruined else (20, 14, 18), inner)
    cap_c = CLR_MATRIX if not ruined else (86, 46, 52)
    hi_c = CLR_MATRIX_HI if not ruined else (120, 62, 68)
    div_c = CLR_MATRIX_DARK if not ruined else (44, 22, 26)
    pygame.draw.rect(surface, cap_c, (inner.x, inner.y, inner.w, 6))
    pygame.draw.rect(surface, hi_c, (inner.x, inner.y, inner.w, 2))
    for x in range(inner.x + 48, inner.right, 48):
        pygame.draw.line(surface, div_c, (x, inner.y + 6), (x, inner.bottom), 2)
    pygame.draw.line(surface, div_c, (inner.x, inner.y + 18), (inner.right, inner.y + 18), 1)
    if ruined:
        cx = r.centerx
        pygame.draw.lines(surface, CLR_BLACK, False, [(cx, r.top), (cx - 10, r.top + 14), (cx + 6, r.bottom)], 3)


def _draw_three_stripe_platform(surface: pygame.Surface, r: pygame.Rect, ruined: bool = False):
    outline = 2
    stripe_h = max(4, (r.h - outline * 4) // 3)
    total_h = stripe_h * 3 + outline * 4
    pygame.draw.rect(surface, CLR_INK, (r.x, r.y, r.w, total_h))
    col = CLR_WHITE if not ruined else (136, 140, 152)
    for i in range(3):
        sy = r.y + outline + i * (stripe_h + outline)
        pygame.draw.rect(surface, col, (r.x + outline, sy, r.w - outline * 2, stripe_h))
    if ruined:
        cx = r.x + int(r.w * 0.42)
        pygame.draw.lines(surface, CLR_BLACK, False, [(cx, r.top), (cx - 8, r.top + 14), (cx + 8, r.top + total_h)], 3)


def _draw_space_platform(surface: pygame.Surface, r: pygame.Rect, ruined: bool = False):
    pygame.draw.rect(surface, (10, 12, 22), r)
    inner = r.inflate(-4, -4)
    pygame.draw.rect(surface, (38, 46, 68) if not ruined else (28, 22, 30), inner)
    top_c = (118, 174, 214) if not ruined else (112, 58, 66)
    hi_c = (196, 236, 255) if not ruined else (152, 82, 88)
    pygame.draw.rect(surface, top_c, (inner.x, inner.y, inner.w, 6))
    pygame.draw.rect(surface, hi_c, (inner.x, inner.y, inner.w, 2))
    for x in range(inner.x + 28, inner.right, 28):
        pygame.draw.line(surface, (22, 26, 42), (x, inner.y + 6), (x, inner.bottom), 2)
        if x + 10 < inner.right:
            led = (56, 226, 252) if not ruined else (140, 32, 38)
            pygame.draw.rect(surface, led, (x + 8, inner.y + 12, 4, 4))
    if ruined:
        cx = r.x + int(r.w * 0.58)
        pygame.draw.lines(surface, CLR_BLACK, False, [(cx, r.top), (cx + 9, r.top + 12), (cx - 7, r.bottom)], 3)


def _draw_mini_trampoline(surface: pygame.Surface, cx: int, floor_y: int, ruined: bool = False):
    w = 88
    h = 24
    top_y = floor_y - h
    pygame.draw.rect(surface, CLR_INK, (cx - w // 2 + 6, floor_y - 12, 10, 12))
    pygame.draw.rect(surface, CLR_INK, (cx + w // 2 - 16, floor_y - 12, 10, 12))
    pygame.draw.rect(surface, CLR_INK, (cx - 8, top_y + 10, 16, floor_y - (top_y + 10)))
    pad = pygame.Rect(cx - w // 2, top_y + (5 if ruined else 0), w, 16)
    pygame.draw.rect(surface, CLR_INK, pad)
    pygame.draw.rect(surface, CLR_GREEN if not ruined else (52, 82, 62), pad.inflate(-6, -6))
    pygame.draw.rect(surface, CLR_GREEN_HI if not ruined else (82, 112, 92), (pad.x + 5, pad.y + 3, pad.w - 10, 4))


class RuinedWorldScene:
    def __init__(self, world_key: str, space_bg: pygame.Surface):
        self.key = world_key
        self.space_bg = space_bg
        self.timer = 0.0
        self.happy_dur = 2.6
        self.trans_dur = 0.55
        self.ruined_dur = 2.9
        self.total_dur = self.happy_dur + self.trans_dur + self.ruined_dur

        self.font_m = load_font(16, bold=True, mono=True)
        self.m_green = {g: self.font_m.render(g, False, CLR_MATRIX) for g in GLYPHS}
        self.m_hi = {g: self.font_m.render(g, False, CLR_MATRIX_HI) for g in GLYPHS}
        self.m_dead = {g: self.font_m.render(g, False, (76, 36, 44)) for g in GLYPHS}
        self.m_cols = [
            {
                "x": x, "y": random.uniform(-500, INTERNAL_HEIGHT),
                "spd": random.uniform(160.0, 320.0), "len": random.randint(8, 16),
                "chars": [random.choice(GLYPHS) for _ in range(18)],
            }
            for x in range(0, INTERNAL_WIDTH, 24)
        ]

        self.sky_stripes = [
            {
                "x": random.uniform(0, INTERNAL_WIDTH),
                "y": random.uniform(18, INTERNAL_HEIGHT - 24),
                "w": random.randint(90, 280),
                "h": random.choice([2, 3, 4]),
                "spd": random.uniform(18.0, 52.0),
                "ph": random.uniform(0, 6.28),
                "a": random.randint(24, 56),
            }
            for _ in range(28)
        ]

        self.cube_verts = [(x, y, z) for x in (-1.0, 1.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)]
        self.cube_edges = [
            (0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7),
            (4, 5), (4, 6), (5, 7), (6, 7),
        ]

        if world_key == "disco":
            self.floor_y = 540
            self.platforms: List[pygame.Rect] = []
            self.residents = [
                {"x": 160.0 + i * 190.0, "foot_y": float(self.floor_y), "ph": i * 0.9}
                for i in range(6)
            ]
            self.tramp_xs = [255, 640, 1025]
            self.fire_spots = [(210, self.floor_y), (580, self.floor_y), (910, self.floor_y), (1120, self.floor_y)]
        else:
            p1 = pygame.Rect(110, 520, 480, 34)
            p2 = pygame.Rect(690, 460, 480, 34)
            self.platforms = [p1, p2]
            self.residents = []
            for p in self.platforms:
                for k in range(3):
                    rx = p.left + 85.0 + k * 155.0
                    self.residents.append({"x": rx, "foot_y": float(p.top), "ph": random.uniform(0, 6.28)})
            self.fire_spots = [
                (p1.left + 160, p1.top), (p1.right - 130, p1.top),
                (p2.left + 150, p2.top), (p2.right - 120, p2.top),
            ]

    def update(self, dt: float) -> bool:
        self.timer += dt
        ruined = self.timer >= (self.happy_dur + self.trans_dur)

        if self.key == "matrix":
            mul = 0.12 if ruined else 1.0
            for col in self.m_cols:
                col["y"] += col["spd"] * mul * dt
                if col["y"] - col["len"] * 20 > INTERNAL_HEIGHT:
                    col["y"] = random.uniform(-220, -20)
        elif self.key == "labyrinth":
            mul = 0.18 if ruined else 1.0
            for s in self.sky_stripes:
                s["x"] -= s["spd"] * mul * dt
                s["ph"] += dt * 1.8 * mul
                if s["x"] + s["w"] < -20:
                    s["x"] = INTERNAL_WIDTH + 40
        return self.timer < self.total_dur

    def _draw_resident(self, surface: pygame.Surface, x: int, foot_y: int, happy: bool, t: float, ph: float):
        hop = abs(math.sin(t * 5.0 + ph)) * 12.0 if happy else 0.0
        by = int(foot_y - hop)

        if self.key == "matrix":
            if happy:
                pygame.draw.ellipse(surface, CLR_MATRIX_DARK, (x - 20, by - 32, 40, 32))
                pygame.draw.ellipse(surface, CLR_MATRIX, (x - 17, by - 29, 34, 26))
                pygame.draw.rect(surface, CLR_INK, (x - 8, by - 21, 4, 5))
                pygame.draw.rect(surface, CLR_INK, (x + 4, by - 21, 4, 5))
                pygame.draw.arc(surface, CLR_INK, (x - 8, by - 16, 16, 10), math.pi, 2 * math.pi, 2)
            else:
                pygame.draw.ellipse(surface, (30, 48, 38), (x - 28, foot_y - 14, 56, 14))
                pygame.draw.line(surface, CLR_RED, (x - 10, foot_y - 10), (x - 4, foot_y - 4), 2)
                pygame.draw.line(surface, CLR_RED, (x - 4, foot_y - 10), (x - 10, foot_y - 4), 2)
                pygame.draw.line(surface, CLR_RED, (x + 4, foot_y - 10), (x + 10, foot_y - 4), 2)
                pygame.draw.line(surface, CLR_RED, (x + 10, foot_y - 10), (x + 4, foot_y - 4), 2)

        elif self.key == "labyrinth":
            if happy:
                for lx in (-10, 0, 10):
                    pygame.draw.rect(surface, CLR_INK, (x + lx - 3, by - 14, 6, 14))
                    pygame.draw.rect(surface, CLR_WHITE, (x + lx - 2, by - 14, 4, 11))
                pygame.draw.ellipse(surface, CLR_INK, (x - 18, by - 36, 36, 25))
                pygame.draw.ellipse(surface, CLR_WHITE, (x - 15, by - 33, 30, 19))
                pygame.draw.rect(surface, CLR_INK, (x - 7, by - 27, 4, 5))
                pygame.draw.rect(surface, CLR_INK, (x + 3, by - 27, 4, 5))
            else:
                pygame.draw.ellipse(surface, CLR_INK, (x - 24, foot_y - 18, 48, 18))
                pygame.draw.ellipse(surface, (152, 156, 168), (x - 21, foot_y - 15, 42, 12))
                pygame.draw.line(surface, CLR_INK, (x - 10, foot_y - 12), (x - 4, foot_y - 6), 2)
                pygame.draw.line(surface, CLR_INK, (x - 4, foot_y - 12), (x - 10, foot_y - 6), 2)
                pygame.draw.line(surface, CLR_INK, (x + 4, foot_y - 12), (x + 10, foot_y - 6), 2)
                pygame.draw.line(surface, CLR_INK, (x + 10, foot_y - 12), (x + 4, foot_y - 6), 2)

        elif self.key == "world_journey":
            if happy:
                pygame.draw.rect(surface, CLR_INK, (x - 13, by - 34, 26, 34))
                pygame.draw.rect(surface, CLR_CYAN, (x - 10, by - 31, 20, 28))
                pygame.draw.rect(surface, CLR_WHITE, (x - 6, by - 25, 12, 7))
                pygame.draw.rect(surface, CLR_INK, (x - 4, by - 23, 3, 3))
                pygame.draw.rect(surface, CLR_INK, (x + 2, by - 23, 3, 3))
            else:
                pygame.draw.rect(surface, (36, 56, 74), (x - 20, foot_y - 16, 40, 16))
                pygame.draw.rect(surface, CLR_INK, (x - 20, foot_y - 16, 40, 16), 2)
                pygame.draw.line(surface, CLR_RED, (x - 8, foot_y - 11), (x - 2, foot_y - 5), 2)
                pygame.draw.line(surface, CLR_RED, (x - 2, foot_y - 11), (x - 8, foot_y - 5), 2)

        else:
            if happy:
                cy = by - 19
                pygame.draw.circle(surface, CLR_INK, (x, cy), 19)
                pygame.draw.circle(surface, CLR_PINK, (x, cy), 16)
                pygame.draw.arc(surface, CLR_CYAN, (x - 21, cy - 21, 42, 38), 0.1, math.pi - 0.1, 4)
                pygame.draw.rect(surface, CLR_WHITE, (x - 7, cy - 5, 4, 4))
                pygame.draw.rect(surface, CLR_WHITE, (x + 3, cy - 5, 4, 4))
                pygame.draw.arc(surface, CLR_INK, (x - 7, cy + 1, 14, 8), math.pi, 2 * math.pi, 2)
            else:
                pygame.draw.ellipse(surface, (58, 42, 68), (x - 22, foot_y - 15, 44, 15))
                pygame.draw.ellipse(surface, CLR_INK, (x - 22, foot_y - 15, 44, 15), 2)
                pygame.draw.line(surface, CLR_RED, (x - 8, foot_y - 10), (x - 2, foot_y - 5), 2)
                pygame.draw.line(surface, CLR_RED, (x - 2, foot_y - 10), (x - 8, foot_y - 5), 2)

    def _draw_disco_bg(self, surface: pygame.Surface, ruined: bool, t: float):
        energy = 0.25 if ruined else 1.0
        s1 = 0.5 + 0.5 * math.sin(t * (0.2 if ruined else 1.3))
        s2 = 0.5 + 0.5 * math.cos(t * (0.2 if ruined else 0.9))
        top = (int((42 + 62 * s1) * energy), int((10 + 18 * s2) * energy), int((92 + 64 * (1 - s1)) * energy))
        mid = (int((124 + 86 * s2) * energy), int((24 + 28 * s1) * energy), int((148 + 56 * s1) * energy))
        bot = (int((186 + 54 * s1) * energy), int((32 + 44 * s2) * energy), int((124 + 78 * s2) * energy))
        half_h = INTERNAL_HEIGHT // 2
        for y in range(0, INTERNAL_HEIGHT, 10):
            if y < half_h:
                k = y / half_h
                c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
            else:
                k = (y - half_h) / (INTERNAL_HEIGHT - half_h)
                c = tuple(int(mid[i] + (bot[i] - mid[i]) * k) for i in range(3))
            pygame.draw.rect(surface, c, (0, y, INTERNAL_WIDTH, 10))

        grid_y0 = 460
        gc = (int(240 * energy), int(110 * energy), int(210 * energy))
        scroll = 0 if ruined else int((t * 180.0) % 64.0)
        for i in range(6):
            gy = grid_y0 + int((i ** 1.55) * 18)
            if gy < INTERNAL_HEIGHT:
                pygame.draw.line(surface, gc, (0, gy), (INTERNAL_WIDTH, gy), 2)
        for gx in range(-64, INTERNAL_WIDTH + 128, 64):
            tx = gx - scroll
            bx = int(INTERNAL_WIDTH / 2 + (tx - INTERNAL_WIDTH / 2) * 1.9)
            pygame.draw.line(surface, gc, (tx, grid_y0), (bx, INTERNAL_HEIGHT), 1)

        bw = INTERNAL_WIDTH // 24
        for i in range(24):
            hv = 0.06 if ruined else (0.28 + abs(math.sin(t * 6.0 + i * 0.5)) * 0.65)
            bh = int(hv * 130)
            eq_s = pygame.Surface((bw - 6, bh), pygame.SRCALPHA)
            eq_s.fill((255, 220, 255, 58) if not ruined else (110, 80, 120, 42))
            surface.blit(eq_s, (i * bw + 3, grid_y0 - bh))

        rx = 0.55 if ruined else t * 1.1
        ry = 0.80 if ruined else t * 1.6
        cx, cy = INTERNAL_WIDTH * 0.5, 260.0
        proj = []
        for vx, vy, vz in self.cube_verts:
            cyx, syx = math.cos(rx), math.sin(rx)
            vy, vz = vy * cyx - vz * syx, vy * syx + vz * cyx
            cyy, syy = math.cos(ry), math.sin(ry)
            vx, vz = vx * cyy + vz * syy, -vx * syy + vz * cyy
            f = 340.0 / max(0.8, 4.2 + vz)
            proj.append((int(cx + vx * f), int(cy + vy * f)))
        ecol = (90, 50, 72) if ruined else CLR_WHITE
        gcol = (52, 24, 38) if ruined else CLR_CYAN
        for a, b in self.cube_edges:
            pygame.draw.line(surface, gcol, proj[a], proj[b], 5)
            pygame.draw.line(surface, ecol, proj[a], proj[b], 2)

        pygame.draw.rect(surface, CLR_INK, (0, self.floor_y, INTERNAL_WIDTH, 6))
        pygame.draw.rect(surface, CLR_PINK if not ruined else (86, 42, 68), (0, self.floor_y + 2, INTERNAL_WIDTH, 2))
        for tx in self.tramp_xs:
            _draw_mini_trampoline(surface, tx, self.floor_y, ruined=ruined)

    def draw(self, surface: pygame.Surface):
        ruined = self.timer >= (self.happy_dur + self.trans_dur)
        t = self.timer

        if self.key == "matrix":
            surface.fill(CLR_BG_MATRIX if not ruined else (10, 6, 8))
            for col in self.m_cols:
                cx, hy, n = col["x"], col["y"], col["len"]
                for i in range(n):
                    cy = int(hy - i * 20)
                    if -24 <= cy <= INTERNAL_HEIGHT:
                        ch = col["chars"][i % len(col["chars"])]
                        if ruined:
                            surface.blit(self.m_dead[ch], (cx, cy))
                        elif i == 0:
                            surface.blit(self.m_hi[ch], (cx, cy))
                        else:
                            ms = self.m_green[ch]
                            ms.set_alpha(max(30, 240 - int((i / n) * 205)))
                            surface.blit(ms, (cx, cy))
                            ms.set_alpha(255)
            for pr in self.platforms:
                _draw_matrix_platform(surface, pr, ruined=ruined)

        elif self.key == "labyrinth":
            surface.fill(CLR_SKY if not ruined else (50, 56, 70))
            for s in self.sky_stripes:
                flick = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(s["ph"]))
                a = int((s["a"] if not ruined else s["a"] * 0.3) * flick)
                ws = pygame.Surface((s["w"], s["h"]), pygame.SRCALPHA)
                ws.fill((255, 255, 255, max(6, a)))
                surface.blit(ws, (int(s["x"]), int(s["y"])))
            for pr in self.platforms:
                _draw_three_stripe_platform(surface, pr, ruined=ruined)

        elif self.key == "world_journey":
            surface.blit(self.space_bg, (0, 0))
            if ruined:
                ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                ov.fill((28, 8, 14, 155))
                surface.blit(ov, (0, 0))
            for pr in self.platforms:
                _draw_space_platform(surface, pr, ruined=ruined)

        else:
            self._draw_disco_bg(surface, ruined, t)

        if ruined:
            for fx, fy in self.fire_spots:
                fh = 24 + int(math.sin(t * 14.0 + fx) * 8)
                pygame.draw.polygon(surface, CLR_LAVA, [(fx - 14, fy), (fx, fy - fh), (fx + 14, fy)])
                pygame.draw.polygon(surface, CLR_AMBER, [(fx - 7, fy), (fx, fy - fh // 2), (fx + 7, fy)])

        for res in self.residents:
            self._draw_resident(surface, int(res["x"]), int(res["foot_y"]), happy=(not ruined), t=t, ph=res["ph"])

        if self.happy_dur <= self.timer < self.happy_dur + self.trans_dur:
            u = (self.timer - self.happy_dur) / self.trans_dur
            a = int(math.sin(u * math.pi) * 235)
            fl = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            fl.fill((0, 0, 0, a))
            surface.blit(fl, (0, 0))

        if self.timer < 0.45:
            a = int((1.0 - self.timer / 0.45) * 255)
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, a))
            surface.blit(ov, (0, 0))
        elif self.timer > self.total_dur - 0.55:
            a = int(((self.timer - (self.total_dur - 0.55)) / 0.55) * 255)
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, min(255, a)))
            surface.blit(ov, (0, 0))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 9-Й МИССИИ
# ==============================================================================
class Mission9Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.player_sprite, self.other_skins = load_equipped_and_other_skins()
        self.hell_bg = load_hell_bg()
        self.space_bg = load_space_bg()

        self.font_huge = load_font(44, bold=True, mono=False)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)

        self.phase = "FALL_FROM_HELL"
        self.floor_y = 540

        self.fall_t = 0.0
        self.px = 450.0
        self.py = -90.0
        self.pvy = 260.0
        self.squish_t = 0.0
        self.embers = [
            {"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(0, INTERNAL_HEIGHT),
             "vy": random.uniform(-420, -180), "sz": random.choice([3, 5, 6])}
            for _ in range(38)
        ]

        self.copy_x = INTERNAL_WIDTH + 60.0
        self.copy_target_x = 780.0
        self.both_alpha = 255.0

        self.copy_dialogue = [
            ("self", "Ты кто? Почему ты так похож на меня?"),
            ("copy", "Я - это и есть ты. Из-за меня ты постоянно срываешься и убиваешь всех невинных в Измерениях. Может, тебе не место в Измерениях."),
            ("self", "Так это ты... Это ты... Из-за тебя..."),
            ("copy", "Ты действительно в это веришь? Меня нет. Я - твоя душа."),
        ]

        self.black_dlg_1 = [
            ("thought", "Ты убил их всех. Ты не жалел их. Ты лишь убивал одного за другим."),
            ("self", "Какая я мразь."),
        ]

        self.black_dlg_2 = [
            ("thought", "Все эти Измерения. Они опустели из-за тебя."),
            ("thought", "Знаешь... За все время твоего \"путешествия\", я заметил одно: ты меня вообще не слушаешь."),
            ("self", "Извини меня..."),
            ("thought", "Какой от этого смысл. Меня - нет. Я - твоя душа."),
        ]

        self.dlg_lines: List[Tuple[str, str]] = []
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = None

        self.boss_kinds = ["matrix_monster", "labyrinth_boss", "disc_dj", "hidden_knot", "friend_symbols"]
        self.boss_idx = 0
        self.cur_boss: Optional[DissolvingBoss] = None

        self.world_keys = ["matrix", "labyrinth", "world_journey", "disco"]
        self.world_idx = 0
        self.cur_world: Optional[RuinedWorldScene] = None

        # Undertale-сцена душ (6 других скинов Speedy без nuarspeedy.png, без кружков и серых линий)
        self.souls_t = 0.0
        self.souls_visible = 0
        self.soul_spawn_timer = 0.0
        self.soul_pop_times: List[float] = [-1.0] * 6
        self.orbit_angle = -math.pi * 0.5
        self.orbit_after_all = 0.0
        self.orbit_speed = 0.0
        self.soul_stage = "spawn"
        self.soul_stage_t = 0.0
        self.soul_radius = 205.0
        self.soul_trails: List[List[Tuple[float, float]]] = [[] for _ in range(6)]
        self.absorb_rings: List[Dict[str, Any]] = []
        self.after_sparks: List[Dict[str, Any]] = []
        self.flash_alpha = 0.0
        self.vow_text = "Я убью тебя, Нуар."
        self.vow_char = 0
        self.vow_timer = 0.0
        self.end_fade = 0.0

        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    def _trigger_shake(self, dur: float, intensity: float):
        self.shake_timer = max(self.shake_timer, dur)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _start_dialogue(self, phase: str, lines: List[Tuple[str, str]], next_fn):
        self.phase = phase
        self.dlg_lines = lines
        self.dlg_idx = 0
        self.dlg_char = 0
        self.dlg_timer = 0.0
        self.dlg_pause = 0.0
        self.dlg_next_fn = next_fn

    def _start_weeping_bosses(self):
        self.phase = "WEEPING_BOSSES"
        self.boss_idx = 0
        self.cur_boss = DissolvingBoss(self.boss_kinds[0])
        self.audio.play_music("stupididiot", loop=True, vol=0.82)

    def _start_ruined_worlds(self):
        self.phase = "RUINED_WORLDS"
        self.world_idx = 0
        self.cur_world = RuinedWorldScene(self.world_keys[0], self.space_bg)

    def _start_souls_finale(self):
        self.phase = "SOULS_FINALE"
        self.souls_t = 0.0
        self.souls_visible = 0
        self.soul_spawn_timer = 0.55
        self.soul_pop_times = [-1.0] * 6
        self.orbit_angle = -math.pi * 0.5
        self.orbit_after_all = 0.0
        self.orbit_speed = 0.0
        self.soul_stage = "spawn"
        self.soul_stage_t = 0.0
        self.soul_radius = 205.0
        self.soul_trails = [[] for _ in range(6)]
        self.absorb_rings.clear()
        self.after_sparks.clear()
        self.flash_alpha = 0.0
        self.vow_char = 0
        self.vow_timer = 0.0
        self.end_fade = 0.0
        self.audio.play_music("finale", loop=False, vol=0.88)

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
                if self.phase in ("COPY_DIALOGUE", "BLACK_DIALOGUE_1", "BLACK_DIALOGUE_2") and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_dialogue()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase in ("COPY_DIALOGUE", "BLACK_DIALOGUE_1", "BLACK_DIALOGUE_2"):
                    self._advance_dialogue()

    def _advance_dialogue(self):
        if self.dlg_idx >= len(self.dlg_lines):
            return
        _, txt = self.dlg_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_char = len(txt)
        else:
            self.dlg_idx += 1
            self.dlg_char = 0
            self.dlg_timer = 0.0
            self.dlg_pause = 0.0
            if self.dlg_idx >= len(self.dlg_lines) and self.dlg_next_fn:
                self.dlg_next_fn()

    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        if self.phase == "FALL_FROM_HELL":
            self._update_fall(dt)
        elif self.phase == "COPY_ENTER":
            self.copy_x -= 180.0 * dt
            if self.copy_x <= self.copy_target_x:
                self.copy_x = self.copy_target_x
                self._start_dialogue("COPY_DIALOGUE", self.copy_dialogue, self._start_both_vanish)
        elif self.phase in ("COPY_DIALOGUE", "BLACK_DIALOGUE_1", "BLACK_DIALOGUE_2"):
            self._update_dialogue(dt)
        elif self.phase == "BOTH_VANISH":
            self.both_alpha = max(0.0, self.both_alpha - 210.0 * dt)
            if self.both_alpha <= 0.0:
                self._start_weeping_bosses()
        elif self.phase == "WEEPING_BOSSES":
            if self.cur_boss and not self.cur_boss.update(dt):
                self.boss_idx += 1
                if self.boss_idx >= len(self.boss_kinds):
                    self._start_dialogue("BLACK_DIALOGUE_1", self.black_dlg_1, self._start_ruined_worlds)
                else:
                    self.cur_boss = DissolvingBoss(self.boss_kinds[self.boss_idx])
        elif self.phase == "RUINED_WORLDS":
            if self.cur_world and not self.cur_world.update(dt):
                self.world_idx += 1
                if self.world_idx >= len(self.world_keys):
                    self._start_dialogue("BLACK_DIALOGUE_2", self.black_dlg_2, self._start_souls_finale)
                else:
                    self.cur_world = RuinedWorldScene(self.world_keys[self.world_idx], self.space_bg)
        elif self.phase == "SOULS_FINALE":
            self._update_souls_finale(dt)

    def _update_fall(self, dt: float):
        self.fall_t += dt
        for em in self.embers:
            em["y"] += em["vy"] * dt
            if em["y"] < -10:
                em["y"] = INTERNAL_HEIGHT + 10
                em["x"] = random.uniform(0, INTERNAL_WIDTH)

        land_y = float(self.floor_y) - 48.0
        if self.py < land_y:
            self.pvy = min(820.0, self.pvy + 980.0 * dt)
            self.py = min(land_y, self.py + self.pvy * dt)
            if self.py >= land_y:
                self.squish_t = 0.25
                self.audio.play("land")
                self._trigger_shake(0.18, 6.0)
        else:
            if self.squish_t > 0:
                self.squish_t = max(0.0, self.squish_t - dt)
            if self.fall_t >= 2.6:
                self.phase = "COPY_ENTER"

    def _start_both_vanish(self):
        self.phase = "BOTH_VANISH"
        self.both_alpha = 255.0

    def _update_dialogue(self, dt: float):
        if self.dlg_idx >= len(self.dlg_lines):
            return
        who, txt = self.dlg_lines[self.dlg_idx]
        if self.dlg_char < len(txt):
            self.dlg_timer += dt
            if self.dlg_timer >= 0.032:
                self.dlg_timer = 0.0
                self.dlg_char += 1
                if self.dlg_char % 2 == 0:
                    self.audio.play("type_copy" if who == "copy" else "type")
        else:
            self.dlg_pause += dt
            wait = 1.65 if len(txt) < 60 else 2.55
            if self.dlg_pause >= wait:
                self._advance_dialogue()

    def _soul_pos(self, idx: int, cx: float, cy: float, radius: float) -> Tuple[float, float]:
        a = self.orbit_angle + idx * (2.0 * math.pi / 6.0)
        return (cx + math.cos(a) * radius, cy + math.sin(a) * radius * 0.90)

    def _update_souls_finale(self, dt: float):
        self.souls_t += dt
        cx, cy = INTERNAL_WIDTH / 2.0, INTERNAL_HEIGHT / 2.0

        if self.soul_stage == "spawn":
            self.soul_spawn_timer -= dt
            if self.souls_visible < 6 and self.soul_spawn_timer <= 0:
                idx = self.souls_visible
                self.soul_pop_times[idx] = self.souls_t
                self.audio.play(f"soul_{idx}")
                self._trigger_shake(0.10, 4.0)
                self.souls_visible += 1
                self.soul_spawn_timer = 0.72 if self.souls_visible < 6 else 0.65
            elif self.souls_visible >= 6 and self.soul_spawn_timer <= 0:
                self.soul_stage = "spin"
                self.soul_stage_t = 0.0
                self.orbit_after_all = 0.0
                self.orbit_speed = 0.8

        elif self.soul_stage == "spin":
            target_rot = 2.5 * 2.0 * math.pi
            progress = min(1.0, self.orbit_after_all / target_rot)
            self.orbit_speed = 1.0 + (progress ** 1.35) * 6.8
            d_ang = self.orbit_speed * dt
            self.orbit_angle += d_ang
            self.orbit_after_all += d_ang

            self.soul_radius = 205.0 - progress * 24.0 + math.sin(self.souls_t * 10.0) * (4.0 + progress * 10.0)

            if progress > 0.65:
                self._trigger_shake(0.06, 2.0 + (progress - 0.65) * 8.0)

            for i in range(6):
                px, py = self._soul_pos(i, cx, cy, self.soul_radius)
                self.soul_trails[i].append((px, py))
                if len(self.soul_trails[i]) > 18:
                    self.soul_trails[i].pop(0)

            if self.orbit_after_all >= target_rot:
                self.soul_stage = "expand"
                self.soul_stage_t = 0.0
                self.audio.play("soul_charge")

        elif self.soul_stage == "expand":
            self.soul_stage_t += dt
            u = min(1.0, self.soul_stage_t / 0.36)
            ease = 1.0 - (1.0 - u) ** 3
            self.soul_radius = 181.0 + ease * 108.0
            self.orbit_angle += (1.8 * (1.0 - u)) * dt
            self._trigger_shake(0.08, 4.0 + u * 5.0)
            if self.soul_stage_t >= 0.42:
                self.soul_stage = "rush"
                self.soul_stage_t = 0.0

        elif self.soul_stage == "rush":
            self.soul_stage_t += dt
            u = min(1.0, self.soul_stage_t / 0.19)
            self.soul_radius = 289.0 * (1.0 - u * u * u)
            for i in range(6):
                px, py = self._soul_pos(i, cx, cy, self.soul_radius)
                self.soul_trails[i].append((px, py))
                if len(self.soul_trails[i]) > 22:
                    self.soul_trails[i].pop(0)
            if self.soul_stage_t >= 0.19:
                self.soul_stage = "flash"
                self.soul_stage_t = 0.0
                self.flash_alpha = 255.0
                self.audio.play("soul_fuse")
                self._trigger_shake(0.50, 15.0)
                for col in UNDERTALE_SOUL_COLORS:
                    self.absorb_rings.append({"col": col, "t": 0.0})
                for _ in range(56):
                    ang = random.random() * math.pi * 2
                    spd = random.uniform(70, 320)
                    self.after_sparks.append({
                        "x": cx, "y": cy,
                        "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd,
                        "col": random.choice(UNDERTALE_SOUL_COLORS + [CLR_WHITE]),
                        "life": random.uniform(0.7, 1.5),
                    })

        elif self.soul_stage == "flash":
            self.soul_stage_t += dt
            self.flash_alpha = max(0.0, 255.0 * (1.0 - self.soul_stage_t / 1.05))
            if self.soul_stage_t >= 1.25:
                self.soul_stage = "vow"
                self.soul_stage_t = 0.0
                self.audio.play("vow")

        elif self.soul_stage == "vow":
            self.soul_stage_t += dt
            if self.vow_char < len(self.vow_text):
                self.vow_timer += dt
                if self.vow_timer >= 0.078:
                    self.vow_timer = 0.0
                    self.vow_char += 1
            elif self.soul_stage_t >= 3.2:
                self.soul_stage = "fadeout"
                self.soul_stage_t = 0.0
                self.audio.fadeout_music(1400)

        elif self.soul_stage == "fadeout":
            self.soul_stage_t += dt
            self.end_fade = min(255.0, (self.soul_stage_t / 1.5) * 255.0)
            if self.soul_stage_t >= 1.7:
                self.completed = True
                self.running = False

        self.absorb_rings = [r for r in self.absorb_rings if self._tick_ring(r, dt)]
        self.after_sparks = [s for s in self.after_sparks if self._tick_spark(s, dt)]

    def _tick_ring(self, r: Dict[str, Any], dt: float) -> bool:
        r["t"] += dt
        return r["t"] < 1.1

    def _tick_spark(self, s: Dict[str, Any], dt: float) -> bool:
        s["x"] += s["vx"] * dt
        s["y"] += s["vy"] * dt
        s["vx"] *= 0.96
        s["vy"] *= 0.96
        s["life"] -= dt
        return s["life"] > 0

    def draw(self):
        self.canvas.fill(CLR_BLACK)
        ox = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0
        oy = int(random.uniform(-self.shake_intensity, self.shake_intensity)) if self.shake_timer > 0 else 0

        if self.phase == "FALL_FROM_HELL":
            self._draw_fall(ox, oy)
        elif self.phase in ("COPY_ENTER", "COPY_DIALOGUE", "BOTH_VANISH"):
            self._draw_copy_scene(ox, oy)
        elif self.phase == "WEEPING_BOSSES":
            if self.cur_boss:
                self.cur_boss.draw(self.canvas, INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy)
        elif self.phase in ("BLACK_DIALOGUE_1", "BLACK_DIALOGUE_2"):
            self._draw_black_dialogue()
        elif self.phase == "RUINED_WORLDS":
            if self.cur_world:
                self.cur_world.draw(self.canvas)
        elif self.phase == "SOULS_FINALE":
            self._draw_souls_finale(ox, oy)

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

    def _draw_fall(self, ox: int, oy: int):
        hell_alpha = max(0, int((1.0 - min(1.0, self.fall_t / 1.55)) * 255))
        if hell_alpha > 4:
            self.hell_bg.set_alpha(hell_alpha)
            self.canvas.blit(self.hell_bg, (0, 0))
            self.hell_bg.set_alpha(255)
            for em in self.embers:
                pygame.draw.rect(self.canvas, CLR_LAVA, (int(em["x"]), int(em["y"]), em["sz"], em["sz"]))

        pygame.draw.line(self.canvas, (34, 34, 42), (0, self.floor_y + oy), (INTERNAL_WIDTH, self.floor_y + oy), 2)

        sp = self.player_sprite
        if self.squish_t > 0:
            k = self.squish_t / 0.25
            w = int(sp.get_width() * (1.0 + 0.24 * k))
            h = int(sp.get_height() * (1.0 - 0.24 * k))
            squished = pygame.transform.scale(sp, (w, h))
            self.canvas.blit(squished, (int(self.px + 19 - w // 2 + ox), int(self.floor_y - h + oy)))
        else:
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

    def _draw_copy_scene(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        pygame.draw.line(self.canvas, (34, 34, 42), (0, self.floor_y + oy), (INTERNAL_WIDTH, self.floor_y + oy), 2)

        alpha = int(self.both_alpha)
        sp_left = self.player_sprite.copy()
        sp_copy = pygame.transform.flip(self.player_sprite, True, False)
        sp_left.set_alpha(alpha)
        sp_copy.set_alpha(alpha)

        self.canvas.blit(sp_left, (int(self.px + ox), int(self.py + oy)))
        self.canvas.blit(sp_copy, (int(self.copy_x + ox), int(self.py + oy)))

        if self.phase == "COPY_DIALOGUE" and self.dlg_idx < len(self.dlg_lines):
            who, txt = self.dlg_lines[self.dlg_idx]
            shown = txt[:self.dlg_char]
            if who == "self":
                draw_wrapped_above(self.canvas, self.font_sub, shown, CLR_TEXT_PRIMARY,
                                   int(self.px + 19), int(self.py - 28), max_w=420)
            else:
                draw_wrapped_above(self.canvas, self.font_sub, shown, CLR_TEXT_COPY,
                                   int(self.copy_x + 19), int(self.py - 28), max_w=480)

    def _draw_black_dialogue(self):
        self.canvas.fill(CLR_BLACK)
        if self.dlg_idx >= len(self.dlg_lines):
            return
        who, txt = self.dlg_lines[self.dlg_idx]
        shown = txt[:self.dlg_char]
        col = CLR_TEXT_THOUGHT if who == "thought" else CLR_TEXT_PRIMARY
        lines = wrap_text(shown, self.font_head, INTERNAL_WIDTH - 160)
        lh = self.font_head.get_height() + 10
        sy = INTERNAL_HEIGHT // 2 - (len(lines) * lh) // 2
        for i, ln in enumerate(lines):
            draw_text(self.canvas, self.font_head, ln, col, center=(INTERNAL_WIDTH // 2, sy + i * lh + lh // 2))

    def _draw_souls_finale(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        cx, cy = INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy

        # Только чистые души без кружков вокруг и без серых лучей/линий
        if self.soul_stage in ("spawn", "spin", "expand", "rush"):
            for i in range(self.souls_visible):
                col = UNDERTALE_SOUL_COLORS[i]
                sk = self.other_skins[i]

                tr = self.soul_trails[i]
                if len(tr) >= 2:
                    line_s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
                    for ti in range(len(tr) - 1):
                        ak = (ti + 1) / len(tr)
                        p0 = (int(tr[ti][0] + ox), int(tr[ti][1] + oy))
                        p1 = (int(tr[ti + 1][0] + ox), int(tr[ti + 1][1] + oy))
                        pygame.draw.line(line_s, (*col, int(135 * ak)), p0, p1, max(2, int(8 * ak)))
                    self.canvas.blit(line_s, (0, 0))
                    for back in (4, 8, 12):
                        if len(tr) > back:
                            gx, gy = tr[-back]
                            ghost = sk.copy()
                            ghost.set_alpha(max(24, 120 - back * 8))
                            self.canvas.blit(ghost, ghost.get_rect(center=(int(gx + ox), int(gy + oy))))

                sx_f, sy_f = self._soul_pos(i, cx, cy, self.soul_radius)
                if self.soul_stage == "expand":
                    sx_f += random.uniform(-4, 4)
                    sy_f += random.uniform(-4, 4)
                sx, sy = int(sx_f), int(sy_f)

                age = max(0.0, self.souls_t - self.soul_pop_times[i])
                if age < 0.28:
                    u = age / 0.28
                    sc = 1.0 + math.sin(u * math.pi) * 0.35 if u > 0.35 else (u / 0.35) * 1.15
                else:
                    sc = 1.0 + math.sin(self.souls_t * 6.0 + i) * 0.04

                sw = max(2, int(sk.get_width() * sc))
                sh = max(2, int(sk.get_height() * sc))
                drawn = pygame.transform.scale(sk, (sw, sh)) if (sw, sh) != sk.get_size() else sk
                self.canvas.blit(drawn, drawn.get_rect(center=(sx, sy)))

        for ri, r in enumerate(self.absorb_rings):
            p = r["t"] / 1.1
            rad = int(20 + (p ** 0.75) * (620 + ri * 55))
            alpha = max(0, int((1.0 - p) * 210))
            rs = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(rs, (*r["col"], alpha), (rad + 6, rad + 6), rad, 5)
            self.canvas.blit(rs, (cx - rad - 6, cy - rad - 6))

        for sp_p in self.after_sparks:
            sz = 4 if sp_p["life"] > 0.5 else 2
            pygame.draw.rect(self.canvas, sp_p["col"], (int(sp_p["x"] + ox), int(sp_p["y"] + oy), sz, sz))

        if self.soul_stage in ("flash", "vow", "fadeout"):
            rad = 95 + int(math.sin(self.souls_t * 5.0) * 12)
            gs = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (255, 255, 255, 38), (rad, rad), rad)
            self.canvas.blit(gs, (cx - rad, cy - rad))

        big = pygame.transform.scale(
            self.player_sprite,
            (int(self.player_sprite.get_width() * 1.35), int(self.player_sprite.get_height() * 1.35))
        )
        self.canvas.blit(big, big.get_rect(center=(cx, cy)))

        if self.flash_alpha > 1.0:
            fl = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            fl.fill((255, 255, 255, int(self.flash_alpha)))
            self.canvas.blit(fl, (0, 0))

        if self.soul_stage in ("vow", "fadeout"):
            shown = self.vow_text[:self.vow_char]
            draw_text(self.canvas, self.font_huge, shown, CLR_RED_HI,
                      center=(INTERNAL_WIDTH // 2 + ox, cy - 110 + oy),
                      shadow_col=CLR_RED_DARK, shadow_off=3)

        if self.end_fade > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.end_fade)))
            self.canvas.blit(ov, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 9")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission9Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()