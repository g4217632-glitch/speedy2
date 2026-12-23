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
# НАСТРОЙКИ И ПАЛИТРА
# ==============================================================================
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120

CLR_INK          = (12, 10, 22)
CLR_BG_BLACK     = (4, 6, 8)
CLR_PANEL        = (20, 26, 30)
CLR_PANEL_HI     = (52, 136, 84)
CLR_PANEL_LO     = (10, 16, 18)

CLR_TEXT_PRIMARY = (244, 248, 242)
CLR_TEXT_MUTED   = (168, 194, 176)

CLR_MATRIX_HI    = (176, 255, 196)
CLR_MATRIX       = (46, 224, 108)
CLR_MATRIX_DARK  = (14, 78, 38)

CLR_CYAN         = (72, 224, 232)
CLR_RED          = (240, 48, 64)
CLR_RED_HI       = (255, 156, 164)
CLR_RED_DARK     = (120, 14, 28)
CLR_AMBER        = (252, 196, 56)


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
# ЗВУК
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
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.20, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.15, False)))
        self.sfx["checkpoint"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(440, 880, 0.20, 0.24, True)))
        self.sfx["death"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 80, 0.24, 0.26, True)))
        self.sfx["crumble"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 65, 0.14, 0.20, False)))
        self.sfx["teleport"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 1240, 0.42, 0.26, True)))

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
            "sound2m.mp3", os.path.join("Assets", "sound2m.mp3"), os.path.join("Assets", "sounds", "sound2m.mp3"),
            "sound1m.mp3", os.path.join("Assets", "sound1m.mp3"), os.path.join("Assets", "sounds", "sound1m.mp3"),
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.80)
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
# ФОН МАТРИЦЫ
# ==============================================================================
class MatrixBackground:
    GLYPHS = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+<>?@")

    def __init__(self):
        self.font_sm = load_font(16, bold=True, mono=True)
        self.glyph_green: Dict[str, pygame.Surface] = {}
        self.glyph_hi: Dict[str, pygame.Surface] = {}
        for g in self.GLYPHS:
            self.glyph_green[g] = self.font_sm.render(g, False, CLR_MATRIX)
            self.glyph_hi[g] = self.font_sm.render(g, False, CLR_MATRIX_HI)

        self.columns: List[Dict[str, Any]] = []
        for x in range(0, INTERNAL_WIDTH, 24):
            self.columns.append({
                "x": x,
                "y": random.uniform(-600, INTERNAL_HEIGHT),
                "speed": random.uniform(130.0, 290.0),
                "len": random.randint(8, 17),
                "chars": [random.choice(self.GLYPHS) for _ in range(18)],
                "swap_t": random.uniform(0.0, 0.2),
            })

    def update(self, dt: float):
        for col in self.columns:
            col["y"] += col["speed"] * dt
            col["swap_t"] -= dt
            if col["swap_t"] <= 0:
                col["swap_t"] = 0.14
                idx = random.randrange(len(col["chars"]))
                col["chars"][idx] = random.choice(self.GLYPHS)
            if col["y"] - col["len"] * 20 > INTERNAL_HEIGHT:
                col["y"] = random.uniform(-240, -20)
                col["speed"] = random.uniform(140.0, 310.0)

    def draw(self, surface: pygame.Surface, parallax_x: float = 0.0):
        surface.fill(CLR_BG_BLACK)
        shift = int(parallax_x * 0.15) % 24
        for col in self.columns:
            cx = (col["x"] - shift) % INTERNAL_WIDTH
            head_y = col["y"]
            n_chars = col["len"]
            for i in range(n_chars):
                cy = int(head_y - i * 20)
                if -24 <= cy <= INTERNAL_HEIGHT:
                    ch = col["chars"][i % len(col["chars"])]
                    if i == 0:
                        surface.blit(self.glyph_hi[ch], (cx, cy))
                    else:
                        surf = self.glyph_green[ch]
                        surf.set_alpha(max(30, 245 - int((i / n_chars) * 210)))
                        surface.blit(surf, (cx, cy))
                        surf.set_alpha(255)


