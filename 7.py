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

CLR_INK          = (10, 8, 16)
CLR_BLACK        = (0, 0, 0)
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (246, 248, 252)
CLR_TEXT_MUTED   = (176, 184, 196)

CLR_MATRIX_HI    = (180, 255, 196)
CLR_MATRIX       = (46, 224, 108)
CLR_MATRIX_DARK  = (14, 78, 38)
CLR_POISON       = (68, 255, 86)

CLR_RED          = (236, 38, 56)
CLR_RED_HI       = (255, 146, 158)
CLR_RED_DARK     = (110, 12, 24)

CLR_CYAN         = (72, 222, 248)
CLR_HALO         = (255, 228, 72)
CLR_HALO_HI      = (255, 250, 188)

CLR_PURPLE       = (178, 56, 255)
CLR_PURPLE_HI    = (236, 182, 255)
CLR_PURPLE_DARK  = (82, 16, 138)

GLYPHS = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+<>?@")


# ==============================================================================
# ПОИСК ФАЙЛОВ И ЗАГРУЗКА СКИНА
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
    pygame.draw.rect(small, CLR_CYAN, (4, 3, 11, 18))
    pygame.draw.rect(small, CLR_WHITE, (6, 6, 8, 4))
    pygame.draw.rect(small, CLR_INK, (8, 7, 2, 2))
    pygame.draw.rect(small, CLR_INK, (12, 7, 2, 2))
    pygame.draw.rect(small, CLR_HALO, (4, 14, 11, 2))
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
# РЕАЛИСТИЧНЫЕ ТРЕЩИНЫ (СВЯЗЬ С РАЗЛОМОМ И ЧЁРНЫМИ СТЕНАМИ ИЗ 6 МИССИИ)
# ==============================================================================
def _build_crack_tree(
    rng: random.Random,
    start_x: float,
    start_y: float,
    angle: float,
    length: float,
    width: float,
    depth: int,
    segments: List[Dict[str, Any]],
    chips: List[List[Tuple[float, float]]],
    max_y: float = 590.0,
):
    """Рекурсивно генерирует реалистичную ветвящуюся трещину с сужением и сколами."""
    if length < 12.0 or depth > 3 or width < 0.7:
        return

    step_len = rng.uniform(14.0, 26.0)
    steps = max(2, int(length / step_len))
    cur_x, cur_y = start_x, start_y
    cur_ang = angle
    w0 = width

    for i in range(steps):
        frac = i / max(1, steps)
        seg_w = max(1, int(round(w0 * (1.0 - frac * 0.68))))
        cur_ang += rng.uniform(-0.36, 0.36)
        s_len = step_len * rng.uniform(0.76, 1.30)
        nx = max(-12.0, min(INTERNAL_WIDTH + 12.0, cur_x + math.cos(cur_ang) * s_len))
        ny = max(-12.0, min(max_y + 2.0, cur_y + math.sin(cur_ang) * s_len))

        segments.append({
            "p1": (cur_x, cur_y),
            "p2": (nx, ny),
            "w": seg_w,
            "depth": depth,
        })

        # Маленькие острые сколы на изломах главных трещин
        if depth <= 1 and seg_w >= 3 and rng.random() < 0.28:
            side = rng.choice([-1.0, 1.0])
            perp = cur_ang + side * (math.pi * 0.5)
            off = rng.uniform(3.0, 5.0 + seg_w * 0.9)
            mx = (cur_x + nx) * 0.5 + math.cos(perp) * off
            my = (cur_y + ny) * 0.5 + math.sin(perp) * off
            chips.append([(cur_x, cur_y), (nx, ny), (mx, my)])

        # Боковые ответвления
        b_chance = 0.36 if depth == 0 else (0.26 if depth == 1 else 0.14)
        if 0 < i < steps - 1 and rng.random() < b_chance:
            b_side = rng.choice([-1.0, 1.0])
            b_ang = cur_ang + b_side * rng.uniform(0.45, 1.15)
            b_len = length * rng.uniform(0.30, 0.58) * (1.0 - frac * 0.32)
            b_w = max(1.0, seg_w * rng.uniform(0.55, 0.78))
            _build_crack_tree(rng, nx, ny, b_ang, b_len, b_w, depth + 1, segments, chips, max_y=max_y)

        cur_x, cur_y = nx, ny


