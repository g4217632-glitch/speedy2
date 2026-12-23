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
CLR_WHITE        = (252, 254, 255)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_THOUGHT = (182, 226, 255)
CLR_TEXT_MUTED   = (176, 174, 204)

CLR_RED          = (240, 44, 66)
CLR_RED_HI       = (255, 154, 168)
CLR_RED_DARK     = (122, 14, 28)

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


# ==============================================================================
# АУДИО (musicfight.mp3 + ЖЁСТКОЕ ГУДЕНИЕ + AK-47)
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
        rng = random.Random(505)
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

    def _make_harsh_buzz_wav(self, dur: float = 0.90, vol: float = 0.38) -> bytes:
        """Жёсткий низкочастотный гудящий перегруз (ударная волна красного батута)."""
        rate = 22050
        n = max(1, int(rate * dur))
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))

        p1 = 0.0
        p2 = 0.0
        p3 = 0.0
        for i in range(n):
            t = i / n
            f1 = 58.0 - 12.0 * t
            f2 = 61.5 - 10.0 * t
            f3 = 117.0 - 18.0 * t
            p1 += 2.0 * math.pi * f1 / rate
            p2 += 2.0 * math.pi * f2 / rate
            p3 += 2.0 * math.pi * f3 / rate

            saw1 = 2.0 * ((p1 / (2.0 * math.pi)) % 1.0) - 1.0
            sq2 = 1.0 if math.sin(p2) >= 0 else -1.0
            sin3 = math.sin(p3)
            raw = (saw1 * 0.55 + sq2 * 0.45 + sin3 * 0.35) * 2.4
            clipped = max(-0.92, min(0.92, raw))
            env = min(1.0, t * 25.0) * ((1.0 - t) ** 0.7)
            val = int(max(-32767, min(32767, vol * env * clipped * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(110, 62, 0.18, 0.26, True)))
        self.sfx["bounce"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(280, 720, 0.11, 0.18, False)))
        self.sfx["harsh_buzz"] = pygame.mixer.Sound(io.BytesIO(self._make_harsh_buzz_wav(0.95, 0.40)))
        self.sfx["ak_shot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(240, 72, 0.09, 0.24, True, noise=True)))
        self.sfx["boss_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(340, 170, 0.06, 0.18, True)))
        self.sfx["boss_appear"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 620, 0.45, 0.28, True)))
        self.sfx["boss_die"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 42, 0.85, 0.34, True, noise=True)))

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
            "musicfight.mp3",
            os.path.join("Assets", "musicfight.mp3"),
            os.path.join("Assets", "sounds", "musicfight.mp3"),
            os.path.join("sounds", "musicfight.mp3"),
            "musicfight.ogg", "musicfight.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.88)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception as e:
                print(f"[Story5] Cannot play musicfight.mp3: {e}")

    def set_music_volume(self, vol: float):
        if self.enabled and self.music_playing:
            try:
                pygame.mixer.music.set_volume(max(0.0, min(1.0, vol)))
            except Exception:
                pass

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
# ВИЗУАЛ: AK-47, 3D-ОБЪЕКТ (ДО ПОЯВЛЕНИЯ БОССА), БОСС-ДИСК В НАУШНИКАХ, БАТУТЫ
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
    return pygame.transform.scale(s, (52, 22))