# ==============================================================================
# ГЕНЕРАТОР 8 МАТРИЧНЫХ УРОВНЕЙ
# ==============================================================================
def generate_matrix_stage(stage_num: int) -> Dict[str, Any]:
    """Генерирует уровень (1..8) в стиле обычной игры, оформленный в мире Матрицы."""
    rng = random.Random(202600 + stage_num * 733)
    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []

    start_x, start_y = 80.0, 490.0
    platforms.append({"rect": [start_x, start_y, 170.0, 32.0], "type": "safe"})
    start_pos = (start_x + 55.0, start_y - 52.0)

    cur_x = start_x + 170.0
    cur_y = start_y

    difficulty = stage_num / 8.0
    num_sections = 6 + stage_num  # от 7 до 14 секций
    has_checkpoint = False

    for s_idx in range(num_sections):
        if not has_checkpoint and s_idx >= num_sections // 2:
            cur_x += 75.0
            chk_w = 110.0
            platforms.append({"rect": [cur_x, cur_y, chk_w, 30.0], "type": "safe"})
            checkpoints.append((cur_x + chk_w / 2.0, cur_y - 42.0))
            cur_x += chk_w
            has_checkpoint = True

        choices = ["normal", "spiked"]
        if stage_num >= 2:
            choices.append("tiered")
        if stage_num >= 3:
            choices.append("crumble")
        if stage_num >= 5:
            choices.append("ceiling_spikes")

        sec = rng.choice(choices)

        if sec == "normal":
            gap = rng.uniform(70.0, 115.0 + difficulty * 45.0)
            cur_x += gap
            cur_y = max(340.0, min(560.0, cur_y + rng.uniform(-55.0, 50.0)))
            w = max(95.0, rng.uniform(135.0, 210.0) - difficulty * 35.0)
            platforms.append({"rect": [cur_x, cur_y, w, 28.0], "type": "normal"})
            cur_x += w

        elif sec == "spiked":
            gap = rng.uniform(75.0, 110.0)
            cur_x += gap
            cur_y = max(360.0, min(545.0, cur_y + rng.uniform(-35.0, 35.0)))
            w = rng.uniform(165.0, 230.0)
            platforms.append({"rect": [cur_x, cur_y, w, 28.0], "type": "normal"})
            sw = rng.uniform(32.0, 56.0)
            hazards.append({"rect": [cur_x + w * 0.5 - sw * 0.5, cur_y - 18.0, sw, 18.0], "dir": "up"})
            cur_x += w

        elif sec == "tiered":
            cur_x += 70.0
            platforms.append({"rect": [cur_x, cur_y, 90.0, 26.0], "type": "normal"})
            cur_x += 90.0

            steps = 2 if stage_num < 6 else 3
            for _ in range(steps):
                cur_x += rng.uniform(65.0, 92.0)
                cur_y = max(310.0, min(560.0, cur_y + rng.choice([-48.0, 38.0])))
                pw = rng.uniform(75.0, 105.0)
                platforms.append({"rect": [cur_x, cur_y, pw, 22.0], "type": "normal"})
                cur_x += pw

        elif sec == "crumble":
            count = 2 if stage_num < 6 else 3
            for _ in range(count):
                cur_x += rng.uniform(68.0, 92.0)
                cur_y = max(350.0, min(540.0, cur_y + rng.uniform(-25.0, 25.0)))
                cw = 72.0
                platforms.append({
                    "rect": [cur_x, cur_y, cw, 22.0],
                    "type": "crumble",
                    "touch_timer": 0.0,
                    "crumbled": False,
                    "regen_timer": 0.0,
                })
                cur_x += cw
            cur_x += 72.0
            platforms.append({"rect": [cur_x, cur_y, 120.0, 28.0], "type": "normal"})
            cur_x += 120.0

        else:  # ceiling_spikes
            cur_x += 75.0
            w = 210.0
            platforms.append({"rect": [cur_x, cur_y, w, 28.0], "type": "normal"})
            ceil_y = cur_y - 118.0
            platforms.append({"rect": [cur_x + 20.0, ceil_y, w - 40.0, 20.0], "type": "normal"})
            hazards.append({"rect": [cur_x + 32.0, ceil_y + 20.0, w - 64.0, 18.0], "dir": "down"})
            cur_x += w

    # Финальная платформа с осколком матрицы
    cur_x += 85.0
    end_y = max(390.0, min(510.0, cur_y))
    end_w = 190.0
    platforms.append({"rect": [cur_x, end_y, end_w, 34.0], "type": "pedestal"})
    shard_pos = (cur_x + end_w / 2.0, end_y - 46.0)
    total_width = cur_x + end_w + 260.0

    return {
        "start_pos": start_pos,
        "platforms": platforms,
        "hazards": hazards,
        "checkpoints": checkpoints,
        "shard_pos": shard_pos,
        "total_width": total_width,
    }