def _build_mission6_spine(floor_y: float) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Воссоздаёт центральный вертикальный разлом из 6-й миссии, дополняя его мелкими изломами."""
    rng = random.Random(60607)
    raw_spine: List[Tuple[float, float]] = []
    cx = INTERNAL_WIDTH // 2
    for y in range(0, int(floor_y) + 1, 36):
        dx = -14 if (y // 36) % 2 == 0 else 16
        raw_spine.append((float(cx + dx), float(y)))

    # Детализируем отрезки между узлами 6-й миссии, сохраняя тот же узнаваемый зигзаг
    spine: List[Tuple[float, float]] = [raw_spine[0]]
    for i in range(len(raw_spine) - 1):
        x0, y0 = raw_spine[i]
        x1, y1 = raw_spine[i + 1]
        mid_x = (x0 + x1) * 0.5 + rng.uniform(-9.0, 9.0)
        mid_y = (y0 + y1) * 0.5 + rng.uniform(-5.0, 5.0)
        spine.append((mid_x, mid_y))
        spine.append((x1, y1))

    return spine, raw_spine


def _build_white_wall_crack_layers(floor_y: int) -> List[pygame.Surface]:
    """Готовит 3 кэшированных слоя реалистичных трещин на белой арене (преемственность с 6 миссией)."""
    spine, _ = _build_mission6_spine(float(floor_y))
    layers: List[pygame.Surface] = []

    for stage in (1, 2, 3):
        rng = random.Random(7000 + stage * 131)
        surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        segments: List[Dict[str, Any]] = []
        chips: List[List[Tuple[float, float]]] = []

        # Остаточные чёрные рваные края стен слева и справа (как в боссфайте 6-й миссии)
        wall_w = 24
        for side, base_x in ((-1, wall_w), (1, INTERNAL_WIDTH - wall_w)):
            edge_pts: List[Tuple[int, int]] = []
            outer_x = 0 if side < 0 else INTERNAL_WIDTH
            edge_pts.append((outer_x, 0))
            for y in range(0, floor_y + 20, 22):
                jag = rng.randint(-6, 10) * (-side)
                edge_pts.append((base_x + jag, y))
            edge_pts.append((outer_x, floor_y + 20))
            pygame.draw.polygon(surf, CLR_BLACK, edge_pts)

        # Трещины от мест захвата чёрных рук в 6-й миссии (y ≈ 320 на краях стен)
        hand_y = INTERNAL_HEIGHT // 2 - 40
        for side, hx in ((-1, wall_w), (1, INTERNAL_WIDTH - wall_w)):
            base_ang = 0.0 if side < 0 else math.pi
            count = 2 if stage == 1 else (4 if stage == 2 else 5)
            for k in range(count):
                ang = base_ang + rng.uniform(-0.78, 0.78)
                hy = hand_y + rng.uniform(-75.0, 75.0)
                length = (110.0 if stage == 1 else (230.0 if stage == 2 else 360.0)) * rng.uniform(0.7, 1.25)
                width = 3.0 if stage == 1 else (5.0 if stage == 2 else 6.5)
                _build_crack_tree(rng, float(hx), hy, ang, length, width, 0, segments, chips, max_y=float(floor_y))

        # Главные трещины, расходящиеся прямо от центрального разлома 6-й миссии
        branch_prob = 0.25 if stage == 1 else (0.58 if stage == 2 else 0.85)
        for i in range(2, len(spine) - 2, 2):
            sx, sy = spine[i]
            if rng.random() < branch_prob:
                side = rng.choice([-1.0, 1.0])
                ang = (0.0 if side > 0 else math.pi) + rng.uniform(-0.62, 0.62)
                length = (95.0 if stage == 1 else (210.0 if stage == 2 else 410.0)) * rng.uniform(0.65, 1.35)
                width = 3.0 if stage == 1 else (4.8 if stage == 2 else 6.8)
                _build_crack_tree(rng, sx, sy, ang, length, width, 0, segments, chips, max_y=float(floor_y))

        # Короткие трещины от пола (в месте падения/ударов 6-й миссии)
        if stage >= 2:
            for fx in (310, 490, 780, 960):
                _build_crack_tree(
                    rng, float(fx), float(floor_y),
                    -math.pi * 0.5 + rng.uniform(-0.45, 0.45),
                    rng.uniform(75.0, 155.0 if stage == 2 else 250.0),
                    4.0 if stage == 2 else 5.5,
                    0, segments, chips, max_y=float(floor_y)
                )

        # 1. Фаска глубины (лёгкая серая тень рядом с крупными трещинами для 3D-объёма)
        for seg in segments:
            if seg["depth"] <= 1 and seg["w"] >= 2:
                p1, p2 = seg["p1"], seg["p2"]
                pygame.draw.line(surf, (172, 176, 188, 210), (p1[0] + 2, p1[1] + 1), (p2[0] + 2, p2[1] + 1), seg["w"])

        # Фаска вдоль центрального разлома
        spine_bevel = [(x + 3, y + 1) for x, y in spine]
        pygame.draw.lines(surf, (162, 168, 182, 220), False, spine_bevel, 6 + stage * 2)

        # 2. Тонкие волосяные микротрещины
        for seg in segments:
            if seg["depth"] >= 2:
                col = (108, 112, 124, 210) if seg["depth"] == 3 else (46, 48, 56, 235)
                pygame.draw.line(surf, col, seg["p1"], seg["p2"], 1)

        # 3. Основные глубокие чёрные трещины
        for seg in segments:
            if seg["depth"] <= 1:
                col = CLR_BLACK if seg["depth"] == 0 else (24, 24, 30)
                pygame.draw.line(surf, col, seg["p1"], seg["p2"], seg["w"])

        # 4. Сколы на пересечениях
        for ch in chips:
            pygame.draw.polygon(surf, CLR_BLACK, ch)

        # 5. Центральный вертикальный разлом из 6-й миссии (становится шире на 2-м и 3-м этапе)
        if stage == 1:
            pygame.draw.lines(surf, CLR_BLACK, False, spine, 5)
        elif stage == 2:
            pygame.draw.lines(surf, CLR_BLACK, False, spine, 8)
            for i in range(1, len(spine) - 1, 3):
                sx, sy = spine[i]
                poly = [
                    (sx - 5, sy - 10), (sx + 7, sy - 4),
                    (sx + 4, sy + 11), (sx - 7, sy + 6),
                ]
                pygame.draw.polygon(surf, CLR_BLACK, poly)
        else:
            # На моменте "Я - Т В О Я  Д" сквозь расширенный разлом уже просвечивает Матрица!
            pygame.draw.lines(surf, CLR_BLACK, False, spine, 16)
            pygame.draw.lines(surf, CLR_MATRIX, False, spine, 6)
            pygame.draw.lines(surf, CLR_MATRIX_HI, False, spine, 2)

        layers.append(surf)

    return layers


def _build_matrix_shatter_layer(hit_index: int) -> pygame.Surface:
    """Создаёт реалистичный пролом стекла в матричном фоне (острая звезда + паутина + белая пустота)."""
    rng = random.Random(7700 + hit_index * 419)
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)

    # Распределяем удары по фону без скученности
    anchors = [
        (640, 260), (410, 210), (880, 230), (540, 380), (770, 390),
        (260, 300), (1020, 310), (480, 140), (820, 150), (640, 440),
    ]
    cx, cy = anchors[hit_index % len(anchors)]
    cx += rng.randint(-38, 38)
    cy += rng.randint(-28, 28)

    # 1. Радиальные лучи трещин
    ray_count = rng.randint(7, 9)
    rays: List[List[Tuple[float, float]]] = []
    base_angles = sorted([i * (2.0 * math.pi / ray_count) + rng.uniform(-0.26, 0.26) for i in range(ray_count)])
    for ang in base_angles:
        pts: List[Tuple[float, float]] = [(float(cx), float(cy))]
        rx, ry = float(cx), float(cy)
        cur_a = ang
        max_len = rng.uniform(115.0, 240.0 + hit_index * 16.0)
        steps = 6
        for s in range(1, steps + 1):
            cur_a += rng.uniform(-0.22, 0.22)
            step = (max_len / steps) * rng.uniform(0.8, 1.25)
            rx += math.cos(cur_a) * step
            ry += math.sin(cur_a) * step
            pts.append((rx, ry))
        rays.append(pts)

    # 2. Кольцевые паутинные перемычки между соседними лучами (эффект разбитого стекла)
    for ring_idx in (1, 2, 3):
        for i in range(ray_count):
            if rng.random() < (0.85 if ring_idx <= 2 else 0.52):
                p_a = rays[i][ring_idx]
                p_b = rays[(i + 1) % ray_count][ring_idx]
                mid_x = (p_a[0] + p_b[0]) * 0.5 + rng.uniform(-8, 8)
                mid_y = (p_a[1] + p_b[1]) * 0.5 + rng.uniform(-8, 8)
                w = 3 if ring_idx == 1 else (2 if ring_idx == 2 else 1)
                pygame.draw.lines(surf, (180, 255, 198, 220), False, [p_a, (mid_x, mid_y), p_b], w + 2)
                pygame.draw.lines(surf, CLR_WHITE, False, [p_a, (mid_x, mid_y), p_b], w)

    # 3. Сами радиальные трещины с сужением
    for pts in rays:
        for i in range(len(pts) - 1):
            w = max(1, 5 - i)
            pygame.draw.line(surf, (90, 235, 140, 175), pts[i], pts[i + 1], w + 3)
            pygame.draw.line(surf, CLR_WHITE, pts[i], pts[i + 1], w)

    # 4. Острый выбитый фрагмент в центре удара (сквозь него сияет чистый белый фон)
    hole_pts = []
    for i, ang in enumerate(base_angles):
        r_hole = rng.uniform(22.0, 38.0 + hit_index * 2.5)
        hole_pts.append((cx + math.cos(ang) * r_hole, cy + math.sin(ang) * r_hole))
    if len(hole_pts) >= 3:
        pygame.draw.polygon(surf, CLR_WHITE, hole_pts)
        pygame.draw.polygon(surf, CLR_MATRIX_HI, hole_pts, 3)

    return surf


class WallChunk:
    """Рваный полигональный кусок обрушивающейся белой стены."""
    def __init__(self, x: float, y: float, vx: float, vy: float, size: float, dark: bool = False):
        rng = random.Random(int(x * 31 + y * 17))
        n = rng.randint(4, 6)
        pts = []
        for i in range(n):
            a = (i / n) * math.pi * 2.0 + rng.uniform(-0.3, 0.3)
            r = size * rng.uniform(0.55, 1.15)
            pts.append((math.cos(a) * r, math.sin(a) * r))
        dim = int(size * 2.6) + 8
        surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
        c = dim // 2
        local = [(c + px, c + py) for px, py in pts]
        col = (26, 26, 32) if dark else CLR_WHITE
        pygame.draw.polygon(surf, col, local)
        pygame.draw.polygon(surf, CLR_BLACK, local, 3)
        self.base_surf = surf
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.angle = rng.uniform(0, 360)
        self.rot_spd = rng.uniform(-340, 340)
        self.life = 1.9

    def update(self, dt: float) -> bool:
        self.vy += 880.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.rot_spd * dt
        self.life -= dt
        return self.life > 0 and self.y < INTERNAL_HEIGHT + 160

    def draw(self, surface: pygame.Surface):
        rot = pygame.transform.rotate(self.base_surf, self.angle)
        surface.blit(rot, rot.get_rect(center=(int(self.x), int(self.y))))


# ==============================================================================
# АУДИО (extremefight2.mp3 + SFX)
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
        rng = random.Random(707)
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += 2.0 * math.pi * freq / rate
            env = (1.0 - t) ** 1.3
            if noise:
                w = rng.uniform(-1.0, 1.0) * 0.68 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.32
            else:
                w = (1.0 if math.sin(phase) >= 0 else -1.0) if square else math.sin(phase)
            val = int(max(-32767, min(32767, vol * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _make_halo_chord(self) -> bytes:
        rate = 22050
        dur = 1.6
        n = int(rate * dur)
        buf = bytearray(b"RIFF")
        buf.extend(struct.pack("<I", 36 + n * 2))
        buf.extend(b"WAVEfmt ")
        buf.extend(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b"data")
        buf.extend(struct.pack("<I", n * 2))
        for i in range(n):
            t = i / n
            env = min(1.0, t * 8.0) * ((1.0 - t) ** 1.2)
            s = i / rate
            w = (
                0.35 * math.sin(2 * math.pi * 523.25 * s) +
                0.30 * math.sin(2 * math.pi * 659.25 * s) +
                0.28 * math.sin(2 * math.pi * 783.99 * s) +
                0.22 * math.sin(2 * math.pi * 1046.5 * s)
            )
            val = int(max(-32767, min(32767, 0.30 * env * w * 32767)))
            buf.extend(struct.pack("<h", val))
        return bytes(buf)

    def _build_sfx(self):
        self.sfx["type"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(520, 620, 0.024, 0.10, True)))
        self.sfx["scary_char"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(105, 56, 0.16, 0.25, True)))
        self.sfx["wall_break"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(180, 38, 0.72, 0.34, False, noise=True)))
        self.sfx["assemble"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(120, 540, 0.85, 0.24, True)))
        self.sfx["jump"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 620, 0.10, 0.18, True)))
        self.sfx["land"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 70, 0.06, 0.14, False)))
        self.sfx["dash"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(540, 210, 0.12, 0.22, True)))
        self.sfx["shoot"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(680, 220, 0.11, 0.18, True)))
        self.sfx["poison"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(160, 95, 0.22, 0.20, False, noise=True)))
        self.sfx["bg_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 52, 0.36, 0.32, True, noise=True)))
        self.sfx["bg_shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(380, 32, 0.90, 0.36, False, noise=True)))
        self.sfx["player_hit"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 75, 0.22, 0.26, True)))
        self.sfx["shatter"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(260, 55, 0.34, 0.30, True, noise=True)))
        self.sfx["halo"] = pygame.mixer.Sound(io.BytesIO(self._make_halo_chord()))
        self.sfx["charge"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(140, 960, 1.35, 0.28, True)))
        self.sfx["mega_punch"] = pygame.mixer.Sound(io.BytesIO(self._make_wav(320, 28, 1.15, 0.38, True, noise=True)))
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
            "extremefight2.mp3",
            os.path.join("Assets", "extremefight2.mp3"),
            os.path.join("Assets", "sounds", "extremefight2.mp3"),
            os.path.join("sounds", "extremefight2.mp3"),
            "extremefight2.ogg", "extremefight2.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.88)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception as e:
                print(f"[Story7] Cannot play extremefight2.mp3: {e}")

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
# ЧАСТИЦЫ, ОСКОЛКИ И КЭШ СИМВОЛОВ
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


class GlyphAtlas:
    def __init__(self):
        self.font_sm = load_font(16, bold=True, mono=True)
        self.font_md = load_font(20, bold=True, mono=True)
        self.font_lg = load_font(26, bold=True, mono=True)
        self.green: Dict[str, pygame.Surface] = {}
        self.green_hi: Dict[str, pygame.Surface] = {}
        self.black: Dict[str, pygame.Surface] = {}
        self.red: Dict[str, pygame.Surface] = {}
        self.bullet_green: Dict[str, pygame.Surface] = {}
        self.bullet_black: Dict[str, pygame.Surface] = {}
        for g in GLYPHS:
            self.green[g] = self.font_sm.render(g, True, CLR_MATRIX)
            self.green_hi[g] = self.font_sm.render(g, True, CLR_MATRIX_HI)
            self.black[g] = self.font_md.render(g, True, CLR_BLACK)
            self.red[g] = self.font_sm.render(g, True, CLR_RED)
            self.bullet_green[g] = self.font_lg.render(g, True, CLR_POISON)
            self.bullet_black[g] = self.font_lg.render(g, True, CLR_BLACK)


class MatrixBackground:
    def __init__(self, atlas: GlyphAtlas):
        self.atlas = atlas
        self.columns: List[Dict[str, Any]] = []
        for x in range(0, INTERNAL_WIDTH, 24):
            self.columns.append({
                "x": x,
                "y": random.uniform(-600, INTERNAL_HEIGHT),
                "speed": random.uniform(170.0, 360.0),
                "len": random.randint(9, 19),
                "chars": [random.choice(GLYPHS) for _ in range(22)],
                "swap_t": random.uniform(0.0, 0.16),
            })
        self.shatter_layers = [_build_matrix_shatter_layer(i) for i in range(10)]

    def update(self, dt: float, speed_mul: float = 1.0):
        for col in self.columns:
            col["y"] += col["speed"] * speed_mul * dt
            col["swap_t"] -= dt
            if col["swap_t"] <= 0:
                col["swap_t"] = 0.08
                col["chars"][random.randrange(len(col["chars"]))] = random.choice(GLYPHS)
            if col["y"] - col["len"] * 20 > INTERNAL_HEIGHT:
                col["y"] = random.uniform(-220, -20)
                col["speed"] = random.uniform(180.0, 380.0)

    def draw(self, surface: pygame.Surface, bg_hits: int = 0, tired_flash: float = 0.0):
        surface.fill((4, 8, 6))

        for col in self.columns:
            cx = col["x"]
            hy = col["y"]
            n = col["len"]
            for i in range(n):
                cy = int(hy - i * 20)
                if -24 <= cy <= INTERNAL_HEIGHT:
                    ch = col["chars"][i % len(col["chars"])]
                    if i == 0:
                        surface.blit(self.atlas.green_hi[ch], (cx, cy))
                    else:
                        s = self.atlas.green[ch]
                        s.set_alpha(max(30, 240 - int((i / n) * 200)))
                        surface.blit(s, (cx, cy))
                        s.set_alpha(255)

        # Реалистичные паутинные проломы в матричном фоне (поверх символов — за ними белый свет)
        if bg_hits > 0:
            for i in range(min(bg_hits, len(self.shatter_layers))):
                surface.blit(self.shatter_layers[i], (0, 0))

        if tired_flash > 0.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 255, 255, int(60 * tired_flash)))
            surface.blit(ov, (0, 0))


# ==============================================================================
# ОГРОМНЫЙ БОСС ИЗ РЕАЛЬНЫХ СИМВОЛОВ (Д.Р.У.Г. И ЧЁРНОЕ ЧУДОВИЩЕ)
# ==============================================================================
class SymbolBodyParticle:
    def __init__(self, part: str, ox: float, oy: float, x: float, y: float):
        self.part = part
        self.ox = ox
        self.oy = oy
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.ch = random.choice(GLYPHS)
        self.swap_t = random.uniform(0.05, 0.28)
        self.is_head_detached = False


def build_symbol_body(scale: float, cx: float, cy: float, scatter: bool = True) -> List[SymbolBodyParticle]:
    pts: List[SymbolBodyParticle] = []
    step = 18.0 if scale < 1.25 else 20.0

    for dy in range(-4, 5):
        for dx in range(-3, 4):
            if (dx / 3.4) ** 2 + (dy / 4.2) ** 2 <= 1.0:
                ox = dx * step * scale
                oy = (-118 + dy * step) * scale
                sx = random.uniform(0, INTERNAL_WIDTH) if scatter else cx + ox
                sy = random.uniform(-120, INTERNAL_HEIGHT) if scatter else cy + oy
                pts.append(SymbolBodyParticle("head", ox, oy, sx, sy))

    for dy in range(-5, 6):
        half_w = 5.0 - abs(dy - 0.5) * 0.45
        for dx in range(-5, 6):
            if abs(dx) <= half_w:
                ox = dx * step * scale
                oy = (dy * step) * scale
                sx = random.uniform(0, INTERNAL_WIDTH) if scatter else cx + ox
                sy = random.uniform(-120, INTERNAL_HEIGHT) if scatter else cy + oy
                pts.append(SymbolBodyParticle("torso", ox, oy, sx, sy))

    for part, side in (("larm", -1.0), ("rarm", 1.0)):
        for dy in range(0, 8):
            for dx in range(-1, 2):
                ox = (side * (126 + dy * 4.5) + dx * step) * scale
                oy = (-44 + dy * step) * scale
                sx = random.uniform(0, INTERNAL_WIDTH) if scatter else cx + ox
                sy = random.uniform(-120, INTERNAL_HEIGHT) if scatter else cy + oy
                pts.append(SymbolBodyParticle(part, ox, oy, sx, sy))

    return pts


def draw_symbol_boss(surface: pygame.Surface, atlas: GlyphAtlas, nodes: List[SymbolBodyParticle],
                     cx: float, cy: float, is_black: bool, t: float,
                     tired: bool = False, head_off: Tuple[float, float] = (0.0, 0.0),
                     larm_off: Tuple[float, float] = (0.0, 0.0),
                     rarm_off: Tuple[float, float] = (0.0, 0.0),
                     fall_angle: float = 0.0):
    ca, sa = math.cos(fall_angle), math.sin(fall_angle)
    for nd in nodes:
        if nd.is_head_detached:
            sx, sy = nd.x, nd.y
        else:
            ox, oy = nd.ox, nd.oy
            if nd.part == "head":
                ox += head_off[0]
                oy += head_off[1] + (24.0 if tired else 0.0)
            elif nd.part == "larm":
                ox += larm_off[0]
                oy += larm_off[1]
            elif nd.part == "rarm":
                ox += rarm_off[0]
                oy += rarm_off[1]

            if abs(fall_angle) > 0.01:
                rx = ox * ca - oy * sa
                ry = ox * sa + oy * ca
                ox, oy = rx, ry

            sx = nd.x + (math.sin(t * 20 + nd.ox) * 1.5)
            sy = nd.y + (math.cos(t * 17 + nd.oy) * 1.5)

        if is_black:
            img = atlas.black[nd.ch]
        else:
            img = atlas.green_hi[nd.ch] if (int(t * 8 + nd.oy) % 9 == 0) else atlas.green[nd.ch]
        surface.blit(img, (int(sx - 8), int(sy - 10)))

    if abs(fall_angle) < 0.9 and head_off == (0.0, 0.0):
        hx = int(cx + head_off[0])
        hy = int(cy - (122 if not is_black else 156) + (24 if tired else 0))
        eye_col = CLR_RED if is_black else (CLR_WHITE if tired else CLR_RED)
        pygame.draw.rect(surface, eye_col, (hx - 28, hy - 6, 18, 12 if not tired else 5))
        pygame.draw.rect(surface, eye_col, (hx + 10, hy - 6, 18, 12 if not tired else 5))


# ==============================================================================
# АТАКИ: ЯДОВИТАЯ ЗОНА ОТ РУК (3 HP ЗА 1 СЕКУНДУ!) И ЛЕТЯЩИЕ СИМВОЛЫ
# ==============================================================================
class PoisonZone:
    def __init__(self, x: float, w: float, floor_y: float, is_black: bool = False,
                 telegraph: float = 0.72, active: float = 2.1):
        self.x = x
        self.w = w
        self.floor_y = floor_y
        self.is_black = is_black
        self.telegraph = telegraph
        self.active = active
        self.timer = 0.0
        self.state = "telegraph"
        self.chars = [random.choice(GLYPHS) for _ in range(max(4, int(w // 20)))]

    def update(self, dt: float):
        self.timer += dt
        if random.random() < 0.35:
            self.chars[random.randrange(len(self.chars))] = random.choice(GLYPHS)
        if self.state == "telegraph" and self.timer >= self.telegraph:
            self.state = "active"
            self.timer = 0.0
        elif self.state == "active" and self.timer >= self.active:
            self.state = "done"

    def hits_rect(self, r: pygame.Rect) -> bool:
        if self.state != "active":
            return False
        zone = pygame.Rect(int(self.x), int(self.floor_y - 54), int(self.w), 58)
        return r.colliderect(zone)

    def draw(self, surface: pygame.Surface, atlas: GlyphAtlas, t: float):
        ix, iw = int(self.x), int(self.w)
        if self.state == "telegraph":
            p = self.timer / max(0.01, self.telegraph)
            alpha = int(50 + 120 * p)
            zs = pygame.Surface((iw, 42), pygame.SRCALPHA)
            col = (20, 20, 24, alpha) if self.is_black else (46, 224, 108, alpha)
            zs.fill(col)
            surface.blit(zs, (ix, int(self.floor_y - 42)))
            pygame.draw.line(surface, CLR_BLACK if self.is_black else CLR_POISON, (ix, int(self.floor_y - 2)), (ix + iw, int(self.floor_y - 2)), 3)
        elif self.state == "active":
            h = 62 + int(math.sin(t * 22.0) * 6)
            zs = pygame.Surface((iw, h), pygame.SRCALPHA)
            col = (12, 12, 16, 215) if self.is_black else (32, 220, 74, 170)
            zs.fill(col)
            surface.blit(zs, (ix, int(self.floor_y - h)))
            step = max(18, iw // max(1, len(self.chars)))
            for i, ch in enumerate(self.chars):
                gx = ix + i * step + 4
                gy = int(self.floor_y - 22 - ((t * 95 + i * 27) % max(10, h - 14)))
                surf = atlas.green_hi[ch] if not self.is_black else atlas.red[ch]
                surface.blit(surf, (gx, gy))


class SymbolProjectile:
    def __init__(self, x: float, y: float, vx: float, vy: float, is_black: bool = False):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.is_black = is_black
        self.ch = random.choice(GLYPHS)
        self.swap_t = 0.08
        self.alive = True

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.swap_t -= dt
        if self.swap_t <= 0:
            self.swap_t = 0.08
            self.ch = random.choice(GLYPHS)
        if not (-60 <= self.x <= INTERNAL_WIDTH + 60 and -60 <= self.y <= INTERNAL_HEIGHT + 60):
            self.alive = False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 11), int(self.y - 12), 22, 24)

    def draw(self, surface: pygame.Surface, atlas: GlyphAtlas):
        img = atlas.bullet_black[self.ch] if self.is_black else atlas.bullet_green[self.ch]
        surface.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 7-Й МИССИИ
# ==============================================================================
class Mission7Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = StoryAudio()
        self.atlas = GlyphAtlas()
        self.matrix_bg = MatrixBackground(self.atlas)
        self.player_sprite = load_equipped_speedy_sprite()

        self.font_huge = load_font(54, bold=True, mono=True)
        self.font_head = load_font(30, bold=True, mono=False)
        self.font_sub  = load_font(22, bold=True, mono=False)
        self.font_mono = load_font(18, bold=True, mono=True)

        self.phase = "WHITE_INTRO"
        self.retry_target = "BOSS1_FIGHT"

        self.floor_y = 590
        self.crack_layers = _build_white_wall_crack_layers(self.floor_y)

        self.intro_lines = [
            ("Я победил?", "black"),
            (". . .", "black"),
            ("Этих ужасных мыслей... Их нет!", "black"),
            ("О Т  М Е Н Я  Н Е  И З Б А В И Т Ь С Я !", "scary"),
            ("Кто ты?", "black"),
            ("Я - Т В О Я  Д", "cut"),
        ]
        self.cut_idx = 0
        self.cut_char = 0
        self.cut_timer = 0.0
        self.cut_pause = 0.0

        self.wall_chunks: List[WallChunk] = []
        self.phase_timer = 0.0

        self.px = INTERNAL_WIDTH / 2.0 - 17.0
        self.py = float(self.floor_y) - 44.0
        self.pvx = 0.0
        self.pvy = 0.0
        self.pw = 34.0
        self.ph = 44.0
        self.facing_right = True
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buf = 0.0

        self.dash_cd = 0.0
        self.dash_dur = 0.0
        self.is_dashing = False
        self.dash_trails: List[Dict[str, Any]] = []

        self.player_hp = 3
        self.player_max_hp = 3
        self.invuln_t = 0.0
        self.poison_flash = 0.0

        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 260.0
        self.boss_t = 0.0
        self.boss_nodes: List[SymbolBodyParticle] = []
        self.boss_fall_angle = 0.0
        self.larm_off = (0.0, 0.0)
        self.rarm_off = (0.0, 0.0)
        self.regen_streams: List[Dict[str, Any]] = []

        self.bg_hits = 0
        self.bg_max_hits = 10
        self.attack_phase_timer = 0.0
        self.is_tired = False
        self.tired_flash = 0.0
        self.attack_cd = 1.0
        self.poison_zones: List[PoisonZone] = []
        self.symbol_bullets: List[SymbolProjectile] = []

        self.boss2_timer = 0.0
        self.nuke_prog = 0.0

        self.death_timer = 0.0
        self.shattered = False
        self.death_shards: List[SpriteShard] = []
        self.restart_btn_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 140, INTERNAL_HEIGHT // 2 + 120, 280, 54)
        self.restart_hovered = False

        self.angel_timer = 0.0
        self.halo_appeared = False

        self.finale_t = 0.0
        self.finale_stage = "charge"
        self.atom_particles: List[Particle] = []
        self.distort_amp = 0.0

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
    def _start_wall_collapse(self):
        self.phase = "WALL_COLLAPSE"
        self.phase_timer = 0.0
        self.audio.play("wall_break")
        self._trigger_shake(0.75, 14.0)
        self.wall_chunks.clear()
        mid_x = INTERNAL_WIDTH / 2.0
        for y in range(20, self.floor_y, 72):
            for x in range(40, INTERNAL_WIDTH - 40, 110):
                side = -1.0 if x < mid_x else 1.0
                vx = side * random.uniform(80.0, 290.0) + random.uniform(-60, 60)
                vy = random.uniform(-160.0, 40.0)
                sz = random.uniform(22.0, 44.0)
                dark = (abs(x - mid_x) < 120 and random.random() < 0.35)
                self.wall_chunks.append(WallChunk(float(x), float(y), vx, vy, sz, dark=dark))

    def _start_assemble_boss(self):
        self.phase = "ASSEMBLE_BOSS"
        self.phase_timer = 0.0
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 260.0
        self.boss_nodes = build_symbol_body(scale=1.08, cx=self.boss_x, cy=self.boss_y, scatter=True)
        self.audio.play("assemble")

    def _start_friend_text(self):
        self.phase = "FRIEND_TEXT"
        self.phase_timer = 0.0
        self.audio.play("scary_char")
        self._trigger_shake(0.45, 11.0)

    def _start_boss1_fight(self):
        self.phase = "BOSS1_FIGHT"
        self.retry_target = "BOSS1_FIGHT"
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 250.0
        self.boss_fall_angle = 0.0
        if not self.boss_nodes:
            self.boss_nodes = build_symbol_body(scale=1.08, cx=self.boss_x, cy=self.boss_y, scatter=False)

        self.player_hp = self.player_max_hp
        self.invuln_t = 0.0
        self.poison_flash = 0.0
        self.px = 200.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.is_dashing = False
        self.dash_cd = 0.0
        self.dash_trails.clear()

        self.bg_hits = 0
        self.attack_phase_timer = 0.0
        self.is_tired = False
        self.tired_flash = 0.0
        self.attack_cd = 0.9
        self.poison_zones.clear()
        self.symbol_bullets.clear()
        self.regen_streams.clear()

        self.audio.start_music()

    def _hit_background(self):
        if not self.is_tired:
            return
        self.bg_hits += 1
        self.is_tired = False
        self.attack_phase_timer = 0.0
        self.attack_cd = 0.75
        self.tired_flash = 0.95
        self.audio.play("bg_hit")
        self._trigger_shake(0.32, 12.0)

        for _ in range(36):
            ang = random.random() * math.pi * 2
            spd = random.uniform(120, 480)
            self.particles.append(Particle(
                INTERNAL_WIDTH / 2.0 + random.uniform(-180, 180),
                random.uniform(120, 380),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.choice([CLR_WHITE, CLR_MATRIX_HI, CLR_MATRIX]),
                0.55, 7.0
            ))

        if self.bg_hits >= self.bg_max_hits:
            self._start_boss1_collapse()

    def _start_boss1_collapse(self):
        self.phase = "BOSS1_COLLAPSE"
        self.phase_timer = 0.0
        self.boss_fall_angle = 0.0
        self.poison_zones.clear()
        self.symbol_bullets.clear()
        self.regen_streams.clear()
        self.audio.play("bg_shatter")
        self._trigger_shake(0.55, 14.0)

    def _start_boss2_assemble(self):
        self.phase = "BOSS2_ASSEMBLE"
        self.phase_timer = 0.0
        self.boss_x = INTERNAL_WIDTH / 2.0
        self.boss_y = 265.0
        self.boss_nodes = build_symbol_body(scale=1.38, cx=self.boss_x, cy=self.boss_y, scatter=True)
        for nd in self.boss_nodes:
            nd.x = self.boss_x + random.uniform(-340, 340)
            nd.y = float(self.floor_y) - random.uniform(10, 120)
        self.audio.play("assemble")

    def _start_boss2_fight(self):
        self.phase = "BOSS2_FIGHT"
        self.retry_target = "BOSS2_FIGHT"
        self.boss2_timer = 0.0
        self.nuke_prog = 0.0
        self.player_hp = self.player_max_hp
        self.invuln_t = 0.0
        self.poison_flash = 0.0
        self.px = 200.0
        self.py = float(self.floor_y) - self.ph
        self.pvx = 0.0
        self.pvy = 0.0
        self.is_dashing = False
        self.dash_cd = 0.0
        self.attack_cd = 0.7
        self.poison_zones.clear()
        self.symbol_bullets.clear()
        self.audio.start_music()

    def _start_boss2_nuke(self):
        self.phase = "BOSS2_NUKE"
        self.phase_timer = 0.0
        self.nuke_prog = 0.0
        self.poison_zones.clear()
        self.symbol_bullets.clear()
        self.audio.play("scary_char")
        self._trigger_shake(1.2, 12.0)

    def _start_angel_awakening(self):
        self.audio.stop_music()
        self.phase = "ANGEL_AWAKENING"
        self.angel_timer = 0.0
        self.halo_appeared = False

    def _start_finale_cutscene(self):
        self.phase = "FINALE_CUTSCENE"
        self.finale_t = 0.0
        self.finale_stage = "charge"
        self.px = 220.0
        self.py = float(self.floor_y) - self.ph
        self.boss_x = INTERNAL_WIDTH / 2.0 + 180.0
        self.boss_y = 265.0
        self.boss_nodes = build_symbol_body(scale=1.38, cx=self.boss_x, cy=self.boss_y, scatter=False)
        for nd in self.boss_nodes:
            nd.x = self.boss_x + nd.ox
            nd.y = self.boss_y + nd.oy
        self.atom_particles.clear()
        self.distort_amp = 0.0
        self.audio.play("charge")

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

                if self.phase == "WHITE_INTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance_intro()

                if self.phase in ("BOSS1_FIGHT", "BOSS2_FIGHT"):
                    if event.key in (pygame.K_q, pygame.K_LSHIFT, pygame.K_RSHIFT):
                        self._try_dash()
                    if self.phase == "BOSS1_FIGHT" and self.is_tired and event.key in (pygame.K_f, pygame.K_e, pygame.K_RETURN):
                        self._hit_background()

                if self.phase == "DEATH_ANIM" and self.shattered and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    self.audio.play("click")
                    if self.retry_target == "BOSS2_FIGHT":
                        self._start_boss2_fight()
                    else:
                        self._start_boss1_fight()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mpos = self._get_logical_mouse_pos()
                if self.phase == "WHITE_INTRO":
                    self._advance_intro()
                elif self.phase == "BOSS1_FIGHT" and self.is_tired:
                    self._hit_background()
                elif self.phase == "DEATH_ANIM" and self.shattered:
                    if self.restart_btn_rect.collidepoint(mpos):
                        self.audio.play("click")
                        if self.retry_target == "BOSS2_FIGHT":
                            self._start_boss2_fight()
                        else:
                            self._start_boss1_fight()

    def _advance_intro(self):
        if self.cut_idx >= len(self.intro_lines):
            return
        text, style = self.intro_lines[self.cut_idx]
        if style == "cut":
            return
        if self.cut_char < len(text):
            self.cut_char = len(text)
        else:
            self.cut_idx += 1
            self.cut_char = 0
            self.cut_timer = 0.0
            self.cut_pause = 0.0
            if self.cut_idx >= len(self.intro_lines):
                self._start_wall_collapse()

    def _try_dash(self):
        if self.is_dashing or self.dash_cd > 0.0:
            return
        self.is_dashing = True
        self.dash_dur = 0.14
        self.dash_cd = 0.90
        self.pvx = 760.0 if self.facing_right else -760.0
        self.pvy = 0.0
        self.audio.play("dash")
        self._trigger_shake(0.08, 3.5)
        for i in range(4):
            self.dash_trails.append({
                "x": self.px + self.pw / 2.0 + ((-12 if self.facing_right else 12) * (i + 1)),
                "y": self.py + self.ph / 2.0,
                "life": 0.22,
                "max_life": 0.22,
            })

    # --------------------------------------------------------------------------
    # ОБНОВЛЕНИЕ ЛОГИКИ
    # --------------------------------------------------------------------------
    def update(self, dt: float):
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]
        self.wall_chunks = [c for c in self.wall_chunks if c.update(dt)]
        self.boss_t += dt

        if self.phase == "WHITE_INTRO":
            self._update_white_intro(dt)
        elif self.phase == "WALL_COLLAPSE":
            self.matrix_bg.update(dt, 1.3)
            self.phase_timer += dt
            if self.phase_timer >= 1.25:
                self._start_assemble_boss()
        elif self.phase == "ASSEMBLE_BOSS":
            self.matrix_bg.update(dt, 1.6)
            self._update_assemble(dt, next_fn=self._start_friend_text, dur=2.2)
        elif self.phase == "FRIEND_TEXT":
            self.matrix_bg.update(dt, 1.5)
            self._sync_boss_nodes(dt, 12.0)
            self.phase_timer += dt
            if self.phase_timer >= 2.0:
                self._start_boss1_fight()
        elif self.phase == "BOSS1_FIGHT":
            self.matrix_bg.update(dt, 1.8 if not self.is_tired else 0.5)
            self._update_boss1_fight(dt)
        elif self.phase == "BOSS1_COLLAPSE":
            self._update_boss1_collapse(dt)
        elif self.phase == "BOSS2_ASSEMBLE":
            self._update_assemble(dt, next_fn=self._start_boss2_fight, dur=2.2)
        elif self.phase == "BOSS2_FIGHT":
            self._update_boss2_fight(dt)
        elif self.phase == "BOSS2_NUKE":
            self._update_boss2_nuke(dt)
        elif self.phase == "ANGEL_AWAKENING":
            self._update_angel_awakening(dt)
        elif self.phase == "FINALE_CUTSCENE":
            self._update_finale_cutscene(dt)
        elif self.phase == "DEATH_ANIM":
            self._update_death_anim(dt)

    def _update_white_intro(self, dt: float):
        if self.cut_idx >= len(self.intro_lines):
            return
        text, style = self.intro_lines[self.cut_idx]
        if self.cut_char < len(text):
            self.cut_timer += dt
            ch = text[self.cut_char]
            delay = (0.11 if ch != " " else 0.05) if style in ("scary", "cut") else 0.038
            if self.cut_timer >= delay:
                self.cut_timer = 0.0
                self.cut_char += 1
                if style in ("scary", "cut"):
                    if ch != " ":
                        self.audio.play("scary_char")
                        self._trigger_shake(0.15, 5.0)
                elif self.cut_char % 2 == 0:
                    self.audio.play("type")
        else:
            if style == "cut":
                self.cut_pause += dt
                if self.cut_pause >= 0.35:
                    self._start_wall_collapse()
            else:
                self.cut_pause += dt
                if self.cut_pause >= (1.3 if style == "scary" else 1.45):
                    self._advance_intro()

    def _sync_boss_nodes(self, dt: float, lerp_spd: float):
        for nd in self.boss_nodes:
            if nd.is_head_detached:
                continue
            nd.swap_t -= dt
            if nd.swap_t <= 0:
                nd.swap_t = random.uniform(0.06, 0.22)
                nd.ch = random.choice(GLYPHS)
            tx = self.boss_x + nd.ox + (self.larm_off[0] if nd.part == "larm" else (self.rarm_off[0] if nd.part == "rarm" else 0.0))
            ty = self.boss_y + nd.oy + (self.larm_off[1] if nd.part == "larm" else (self.rarm_off[1] if nd.part == "rarm" else 0.0))
            if self.is_tired and nd.part == "head":
                ty += 24.0
            k = min(1.0, dt * lerp_spd)
            nd.x += (tx - nd.x) * k
            nd.y += (ty - nd.y) * k

    def _update_assemble(self, dt: float, next_fn, dur: float):
        self.phase_timer += dt
        self._sync_boss_nodes(dt, 4.2 + self.phase_timer * 3.5)
        if self.phase_timer >= dur:
            next_fn()

    def _move_player(self, dt: float):
        keys = pygame.key.get_pressed()
        move_axis = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_axis -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_axis += 1.0
        jump_held = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]

        if not self.is_dashing:
            target_vx = move_axis * 460.0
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

        if self.jump_buf > 0.0 and self.coyote > 0.0 and not self.is_dashing:
            self.pvy = -690.0
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.on_ground = False
            self.audio.play("jump")

        if not self.is_dashing:
            self.pvy += BASE_GRAVITY * dt
        else:
            self.pvy = 0.0

        self.px = max(20.0, min(float(INTERNAL_WIDTH - 20) - self.pw, self.px + self.pvx * dt))
        self.py += self.pvy * dt
        if self.py + self.ph >= self.floor_y:
            was_air = not self.on_ground
            self.py = float(self.floor_y) - self.ph
            self.pvy = 0.0
            self.on_ground = True
            if was_air:
                self.audio.play("land")

    def _tick_common_combat(self, dt: float):
        if self.invuln_t > 0:
            self.invuln_t = max(0.0, self.invuln_t - dt)
        if self.poison_flash > 0:
            self.poison_flash = max(0.0, self.poison_flash - dt * 2.8)
        if self.tired_flash > 0:
            self.tired_flash = max(0.0, self.tired_flash - dt * 2.4)
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
        if self.is_dashing:
            self.dash_dur -= dt
            if self.dash_dur <= 0:
                self.is_dashing = False
        kept = []
        for tr in self.dash_trails:
            tr["life"] -= dt
            if tr["life"] > 0:
                kept.append(tr)
        self.dash_trails = kept

    def _damage_player_bullet(self):
        if self.invuln_t > 0.0 or self.is_dashing:
            return
        self.player_hp -= 1.0
        self.invuln_t = 0.72
        self.audio.play("player_hit")
        self._trigger_shake(0.20, 8.0)
        if self.player_hp <= 0.0:
            self._trigger_death()

    def _update_boss1_fight(self, dt: float):
        self._tick_common_combat(dt)
        self._move_player(dt)

        if not self.is_tired:
            self.boss_x = INTERNAL_WIDTH / 2.0 + math.sin(self.boss_t * 0.95) * 260.0
            self.boss_y = 250.0 + math.sin(self.boss_t * 2.1) * 18.0
            self.larm_off = (0.0, math.sin(self.boss_t * 3.0) * 10.0)
            self.rarm_off = (0.0, math.cos(self.boss_t * 3.0) * 10.0)

            if random.random() < 0.35:
                self.regen_streams.append({
                    "x": random.uniform(40, INTERNAL_WIDTH - 40),
                    "y": random.uniform(20, 420),
                    "ch": random.choice(GLYPHS),
                    "life": 0.55,
                })

            self.attack_phase_timer += dt
            if self.attack_phase_timer >= 20.0:
                self.is_tired = True
                self.poison_zones.clear()
                self.symbol_bullets.clear()
                self.larm_off = (0.0, 48.0)
                self.rarm_off = (0.0, 48.0)
            else:
                self.attack_cd -= dt
                if self.attack_cd <= 0:
                    if random.random() < 0.45:
                        zw = random.uniform(130.0, 175.0)
                        zx = max(30.0, min(INTERNAL_WIDTH - zw - 30.0, self.px + self.pw / 2.0 - zw / 2.0))
                        self.poison_zones.append(PoisonZone(zx, zw, float(self.floor_y), is_black=False))
                        self.audio.play("poison")
                        self.attack_cd = 1.45
                    else:
                        cnt = 3 + (self.bg_hits // 3)
                        pc = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
                        base_a = math.atan2(pc[1] - self.boss_y, pc[0] - self.boss_x)
                        for i in range(cnt):
                            a = base_a + (i - (cnt - 1) / 2.0) * 0.22
                            spd = 420.0 + self.bg_hits * 18.0
                            self.symbol_bullets.append(SymbolProjectile(
                                self.boss_x, self.boss_y, math.cos(a) * spd, math.sin(a) * spd, is_black=False
                            ))
                        self.audio.play("shoot")
                        self.attack_cd = max(0.82, 1.32 - self.bg_hits * 0.04)

        self._sync_boss_nodes(dt, 14.0)

        kept_reg = []
        for rs in self.regen_streams:
            rs["life"] -= dt
            rs["x"] += (self.boss_x - rs["x"]) * min(1.0, dt * 6.5)
            rs["y"] += (self.boss_y - rs["y"]) * min(1.0, dt * 6.5)
            if rs["life"] > 0:
                kept_reg.append(rs)
        self.regen_streams = kept_reg

        p_rect = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))

        kept_pz: List[PoisonZone] = []
        for pz in self.poison_zones:
            pz.update(dt)
            if pz.hits_rect(p_rect) and not self.is_dashing:
                self.player_hp -= 3.0 * dt
                self.poison_flash = 0.65
                self._trigger_shake(0.06, 4.0)
                if self.player_hp <= 0.0:
                    self._trigger_death()
                    return
            if pz.state != "done":
                kept_pz.append(pz)
        self.poison_zones = kept_pz

        kept_sb: List[SymbolProjectile] = []
        for sb in self.symbol_bullets:
            sb.update(dt)
            if not sb.alive:
                continue
            if p_rect.colliderect(sb.get_rect()):
                self._damage_player_bullet()
                if self.phase != "BOSS1_FIGHT":
                    return
                continue
            kept_sb.append(sb)
        self.symbol_bullets = kept_sb

    def _update_boss1_collapse(self, dt: float):
        self.phase_timer += dt
        if self.phase_timer < 1.1:
            u = self.phase_timer / 1.1
            self.boss_fall_angle = u * (math.pi * 0.5)
            self.boss_y = 250.0 + (u * u) * 260.0
            for nd in self.boss_nodes:
                ca, sa = math.cos(self.boss_fall_angle), math.sin(self.boss_fall_angle)
                nd.x = self.boss_x + nd.ox * ca - nd.oy * sa
                nd.y = self.boss_y + nd.ox * sa + nd.oy * ca
        else:
            if self.phase_timer - dt < 1.1:
                self._trigger_shake(0.40, 12.0)
                for nd in self.boss_nodes:
                    nd.vx = random.uniform(-280, 280)
                    nd.vy = random.uniform(-340, -60)
            for nd in self.boss_nodes:
                nd.vy += 680.0 * dt
                nd.x += nd.vx * dt
                nd.y += nd.vy * dt
                if nd.y > self.floor_y - 10:
                    nd.y = self.floor_y - 10
                    nd.vy *= -0.35
                    nd.vx *= 0.72
            if self.phase_timer >= 2.55:
                self._start_boss2_assemble()

    def _update_boss2_fight(self, dt: float):
        self._tick_common_combat(dt)
        self._move_player(dt)
        self.boss2_timer += dt

        self.boss_x = INTERNAL_WIDTH / 2.0 + math.sin(self.boss_t * 1.15) * 290.0
        self.boss_y = 265.0 + math.sin(self.boss_t * 2.4) * 20.0
        self.larm_off = (0.0, math.sin(self.boss_t * 4.0) * 18.0)
        self.rarm_off = (0.0, math.cos(self.boss_t * 4.0) * 18.0)
        self._sync_boss_nodes(dt, 14.0)

        self.attack_cd -= dt
        if self.attack_cd <= 0:
            if random.random() < 0.48:
                zw = random.uniform(140.0, 200.0)
                zx = max(30.0, min(INTERNAL_WIDTH - zw - 30.0, self.px + self.pw / 2.0 - zw / 2.0))
                self.poison_zones.append(PoisonZone(zx, zw, float(self.floor_y), is_black=True, telegraph=0.68, active=2.0))
                self.audio.play("poison")
                self.attack_cd = 1.25
            else:
                cnt = 5
                pc = (self.px + self.pw / 2.0, self.py + self.ph / 2.0)
                base_a = math.atan2(pc[1] - self.boss_y, pc[0] - self.boss_x)
                for i in range(cnt):
                    a = base_a + (i - (cnt - 1) / 2.0) * 0.22
                    self.symbol_bullets.append(SymbolProjectile(
                        self.boss_x, self.boss_y, math.cos(a) * 480.0, math.sin(a) * 480.0, is_black=True
                    ))
                self.audio.play("shoot")
                self.attack_cd = 1.05

        p_rect = pygame.Rect(int(self.px + 4), int(self.py + 4), int(self.pw - 8), int(self.ph - 6))
        kept_pz: List[PoisonZone] = []
        for pz in self.poison_zones:
            pz.update(dt)
            if pz.hits_rect(p_rect) and not self.is_dashing:
                self.player_hp -= 3.0 * dt
                self.poison_flash = 0.65
                if self.player_hp <= 0.0:
                    self._trigger_death()
                    return
            if pz.state != "done":
                kept_pz.append(pz)
        self.poison_zones = kept_pz

        kept_sb: List[SymbolProjectile] = []
        for sb in self.symbol_bullets:
            sb.update(dt)
            if not sb.alive:
                continue
            if p_rect.colliderect(sb.get_rect()):
                self._damage_player_bullet()
                if self.phase != "BOSS2_FIGHT":
                    return
                continue
            kept_sb.append(sb)
        self.symbol_bullets = kept_sb

        if self.boss2_timer >= 30.0:
            self._start_boss2_nuke()

    def _update_boss2_nuke(self, dt: float):
        self.phase_timer += dt
        self.nuke_prog = min(1.0, self.phase_timer / 1.45)
        self._trigger_shake(0.10, 6.0 + self.nuke_prog * 12.0)
        if self.phase_timer >= 1.55:
            self._start_angel_awakening()

    def _update_angel_awakening(self, dt: float):
        self.angel_timer += dt
        if not self.halo_appeared and self.angel_timer >= 5.0:
            self.halo_appeared = True
            self.audio.play("halo")
            self._trigger_shake(0.18, 4.0)
        if self.angel_timer >= 7.2:
            self._start_finale_cutscene()

    def _update_finale_cutscene(self, dt: float):
        self.finale_t += dt
        if self.finale_stage == "charge":
            self._sync_boss_nodes(dt, 10.0)
            self.distort_amp = min(12.0, self.finale_t * 7.0)
            if random.random() < 0.65:
                ang = random.random() * math.pi * 2
                spd = random.uniform(40, 180)
                self.particles.append(Particle(
                    self.px - 10.0, self.py + 16.0,
                    math.cos(ang) * spd, math.sin(ang) * spd - 40.0,
                    random.choice([CLR_PURPLE, CLR_PURPLE_HI, CLR_WHITE]),
                    0.45, 7.0
                ))
            if self.finale_t >= 1.7:
                self.finale_stage = "rush"
                self.finale_t = 0.0
                self._trigger_shake(0.25, 9.0)

        elif self.finale_stage == "rush":
            tx = self.boss_x - 80.0
            ty = self.boss_y - 120.0
            self.px += (tx - self.px) * min(1.0, dt * 16.0)
            self.py += (ty - self.py) * min(1.0, dt * 16.0)
            self.distort_amp = 14.0
            if self.finale_t >= 0.24 or math.hypot(self.px - tx, self.py - ty) < 42.0:
                self.finale_stage = "impact"
                self.finale_t = 0.0
                self.audio.play("mega_punch")
                self._trigger_shake(0.90, 20.0)
                for nd in self.boss_nodes:
                    if nd.part == "head":
                        nd.is_head_detached = True
                        nd.vx = random.uniform(360.0, 680.0)
                        nd.vy = random.uniform(-420.0, -140.0)
                    else:
                        nd.vx = random.uniform(-180.0, 260.0)
                        nd.vy = random.uniform(-220.0, 60.0)
                for _ in range(180):
                    ang = random.random() * math.pi * 2
                    spd = random.uniform(80.0, 740.0)
                    self.atom_particles.append(Particle(
                        self.boss_x + random.uniform(-70, 70),
                        self.boss_y + random.uniform(-140, 80),
                        math.cos(ang) * spd, math.sin(ang) * spd,
                        random.choice([CLR_BLACK, CLR_PURPLE, CLR_PURPLE_HI, CLR_WHITE]),
                        random.uniform(0.9, 2.2), random.choice([2, 3, 4, 5])
                    ))

        elif self.finale_stage == "impact":
            self.distort_amp = 22.0 + math.sin(self.finale_t * 14.0) * 10.0
            for nd in self.boss_nodes:
                if nd.is_head_detached:
                    nd.x += nd.vx * dt
                    nd.y += nd.vy * dt
                    nd.vy += 420.0 * dt
                elif self.finale_t > 0.35:
                    nd.x += nd.vx * dt
                    nd.y += nd.vy * dt
            self.atom_particles = [p for p in self.atom_particles if p.update(dt)]
            if self.finale_t >= 2.8:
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
                    random.choice([CLR_RED, CLR_MATRIX, CLR_WHITE]),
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

        if self.phase == "WHITE_INTRO":
            self._draw_white_intro(ox, oy)
        elif self.phase in ("WALL_COLLAPSE", "ASSEMBLE_BOSS", "FRIEND_TEXT", "BOSS1_FIGHT"):
            self._draw_matrix_arena(ox, oy)
        elif self.phase in ("BOSS1_COLLAPSE", "BOSS2_ASSEMBLE", "BOSS2_FIGHT", "BOSS2_NUKE"):
            self._draw_white_boss2_arena(ox, oy)
        elif self.phase == "ANGEL_AWAKENING":
            self._draw_angel_awakening(ox, oy)
        elif self.phase == "FINALE_CUTSCENE":
            self._draw_finale_cutscene(ox, oy)
        elif self.phase == "DEATH_ANIM":
            self._draw_death_anim(ox, oy)

        out_surf = self.canvas
        if self.phase == "FINALE_CUTSCENE" and self.distort_amp > 0.5:
            distorted = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
            distorted.fill((12, 4, 22))
            strip_h = 12
            for y in range(0, INTERNAL_HEIGHT, strip_h):
                dx = int(math.sin(y * 0.04 + time.time() * 20.0) * self.distort_amp)
                distorted.blit(self.canvas, (dx, y), (0, y, INTERNAL_WIDTH, strip_h))
            tint = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            tint.fill((150, 40, 235, 36 if self.finale_stage != "impact" else 70))
            distorted.blit(tint, (0, 0))
            out_surf = distorted

        win_w, win_h = self.screen.get_size()
        if win_w <= 0 or win_h <= 0:
            return
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
        sw = max(1, int(INTERNAL_WIDTH * scale))
        sh = max(1, int(INTERNAL_HEIGHT * scale))
        dx = (win_w - sw) // 2
        dy = (win_h - sh) // 2

        scaled = pygame.transform.scale(out_surf, (sw, sh)) if (sw != INTERNAL_WIDTH or sh != INTERNAL_HEIGHT) else out_surf
        if dx > 0 or dy > 0:
            self.screen.fill((0, 0, 0))
        self.screen.blit(scaled, (dx, dy))
        pygame.display.flip()

    def _draw_white_intro(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)

        # Выбор стадии реалистичных трещин (продолжение разлома из 6-й миссии)
        if self.cut_idx < 3:
            layer_idx = 0
        elif self.cut_idx < 5:
            layer_idx = 1
        else:
            layer_idx = 2
        self.canvas.blit(self.crack_layers[layer_idx], (ox, oy))

        # Пол арены
        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (232, 234, 240), (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.canvas.blit(self.player_sprite, (int(self.px + ox), int(self.py + oy)))

        if self.cut_idx < len(self.intro_lines):
            text, style = self.intro_lines[self.cut_idx]
            shown = text[:self.cut_char]
            if style in ("scary", "cut"):
                jx = ox + int(random.uniform(-4, 4))
                jy = oy + int(random.uniform(-4, 4))
                draw_text(self.canvas, self.font_huge, shown, CLR_RED,
                          center=(INTERNAL_WIDTH // 2 + jx, 190 + jy), shadow_col=CLR_RED_DARK, shadow_off=3)
            else:
                draw_text(self.canvas, self.font_head, shown, CLR_BLACK,
                          center=(INTERNAL_WIDTH // 2, 190), shadow_col=None)

    def _draw_player_and_hud(self, ox: int, oy: int, black_bg: bool):
        for tr in self.dash_trails:
            a = int(190 * (tr["life"] / tr["max_life"]))
            ts = pygame.Surface((26, 34), pygame.SRCALPHA)
            ts.fill((*CLR_CYAN, a))
            self.canvas.blit(ts, (int(tr["x"] - 13), int(tr["y"] - 17)))

        if self.invuln_t <= 0 or int(time.time() * 24) % 2 == 0:
            sp = self.player_sprite if self.facing_right else pygame.transform.flip(self.player_sprite, True, False)
            self.canvas.blit(sp, (int(self.px + ox), int(self.py + oy)))

        for i in range(int(self.player_max_hp)):
            hr = pygame.Rect(24 + i * 32, 18, 24, 18)
            pygame.draw.rect(self.canvas, CLR_BLACK, hr)
            inner = hr.inflate(-4, -4)
            pygame.draw.rect(self.canvas, (40, 18, 24) if black_bg else (210, 210, 218), inner)
            fill_amt = max(0.0, min(1.0, self.player_hp - i))
            if fill_amt > 0:
                pygame.draw.rect(self.canvas, CLR_RED, (inner.x, inner.y, int(inner.w * fill_amt), inner.h))

        draw_text(self.canvas, self.font_mono, "[Q] DASH" if self.dash_cd <= 0 else f"[Q] {self.dash_cd:.1f}",
                  CLR_CYAN if self.dash_cd <= 0 else CLR_TEXT_MUTED, pos=(24, 46))

    def _draw_matrix_arena(self, ox: int, oy: int):
        self.matrix_bg.draw(self.canvas, bg_hits=self.bg_hits, tired_flash=self.tired_flash)

        pygame.draw.rect(self.canvas, CLR_INK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, CLR_MATRIX_DARK, (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        for wc in self.wall_chunks:
            wc.draw(self.canvas)

        for rs in self.regen_streams:
            self.canvas.blit(self.atlas.green[rs["ch"]], (int(rs["x"]), int(rs["y"])))

        if self.phase in ("ASSEMBLE_BOSS", "FRIEND_TEXT", "BOSS1_FIGHT"):
            draw_symbol_boss(self.canvas, self.atlas, self.boss_nodes, self.boss_x + ox, self.boss_y + oy,
                             is_black=False, t=self.boss_t, tired=self.is_tired,
                             larm_off=self.larm_off, rarm_off=self.rarm_off)

        if self.phase == "FRIEND_TEXT":
            jx = ox + int(random.uniform(-4, 4))
            jy = oy + int(random.uniform(-4, 4))
            draw_text(self.canvas, self.font_huge, "", CLR_POISON,
                      center=(INTERNAL_WIDTH // 2 + jx, 120 + jy), shadow_col=CLR_MATRIX_DARK, shadow_off=4)

        for pz in self.poison_zones:
            pz.draw(self.canvas, self.atlas, self.boss_t)
        for sb in self.symbol_bullets:
            sb.draw(self.canvas, self.atlas)

        for p in self.particles:
            p.draw(self.canvas)

        self._draw_player_and_hud(ox, oy, black_bg=True)

        if self.phase == "BOSS1_FIGHT":
            bw, bh = 380, 18
            bx = INTERNAL_WIDTH // 2 - bw // 2
            by = 18
            pygame.draw.rect(self.canvas, CLR_INK, (bx - 3, by - 3, bw + 6, bh + 6))
            pygame.draw.rect(self.canvas, (14, 34, 22), (bx, by, bw, bh))
            rem_ratio = max(0.0, (self.bg_max_hits - self.bg_hits) / self.bg_max_hits)
            pygame.draw.rect(self.canvas, CLR_MATRIX, (bx, by, int(bw * rem_ratio), bh))
            for i in range(1, self.bg_max_hits):
                dx = bx + int(i * (bw / self.bg_max_hits))
                pygame.draw.rect(self.canvas, CLR_INK, (dx, by, 2, bh))
            draw_text(self.canvas, self.font_mono, f"ФОН: {self.bg_hits} / {self.bg_max_hits}",
                      CLR_WHITE if self.is_tired else CLR_MATRIX_HI, center=(INTERNAL_WIDTH // 2, by + bh + 15))

            if self.is_tired and int(time.time() * 6) % 2 == 0:
                draw_text(self.canvas, self.font_sub, "", CLR_WHITE,
                          center=(INTERNAL_WIDTH // 2, 82))

        if self.poison_flash > 0:
            pf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            pf.fill((46, 255, 86, int(90 * self.poison_flash)))
            self.canvas.blit(pf, (0, 0))

    def _draw_white_boss2_arena(self, ox: int, oy: int):
        self.canvas.fill(CLR_WHITE)

        pygame.draw.rect(self.canvas, CLR_BLACK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (226, 228, 234), (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        is_black_boss = self.phase in ("BOSS2_ASSEMBLE", "BOSS2_FIGHT", "BOSS2_NUKE")
        draw_symbol_boss(self.canvas, self.atlas, self.boss_nodes, self.boss_x + ox, self.boss_y + oy,
                         is_black=is_black_boss, t=self.boss_t,
                         larm_off=self.larm_off, rarm_off=self.rarm_off,
                         fall_angle=self.boss_fall_angle if self.phase == "BOSS1_COLLAPSE" else 0.0)

        for pz in self.poison_zones:
            pz.draw(self.canvas, self.atlas, self.boss_t)
        for sb in self.symbol_bullets:
            sb.draw(self.canvas, self.atlas)

        self._draw_player_and_hud(ox, oy, black_bg=False)

        if self.phase == "BOSS2_NUKE":
            alpha = int(min(235, self.nuke_prog * 235))
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, alpha))
            self.canvas.blit(ov, (0, 0))
            for _ in range(int(40 + self.nuke_prog * 140)):
                ch = random.choice(GLYPHS)
                gx = random.randint(0, INTERNAL_WIDTH - 16)
                gy = random.randint(0, INTERNAL_HEIGHT - 16)
                self.canvas.blit(self.atlas.green_hi[ch] if random.random() > 0.4 else self.atlas.red[ch], (gx, gy))

    def _draw_angel_awakening(self, ox: int, oy: int):
        self.canvas.fill(CLR_BLACK)
        cx = INTERNAL_WIDTH // 2 + ox
        cy = INTERNAL_HEIGHT // 2 - 20 + oy

        big = pygame.transform.scale(self.player_sprite, (self.player_sprite.get_width() * 2, self.player_sprite.get_height() * 2))
        self.canvas.blit(big, big.get_rect(center=(cx, cy)))

        if self.halo_appeared:
            hx, hy = cx, cy - big.get_height() // 2 - 22
            glow_r = 46 + int(math.sin(self.angel_timer * 8.0) * 6)
            gs = pygame.Surface((glow_r * 2 + 12, glow_r * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(gs, (255, 228, 72, 95), (glow_r + 6, glow_r + 6), glow_r)
            self.canvas.blit(gs, (hx - glow_r - 6, hy - glow_r - 6))
            pygame.draw.ellipse(self.canvas, CLR_HALO, (hx - 34, hy - 10, 68, 20), 6)
            pygame.draw.ellipse(self.canvas, CLR_HALO_HI, (hx - 31, hy - 8, 62, 16), 2)

    def _draw_finale_cutscene(self, ox: int, oy: int):
        self.canvas.fill((240, 232, 248) if self.finale_stage == "charge" else (218, 198, 242))
        pygame.draw.rect(self.canvas, CLR_BLACK, (0, self.floor_y + oy, INTERNAL_WIDTH, 6))
        pygame.draw.rect(self.canvas, (186, 164, 214), (0, self.floor_y + 6 + oy, INTERNAL_WIDTH, INTERNAL_HEIGHT))

        if self.finale_stage != "impact" or self.finale_t < 1.2:
            draw_symbol_boss(self.canvas, self.atlas, self.boss_nodes, self.boss_x + ox, self.boss_y + oy,
                             is_black=True, t=self.boss_t)

        for p in self.atom_particles:
            p.draw(self.canvas)
        for p in self.particles:
            p.draw(self.canvas)

        cx = int(self.px + self.pw / 2.0 + ox)
        cy = int(self.py + self.ph / 2.0 + oy)
        big = pygame.transform.scale(self.player_sprite, (int(self.player_sprite.get_width() * 1.4), int(self.player_sprite.get_height() * 1.4)))
        self.canvas.blit(big, big.get_rect(center=(cx, cy)))

        hx, hy = cx, cy - big.get_height() // 2 - 14
        pygame.draw.ellipse(self.canvas, CLR_HALO, (hx - 24, hy - 8, 48, 15), 4)

        if self.finale_stage == "charge":
            fx, fy = cx - 28, cy + 4
        else:
            fx, fy = cx + 44, cy - 6
        aura_r = int(38 + math.sin(time.time() * 28.0) * 8 + (self.finale_t * 24 if self.finale_stage == "charge" else 42))
        asurf = pygame.Surface((aura_r * 2 + 20, aura_r * 2 + 20), pygame.SRCALPHA)
        pygame.draw.circle(asurf, (*CLR_PURPLE, 110), (aura_r + 10, aura_r + 10), aura_r)
        pygame.draw.circle(asurf, (*CLR_PURPLE_HI, 170), (aura_r + 10, aura_r + 10), max(8, aura_r // 2))
        self.canvas.blit(asurf, (fx - aura_r - 10, fy - aura_r - 10))
        pygame.draw.circle(self.canvas, CLR_PURPLE_DARK, (fx, fy), 16)
        pygame.draw.circle(self.canvas, CLR_PURPLE_HI, (fx, fy), 11)
        pygame.draw.circle(self.canvas, CLR_WHITE, (fx, fy), 6)

        if self.finale_stage == "impact" and self.finale_t < 0.35:
            fa = int(255 * (1.0 - self.finale_t / 0.35))
            fl = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            fl.fill((236, 188, 255, fa))
            self.canvas.blit(fl, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Миссия 7")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission7Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()