def draw_pixel_trampoline(surface: pygame.Surface, cx: int, floor_y: int,
                          is_red: bool = False, compress: float = 0.0,
                          ring_prog: Optional[float] = None):
    w = 104 if is_red else 92
    h = 28 if is_red else 24
    squish = int(compress * 10)
    top_y = floor_y - h + squish

    pygame.draw.rect(surface, CLR_INK, (cx - w // 2 + 6, floor_y - 14, 12, 14))
    pygame.draw.rect(surface, CLR_INK, (cx + w // 2 - 18, floor_y - 14, 12, 14))
    pygame.draw.rect(surface, (145, 155, 165), (cx - w // 2 + 8, floor_y - 12, 8, 12))
    pygame.draw.rect(surface, (145, 155, 165), (cx + w // 2 - 16, floor_y - 12, 8, 12))

    c_main = CLR_RED if is_red else CLR_GREEN
    c_hi = CLR_RED_HI if is_red else CLR_GREEN_HI
    c_lo = CLR_RED_DARK if is_red else CLR_GREEN_DARK

    pygame.draw.rect(surface, CLR_INK, (cx - 10, top_y + 12, 20, max(4, floor_y - (top_y + 12))))
    for sy in range(top_y + 14, floor_y - 2, 6):
        pygame.draw.rect(surface, c_hi, (cx - 7, sy, 14, 3))

    pad = pygame.Rect(cx - w // 2, top_y, w, 18)
    pygame.draw.rect(surface, CLR_INK, pad)
    pygame.draw.rect(surface, c_main, pad.inflate(-6, -6))
    pygame.draw.rect(surface, c_hi, (pad.x + 5, pad.y + 3, pad.w - 10, 4))
    pygame.draw.rect(surface, c_lo, (pad.x + 5, pad.bottom - 6, pad.w - 10, 3))

    if is_red:
        rad = 32 + int(math.sin(time.time() * 14.0) * 6)
        aura = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(aura, (255, 50, 75, 85), (rad + 4, rad + 4), rad, 3)
        surface.blit(aura, (cx - rad - 4, top_y - rad + 4))

    if ring_prog is not None and 0.0 <= ring_prog <= 1.0:
        rad = int(20 + (1.0 - ring_prog) * 64)
        alpha = int(60 + 185 * ring_prog)
        ring_s = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
        col = (*c_hi, alpha) if ring_prog > 0.68 else (*CLR_WHITE, alpha)
        pygame.draw.circle(ring_s, col, (rad + 6, rad + 6), rad, 3)
        surface.blit(ring_s, (cx - rad - 6, top_y - rad - 6))


def draw_disc_boss(surface: pygame.Surface, cx: float, cy: float, spin_angle: float,
                   beat_pulse: float, stunned: bool, hurt_flash: float, t: float,
                   appear_scale: float = 1.0):
    """Босс: круглое лицо в форме диска, в наушниках, крутится под музыку."""
    sc = max(0.05, appear_scale * (1.0 + (0.0 if stunned else beat_pulse * 0.14)))
    rad = int(112 * sc)
    ix = int(cx + (math.sin(t * 50.0) * 5 if stunned else 0))
    iy = int(cy + (math.cos(t * 42.0) * 4 if stunned else math.sin(t * 3.0) * 14))

    glow_r = rad + 26
    glow_s = pygame.Surface((glow_r * 2 + 8, glow_r * 2 + 8), pygame.SRCALPHA)
    gcol = (255, 68, 184, 70 if not stunned else 28) if hurt_flash <= 0 else (255, 255, 255, 130)
    pygame.draw.circle(glow_s, gcol, (glow_r + 4, glow_r + 4), glow_r)
    surface.blit(glow_s, (ix - glow_r - 4, iy - glow_r - 4))

    disc_sz = (rad + 14) * 2
    disc_surf = pygame.Surface((disc_sz, disc_sz), pygame.SRCALPHA)
    dc = disc_sz // 2

    pygame.draw.circle(disc_surf, CLR_INK, (dc, dc), rad + 6)
    base_col = CLR_WHITE if hurt_flash > 0 else (188, 196, 224)
    pygame.draw.circle(disc_surf, base_col, (dc, dc), rad)

    if hurt_flash <= 0:
        for k in range(6):
            a0 = k * (math.pi / 3.0)
            a1 = a0 + 0.36
            p1 = (dc + math.cos(a0) * (rad - 4), dc + math.sin(a0) * (rad - 4))
            p2 = (dc + math.cos(a1) * (rad - 4), dc + math.sin(a1) * (rad - 4))
            scol = CLR_PINK if k % 2 == 0 else CLR_CYAN
            pygame.draw.polygon(disc_surf, scol, [(dc, dc), p1, p2])

        for r_ring in (int(rad * 0.84), int(rad * 0.68), int(rad * 0.52)):
            pygame.draw.circle(disc_surf, (78, 66, 118), (dc, dc), r_ring, 2)

        pygame.draw.circle(disc_surf, CLR_INK, (dc, dc), int(rad * 0.64) + 3)
        pygame.draw.circle(disc_surf, (236, 232, 250), (dc, dc), int(rad * 0.64))

    rot_disc = pygame.transform.rotate(disc_surf, -math.degrees(spin_angle))
    surface.blit(rot_disc, rot_disc.get_rect(center=(ix, iy)))

    face_ang = math.sin(spin_angle) * 0.14 if not stunned else math.sin(t * 20.0) * 0.25
    eye_dx = int(28 * sc)
    eye_y = iy - int(14 * sc)
    le = (ix - eye_dx + int(math.sin(face_ang) * 6), eye_y - int(math.sin(face_ang) * 4))
    re = (ix + eye_dx + int(math.sin(face_ang) * 6), eye_y + int(math.sin(face_ang) * 4))

    if stunned:
        es = max(6, int(14 * sc))
        for ex, ey in (le, re):
            pygame.draw.line(surface, CLR_INK, (ex - es, ey - es), (ex + es, ey + es), 6)
            pygame.draw.line(surface, CLR_INK, (ex + es, ey - es), (ex - es, ey + es), 6)
            pygame.draw.line(surface, CLR_RED, (ex - es + 2, ey - es + 2), (ex + es - 2, ey + es - 2), 2)
            pygame.draw.line(surface, CLR_RED, (ex + es - 2, ey - es + 2), (ex - es + 2, ey + es - 2), 2)
        mr = pygame.Rect(ix - int(22 * sc), iy + int(14 * sc), int(44 * sc), int(22 * sc))
        pygame.draw.ellipse(surface, CLR_INK, mr)
        pygame.draw.ellipse(surface, CLR_RED_DARK, mr.inflate(-8, -8))
    else:
        er = max(6, int(15 * sc))
        for ex, ey in (le, re):
            pygame.draw.circle(surface, CLR_INK, (ex, ey), er + 3)
            pygame.draw.circle(surface, CLR_WHITE, (ex, ey), er)
            pygame.draw.circle(surface, CLR_PINK if beat_pulse > 0.4 else CLR_PURPLE, (ex - 2, ey), max(3, er // 2))
            pygame.draw.circle(surface, CLR_WHITE, (ex - 5, ey - 4), max(2, er // 4))
        mw = int((46 + beat_pulse * 12) * sc)
        mh = int((20 + beat_pulse * 10) * sc)
        mrect = pygame.Rect(ix - mw // 2, iy + int(10 * sc), mw, mh)
        pygame.draw.arc(surface, CLR_INK, mrect, math.pi, 2 * math.pi, max(4, int(7 * sc)))

    band_r = rad + int(14 * sc)
    band_rect = pygame.Rect(ix - band_r, iy - band_r, band_r * 2, band_r * 2)
    pygame.draw.arc(surface, CLR_INK, band_rect, 0.05, math.pi - 0.05, max(8, int(20 * sc)))
    pygame.draw.arc(surface, CLR_PURPLE if not stunned else (90, 82, 110), band_rect.inflate(-6, -6), 0.08, math.pi - 0.08, max(5, int(11 * sc)))
    pygame.draw.arc(surface, CLR_CYAN if not stunned else (130, 130, 145), band_rect.inflate(-10, -10), 0.14, math.pi - 0.14, max(2, int(4 * sc)))

    cup_w = int(34 * sc)
    cup_h = int(76 * sc)
    pulse_cup = int(beat_pulse * 8 * sc) if not stunned else 0
    for side in (-1, 1):
        cx_cup = ix + side * (rad + int(8 * sc) + pulse_cup)
        cup_r = pygame.Rect(cx_cup - cup_w // 2, iy - cup_h // 2, cup_w, cup_h)
        pygame.draw.rect(surface, CLR_INK, cup_r)
        pygame.draw.rect(surface, (46, 38, 72), cup_r.inflate(-6, -6))
        led_col = CLR_RED if stunned else (CLR_PINK if beat_pulse > 0.35 else CLR_CYAN)
        pygame.draw.rect(surface, led_col, (cup_r.centerx - 4, cup_r.y + 10, 8, cup_r.h - 20))


# ==============================================================================
# ФОН
# ==============================================================================
class BossDiscoBackdrop:
    def __init__(self):
        self.t = 0.0
        self.rot_x = 0.0
        self.rot_y = 0.0
        self.beat_pulse = 0.0
        self.grid_scroll = 0.0
        self.eq_bars = [0.15] * 24
        self.corner_pops: List[Dict[str, Any]] = []

        self.cube_verts = [(x, y, z) for x in (-1.0, 1.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)]
        self.cube_edges = [
            (0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7),
            (4, 5), (4, 6), (5, 7), (6, 7),
        ]

    def trigger_beat(self, strong: bool = False):
        self.beat_pulse = 1.0 if strong else 0.7
        for i in range(len(self.eq_bars)):
            self.eq_bars[i] = random.uniform(0.4, 1.0) if strong else random.uniform(0.2, 0.8)
        for c in random.sample([0, 1, 2, 3], k=2 if strong else 1):
            self.corner_pops.append({
                "corner": c,
                "life": 0.45,
                "max_life": 0.45,
                "col": random.choice([CLR_PINK, CLR_CYAN, CLR_AMBER, CLR_WHITE]),
                "size": random.randint(24, 42),
                "angle": random.uniform(0, 360),
                "spin": random.uniform(-220, 220),
            })

    def update(self, dt: float, active_music: bool, stunned: bool):
        speed = 0.25 if (not active_music or stunned) else 1.0
        self.t += dt * speed
        self.rot_x += dt * 0.9 * speed
        self.rot_y += dt * 1.3 * speed
        self.beat_pulse = max(0.0, self.beat_pulse - dt * 3.4)
        self.grid_scroll = (self.grid_scroll + dt * (240.0 * speed + self.beat_pulse * 180.0)) % 64.0
        for i in range(len(self.eq_bars)):
            self.eq_bars[i] = max(0.08, self.eq_bars[i] - dt * 2.5)
        kept = []
        for cp in self.corner_pops:
            cp["life"] -= dt
            cp["angle"] += cp["spin"] * dt
            if cp["life"] > 0:
                kept.append(cp)
        self.corner_pops = kept

    def draw(self, surface: pygame.Surface, active_music: bool, stunned: bool,
             show_placeholder_3d: bool = False, dim: float = 1.0):
        energy = (0.35 if not active_music else (0.42 if stunned else 1.0)) * dim
        s1 = 0.5 + 0.5 * math.sin(self.t * 1.2)
        s2 = 0.5 + 0.5 * math.cos(self.t * 0.85)
        p = (self.beat_pulse * 26.0) if (active_music and not stunned) else 0.0

        top = (int(min(255, (38 + 56 * s1 + p) * energy)), int(10 * energy), int(min(255, (88 + 64 * s2 + p) * energy)))
        bot = (int(min(255, (180 + 50 * s2 + p) * energy)), int(28 * energy), int(min(255, (132 + 68 * s1) * energy)))

        step = 10
        for y in range(0, INTERNAL_HEIGHT, step):
            k = y / INTERNAL_HEIGHT
            c = (
                int(top[0] + (bot[0] - top[0]) * k),
                int(top[1] + (bot[1] - top[1]) * k),
                int(top[2] + (bot[2] - top[2]) * k),
            )
            pygame.draw.rect(surface, c, (0, y, INTERNAL_WIDTH, step))

        grid_y0 = 490
        gc = (int(220 * energy), int(100 * energy), int(210 * energy))
        for i in range(6):
            gy = grid_y0 + int((i ** 1.55) * 18)
            if gy < INTERNAL_HEIGHT:
                pygame.draw.line(surface, gc, (0, gy), (INTERNAL_WIDTH, gy), 2)
        for gx in range(-64, INTERNAL_WIDTH + 128, 64):
            tx = gx - int(self.grid_scroll)
            bx = int(INTERNAL_WIDTH / 2 + (tx - INTERNAL_WIDTH / 2) * 1.9)
            pygame.draw.line(surface, gc, (tx, grid_y0), (bx, INTERNAL_HEIGHT), 1)

        if active_music and not stunned:
            bw = INTERNAL_WIDTH // len(self.eq_bars)
            for i, hv in enumerate(self.eq_bars):
                bh = int(hv * 125 * dim)
                if bh > 2:
                    s = pygame.Surface((bw - 6, bh), pygame.SRCALPHA)
                    s.fill((255, 220, 255, 52))
                    surface.blit(s, (i * bw + 3, grid_y0 - bh))

        if show_placeholder_3d:
            cx, cy = INTERNAL_WIDTH * 0.68, INTERNAL_HEIGHT * 0.42
            proj = []
            for x, y, z in self.cube_verts:
                cyx, syx = math.cos(self.rot_x), math.sin(self.rot_x)
                y, z = y * cyx - z * syx, y * syx + z * cyx
                cyy, syy = math.cos(self.rot_y), math.sin(self.rot_y)
                x, z = x * cyy + z * syy, -x * syy + z * cyy
                f = 340.0 / max(0.8, 4.0 + z)
                proj.append((int(cx + x * f), int(cy + y * f)))
            for a, b in self.cube_edges:
                pygame.draw.line(surface, (110, 200, 235), proj[a], proj[b], 4)
                pygame.draw.line(surface, CLR_WHITE, proj[a], proj[b], 2)

        for cp in self.corner_pops:
            prog = 1.0 - cp["life"] / cp["max_life"]
            ease = math.sin(min(1.0, prog) * math.pi)
            dist = 32.0 + ease * 82.0
            c = cp["corner"]
            x = dist if c in (0, 2) else INTERNAL_WIDTH - dist
            y = dist if c in (0, 1) else INTERNAL_HEIGHT - dist
            sz = max(6, int(cp["size"] * (0.4 + 0.8 * ease)))
            ang = math.radians(cp["angle"])
            pts = [(x + math.cos(ang + k * 2.094) * sz, y + math.sin(ang + k * 2.094) * sz) for k in range(3)]
            pygame.draw.polygon(surface, cp["col"], pts)
            pygame.draw.polygon(surface, CLR_INK, pts, 2)


# ==============================================================================
# ЧАСТИЦЫ, УДАРНАЯ ВОЛНА ГУДЕНИЯ, ПУЛИ И БАТУТЫ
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


class SoundShockwave:
    """Ударная волна жёсткого гудения от красного батута до босса."""
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.age = 0.0
        self.duration = 0.85

    def update(self, dt: float) -> bool:
        self.age += dt
        return self.age < self.duration

    def draw(self, surface: pygame.Surface):
        prog = self.age / self.duration
        for k in range(3):
            p = prog - k * 0.12
            if p <= 0.0:
                continue
            rad = int(30 + p * 1150)
            alpha = max(0, int(210 * (1.0 - p)))
            pts = []
            segs = 36
            for i in range(segs):
                a = (i / segs) * math.pi * 2
                wobble = math.sin(a * 12.0 + self.age * 40.0) * 10.0
                r = rad + wobble
                pts.append((int(self.x + math.cos(a) * r), int(self.y + math.sin(a) * r)))
            col = CLR_RED_HI if k == 0 else (CLR_RED if k == 1 else CLR_WHITE)
            ring_s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(ring_s, (*col, alpha), pts, 6 if k == 0 else 3)
            surface.blit(ring_s, (0, 0))


class Bullet:
    def __init__(self, x: float, y: float, tx: float, ty: float):
        self.x = x
        self.y = y
        dx = tx - x
        dy = ty - y
        d = max(1.0, math.hypot(dx, dy))
        spd = 1280.0
        self.vx = (dx / d) * spd
        self.vy = (dy / d) * spd
        self.life = 1.0

    def update(self, dt: float) -> bool:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0 and -40 <= self.x <= INTERNAL_WIDTH + 40 and -40 <= self.y <= INTERNAL_HEIGHT + 40

    def draw(self, surface: pygame.Surface):
        ang = math.atan2(self.vy, self.vx)
        x2 = self.x - math.cos(ang) * 16
        y2 = self.y - math.sin(ang) * 16
        pygame.draw.line(surface, CLR_INK, (int(self.x), int(self.y)), (int(x2), int(y2)), 7)
        pygame.draw.line(surface, CLR_AMBER, (int(self.x), int(self.y)), (int(x2), int(y2)), 3)


class BossTrampoline:
    def __init__(self, hit_time: float, is_red: bool):
        self.hit_time = hit_time
        self.is_red = is_red
        self.triggered = False
        self.compress_t = 0.0

    def update(self, dt: float):
        if self.compress_t > 0:
            self.compress_t = max(0.0, self.compress_t - dt * 5.0)


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 5-Й МИССИИ
# ==============================================================================
class Mission5Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.backdrop = BossDiscoBackdrop()
        self.player_sprite = load_equipped_speedy_sprite()
        self.ak47_img = create_ak47_surface()

        self.font_huge = load_font(46, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(21, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        # Фазы: INTRO -> QUIET_FLIGHT -> BOSS_ARRIVAL -> BOSS_FIGHT -> VICTORY
        self.phase = "INTRO"

        self.cutscene_lines = [
            ("П О Ч Е М У  Т Ы  Т А К О Й  Ж И В У Ч И Й ?  П А Д Л А !", "scary"),
            ("Я устал. Кажется, это все.", "thought"),
            ("О нет...", "normal"),
        ]
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0

        self.quiet_timer = 0.0
        self.arrival_timer = 0.0

        # Игрок
        self.player_x = 220.0
        self.top_y = 150.0
        self.floor_y = 600.0
        self.bounce_y = self.floor_y - 78.0
        self.player_y = 280.0
        self.player_rot = 0.0

        # Ритм / батуты (без атак у босса, изредка красные батуты)
        self.fight_time = 0.0
        self.bpm = 150.0
        self.beat_interval = 60.0 / self.bpm
        self.last_beat_idx = -1
        self.scroll_speed = 640.0
        self.trampolines: List[BossTrampoline] = []
        self.next_spawn_t = 0.0
        self.trampolines_until_red = 7

        # Босс-диск
        self.boss_x = INTERNAL_WIDTH * 0.68
        self.boss_y = INTERNAL_HEIGHT * 0.42
        self.boss_hp = 100
        self.boss_max_hp = 100
        self.boss_spin = 0.0
        self.boss_hurt_timer = 0.0

        # Оглушение босса (5 секунд: музыка утихает + появляется AK-47)
        self.stun_timer = 0.0
        self.shoot_cd = 0.0
        self.recoil_t = 0.0
        self.muzzle_t = 0.0
        self.aim_angle = 0.0
        self.bullets: List[Bullet] = []
        self.shockwaves: List[SoundShockwave] = []
        self.particles: List[Particle] = []

        self.victory_timer = 0.0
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
    def _start_quiet_flight(self):
        self.phase = "QUIET_FLIGHT"
        self.quiet_timer = 0.0
        self.player_y = 260.0
        self.player_rot = 0.0
        self.audio.stop_music()

    def _start_boss_arrival(self):
        self.phase = "BOSS_ARRIVAL"
        self.arrival_timer = 0.0
        self.audio.play("boss_appear")
        self._trigger_shake(0.35, 9.0)
        for _ in range(42):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 380)
            self.particles.append(Particle(
                self.boss_x, self.boss_y,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_CYAN, CLR_PINK, CLR_WHITE]),
                0.65, 7.0
            ))

    def _start_boss_fight(self):
        self.phase = "BOSS_FIGHT"
        self.fight_time = 0.0
        self.last_beat_idx = -1
        self.trampolines.clear()
        self.next_spawn_t = self.beat_interval * 3.0
        self.trampolines_until_red = random.randint(6, 9)
        self.stun_timer = 0.0
        self._ensure_trampolines()
        self.audio.start_music()

    def _ensure_trampolines(self):
        while self.next_spawn_t < self.fight_time + 4.5:
            self.trampolines_until_red -= 1
            if self.trampolines_until_red <= 0:
                is_red = True
                self.trampolines_until_red = random.randint(6, 9)
            else:
                is_red = False
            self.trampolines.append(BossTrampoline(self.next_spawn_t, is_red=is_red))
            self.next_spawn_t += self.beat_interval * 2.0

    def _trigger_red_trampoline_stun(self, tr: BossTrampoline):
        tr.triggered = True
        tr.compress_t = 1.0
        self.stun_timer = 5.0
        self.audio.play("harsh_buzz")
        self.audio.set_music_volume(0.10)  # Музыка утихает на 5 секунд
        self._trigger_shake(0.55, 13.0)
        self.shockwaves.append(SoundShockwave(self.player_x + 22.0, self.floor_y - 20.0))

        for _ in range(36):
            ang = random.uniform(-math.pi, 0.0)
            spd = random.uniform(160, 520)
            self.particles.append(Particle(
                self.player_x + 22.0, self.floor_y - 20.0,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_RED, CLR_RED_HI, CLR_WHITE]),
                0.65, 7.0, gravity=340.0
            ))

    def _kill_boss(self):
        self.phase = "VICTORY"
        self.victory_timer = 0.0
        self.bullets.clear()
        self.trampolines.clear()
        self.audio.fadeout_music(1500)
        self.audio.play("boss_die")
        self._trigger_shake(0.75, 16.0)
        for _ in range(110):
            ang = random.random() * math.pi * 2
            spd = random.uniform(90, 580)
            self.particles.append(Particle(
                self.boss_x + random.uniform(-50, 50),
                self.boss_y + random.uniform(-50, 50),
                math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                random.choice([CLR_PINK, CLR_CYAN, CLR_WHITE, CLR_PURPLE, CLR_INK]),
                random.uniform(0.7, 1.6), random.uniform(7, 15), gravity=320.0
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

                if self.phase == "INTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._try_skip_intro()
                elif self.phase == "BOSS_FIGHT" and self.stun_timer <= 0 and event.key == pygame.K_SPACE:
                    self._try_bounce_click()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "INTRO":
                    self._try_skip_intro()
                elif self.phase == "BOSS_FIGHT" and self.stun_timer <= 0:
                    self._try_bounce_click()

    def _try_skip_intro(self):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if style == "scary" and self.cut_char < len(text):
            return
        if self.cut_char < len(text):
            self.cut_char = len(text)
        else:
            self._next_intro_line()

    def _next_intro_line(self):
        self.cut_idx += 1
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0
        if self.cut_idx >= len(self.cutscene_lines):
            self._start_quiet_flight()

    def _try_bounce_click(self):
        best: Optional[BossTrampoline] = None
        best_diff = 999.0
        for tr in self.trampolines:
            if tr.triggered:
                continue
            d = abs(tr.hit_time - self.fight_time)
            if d < best_diff:
                best_diff = d
                best = tr

        if best is None:
            return
        window = 0.28 if best.is_red else 0.22
        if best_diff <= window:
            if best.is_red:
                self._trigger_red_trampoline_stun(best)
            else:
                best.triggered = True
                best.compress_t = 1.0
                self.audio.play("bounce")
                self._trigger_shake(0.08, 3.0)
                for _ in range(12):
                    ang = random.uniform(-math.pi, 0.0)
                    spd = random.uniform(110, 310)
                    self.particles.append(Particle(
                        self.player_x + 22.0, self.floor_y - 18.0,
                        math.cos(ang) * spd, math.sin(ang) * spd,
                        random.choice([CLR_GREEN, CLR_GREEN_HI, CLR_WHITE]),
                        0.40, 5.0, gravity=440.0
                    ))

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.shockwaves = [w for w in self.shockwaves if w.update(dt)]

        if self.phase == "INTRO":
            self._update_intro(dt)
        elif self.phase == "QUIET_FLIGHT":
            self.quiet_timer += dt
            self.backdrop.update(dt, active_music=False, stunned=False)
            self.player_y = 260.0 + math.sin(self.quiet_timer * 2.5) * 16.0
            if self.quiet_timer >= 3.0:
                self._start_boss_arrival()
        elif self.phase == "BOSS_ARRIVAL":
            self.arrival_timer += dt
            self.backdrop.update(dt, active_music=False, stunned=False)
            self.player_y += (self.top_y - self.player_y) * min(1.0, dt * 4.0)
            if self.arrival_timer >= 1.0:
                self._start_boss_fight()
        elif self.phase == "BOSS_FIGHT":
            self._update_boss_fight(dt)
        elif self.phase == "VICTORY":
            self.victory_timer += dt
            self.backdrop.update(dt, active_music=False, stunned=True)
            if self.victory_timer >= 2.6:
                self.completed = True
                self.running = False

    def _update_intro(self, dt: float):
        if self.cut_idx >= len(self.cutscene_lines):
            return
        text, style = self.cutscene_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_timer += dt
            ch = text[self.cut_char]
            delay = (0.13 if ch != " " else 0.06) if style == "scary" else 0.036
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style == "scary":
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.16, 4.0 + min(7.0, self.cut_char * 0.2))
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "scary":
                self._trigger_shake(0.10, 8.0)
            self.cut_pause += dt
            if self.cut_pause >= (1.4 if style == "scary" else 1.65):
                self._next_intro_line()

    def _update_boss_fight(self, dt: float):
        if self.boss_hurt_timer > 0:
            self.boss_hurt_timer = max(0.0, self.boss_hurt_timer - dt)
        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.recoil_t > 0:
            self.recoil_t = max(0.0, self.recoil_t - dt)
        if self.muzzle_t > 0:
            self.muzzle_t = max(0.0, self.muzzle_t - dt)

        is_stunned = self.stun_timer > 0.0
        self.backdrop.update(dt, active_music=True, stunned=is_stunned)

        if is_stunned:
            # 5 секунд оглушения: музыка приглушена, босс не крутится, у Speedy в руках AK-47!
            self.stun_timer -= dt
            target_y = self.boss_y
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                self.player_y = max(90.0, self.player_y - 340.0 * dt)
            elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                self.player_y = min(self.floor_y - 80.0, self.player_y + 340.0 * dt)
            else:
                self.player_y += (target_y - 24.0 - self.player_y) * min(1.0, dt * 4.0)
            self.player_rot += (0.0 - self.player_rot) * min(1.0, dt * 10.0)

            mouse_down = pygame.mouse.get_pressed()[0]
            key_fire = keys[pygame.K_f] or keys[pygame.K_e] or keys[pygame.K_SPACE]
            mx, my = self._get_logical_mouse_pos()
            gun_x = self.player_x + 36.0
            gun_y = self.player_y + 28.0

            if key_fire and not mouse_down:
                tx, ty = self.boss_x, self.boss_y
            else:
                tx, ty = float(mx), float(my)
            self.aim_angle = math.atan2(ty - gun_y, tx - gun_x)

            if (mouse_down or key_fire) and self.shoot_cd <= 0.0:
                self.shoot_cd = 0.115
                self.recoil_t = 0.06
                self.muzzle_t = 0.04
                self.audio.play("ak_shot")
                bx = gun_x + math.cos(self.aim_angle) * 34.0
                by = gun_y + math.sin(self.aim_angle) * 34.0
                self.bullets.append(Bullet(bx, by, tx, ty))
                self.particles.append(Particle(
                    gun_x, gun_y,
                    random.uniform(-90, -40), random.uniform(-140, -70),
                    CLR_AMBER, 0.35, 4.0, gravity=520.0
                ))

            # Выход из оглушения через 5 секунд — сбрасываем счётчик красных батутов!
            if self.stun_timer <= 0.0:
                self.stun_timer = 0.0
                self.audio.set_music_volume(0.88)
                self.trampolines.clear()
                self.trampolines_until_red = random.randint(6, 9)
                self.next_spawn_t = self.fight_time + self.beat_interval * 2.0
                self._ensure_trampolines()
        else:
            self.fight_time += dt
            self.boss_spin += dt * 4.2

            cur_beat = int(self.fight_time / self.beat_interval)
            if cur_beat > self.last_beat_idx:
                self.last_beat_idx = cur_beat
                self.backdrop.trigger_beat(strong=(cur_beat % 4 == 0))

            self._ensure_trampolines()
            for tr in self.trampolines:
                tr.update(dt)
                if not tr.triggered and not tr.is_red and self.fight_time >= tr.hit_time:
                    tr.triggered = True
                    tr.compress_t = 0.65

            self.trampolines = [t for t in self.trampolines if t.hit_time > self.fight_time - 2.0]
            self._update_bounce_arc(dt)

        kept_bullets: List[Bullet] = []
        for b in self.bullets:
            if not b.update(dt):
                continue
            if math.hypot(b.x - self.boss_x, b.y - self.boss_y) <= 118.0:
                self.boss_hp -= 1
                self.boss_hurt_timer = 0.08
                self.audio.play("boss_hit")
                self._trigger_shake(0.06, 3.0)
                for _ in range(5):
                    self.particles.append(Particle(
                        b.x, b.y,
                        random.uniform(-160, 160), random.uniform(-160, 160),
                        random.choice([CLR_PINK, CLR_CYAN, CLR_WHITE]),
                        0.32, 4.0
                    ))
                if self.boss_hp <= 0:
                    self._kill_boss()
                    return
                continue
            kept_bullets.append(b)
        self.bullets = kept_bullets

    def _update_bounce_arc(self, dt: float):
        if not self.trampolines:
            self.player_y += (self.top_y - self.player_y) * min(1.0, dt * 8.0)
            return

        prev_t = 0.0
        next_t = self.trampolines[0].hit_time
        has_prev = False
        for tr in self.trampolines:
            if tr.hit_time <= self.fight_time:
                prev_t = tr.hit_time
                has_prev = True
            else:
                next_t = tr.hit_time
                break

        if not has_prev:
            lead = self.beat_interval * 1.4
            rem = next_t - self.fight_time
            if rem >= lead:
                target_y = self.top_y + math.sin(self.fight_time * 5.0) * 8.0
                self.player_y += (target_y - self.player_y) * min(1.0, dt * 10.0)
                self.player_rot = 0.0
            else:
                u = 1.0 - (rem / lead)
                self.player_y = self.top_y + (self.bounce_y - self.top_y) * (u * u)
                self.player_rot = u * 25.0
        else:
            span = max(0.15, next_t - prev_t)
            u = max(0.0, min(1.0, (self.fight_time - prev_t) / span))
            arc = 4.0 * u * (1.0 - u)
            self.player_y = self.bounce_y - (self.bounce_y - self.top_y) * arc
            self.player_rot = u * 360.0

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

        if self.phase == "INTRO":
            self._draw_intro(ox, oy)
        else:
            self._draw_scene(ox, oy)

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
            jx = ox + int(random.uniform(-4, 4))
            jy = oy + int(random.uniform(-4, 4))
            font = load_font(30, bold=True, mono=True)
            draw_text(self.canvas, font, shown, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)
        elif style == "thought":
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_THOUGHT,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))
        else:
            draw_text(self.canvas, self.font_sub, shown, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_scene(self, ox: int, oy: int):
        is_music_active = (self.phase == "BOSS_FIGHT")
        is_stunned = (self.phase == "BOSS_FIGHT" and self.stun_timer > 0.0)
        dim = max(0.0, 1.0 - self.victory_timer / 2.5) if self.phase == "VICTORY" else 1.0

        self.backdrop.draw(
            self.canvas,
            active_music=is_music_active,
            stunned=is_stunned,
            show_placeholder_3d=(self.phase == "QUIET_FLIGHT"),
            dim=dim
        )

        if self.phase == "BOSS_FIGHT" and not is_stunned:
            pygame.draw.rect(self.canvas, CLR_INK, (0, int(self.floor_y + oy), INTERNAL_WIDTH, 6))
            pygame.draw.rect(self.canvas, CLR_PINK, (0, int(self.floor_y + 2 + oy), INTERNAL_WIDTH, 2))

            for tr in self.trampolines:
                dt_n = tr.hit_time - self.fight_time
                nx = int(self.player_x + 22.0 + dt_n * self.scroll_speed + ox)
                if -120 <= nx <= INTERNAL_WIDTH + 120:
                    ring_p = None
                    ring_win = 0.7 if tr.is_red else 0.55
                    if not tr.triggered and -0.15 <= dt_n <= ring_win:
                        ring_p = max(0.0, min(1.0, 1.0 - dt_n / ring_win))
                    draw_pixel_trampoline(self.canvas, nx, int(self.floor_y + oy),
                                          is_red=tr.is_red, compress=tr.compress_t, ring_prog=ring_p)

        if self.phase == "BOSS_ARRIVAL":
            sc = min(1.0, self.arrival_timer / 0.75)
            draw_disc_boss(self.canvas, self.boss_x + ox, self.boss_y + oy,
                           self.boss_spin, 0.0, False, 0.0, time.time(), appear_scale=sc)
        elif self.phase == "BOSS_FIGHT":
            draw_disc_boss(self.canvas, self.boss_x + ox, self.boss_y + oy,
                           self.boss_spin, self.backdrop.beat_pulse, is_stunned,
                           self.boss_hurt_timer, time.time(), appear_scale=1.0)

        for w in self.shockwaves:
            w.draw(self.canvas)

        for b in self.bullets:
            b.draw(self.canvas)

        for p in self.particles:
            p.draw(self.canvas)

        cx = int(self.player_x + 22.0 + ox)
        cy = int(self.player_y + 28.0 + oy)
        if is_stunned:
            self.canvas.blit(self.player_sprite, self.player_sprite.get_rect(center=(cx, cy)))
            recoil = int((self.recoil_t / 0.06) * 6) if self.recoil_t > 0 else 0
            gun_img = self.ak47_img
            deg = -math.degrees(self.aim_angle)
            if abs(self.aim_angle) > math.pi / 2:
                gun_img = pygame.transform.flip(self.ak47_img, False, True)
            rot_gun = pygame.transform.rotate(gun_img, deg)
            gx = cx + 10 - int(math.cos(self.aim_angle) * recoil)
            gy = cy + 2 - int(math.sin(self.aim_angle) * recoil)
            self.canvas.blit(rot_gun, rot_gun.get_rect(center=(gx, gy)))
            if self.muzzle_t > 0:
                mx = int(gx + math.cos(self.aim_angle) * 28)
                my = int(gy + math.sin(self.aim_angle) * 28)
                pygame.draw.circle(self.canvas, CLR_AMBER, (mx, my), 9)
                pygame.draw.circle(self.canvas, CLR_WHITE, (mx, my), 4)
        else:
            rot_sp = pygame.transform.rotate(self.player_sprite, -self.player_rot)
            self.canvas.blit(rot_sp, rot_sp.get_rect(center=(cx, cy)))

        if self.phase == "BOSS_FIGHT":
            bar_w = 420
            bar_h = 18
            bx = INTERNAL_WIDTH // 2 - bar_w // 2
            by = 20
            pygame.draw.rect(self.canvas, CLR_INK, (bx - 3, by - 3, bar_w + 6, bar_h + 6))
            pygame.draw.rect(self.canvas, (26, 16, 40), (bx, by, bar_w, bar_h))
            fill = int(bar_w * max(0.0, self.boss_hp / self.boss_max_hp))
            if fill > 0:
                col = CLR_RED if is_stunned else CLR_PINK
                pygame.draw.rect(self.canvas, col, (bx, by, fill, bar_h))
                pygame.draw.rect(self.canvas, CLR_WHITE, (bx, by, fill, 4))

            if is_stunned:
                sw = 200
                sx = INTERNAL_WIDTH // 2 - sw // 2
                sy = by + bar_h + 10
                pygame.draw.rect(self.canvas, CLR_INK, (sx - 2, sy - 2, sw + 4, 10))
                pygame.draw.rect(self.canvas, CLR_AMBER, (sx, sy, int(sw * (self.stun_timer / 5.0)), 6))

        if self.phase == "VICTORY" and self.victory_timer > 1.2:
            fade = int(min(255, ((self.victory_timer - 1.2) / 1.4) * 255))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, fade))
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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 5")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission5Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()