# ==============================================================================
# ОТРИСОВКА ОБЪЕКТОВ МАТРИЧНОГО МИРА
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


def draw_matrix_platform(surface: pygame.Surface, rect: pygame.Rect, p_type: str, touch_t: float = 0.0):
    pygame.draw.rect(surface, CLR_INK, rect)
    inner = rect.inflate(-4, -4)
    if inner.w <= 0 or inner.h <= 0:
        return

    if p_type == "crumble":
        bg = (22, 34, 34)
        top = CLR_CYAN if int(touch_t * 14) % 2 == 0 else CLR_AMBER
        top_hi = (220, 255, 255)
        line_c = (32, 74, 78)
    elif p_type == "pedestal":
        bg = (14, 34, 22)
        top = CLR_MATRIX_HI
        top_hi = (255, 255, 255)
        line_c = CLR_MATRIX
    elif p_type == "safe":
        bg = (12, 28, 18)
        top = CLR_MATRIX
        top_hi = CLR_MATRIX_HI
        line_c = CLR_MATRIX_DARK
    else:
        bg = (10, 20, 14)
        top = CLR_MATRIX
        top_hi = CLR_MATRIX_HI
        line_c = CLR_MATRIX_DARK

    pygame.draw.rect(surface, bg, inner)
    cap_h = min(6, max(3, inner.h // 3))
    pygame.draw.rect(surface, top, (inner.x, inner.y, inner.w, cap_h))
    pygame.draw.rect(surface, top_hi, (inner.x, inner.y, inner.w, 2))

    for x in range(inner.x + 28, inner.right, 28):
        pygame.draw.line(surface, line_c, (x, inner.y + cap_h), (x, inner.bottom), 1)

    if p_type == "crumble" and touch_t > 0.05:
        for i in range(3):
            cx = inner.x + ((i * 23 + 9) % max(1, inner.w - 6))
            pygame.draw.line(surface, CLR_INK, (cx, inner.y), (cx + 4, inner.bottom), 2)


def draw_matrix_spikes(surface: pygame.Surface, rect: pygame.Rect, is_down: bool = False):
    tooth_w = 14
    count = max(1, rect.w // tooth_w)
    step = rect.w / count
    for i in range(count):
        x0 = rect.x + int(i * step)
        x1 = rect.x + int((i + 1) * step)
        xm = (x0 + x1) // 2
        if is_down:
            pts = [(x0, rect.top), (x1, rect.top), (xm, rect.bottom)]
        else:
            pts = [(x0, rect.bottom), (x1, rect.bottom), (xm, rect.top)]
        pygame.draw.polygon(surface, CLR_RED, pts)
        pygame.draw.polygon(surface, CLR_INK, pts, 2)


def draw_matrix_shard(surface: pygame.Surface, cx: int, cy: int, t: float, scale: float = 1.0):
    """Рисует светящийся матричный осколок (пиксельный кристалл)."""
    bob = int(math.sin(t * 3.8) * 6.0 * scale)
    iy = cy + bob

    # Ореол
    pulse = int((26 + math.sin(t * 5.0) * 5) * scale)
    aura = pygame.Surface((pulse * 2 + 8, pulse * 2 + 8), pygame.SRCALPHA)
    pygame.draw.circle(aura, (46, 224, 108, 65), (pulse + 4, pulse + 4), pulse)
    surface.blit(aura, (cx - pulse - 4, iy - pulse - 4))

    w = int(16 * scale)
    h = int(26 * scale)
    pts_outer = [(cx, iy - h), (cx + w, iy), (cx, iy + h), (cx - w, iy)]
    pts_left = [(cx, iy - h + 4), (cx, iy + h - 4), (cx - w + 4, iy)]
    pts_right = [(cx, iy - h + 4), (cx + w - 4, iy), (cx, iy + h - 4)]

    pygame.draw.polygon(surface, CLR_INK, pts_outer)
    pygame.draw.polygon(surface, CLR_MATRIX_HI, pts_left)
    pygame.draw.polygon(surface, CLR_MATRIX, pts_right)
    pygame.draw.polygon(surface, (255, 255, 255), pts_outer, 2)

    # Орбитальные пиксели
    for k in range(3):
        ang = t * 3.0 + k * (2.0 * math.pi / 3.0)
        ox = int(cx + math.cos(ang) * 28 * scale)
        oy = int(iy + math.sin(ang) * 14 * scale)
        pygame.draw.rect(surface, CLR_MATRIX_HI, (ox - 2, oy - 2, 4, 4))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 2-Й МИССИИ
# ==============================================================================
class Mission2Runner:
    TOTAL_SHARDS = 8

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.bg = MatrixBackground()
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_huge = load_font(50, bold=True, mono=True)
        self.font_head = load_font(28, bold=True, mono=False)
        self.font_sub  = load_font(20, bold=True, mono=False)
        self.font_body = load_font(16, bold=False, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        # INTRO_1 -> TELEPORT_IN -> GAMEPLAY -> TELEPORT_OUT -> ... -> OUTRO
        self.phase = "INTRO_1"

        self.intro_lines = [
            "И вот так, Speedy смог сбежать.",
            "Но, помимо убийства монстра ему нужно открыть портал.",
            "Чтобы его открыть, нужно собрать все восемь матричных осколков.",
        ]
        self.intro_line_idx = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0

        self.outro_subphase = 0  # 0 = "Молодец.", 1 = "Н Е  В О З В Р А Щ А Й С Я!!!!"
        self.outro_text_1 = "Молодец."
        self.outro_text_2 = "Н Е  В О З В Р А Щ А Й С Я!!!!"

        self.current_stage = 1
        self.shards_collected = 0
        self.stage_data: Dict[str, Any] = {}
        self.active_checkpoints: List[bool] = []

        # Игрок (как в обычной игре)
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
        self.respawn_timer = 0.0

        self.camera_x = 0.0
        self.particles: List[Particle] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        # Анимация телепортации
        self.tp_timer = 0.0
        self.tp_duration = 0.72
        self.tp_origin = (0.0, 0.0)

        self._start_intro()

    def _trigger_shake(self, dur: float, intensity: float):
        self.shake_timer = max(self.shake_timer, dur)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _start_intro(self):
        self.phase = "INTRO_1"
        self.intro_line_idx = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0

    def _load_stage(self, stage_num: int, with_teleport_in: bool = True):
        self.current_stage = stage_num
        self.stage_data = generate_matrix_stage(stage_num)
        self.active_checkpoints = [False] * len(self.stage_data["checkpoints"])
        self.particles.clear()

        sx, sy = self.stage_data["start_pos"]
        self.px = sx
        self.py = sy
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.12
        self.jump_buf = 0.0
        self.dead = False
        self.respawn_timer = 0.0
        self.respawn_pos = (sx, sy)
        self.camera_x = max(0.0, self.px - 300.0)

        self.audio.start_music()

        if with_teleport_in:
            self.phase = "TELEPORT_IN"
            self.tp_timer = 0.0
            self.tp_duration = 0.55
            self.tp_origin = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
            self.audio.play("teleport")
            for _ in range(28):
                self.particles.append(Particle(
                    self.tp_origin[0] + random.uniform(-22, 22),
                    self.tp_origin[1] + random.uniform(-30, 30),
                    random.uniform(-90, 90), random.uniform(-260, -60),
                    random.choice([CLR_MATRIX, CLR_MATRIX_HI, (255, 255, 255)]),
                    0.55, 5.0
                ))
        else:
            self.phase = "GAMEPLAY"

    def _start_teleport_out(self):
        self.phase = "TELEPORT_OUT"
        self.tp_timer = 0.0
        self.tp_duration = 0.72
        self.shards_collected += 1
        self.tp_origin = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
        self.audio.play("teleport")
        self._trigger_shake(0.18, 5.0)
        for _ in range(38):
            self.particles.append(Particle(
                self.tp_origin[0] + random.uniform(-20, 20),
                self.tp_origin[1] + random.uniform(-26, 26),
                random.uniform(-120, 120), random.uniform(-380, -90),
                random.choice([CLR_MATRIX, CLR_MATRIX_HI, (255, 255, 255)]),
                0.70, 6.0
            ))

    def _start_outro(self):
        self.phase = "OUTRO"
        self.outro_subphase = 0
        self.intro_char_idx = 0
        self.intro_timer = 0.0
        self.intro_pause_timer = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

    # --------------------------------------------------------------------------
    # СОБЫТИЯ
    # --------------------------------------------------------------------------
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
                elif self.phase == "GAMEPLAY" and event.key == pygame.K_r:
                    self._load_stage(self.current_stage, with_teleport_in=False)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "INTRO_1":
                    self._advance_intro_1()

    def _advance_intro_1(self):
        cur_text = self.intro_lines[self.intro_line_idx]
        if self.intro_char_idx < len(cur_text):
            self.intro_char_idx = len(cur_text)
        else:
            self.intro_line_idx += 1
            self.intro_char_idx = 0
            self.intro_pause_timer = 0.0
            if self.intro_line_idx >= len(self.intro_lines):
                self._load_stage(1, with_teleport_in=True)

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

        if self.phase == "INTRO_1":
            self._update_intro_1(dt)
        elif self.phase == "TELEPORT_IN":
            self.bg.update(dt)
            self.tp_timer += dt
            if random.random() < 0.45:
                self.particles.append(Particle(
                    self.px + self.pw / 2.0 + random.uniform(-18, 18),
                    self.py + self.ph,
                    random.uniform(-40, 40), random.uniform(-200, -80),
                    CLR_MATRIX_HI, 0.35, 4.0
                ))
            if self.tp_timer >= self.tp_duration:
                self.phase = "GAMEPLAY"
        elif self.phase == "GAMEPLAY":
            self.bg.update(dt)
            self._update_gameplay(dt)
        elif self.phase == "TELEPORT_OUT":
            self.bg.update(dt)
            self.tp_timer += dt
            if random.random() < 0.6:
                self.particles.append(Particle(
                    self.tp_origin[0] + random.uniform(-16, 16),
                    self.tp_origin[1] + random.uniform(-20, 20),
                    random.uniform(-50, 50), random.uniform(-340, -140),
                    random.choice([CLR_MATRIX_HI, (255, 255, 255)]), 0.45, 5.0
                ))
            if self.tp_timer >= self.tp_duration:
                if self.shards_collected >= self.TOTAL_SHARDS:
                    self._start_outro()
                else:
                    self._load_stage(self.current_stage + 1, with_teleport_in=True)
        elif self.phase == "OUTRO":
            self._update_outro(dt)

    def _update_intro_1(self, dt: float):
        cur_text = self.intro_lines[self.intro_line_idx]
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

    def _update_outro(self, dt: float):
        if self.outro_subphase == 0:
            if self.intro_char_idx < len(self.outro_text_1):
                self.intro_timer += dt
                if self.intro_timer >= 0.05:
                    self.intro_timer = 0.0
                    self.intro_char_idx += 1
                    if self.intro_char_idx % 2 == 0:
                        self.audio.play("type")
            else:
                self.intro_pause_timer += dt
                if self.intro_pause_timer >= 1.2:
                    self.outro_subphase = 1
                    self.intro_char_idx = 0
                    self.intro_timer = 0.0
                    self.intro_pause_timer = 0.0
        else:
            if self.intro_char_idx < len(self.outro_text_2):
                self.intro_timer += dt
                ch = self.outro_text_2[self.intro_char_idx]
                delay = 0.19 if ch != " " else 0.10
                if self.intro_timer >= delay:
                    self.intro_timer = 0.0
                    self.intro_char_idx += 1
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.20, 4.0 + self.intro_char_idx * 0.45)
            else:
                self._trigger_shake(0.10, 10.0)
                self.intro_pause_timer += dt
                if self.intro_pause_timer >= 1.8:
                    self.completed = True
                    self.running = False

    def _trigger_player_death(self):
        if self.dead:
            return
        self.dead = True
        self.respawn_timer = 0.0
        self.audio.play("death")
        self._trigger_shake(0.20, 7.0)
        for _ in range(24):
            ang = random.random() * math.pi * 2
            spd = 60.0 + random.random() * 210.0
            self.particles.append(Particle(
                self.px + self.pw / 2.0, self.py + self.ph / 2.0,
                math.cos(ang) * spd, math.sin(ang) * spd - 45.0,
                random.choice([CLR_RED, CLR_MATRIX, (255, 255, 255)]),
                0.48, 5.0, gravity=420.0
            ))

    def _respawn_player(self):
        self.px, self.py = self.respawn_pos
        self.pvx = 0.0
        self.pvy = 0.0
        self.dead = False
        self.on_ground = True
        for plat in self.stage_data["platforms"]:
            if plat.get("type") == "crumble":
                plat["crumbled"] = False
                plat["touch_timer"] = 0.0
                plat["regen_timer"] = 0.0

    def _update_gameplay(self, dt: float):
        if self.dead:
            self.respawn_timer += dt
            if self.respawn_timer >= 0.65:
                self._respawn_player()
            return

        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_pressed = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        # Обычная физика игры
        target_vx = move_axis * BASE_SPEED
        rate = BASE_ACCEL if move_axis != 0 else BASE_ACCEL * 1.5
        if move_axis != 0:
            self.facing_right = move_axis > 0
        if self.pvx < target_vx:
            self.pvx = min(target_vx, self.pvx + rate * dt)
        elif self.pvx > target_vx:
            self.pvx = max(target_vx, self.pvx - rate * dt)

        if self.on_ground:
            self.coyote = 0.12
        else:
            self.coyote = max(0.0, self.coyote - dt)

        if jump_pressed:
            self.jump_buf = 0.12
        else:
            self.jump_buf = max(0.0, self.jump_buf - dt)

        if self.jump_buf > 0.0 and self.coyote > 0.0:
            self.pvy = -BASE_JUMP
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        self.pvy += BASE_GRAVITY * dt
        self.px += self.pvx * dt

        pr = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for plat in self.stage_data["platforms"]:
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
        was_on_ground = self.on_ground
        self.on_ground = False

        for plat in self.stage_data["platforms"]:
            if plat.get("crumbled"):
                continue
            r = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr.colliderect(r):
                if self.pvy > 0:
                    self.py = float(r.top) - self.ph
                    self.pvy = 0.0
                    self.on_ground = True
                    if not was_on_ground:
                        self.audio.play("land")
                elif self.pvy < 0:
                    self.py = float(r.bottom)
                    self.pvy = 0.0
                pr.y = int(self.py)

        if self.py > 920.0:
            self._trigger_player_death()
            return

        # Хрупкие глитч-платформы
        for plat in self.stage_data["platforms"]:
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
                    for _ in range(12):
                        self.particles.append(Particle(
                            px + pw / 2.0, py + ph / 2.0,
                            random.uniform(-120, 120), random.uniform(-140, 20),
                            CLR_CYAN, 0.45, 5.0, gravity=380.0
                        ))
            else:
                plat["touch_timer"] = max(0.0, plat.get("touch_timer", 0.0) - dt * 0.6)

        # Шипы
        hit_r = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        for haz in self.stage_data["hazards"]:
            hr = pygame.Rect(*[int(v) for v in haz["rect"]])
            if hit_r.colliderect(hr):
                self._trigger_player_death()
                return

        # Чекпоинты
        p_rect = pygame.Rect(int(self.px), int(self.py), int(self.pw), int(self.ph))
        for idx, (cx, cy) in enumerate(self.stage_data["checkpoints"]):
            if not self.active_checkpoints[idx]:
                if p_rect.colliderect(pygame.Rect(int(cx - 16), int(cy - 20), 40, 62)):
                    self.active_checkpoints[idx] = True
                    self.respawn_pos = (cx, cy - 8.0)
                    self.audio.play("checkpoint")
                    for _ in range(16):
                        self.particles.append(Particle(
                            cx, cy, random.uniform(-100, 100), random.uniform(-140, -30),
                            CLR_MATRIX_HI, 0.5, 5.0
                        ))

        # Сбор осколка матрицы в конце уровня
        sx, sy = self.stage_data["shard_pos"]
        if p_rect.colliderect(pygame.Rect(int(sx - 28), int(sy - 34), 56, 68)):
            self._start_teleport_out()
            return

        target_cam = self.px - 400.0 + self.pvx * 0.3
        self.camera_x += (target_cam - self.camera_x) * min(1.0, dt * 6.0)
        self.camera_x = max(0.0, min(self.camera_x, max(0.0, self.stage_data["total_width"] - INTERNAL_WIDTH)))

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

        if self.phase == "INTRO_1":
            self._draw_intro()
        elif self.phase in ("TELEPORT_IN", "GAMEPLAY", "TELEPORT_OUT"):
            self._draw_world(ox, oy)
        elif self.phase == "OUTRO":
            self._draw_outro(ox, oy)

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

    def _draw_intro(self):
        self.canvas.fill((0, 0, 0))
        txt = self.intro_lines[self.intro_line_idx][:self.intro_char_idx]
        draw_text(self.canvas, self.font_sub, txt, CLR_TEXT_PRIMARY,
                  center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2))

    def _draw_outro(self, ox: int, oy: int):
        self.canvas.fill((0, 0, 0))
        if self.outro_subphase == 0:
            txt = self.outro_text_1[:self.intro_char_idx]
            draw_text(self.canvas, self.font_head, txt, CLR_TEXT_PRIMARY,
                      center=(INTERNAL_WIDTH // 2 + ox, INTERNAL_HEIGHT // 2 + oy))
        else:
            txt = self.outro_text_2[:self.intro_char_idx]
            jx = ox + int(random.uniform(-4, 4))
            jy = oy + int(random.uniform(-4, 4))
            draw_text(self.canvas, self.font_huge, txt, CLR_RED,
                      center=(INTERNAL_WIDTH // 2 + jx, INTERNAL_HEIGHT // 2 + jy),
                      shadow_col=CLR_RED_DARK, shadow_off=4)

    def _draw_teleport_column(self, cx: int, cy: int, progress: float, outgoing: bool):
        # Световой цифровой столб телепортации и сжатие/растяжение спрайта
        intensity = math.sin(min(1.0, max(0.0, progress)) * math.pi)
        beam_w = max(4, int(52 * intensity))
        col_surf = pygame.Surface((beam_w + 24, INTERNAL_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(col_surf, (46, 224, 108, int(110 * intensity)), (12, 0, beam_w, INTERNAL_HEIGHT))
        inner_w = max(2, beam_w // 2)
        pygame.draw.rect(col_surf, (220, 255, 230, int(200 * intensity)), (12 + (beam_w - inner_w) // 2, 0, inner_w, INTERNAL_HEIGHT))
        self.canvas.blit(col_surf, (cx - (beam_w + 24) // 2, 0))

        # Спрайт Speedy в процессе дематериализации / материализации
        sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
        ratio = (1.0 - progress) if outgoing else progress
        ratio = max(0.05, min(1.0, ratio))
        sw = max(2, int(sp.get_width() * ratio))
        sh = max(2, int(sp.get_height() * (1.0 + (1.0 - ratio) * 0.9)))
        scaled = pygame.transform.scale(sp, (sw, sh))
        scaled.set_alpha(int(255 * ratio))
        self.canvas.blit(scaled, scaled.get_rect(center=(cx, cy)))

    def _draw_world(self, ox: int, oy: int):
        cam_x = self.camera_x - ox
        cam_y = -oy

        self.bg.draw(self.canvas, parallax_x=self.camera_x)

        view_l = cam_x - 120
        view_r = cam_x + INTERNAL_WIDTH + 120

        # Платформы
        for plat in self.stage_data["platforms"]:
            if plat.get("crumbled"):
                continue
            px, py, pw, ph = plat["rect"]
            if px + pw < view_l or px > view_r:
                continue
            r = pygame.Rect(int(px - cam_x), int(py - cam_y), int(pw), int(ph))
            draw_matrix_platform(self.canvas, r, plat.get("type", "normal"), plat.get("touch_timer", 0.0))

        # Шипы
        for haz in self.stage_data["hazards"]:
            hx, hy, hw, hh = haz["rect"]
            if hx + hw < view_l or hx > view_r:
                continue
            r = pygame.Rect(int(hx - cam_x), int(hy - cam_y), int(hw), int(hh))
            draw_matrix_spikes(self.canvas, r, is_down=(haz.get("dir") == "down"))

        # Чекпоинты
        wave = int(time.time() * 6) % 2
        for idx, (cx, cy) in enumerate(self.stage_data["checkpoints"]):
            if view_l <= cx <= view_r:
                sx = int(cx - cam_x)
                sy = int(cy - cam_y)
                active = self.active_checkpoints[idx]
                fcol = CLR_MATRIX if active else CLR_RED
                pygame.draw.rect(self.canvas, CLR_INK, (sx - 8, sy + 32, 18, 8))
                pygame.draw.rect(self.canvas, CLR_INK, (sx - 2, sy - 14, 6, 48))
                pygame.draw.rect(self.canvas, CLR_MATRIX_HI, (sx, sy - 12, 2, 44))
                pygame.draw.rect(self.canvas, CLR_INK, (sx + 4, sy - 12, 22, 14))
                pygame.draw.rect(self.canvas, fcol, (sx + 4, sy - 10, 10, 10))
                pygame.draw.rect(self.canvas, fcol, (sx + 14, sy - 10 + (-2 if wave == 0 else 2), 10, 10))

        # Осколок матрицы в конце уровня (прячем, когда уже пошёл TELEPORT_OUT)
        if self.phase != "TELEPORT_OUT":
            sx, sy = self.stage_data["shard_pos"]
            if view_l <= sx <= view_r:
                draw_matrix_shard(self.canvas, int(sx - cam_x), int(sy - cam_y), time.time())

        # Игрок или анимация телепортации
        if self.phase == "TELEPORT_IN":
            self._draw_teleport_column(
                int(self.px + self.pw / 2.0 - cam_x),
                int(self.py + self.ph / 2.0 - cam_y),
                self.tp_timer / self.tp_duration,
                outgoing=False
            )
        elif self.phase == "TELEPORT_OUT":
            self._draw_teleport_column(
                int(self.tp_origin[0] - cam_x),
                int(self.tp_origin[1] - cam_y),
                self.tp_timer / self.tp_duration,
                outgoing=True
            )
        elif not self.dead:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px - cam_x), int(self.py - cam_y)))

        for p in self.particles:
            p.draw(self.canvas, cam_x, cam_y)

        # Верхний HUD со счётчиком собранных осколков
        pygame.draw.rect(self.canvas, (8, 12, 10), (0, 0, INTERNAL_WIDTH, 48))
        pygame.draw.rect(self.canvas, CLR_MATRIX_DARK, (0, 45, INTERNAL_WIDTH, 3))

        draw_matrix_shard(self.canvas, 34, 24, time.time(), scale=0.55)
        draw_text(
            self.canvas, self.font_mono,
            f"ОСКОЛКИ МАТРИЦЫ: {self.shards_collected} / {self.TOTAL_SHARDS}",
            CLR_MATRIX_HI, pos=(60, 13)
        )
        draw_text(
            self.canvas, self.font_mono,
            f"УРОВЕНЬ {self.current_stage} / {self.TOTAL_SHARDS}",
            CLR_TEXT_MUTED, right_x=INTERNAL_WIDTH - 24, top_y=13
        )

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 2")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission2Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()