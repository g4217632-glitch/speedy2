import os
import sys
import math
import json
import time
import struct
import io
import random
from typing import Dict, List, Tuple, Any, Optional

import pygame

try:
    import cv2
except Exception:
    cv2 = None

import levels
import localization as loc
import story_bridge
import extra_worlds
import mobile_controls

# ==============================================================================
# НАСТРОЙКИ И РЕТРО-ПИКСЕЛЬНАЯ ПАЛИТРА
# ==============================================================================
TITLE = loc.t("GAME_TITLE")
INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
FPS = 120
PX = 3

TELEGRAM_URL = "https://t.me/hykergames"
GAMEJOLT_URL = "https://gamejolt.com/games/hyker_speedy/1054740"

_APP_BG_EVENT = getattr(pygame, "APP_WILLENTERBACKGROUND", -1)
_APP_FG_EVENT = getattr(pygame, "APP_DIDENTERFOREGROUND", -1)

CLR_INK          = (12, 10, 22)
CLR_BG_DARK      = (16, 14, 28)
CLR_PANEL        = (32, 28, 52)
CLR_PANEL_ALT    = (22, 20, 38)
CLR_PANEL_HI     = (64, 58, 98)
CLR_PANEL_LO     = (18, 15, 32)
CLR_BORDER       = (56, 52, 86)
CLR_BORDER_HOVER = (118, 112, 168)

CLR_TEXT_PRIMARY = (248, 246, 238)
CLR_TEXT_MUTED   = (176, 174, 204)
CLR_TEXT_FAINT   = (114, 112, 144)

CLR_AMBER        = (252, 196, 56)
CLR_AMBER_HI     = (255, 238, 146)
CLR_AMBER_LO     = (168, 102, 24)
CLR_EMERALD      = (72, 208, 104)
CLR_EMERALD_LO   = (34, 114, 58)
CLR_ROSE         = (236, 72, 88)
CLR_ROSE_LO      = (132, 28, 44)
CLR_CYAN         = (72, 218, 248)
CLR_CYAN_LO      = (32, 112, 146)

SKY_BANDS = [
    (30, 96, 198),
    (40, 128, 226),
    (58, 158, 244),
    (92, 188, 252),
    (138, 214, 255),
]


def resource_path(relative_path: str) -> str:
    try:
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def find_media_path(filename: str) -> Optional[str]:
    candidates = [
        resource_path(os.path.join("Assets", "pictures", filename)),
        resource_path(os.path.join("assets", "pictures", filename)),
        resource_path(os.path.join("Assets", "sounds", filename)),
        resource_path(os.path.join("assets", "sounds", filename)),
        resource_path(os.path.join("Assets", filename)),
        resource_path(os.path.join("assets", filename)),
        resource_path(filename),
        os.path.abspath(os.path.join("Assets", "pictures", filename)),
        os.path.abspath(os.path.join("assets", "pictures", filename)),
        os.path.abspath(os.path.join("Assets", "sounds", filename)),
        os.path.abspath(os.path.join("assets", "sounds", filename)),
        os.path.abspath(os.path.join("Assets", filename)),
        os.path.abspath(os.path.join("assets", filename)),
        os.path.abspath(filename),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


_FONT_CACHE: Dict[Tuple[int, bool, bool], pygame.font.Font] = {}


def _load_font(size: int, bold: bool = False, mono: bool = False) -> pygame.font.Font:
    key = (size, bold, mono)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for name in ("Assets/pixel_font.ttf", "Assets/font.ttf", "Assets/font.otf", "font.ttf", "font.otf"):
        p = resource_path(name)
        if os.path.exists(p):
            try:
                f = pygame.font.Font(p, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    sys_fonts = ("Consolas", "DejaVu Sans Mono", "Lucida Console", "Courier New", "Courier") if mono else ("Segoe UI", "Verdana", "DejaVu Sans", "Tahoma", "Arial", "Liberation Sans")
    for sys_name in sys_fonts:
        try:
            f = pygame.font.SysFont(sys_name, size, bold=bold)
            if f:
                _FONT_CACHE[key] = f
                return f
        except Exception:
            pass
    f = pygame.font.Font(None, size)
    _FONT_CACHE[key] = f
    return f


# ==============================================================================
# ПИКСЕЛЬНЫЙ UI, ШРИФТЫ И ИКОНКИ
# ==============================================================================
_CHUNKY_TEXT_CACHE: Dict[Tuple[Any, ...], pygame.Surface] = {}
_PIXEL_ICON_CACHE: Dict[Tuple[str, int, Tuple[int, int, int], Tuple[int, int, int]], pygame.Surface] = {}

PIXEL_ICONS_RAW: Dict[str, List[str]] = {
    "play": ["10000000", "11000000", "11100000", "11110000", "11111000", "11110000", "11100000", "11000000", "10000000"],
    "map": ["01110011", "12221121", "12121221", "12221211", "12121221", "12221221", "11101110"],
    "hero": ["00111100", "01111110", "01211210", "01111110", "00111100", "01122110", "11122111", "10111101"],
    "tele": ["00000011", "00001111", "00111211", "11122110", "00111100", "00010100", "00010000"],
    "quit": ["11111000", "10001010", "10001011", "10111111", "10001011", "10001010", "11111000"],
    "story": ["11111111", "10100101", "11111111", "10011001", "10011001", "11111111", "10100101", "11111111"],
    "trophy": ["01111110", "11222211", "10122101", "01111110", "00111100", "00011000", "00111100", "01111110"],
    "clock": ["00111100", "01000010", "10010001", "10010001", "10011101", "10000001", "01000010", "00111100"],
    "skull": ["00111100", "01111110", "11011011", "11011011", "11111111", "01100110", "00111100", "00101010"],
    "lock": ["00111100", "01000010", "01000010", "11111111", "11122111", "11122111", "11111111", "01111110"],
    "check": ["00000001", "00000011", "00000110", "10001100", "11011000", "01110000", "00100000"],
    "speaker": ["00011000", "00111010", "11111001", "11111001", "11111001", "00111010", "00011000"],
    "mute": ["00011000", "00111020", "11111002", "11111220", "11111002", "00111020", "00011000"],
    "bolt": ["00011100", "00111000", "01111110", "00011100", "00111000", "01100000", "11000000"],
    "heart": ["01100110", "11111111", "12111111", "11111111", "01111110", "00111100", "00011000"],
    "star": ["0001000", "0001000", "0012100", "1122211", "0012100", "0001000", "0001000"],
    "w1_cosmos": ["000000001100", "000011110100", "000122211000", "001221111100", "001211112100", "011111122110", "110111111011", "100011110000", "000000000000"],
    "w2_jungle": ["001100011000", "012210122100", "112111121110", "000011100000", "000002000000", "000002000000", "000022000000", "000022000000", "001122110000"],
    "w3_heaven": ["000222220000", "002000002000", "000222220000", "000000000000", "000111100000", "011111111000", "111111111110", "111111111110", "011111111100"],
    "w4_hell": ["000200020000", "002211122000", "001111111000", "011011101100", "011011101100", "011110111100", "001111111000", "000101010000", "000000000000"],
    "cloud": ["00000001111100000000", "00000111111111000000", "00011111111111110000", "00111111111111111100", "01111111111111111110", "11111111111111111111", "12211111111111111221", "02222222222222222220"],
}


def get_pixel_icon(name: str, scale: int, col1: Tuple[int, int, int],
                   col2: Tuple[int, int, int] = (255, 255, 255)) -> pygame.Surface:
    key = (name, scale, col1, col2)
    if key in _PIXEL_ICON_CACHE:
        return _PIXEL_ICON_CACHE[key]
    rows = PIXEL_ICONS_RAW.get(name, ["1"])
    h, w = len(rows), max(len(r) for r in rows)
    base = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "1":
                base.set_at((x, y), (*col1, 255))
            elif ch == "2":
                base.set_at((x, y), (*col2, 255))
    scaled = pygame.transform.scale(base, (w * scale, h * scale))
    _PIXEL_ICON_CACHE[key] = scaled
    return scaled


def draw_pixel_text(surface: pygame.Surface, font: pygame.font.Font, text: str,
                    color: Tuple[int, int, int], pos: Tuple[int, int] = None,
                    shadow_col: Optional[Tuple[int, int, int]] = CLR_INK,
                    shadow_off: int = 1, center: Tuple[int, int] = None,
                    midleft: Tuple[int, int] = None, right_x: int = None,
                    top_y: int = None, max_width: int = None) -> pygame.Rect:
    txt_s = font.render(text, True, color)
    shd_s = font.render(text, True, shadow_col) if shadow_col else None
    if max_width and txt_s.get_width() > max_width and max_width > 12:
        ratio = max_width / txt_s.get_width()
        nh = max(10, int(txt_s.get_height() * ratio))
        txt_s = pygame.transform.smoothscale(txt_s, (max_width, nh))
        if shd_s:
            shd_s = pygame.transform.smoothscale(shd_s, (max_width, nh))
    rect = txt_s.get_rect()
    if center is not None:
        rect.center = center
    elif midleft is not None:
        rect.midleft = midleft
    elif right_x is not None and top_y is not None:
        rect.topright = (right_x, top_y)
    elif pos is not None:
        rect.topleft = pos
    if shd_s:
        surface.blit(shd_s, (rect.x + shadow_off, rect.y + shadow_off))
    surface.blit(txt_s, rect)
    return rect


def get_chunky_pixel_title(text: str, base_size: int, scale: int,
                           top_col: Tuple[int, int, int], bot_col: Tuple[int, int, int],
                           outline_col: Tuple[int, int, int] = CLR_INK,
                           shadow_col: Tuple[int, int, int] = (20, 12, 34)) -> pygame.Surface:
    key = (text, base_size, scale, top_col, bot_col, outline_col, shadow_col)
    if key in _CHUNKY_TEXT_CACHE:
        return _CHUNKY_TEXT_CACHE[key]
    f = _load_font(base_size, bold=True, mono=False)
    raw = f.render(text, False, (255, 255, 255))
    rw, rh = raw.get_size()
    if rw == 0 or rh == 0:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    split_y = int(rh * 0.52)
    pad = 2
    small = pygame.Surface((rw + pad * 2 + 2, rh + pad * 2 + 2), pygame.SRCALPHA)
    fg_coords = [(x, y) for y in range(rh) for x in range(rw) if raw.get_at((x, y)).r > 128 and raw.get_at((x, y)).a > 128]
    for x, y in fg_coords:
        small.set_at((pad + x + 2, pad + y + 2), (*shadow_col, 255))
    for x, y in fg_coords:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                if ox != 0 or oy != 0:
                    small.set_at((pad + x + ox, pad + y + oy), (*outline_col, 255))
    for x, y in fg_coords:
        small.set_at((pad + x, pad + y), (*(top_col if y < split_y else bot_col), 255))
    big = pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))
    if len(_CHUNKY_TEXT_CACHE) > 96:
        _CHUNKY_TEXT_CACHE.clear()
    _CHUNKY_TEXT_CACHE[key] = big
    return big


def draw_pixel_box(surface: pygame.Surface, rect: pygame.Rect,
                   bg: Tuple[int, int, int] = CLR_PANEL, outline: Tuple[int, int, int] = CLR_INK,
                   bevel_hi: Tuple[int, int, int] = CLR_PANEL_HI, bevel_lo: Tuple[int, int, int] = CLR_PANEL_LO,
                   px: int = PX, shadow: bool = True, rivets: bool = False,
                   stripe_top: Optional[Tuple[int, int, int]] = None):
    r = pygame.Rect(rect)
    if r.w < px * 4 or r.h < px * 4:
        pygame.draw.rect(surface, bg, r)
        pygame.draw.rect(surface, outline, r, 1)
        return
    if shadow:
        shd_surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        shd_surf.fill((8, 6, 16, 120))
        surface.blit(shd_surf, (r.x + px * 2, r.y + px * 2))
    pygame.draw.rect(surface, outline, (r.x + px, r.y, r.w - px * 2, r.h))
    pygame.draw.rect(surface, outline, (r.x, r.y + px, r.w, r.h - px * 2))
    inner = pygame.Rect(r.x + px, r.y + px, r.w - px * 2, r.h - px * 2)
    pygame.draw.rect(surface, bg, inner)
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, inner.w - px, px))
    pygame.draw.rect(surface, bevel_hi, (inner.x, inner.y, px, inner.h - px))
    pygame.draw.rect(surface, bevel_lo, (inner.x + px, inner.bottom - px, inner.w - px, px))
    pygame.draw.rect(surface, bevel_lo, (inner.right - px, inner.y + px, px, inner.h - px))
    if stripe_top:
        pygame.draw.rect(surface, stripe_top, (inner.x + px, inner.y + px, inner.w - px * 2, px * 2))
    if rivets and inner.w > px * 10 and inner.h > px * 10:
        off = px * 2
        for rx, ry in ((inner.x + off, inner.y + off), (inner.right - off - px, inner.y + off),
                       (inner.x + off, inner.bottom - off - px), (inner.right - off - px, inner.bottom - off - px)):
            pygame.draw.rect(surface, bevel_lo, (rx + 1, ry + 1, px, px))
            pygame.draw.rect(surface, bevel_hi, (rx, ry, px, px))


def draw_pixel_progress_bar(surface: pygame.Surface, rect: Tuple[int, int, int, int],
                            ratio: float, fill_col: Tuple[int, int, int], hi_col: Tuple[int, int, int],
                            bg_col: Tuple[int, int, int] = (18, 16, 30), segs: int = 10, px: int = 2):
    r = pygame.Rect(rect)
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(surface, CLR_INK, r)
    inner = r.inflate(-px * 2, -px * 2)
    pygame.draw.rect(surface, bg_col, inner)
    fill_w = int(inner.w * ratio)
    if fill_w > 0:
        pygame.draw.rect(surface, fill_col, (inner.x, inner.y, fill_w, inner.h))
        if inner.h >= 6:
            pygame.draw.rect(surface, hi_col, (inner.x, inner.y, fill_w, max(2, inner.h // 3)))
    if segs > 1 and inner.w > segs * 4:
        step = inner.w / segs
        for i in range(1, segs):
            pygame.draw.rect(surface, CLR_INK, (inner.x + int(i * step), inner.y, px, inner.h))


def draw_dithered_sky(surface: pygame.Surface, bands: List[Tuple[int, int, int]], height: int):
    if not bands or height <= 0:
        return
    if len(bands) == 1:
        pygame.draw.rect(surface, bands[0], (0, 0, INTERNAL_WIDTH, height))
        return
    step_h = 8
    num_steps = max(1, (height + step_h - 1) // step_h)
    for i in range(num_steps):
        pos = (i / max(1, num_steps - 1)) * (len(bands) - 1)
        idx = min(len(bands) - 2, int(pos))
        frac = pos - idx
        c0, c1 = bands[idx], bands[idx + 1]
        col = tuple(int(c0[k] + (c1[k] - c0[k]) * frac) for k in range(3))
        y0 = i * step_h
        pygame.draw.rect(surface, col, (0, y0, INTERNAL_WIDTH, min(step_h, height - y0)))


# ==============================================================================
# ГЕНЕРАТОР ПИКСЕЛЬНЫХ ТАЙЛОВ ПЛАТФОРМ И ШИПОВ (МИРЫ 1–10)
# ==============================================================================
class PixelTileset:
    THEMES: Dict[int, Dict[str, Any]] = {
        1: {"style": "metal", "outline": (10, 12, 22), "top": (118, 174, 214), "top_hi": (196, 236, 255), "top_lo": (58, 92, 128), "body": (38, 46, 68), "body_hi": (62, 74, 104), "body_lo": (22, 26, 42), "accent": (56, 226, 252), "spike": (236, 78, 98), "spike_hi": (255, 196, 204)},
        2: {"style": "jungle", "outline": (16, 20, 14), "top": (64, 186, 78), "top_hi": (144, 234, 96), "top_lo": (32, 118, 52), "body": (116, 78, 50), "body_hi": (152, 108, 72), "body_lo": (72, 46, 30), "accent": (252, 212, 68), "spike": (228, 216, 178), "spike_hi": (255, 250, 234)},
        3: {"style": "marble", "outline": (42, 48, 78), "top": (255, 248, 222), "top_hi": (255, 255, 255), "top_lo": (234, 186, 68), "body": (214, 224, 244), "body_hi": (240, 246, 255), "body_lo": (146, 162, 202), "accent": (252, 204, 64), "spike": (244, 194, 58), "spike_hi": (255, 248, 198)},
        4: {"style": "inferno", "outline": (12, 6, 12), "top": (182, 46, 58), "top_hi": (255, 142, 58), "top_lo": (92, 20, 32), "body": (40, 26, 38), "body_hi": (66, 44, 58), "body_lo": (20, 12, 22), "accent": (255, 102, 42), "spike": (248, 68, 56), "spike_hi": (255, 210, 120)},
        5: {"style": "winter", "outline": (22, 34, 58), "top": (242, 250, 255), "top_hi": (255, 255, 255), "top_lo": (162, 204, 238), "body": (76, 104, 140), "body_hi": (112, 144, 182), "body_lo": (46, 66, 94), "accent": (148, 226, 255), "spike": (158, 226, 255), "spike_hi": (248, 254, 255)},
        6: {"style": "autumn", "outline": (28, 16, 12), "top": (232, 118, 42), "top_hi": (254, 194, 72), "top_lo": (156, 62, 26), "body": (112, 70, 54), "body_hi": (148, 100, 76), "body_lo": (68, 42, 32), "accent": (246, 182, 62), "spike": (196, 68, 52), "spike_hi": (252, 168, 114)},
        7: {"style": "summer", "outline": (44, 30, 18), "top": (248, 214, 124), "top_hi": (255, 242, 184), "top_lo": (204, 156, 74), "body": (188, 134, 76), "body_hi": (220, 170, 108), "body_lo": (128, 84, 46), "accent": (72, 214, 224), "spike": (234, 92, 108), "spike_hi": (255, 198, 206)},
    }

    def __init__(self):
        self._plat_cache: Dict[Tuple[Any, ...], pygame.Surface] = {}
        self._spike_cache: Dict[Tuple[Any, ...], pygame.Surface] = {}
        self._menu_ground_strip: Optional[pygame.Surface] = None

    def get_platform_surface(self, world_id: int, p_type: str, width: int, height: int,
                             variant: int = 0, crack_stage: int = 0) -> pygame.Surface:
        w, h = max(16, int(width)), max(12, int(height))
        lw, lh = max(8, (w + 1) // 2), max(6, (h + 1) // 2)
        extra_bottom = 6 if (world_id in (2, 5) and p_type in ("normal", "ground", "safe")) else 0
        key = (world_id, p_type, lw, lh, variant % 4, crack_stage)
        if key in self._plat_cache:
            return self._plat_cache[key]

        theme = self.THEMES.get(world_id, self.THEMES[1])
        rng = random.Random(world_id * 997 + variant * 131 + lw * 17)
        small = pygame.Surface((lw, lh + extra_bottom), pygame.SRCALPHA)
        out = theme["outline"]
        top_c, top_hi, top_lo = theme["top"], theme["top_hi"], theme["top_lo"]
        body_c, body_hi, body_lo = theme["body"], theme["body_hi"], theme["body_lo"]
        accent = theme["accent"]

        if p_type == "ice":
            out = (34, 78, 128)
            top_c, top_hi, top_lo = (196, 240, 255), (252, 255, 255), (122, 196, 244)
            body_c, body_hi, body_lo = (138, 212, 252), (186, 236, 255), (86, 158, 216)
        elif p_type == "crumble":
            top_c = (min(255, int(top_c[0] * 0.75 + 55)), min(255, int(top_c[1] * 0.65 + 35)), max(0, int(top_c[2] * 0.55)))
            body_c = (min(255, int(body_c[0] * 0.8 + 24)), min(255, int(body_c[1] * 0.7 + 16)), max(0, int(body_c[2] * 0.6)))
        elif p_type == "glitch":
            out = (6, 48, 22)
            top_c, top_hi, top_lo = (52, 248, 122), (206, 255, 218), (18, 134, 58)
            body_c, body_hi, body_lo = (12, 48, 24), (26, 98, 48), (6, 20, 12)
        elif p_type == "reward_pedestal":
            top_c, top_hi, top_lo = (252, 202, 62), (255, 246, 174), (178, 114, 24)
            body_c, body_hi, body_lo = (88, 62, 42), (132, 94, 56), (48, 32, 22)
        elif p_type == "safe":
            top_c, top_hi, top_lo = (76, 212, 112), (176, 252, 186), (36, 126, 62)

        pygame.draw.rect(small, out, (1, 0, lw - 2, lh))
        pygame.draw.rect(small, out, (0, 1, lw, lh - 2))
        pygame.draw.rect(small, body_c, (1, 1, lw - 2, lh - 2))

        top_cap_h = min(4, max(2, lh // 3))
        style = theme["style"]

        if p_type == "ice":
            for sx in range(2, lw - 2, 7):
                for d in range(min(lh - 2, 6)):
                    px_x, px_y = sx + d, 2 + d
                    if 1 <= px_x < lw - 1 and 1 <= px_y < lh - 1:
                        small.set_at((px_x, px_y), top_hi)
                        if px_x + 1 < lw - 1:
                            small.set_at((px_x + 1, px_y), body_hi)
        elif style == "metal" or p_type == "glitch":
            for x in range(1, lw - 1, 12):
                pygame.draw.line(small, body_lo, (x, top_cap_h + 1), (x, lh - 2))
                if x + 1 < lw - 1:
                    pygame.draw.line(small, body_hi, (x + 1, top_cap_h + 1), (x + 1, lh - 2))
                if x + 4 < lw - 2 and lh > top_cap_h + 4:
                    small.set_at((x + 3, top_cap_h + 2), body_hi)
                    small.set_at((x + 3, lh - 3), body_hi)
                    if rng.random() < 0.45:
                        small.set_at((x + 6, top_cap_h + 3), accent)
        elif style == "marble":
            for x in range(2, lw - 2, 4):
                pygame.draw.line(small, body_hi, (x, top_cap_h + 1), (x, lh - 2))
                if x + 2 < lw - 1:
                    pygame.draw.line(small, body_lo, (x + 2, top_cap_h + 1), (x + 2, lh - 2))
            if lh >= 10:
                pygame.draw.line(small, top_lo, (1, lh - 3), (lw - 2, lh - 3))
        else:
            row_h, row_idx = 5, 0
            for y in range(top_cap_h + 1, lh - 1, row_h):
                pygame.draw.line(small, body_lo, (1, y), (lw - 2, y))
                if y + 1 < lh - 1:
                    pygame.draw.line(small, body_hi, (2, y + 1), (lw - 3, y + 1))
                brick_w = 10
                offset = (brick_w // 2) if (row_idx % 2 == 1) else 0
                for x in range(1 + offset, lw - 1, brick_w):
                    pygame.draw.line(small, body_lo, (x, y), (x, min(lh - 2, y + row_h - 1)))
                    if x + 1 < lw - 1:
                        pygame.draw.line(small, body_hi, (x + 1, y + 1), (x + 1, min(lh - 2, y + row_h - 2)))
                row_idx += 1
            for _ in range(max(2, lw // 8)):
                rx = rng.randint(2, max(2, lw - 3))
                ry = rng.randint(top_cap_h + 1, max(top_cap_h + 1, lh - 2))
                small.set_at((rx, ry), accent if style == "inferno" else (top_lo if (style == "jungle" and ry <= top_cap_h + 4) else body_lo))

        pygame.draw.rect(small, top_c, (1, 1, lw - 2, top_cap_h))
        pygame.draw.line(small, top_hi, (2, 1), (lw - 3, 1))
        pygame.draw.line(small, top_lo, (1, top_cap_h), (lw - 2, top_cap_h))

        if p_type == "safe" and style == "metal":
            for x in range(1, lw - 1):
                for y in range(1, min(lh - 1, top_cap_h + 1)):
                    small.set_at((x, y), (248, 202, 54) if ((x + y) // 3) % 2 == 0 else (28, 30, 42))
        elif p_type == "reward_pedestal":
            for x in range(3, lw - 3, 6):
                small.set_at((x, top_cap_h + 2), top_hi)
                small.set_at((x + 1, top_cap_h + 2), accent)
        elif style in ("jungle", "winter", "autumn", "summer") and p_type != "ice":
            for x in range(2, lw - 2, 3):
                for dy in range(1, rng.randint(1, 2) + 1):
                    if top_cap_h + dy < lh - 1:
                        small.set_at((x, top_cap_h + dy), top_c if dy == 1 else top_lo)
                if style == "jungle" and rng.random() < 0.14:
                    small.set_at((x, 1), accent)

        pygame.draw.line(small, body_lo, (1, lh - 2), (lw - 2, lh - 2))

        if extra_bottom > 0:
            for x in range(4, lw - 4, rng.randint(7, 13)):
                length = rng.randint(2, extra_bottom - 1)
                if world_id == 2:
                    for dy in range(length):
                        vx = x + (1 if dy % 2 == 1 and x + 1 < lw - 1 else 0)
                        small.set_at((vx, lh + dy), top_lo if dy % 2 == 0 else top_c)
                elif world_id == 5:
                    for dy in range(length):
                        small.set_at((x, lh + dy), top_hi if dy == 0 else (164, 224, 255))
                        if dy == 0 and x + 1 < lw - 1:
                            small.set_at((x + 1, lh), (120, 184, 232))

        if p_type == "crumble" or crack_stage > 0:
            cracks = 2 + crack_stage * 2 if crack_stage > 0 else max(2, lw // 14)
            crack_col = out if world_id != 4 else (255, 160, 56)
            for ci in range(cracks):
                cx, cy = 3 + ((ci * 13 + variant * 5) % max(1, lw - 6)), 1
                for step in range(min(lh - 2, 4 + crack_stage * 2)):
                    if 1 <= cx < lw - 1 and 1 <= cy < lh - 1:
                        small.set_at((cx, cy), crack_col)
                    cy += 1
                    cx += -1 if (step + ci) % 2 == 0 else 1

        scaled = pygame.transform.scale(small, (lw * 2, (lh + extra_bottom) * 2))
        if len(self._plat_cache) > 512:
            self._plat_cache.clear()
        self._plat_cache[key] = scaled
        return scaled

    def get_spike_surface(self, world_id: int, width: int, height: int, is_down: bool = False) -> pygame.Surface:
        w, h = max(14, int(width)), max(12, int(height))
        lw, lh = max(8, (w + 1) // 2), max(6, (h + 1) // 2)
        key = (world_id, lw, lh, is_down)
        if key in self._spike_cache:
            return self._spike_cache[key]
        theme = self.THEMES.get(world_id, self.THEMES[1])
        out, sc, shi = theme["outline"], theme["spike"], theme["spike_hi"]
        sdark = (max(0, sc[0] - 65), max(0, sc[1] - 45), max(0, sc[2] - 45))
        small = pygame.Surface((lw, lh), pygame.SRCALPHA)
        count = max(1, lw // 8)
        step = lw / count
        for i in range(count):
            x0, x1 = int(i * step), int((i + 1) * step) - 1
            xm = (x0 + x1) // 2
            for row in range(lh):
                half = int((row / max(1, lh - 1)) * ((x1 - x0) / 2.0))
                left_x, right_x = max(0, xm - half), min(lw - 1, xm + half)
                y = (lh - 1 - row) if is_down else row
                for x in range(left_x, right_x + 1):
                    c = out if (x == left_x or x == right_x or row == 0) else ((shi if x == left_x + 1 else sc) if x < xm else (sdark if x == right_x - 1 else sc))
                    small.set_at((x, y), (*c, 255))
        scaled = pygame.transform.scale(small, (lw * 2, lh * 2))
        if len(self._spike_cache) > 256:
            self._spike_cache.clear()
        self._spike_cache[key] = scaled
        return scaled

    def get_menu_ground(self) -> pygame.Surface:
        if self._menu_ground_strip is None:
            self._menu_ground_strip = self.get_platform_surface(2, "ground", INTERNAL_WIDTH + 8, 56, variant=3)
        return self._menu_ground_strip


# ==============================================================================
# МИРЫ 4–10: РЕГИСТРАЦИЯ И ГЕНЕРАТОРЫ
# ==============================================================================
WORLD_4_NAMES = [
    "Проба на прочность", "Шипованный коридор", "Двухъярусный разлом", "Прыжок над бездной",
    "Потолок из лезвий", "Ступени в пустоту", "Прецизионный тайминг", "Игольное ушко",
    "Сэндвич из шипов", "Вертикальный разлом", "Предел скорости", "Капкан титана",
    "Островки погибели", "Сталактитовый шторм", "Слепая траектория", "Лабиринт лезвий",
    "Грань пикселя", "Клаустрофобия", "Врата инферно", "Конец пути: Хардкор"
]
WINTER_PREFIXES = ["Ледяной", "Морозный", "Снежный", "Хрустальный", "Метельный", "Замёрзший", "Сугробный", "Полярный"]
WINTER_SUFFIXES = ["Перевал", "Тоннель", "Обрыв", "Каскад", "Пик", "Разлом", "Простор", "Заслон"]
AUTUMN_PREFIXES = ["Осенний", "Багряный", "Ветреный", "Листопадный", "Туманный", "Кленовый"]
AUTUMN_SUFFIXES = ["Вихрь", "Полёт", "Каньон", "Шквал", "Простор", "Поток"]
SUMMER_PREFIXES = ["Солнечный", "Пляжный", "Жаркий", "Тропический", "Ванильный", "Прохладный"]
SUMMER_SUFFIXES = ["Берег", "Прибой", "Оазис", "Пломбир", "Пляж", "Зной"]


def _s2_name(prefixes, suffixes, i, tag):
    return f"{prefixes[(i * 3) % len(prefixes)]} {suffixes[(i * 7) % len(suffixes)]} #{i}", f"{tag}-{i:02d}"


def get_world_4_level_info(lid: int) -> Dict[str, Any]:
    return {"id": lid, "name": WORLD_4_NAMES[max(0, min(len(WORLD_4_NAMES) - 1, lid - 1))], "code": f"EX-{lid:02d}", "silhouette": []}


def get_speedy2_level_info(world_id: int, level_id: int) -> Dict[str, Any]:
    lid = max(1, min(50, level_id))
    if world_id == 5:
        name, code = _s2_name(WINTER_PREFIXES, WINTER_SUFFIXES, lid, "WNT")
    elif world_id == 6:
        name, code = _s2_name(AUTUMN_PREFIXES, AUTUMN_SUFFIXES, lid, "ATN")
    else:
        name, code = _s2_name(SUMMER_PREFIXES, SUMMER_SUFFIXES, lid, "SUM")
    return {"id": lid, "level_id": lid, "name": name, "code": code, "silhouette": []}


def generate_world_4_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    rng = random.Random(seed + level_id * 977)
    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []
    start_x, start_y = 70.0, 480.0
    platforms.append({"rect": (start_x, start_y, 140.0, 32.0), "type": "safe"})
    cur_x, cur_y = start_x + 140.0, start_y
    total_sections = 5 + (level_id // 4)
    has_checkpoint = False
    for s_idx in range(total_sections):
        if not has_checkpoint and s_idx >= total_sections // 2:
            gap_to_check = rng.randint(70, 90)
            hazards.append({"rect": (cur_x, 560.0, gap_to_check, 24.0), "subtype": "gap", "dir": "up"})
            cur_x += gap_to_check
            platforms.append({"rect": (cur_x, cur_y, 90.0, 28.0), "type": "safe"})
            checkpoints.append((cur_x + 45.0, cur_y - 40.0))
            cur_x += 90.0
            has_checkpoint = True
        s_type = rng.choice(["sandwich", "tiered", "long_jump", "crumble_stones"])
        if s_type == "sandwich":
            platforms.append({"rect": (cur_x, cur_y, 60.0, 24.0), "type": "normal"})
            cur_x += 60.0
            gap1 = rng.randint(75, 95)
            hazards.append({"rect": (cur_x, 560.0, gap1 + 45.0 + gap1, 24.0), "subtype": "gap", "dir": "up"})
            ceil_y, ceil_w = cur_y - 120.0, gap1 * 2 + 50.0
            platforms.append({"rect": (cur_x, ceil_y, ceil_w, 18.0), "type": "normal"})
            hazards.append({"rect": (cur_x + 10.0, ceil_y + 18.0, ceil_w - 20.0, 16.0), "dir": "down"})
            cur_x += gap1
            platforms.append({"rect": (cur_x, cur_y, 46.0, 18.0), "type": "normal"})
            cur_x += 46.0 + gap1
            cur_y = max(380.0, min(480.0, cur_y + rng.randint(-15, 15)))
            platforms.append({"rect": (cur_x, cur_y, 65.0, 24.0), "type": "normal"})
            cur_x += 65.0
        elif s_type == "tiered":
            platforms.append({"rect": (cur_x, cur_y, 60.0, 24.0), "type": "normal"})
            cur_x += 60.0
            step_x = 75.0
            hazards.append({"rect": (cur_x, 560.0, step_x * 3 + 60.0, 24.0), "subtype": "gap", "dir": "up"})
            t1_x, t1_y = cur_x + 20.0, cur_y + 20.0
            t2_x, t2_y = t1_x + step_x, cur_y - 45.0
            t3_x, t3_y = t2_x + step_x, cur_y - 15.0
            platforms.extend([{"rect": (t1_x, t1_y, 55.0, 18.0), "type": "normal"}, {"rect": (t2_x, t2_y, 55.0, 18.0), "type": "normal"}, {"rect": (t3_x, t3_y, 55.0, 18.0), "type": "normal"}])
            cur_x = t3_x + 120.0
            cur_y = max(380.0, min(480.0, t3_y + 25.0))
            platforms.append({"rect": (cur_x, cur_y, 65.0, 24.0), "type": "normal"})
            cur_x += 65.0
        elif s_type == "long_jump":
            platforms.append({"rect": (cur_x, cur_y, 75.0, 24.0), "type": "normal"})
            cur_x += 75.0
            jump_gap = rng.randint(98, 118)
            hazards.append({"rect": (cur_x, 560.0, jump_gap, 24.0), "subtype": "gap", "dir": "up"})
            cur_x += jump_gap
            cur_y = min(490.0, cur_y + 15.0)
            platforms.append({"rect": (cur_x, cur_y, 54.0, 20.0), "type": "normal"})
            cur_x += 54.0
        else:
            platforms.append({"rect": (cur_x, cur_y, 60.0, 24.0), "type": "normal"})
            cur_x += 60.0
            c_gap = rng.randint(70, 85)
            hazards.append({"rect": (cur_x, 560.0, c_gap * 3 + 80.0, 24.0), "subtype": "gap", "dir": "up"})
            c1_x, c1_y = cur_x + c_gap, cur_y - 10.0
            c2_x, c2_y = c1_x + 46.0 + c_gap, cur_y - 20.0
            platforms.extend([{"rect": (c1_x, c1_y, 46.0, 18.0), "type": "crumble"}, {"rect": (c2_x, c2_y, 46.0, 18.0), "type": "crumble"}])
            cur_x = c2_x + 46.0 + c_gap
            cur_y = max(380.0, min(480.0, cur_y))
            platforms.append({"rect": (cur_x, cur_y, 65.0, 24.0), "type": "normal"})
            cur_x += 65.0
    hazards.append({"rect": (cur_x, 560.0, 85.0, 24.0), "subtype": "gap", "dir": "up"})
    end_x, end_y = cur_x + 85.0, 450.0
    platforms.append({"rect": (end_x, end_y, 160.0, 36.0), "type": "reward_pedestal"})
    return {"start_pos": (start_x + 40.0, start_y - 50.0), "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
            "cannons": [], "icecreams": [], "vehicle": None, "reward_pos": (end_x + 80.0, end_y - 45.0), "total_width": end_x + 360.0}


def generate_winter_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    rng = random.Random(seed + level_id * 613 + 5)
    platforms, hazards, checkpoints, cannons = [], [], [], []
    start_x, start_y = 80.0, 480.0
    platforms.append({"rect": [start_x, start_y, 160.0, 32.0], "type": "safe"})
    cur_x, cur_y, difficulty, has_checkpoint = start_x + 160.0, start_y, min(1.0, level_id / 50.0), False
    num_sections = 9 + int(level_id / 6)
    for s_idx in range(num_sections):
        if not has_checkpoint and s_idx >= num_sections // 2:
            platforms.append({"rect": [cur_x, cur_y, 100.0, 30.0], "type": "safe"})
            checkpoints.append((cur_x + 50.0, cur_y - 40.0))
            cur_x += 160.0
            has_checkpoint = True
        section = rng.choice(["ice_run", "cannon_gap", "normal", "spiked_ice"])
        if section == "cannon_gap" and level_id >= 3:
            platforms.append({"rect": [cur_x, cur_y, 70.0, 32.0], "type": "normal"})
            cannons.append({"pos": (cur_x + 52.0, cur_y - 8.0), "dir": 1})
            cur_x += 370.0 + rng.uniform(-20.0, 20.0)
            cur_y = max(360.0, min(560.0, cur_y + rng.uniform(-20.0, 20.0)))
            platforms.append({"rect": [cur_x, cur_y, 150.0, 32.0], "type": "normal"})
            cur_x += 150.0
        elif section == "ice_run":
            for _ in range(2 + int(rng.random() * 2 + difficulty)):
                cur_x += 70.0 + rng.uniform(0.0, 40.0)
                platforms.append({"rect": [cur_x, cur_y, 90.0, 28.0], "type": "ice", "touch_timer": 0.0})
                cur_x += 90.0
            cur_x += 80.0
            platforms.append({"rect": [cur_x, cur_y, 130.0, 32.0], "type": "normal"})
            cur_x += 130.0
        elif section == "spiked_ice":
            cur_x += 85.0
            platforms.append({"rect": [cur_x, cur_y, 110.0, 28.0], "type": "ice", "touch_timer": 0.0})
            if rng.random() < 0.5 + difficulty * 0.3:
                hazards.append({"rect": [cur_x + 35.0, cur_y - 22.0, 38.0, 22.0], "subtype": "platform"})
            cur_x += 110.0
        else:
            cur_x += min(190.0, 70.0 + rng.uniform(0.0, 60.0) * (0.5 + difficulty))
            cur_y = max(360.0, min(560.0, cur_y + rng.uniform(-40.0, 40.0)))
            w = max(110.0, 190.0 - difficulty * 60.0)
            platforms.append({"rect": [cur_x, cur_y, w, 32.0], "type": "normal"})
            cur_x += w
    cur_x += 100.0
    platforms.append({"rect": [cur_x, 480.0, 300.0, 36.0], "type": "reward_pedestal"})
    return {"start_pos": (start_x + 50.0, start_y - 50.0), "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
            "cannons": cannons, "icecreams": [], "vehicle": None, "reward_pos": (cur_x + 150.0, 415.0), "total_width": cur_x + 600.0}


def generate_autumn_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    rng = random.Random(seed + level_id * 811 + 11)
    platforms, hazards, checkpoints = [], [], []
    vehicle = "helicopter" if (level_id % 5 == 0) else "leaf"
    start_x, start_y = 90.0, 480.0
    platforms.append({"rect": [start_x, start_y, 160.0, 32.0], "type": "safe"})
    cur_x, has_checkpoint, num_sections = start_x + 160.0, False, 8 + int(level_id / 7)
    for s_idx in range(num_sections):
        band_x = cur_x + 230.0
        if not has_checkpoint and s_idx >= num_sections // 2:
            checkpoints.append((band_x, 400.0))
            has_checkpoint = True
        for _ in range(2 + int(rng.random() * 3)):
            platforms.append({"rect": [band_x + rng.uniform(-70.0, 70.0), rng.uniform(150.0, 620.0), rng.uniform(70.0, 140.0), 26.0], "type": "normal"})
        if rng.random() < 0.55:
            hazards.append({"rect": [band_x + rng.uniform(-40.0, 40.0), rng.uniform(200.0, 600.0), rng.uniform(50.0, 110.0), 26.0], "subtype": "platform"})
        cur_x = band_x + 260.0
    end_x, end_y = cur_x + 150.0, 460.0
    platforms.append({"rect": [end_x, end_y, 260.0, 34.0], "type": "reward_pedestal"})
    return {"start_pos": (start_x + 50.0, start_y - 60.0), "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
            "cannons": [], "icecreams": [], "vehicle": vehicle, "reward_pos": (end_x + 130.0, end_y - 65.0), "total_width": end_x + 580.0}


def generate_summer_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    rng = random.Random(seed + level_id * 419 + 21)
    platforms, hazards, checkpoints, icecreams = [], [], [], []
    start_x, start_y = 90.0, 500.0
    platforms.append({"rect": [start_x, start_y, 170.0, 34.0], "type": "safe"})
    cur_x, cur_y, difficulty, has_checkpoint = start_x + 170.0, start_y, min(1.0, level_id / 50.0), False
    num_sections = 10 + int(level_id / 6)
    for s_idx in range(num_sections):
        if not has_checkpoint and s_idx >= num_sections // 2:
            platforms.append({"rect": [cur_x, cur_y, 100.0, 34.0], "type": "safe"})
            checkpoints.append((cur_x + 50.0, cur_y - 40.0))
            cur_x += 170.0
            has_checkpoint = True
        cur_x += min(195.0, 70.0 + rng.uniform(0.0, 70.0) * (0.4 + difficulty * 0.6))
        cur_y = max(360.0, min(560.0, cur_y + rng.uniform(-45.0, 45.0)))
        w = max(120.0, 210.0 - difficulty * 60.0)
        platforms.append({"rect": [cur_x, cur_y, w, 34.0], "type": "normal"})
        roll = rng.random()
        if roll < 0.22:
            icecreams.append({"pos": (cur_x + w / 2.0, cur_y - 30.0), "consumed": False})
        elif roll < 0.40 and w > 150.0:
            hazards.append({"rect": [cur_x + w * 0.35, cur_y - 22.0, w * 0.3, 22.0], "subtype": "platform"})
        cur_x += w
    cur_x += 100.0
    platforms.append({"rect": [cur_x, cur_y, 300.0, 36.0], "type": "reward_pedestal"})
    return {"start_pos": (start_x + 55.0, start_y - 55.0), "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
            "cannons": [], "icecreams": icecreams, "vehicle": None, "reward_pos": (cur_x + 150.0, cur_y - 65.0), "total_width": cur_x + 600.0}


if 4 not in levels.WORLDS_CONFIG:
    levels.WORLDS_CONFIG[4] = {"name_key": "TAB_WORLD_4", "total_levels": 20, "difficulty": "hardcore", "bg_theme": "inferno"}
for _wid, _tab, _total in ((5, "TAB_WORLD_5", 50), (6, "TAB_WORLD_6", 50), (7, "TAB_WORLD_7", 50)):
    if _wid not in levels.WORLDS_CONFIG:
        levels.WORLDS_CONFIG[_wid] = {"name_key": f"WORLD_{_wid}_NAME", "tab_key": _tab, "total_levels": _total}

_orig_get_level_info = levels.get_level_info
_orig_generate_level = levels.generate_level
_orig_loc_t = loc.t

_EXTRA_LOC_STRINGS = {
    "TAB_WORLD_4": "ДОП. УРОВНИ", "TAB_WORLD_5": "5: Зима", "TAB_WORLD_6": "6: Осень",
    "TAB_WORLD_7": "7: Лето", "WORLD_5_NAME": "Зима", "WORLD_6_NAME": "Осень", "WORLD_7_NAME": "Лето",
}

extra_worlds.register_worlds(levels.WORLDS_CONFIG, PixelTileset.THEMES, PIXEL_ICONS_RAW, _EXTRA_LOC_STRINGS)


def hooked_get_level_info(world_id: int, level_id: int) -> Dict[str, Any]:
    if world_id in extra_worlds.NEW_WORLD_IDS:
        return extra_worlds.get_extra_level_info(world_id, level_id)
    if world_id == 4:
        return get_world_4_level_info(level_id)
    if world_id in (5, 6, 7):
        return get_speedy2_level_info(world_id, level_id)
    info = dict(_orig_get_level_info(world_id, level_id))
    if world_id == 2:
        info["name"] = loc.get_green_path_level_name(level_id) if hasattr(loc, "get_green_path_level_name") else loc.t(f"W2_LEVEL_{level_id}")
    elif world_id == 3:
        info["name"] = loc.get_heaven_level_name(level_id) if hasattr(loc, "get_heaven_level_name") else loc.t(f"W3_LEVEL_{level_id}")
    return info


def hooked_generate_level(world_id: int, level_id: int, seed: int = 0) -> Dict[str, Any]:
    if world_id in extra_worlds.NEW_WORLD_IDS:
        return extra_worlds.generate_extra_level(world_id, level_id, seed)
    if world_id == 4:
        return generate_world_4_level(level_id, seed)
    if world_id == 5:
        return generate_winter_level(level_id, seed)
    if world_id == 6:
        return generate_autumn_level(level_id, seed)
    if world_id == 7:
        return generate_summer_level(level_id, seed)
    return _orig_generate_level(world_id, level_id, seed)


def hooked_loc_t(key: str, **kwargs) -> str:
    return _EXTRA_LOC_STRINGS[key] if key in _EXTRA_LOC_STRINGS else _orig_loc_t(key, **kwargs)


levels.get_level_info = hooked_get_level_info
levels.generate_level = hooked_generate_level
loc.t = hooked_loc_t


# ==============================================================================
# ПАРСЕРЫ ФАЙЛОВ ПЕРСОНАЖЕЙ, КАРТОЧЕК И ЗВУКОВ СМЕРТИ
# ==============================================================================
DEFAULT_CARDS: List[Dict[str, str]] = [
    {"name": "Назад в Бруклин", "desc": "Speedy вернулся в родной город.", "image": "brooklyn.jpg"},
    {"name": "Конец?", "desc": "Пройти джунглевый мир.", "image": "jungle.jpg"},
    {"name": "Quicksilver!", "desc": "Пройти миссию 1 сюжетной кампании.", "image": "quicksilver.jpg"},
    {"name": "Высший уровень туризма", "desc": "Пройти мир стран.", "image": "tourist.jpg"},
    {"name": "Устрой дестрой", "desc": "Пройти миссию 8 сюжетной кампании.", "image": "destroy.jpg"},
    {"name": "Ангел", "desc": "Пройти Рай.", "image": "ray.jpg"},
    {"name": "Проблемы в Джунглях", "desc": "Пройти миссию 11 сюжетной кампании.", "image": "jungles.jpg"},
    {"name": "Готов ко всему", "desc": "Примерить все костюмы", "image": "kostum.jpg"},
    {"name": "После полевых испытаний", "desc": "Пройти все миры Вселенной 1", "image": "miri1.jpg"},
    {"name": "Последний рывок", "desc": "Пройти доп. уровни", "image": "dopurovni.jpg"},
    {"name": "Кинотеатр", "desc": "Полностью пройти сюжетную кампанию.", "image": "kinoteatr.jpg"},
    {"name": "Безумный безумец", "desc": "Собрать все карточки", "image": "bezumec.jpg"},
]

_STORY_CARD_DESC_OVERRIDES: Dict[str, str] = {
    "Quicksilver!": "Пройти миссию 1 сюжетной кампании.",
    "Устрой дестрой": "Пройти миссию 8 сюжетной кампании.",
    "Проблемы в Джунглях": "Пройти миссию 11 сюжетной кампании.",
    "Кинотеатр": "Полностью пройти сюжетную кампанию.",
}

DEFAULT_DEATH_SOUNDS: List[Dict[str, str]] = [
    {"name": "Банановая кожурка", "desc": "Раздражает своим присутствием.", "file": "bananapeel.mp3"},
    {"name": "Гав-гав!", "desc": "Собачка. С одним нюансом.", "file": "bark.mp3"},
    {"name": "Роблокс", "desc": "Тях.", "file": "roblox.mp3"},
    {"name": "Пощечина", "desc": "Come slap slap me again", "file": "slap.mp3"},
]


def find_pictures_txt_file() -> Optional[str]:
    for d in (resource_path(os.path.join("Assets", "pictures")), resource_path(os.path.join("assets", "pictures")),
              resource_path("pictures"), os.path.abspath(os.path.join("Assets", "pictures")),
              os.path.abspath(os.path.join("assets", "pictures")), os.path.abspath("pictures")):
        if os.path.isdir(d):
            for name in ("pictures.txt", "cards.txt", "карточки.txt", "card.txt"):
                fp = os.path.join(d, name)
                if os.path.isfile(fp):
                    return fp
            try:
                for f in os.listdir(d):
                    if f.lower().endswith(".txt"):
                        return os.path.join(d, f)
            except Exception:
                pass
    for c in (resource_path("Assets/pictures.txt"), resource_path("assets/pictures.txt"), resource_path("pictures.txt"),
              resource_path("Assets/cards.txt"), resource_path("cards.txt"), os.path.abspath("pictures.txt")):
        if os.path.isfile(c):
            return c
    return None


def find_death_sounds_txt_file() -> Optional[str]:
    names = ("deathsounds.txt", "death_sounds.txt", "deaths.txt", "death.txt", "sounds.txt", "звуки_смерти.txt", "звуки.txt")
    for d in (resource_path(os.path.join("Assets", "sounds")), resource_path(os.path.join("assets", "sounds")),
              resource_path("sounds"), resource_path("Assets"), resource_path("assets"), resource_path("."),
              os.path.abspath(os.path.join("Assets", "sounds")), os.path.abspath("sounds"), os.path.abspath("Assets"), os.path.abspath(".")):
        if os.path.isdir(d):
            for name in names:
                fp = os.path.join(d, name)
                if os.path.isfile(fp):
                    return fp
    return None


def parse_characters_file(path: str) -> List[Dict[str, str]]:
    characters = []
    if not os.path.exists(path):
        return characters
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return characters
    for block in [b.strip() for b in content.split("\n\n") if b.strip()]:
        char = {"name": "", "desc": "", "sprite": "", "code": ""}
        for line in [ln.strip() for ln in block.splitlines() if ln.strip()]:
            low = line.lower()
            if low.startswith("name:"):
                char["name"] = line[5:].strip()
            elif low.startswith("desc:"):
                char["desc"] = line[5:].strip()
            elif low.startswith("code"):
                parts = line.split(":", 1)
                char["code"] = parts[1].strip() if len(parts) > 1 else "yes"
            elif "." in line and ":" not in line:
                char["sprite"] = line.strip()
        if char["name"]:
            characters.append(char)
    return characters


def parse_death_sounds_file(path: Optional[str]) -> List[Dict[str, str]]:
    sounds: List[Dict[str, str]] = []
    if not path or not os.path.exists(path):
        return sounds
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return sounds
    for block in [b.strip() for b in content.split("\n\n") if b.strip()]:
        snd = {"name": "", "desc": "", "file": ""}
        for line in [ln.strip() for ln in block.splitlines() if ln.strip()]:
            low = line.lower()
            if low.startswith("name:"):
                snd["name"] = line[5:].strip()
            elif low.startswith("desc:"):
                snd["desc"] = line[5:].strip()
            elif any(low.endswith(ext) for ext in (".mp3", ".wav", ".ogg")) and ":" not in line:
                snd["file"] = line.strip()
            elif "." in line and ":" not in line and not snd["file"]:
                snd["file"] = line.strip()
        if snd["name"]:
            sounds.append(snd)
    return sounds


def parse_pictures_file(path: Optional[str]) -> List[Dict[str, str]]:
    cards: List[Dict[str, str]] = []
    if not path or not os.path.exists(path):
        return cards
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return cards
    cur_card: Dict[str, str] = {}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            if cur_card.get("name"):
                cards.append(cur_card)
                cur_card = {}
            continue
        low = line.lower()
        if low.startswith("name:"):
            if cur_card.get("name"):
                cards.append(cur_card)
                cur_card = {}
            cur_card["name"] = line[5:].strip()
        elif low.startswith("desc:"):
            cur_card["desc"] = line[5:].strip()
        elif ("." in line or low.endswith((".jpg", ".png", ".jpeg", ".webp"))) and ":" not in line:
            cur_card["image"] = line
    if cur_card.get("name"):
        cards.append(cur_card)
    return cards


def fit_text_to_bounds(text: str, max_chars: int = 22) -> str:
    return text if len(text) <= max_chars else text[:max_chars - 2].strip() + ".."


def make_surface_grayscale(surf: pygame.Surface) -> pygame.Surface:
    try:
        if hasattr(pygame.transform, "grayscale"):
            gray = pygame.transform.grayscale(surf)
            darken = pygame.Surface(gray.get_size(), pygame.SRCALPHA)
            darken.fill((24, 22, 34, 150))
            gray.blit(darken, (0, 0))
            return gray
    except Exception:
        pass
    res = surf.copy()
    dark = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    dark.fill((45, 50, 60, 200))
    res.blit(dark, (0, 0))
    return res


# ==============================================================================
# МЕНЕДЖЕР СОХРАНЕНИЙ (МИРЫ 1–10 + СЮЖЕТ 1–19 + ANDROID STORAGE)
# ==============================================================================
class SaveManager:
    XP_PER_LEVEL = 3
    MAX_CHAR_LEVEL = 10
    _KNOWN_KEYS = {
        "version", "collected", "collected_countries", "best_times",
        "selected_character", "selected_death_sound", "unlocked_cards",
        "tried_characters", "unlocked_codes", "char_xp",
        "story_mission", "story_max_mission", "story_completed",
    }

    def __init__(self):
        self.version = 5
        self.collected: Dict[str, List[int]] = {str(i): [] for i in range(1, 11)}
        self.best_times: Dict[str, float] = {}
        self.selected_character = 0
        self.selected_death_sound = 0
        self.unlocked_cards: List[str] = []
        self.tried_characters: List[str] = []
        self.unlocked_codes: List[str] = []
        self.char_xp: Dict[str, int] = {}
        self.story_mission = 1
        self.story_max_mission = 1
        self.story_completed = False
        self._raw_extra: Dict[str, Any] = {}
        self.save_dir = self._get_save_dir()
        self.save_file = os.path.join(self.save_dir, "speedy2_save.json")
        self.load()

    def _get_save_dir(self) -> str:
        if mobile_controls.IS_ANDROID:
            return mobile_controls.get_android_save_dir("Speedy2Journey")
        if sys.platform == "win32":
            appdata = os.getenv("APPDATA")
            if appdata:
                target = os.path.join(appdata, "Speedy2Journey")
                os.makedirs(target, exist_ok=True)
                return target
        target = os.path.join(os.path.expanduser("~"), ".speedy2_journey")
        try:
            os.makedirs(target, exist_ok=True)
            return target
        except Exception:
            return os.path.abspath(".")

    def load(self):
        if not os.path.exists(self.save_file):
            return
        try:
            with open(self.save_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                if "collected" in data:
                    self.collected = {str(k): list(v) for k, v in data["collected"].items()}
                elif "collected_countries" in data:
                    self.collected["1"] = list(data.get("collected_countries", []))
                for w_key in tuple(str(i) for i in range(1, 11)):
                    if w_key not in self.collected:
                        self.collected[w_key] = []
                self.best_times = data.get("best_times", {})
                self.selected_character = int(data.get("selected_character", 0))
                self.selected_death_sound = int(data.get("selected_death_sound", 0))
                self.unlocked_cards = list(data.get("unlocked_cards", []))
                self.tried_characters = list(data.get("tried_characters", []))
                self.unlocked_codes = list(data.get("unlocked_codes", []))
                self.char_xp = {str(k): int(v) for k, v in data.get("char_xp", {}).items()}
                total_m = story_bridge.TOTAL_MISSIONS
                self.story_mission = max(1, min(total_m, int(data.get("story_mission", 1))))
                self.story_max_mission = max(self.story_mission, min(total_m, int(data.get("story_max_mission", self.story_mission))))
                self.story_completed = bool(data.get("story_completed", False))
                if self.story_completed:
                    self.story_max_mission = total_m
                self._raw_extra = {k: v for k, v in data.items() if k not in self._KNOWN_KEYS}
        except Exception as e:
            print(f"[SaveManager] Warning: {e}")

    def save(self):
        data = dict(self._raw_extra)
        data.update({
            "version": self.version,
            "collected": {k: sorted(list(set(v))) for k, v in self.collected.items()},
            "best_times": self.best_times,
            "selected_character": self.selected_character,
            "selected_death_sound": self.selected_death_sound,
            "unlocked_cards": sorted(list(set(self.unlocked_cards))),
            "tried_characters": sorted(list(set(self.tried_characters))),
            "unlocked_codes": sorted(list(set(self.unlocked_codes))),
            "char_xp": self.char_xp,
            "story_mission": max(1, min(story_bridge.TOTAL_MISSIONS, int(self.story_mission))),
            "story_max_mission": max(1, min(story_bridge.TOTAL_MISSIONS, int(self.story_max_mission))),
            "story_completed": bool(self.story_completed),
        })
        try:
            tmp = self.save_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.save_file)
        except Exception as e:
            print(f"[SaveManager] Save error: {e}")

    def update_story_progress(self, mission_id: int, max_mission: Optional[int] = None, completed: bool = False):
        total_m = story_bridge.TOTAL_MISSIONS
        mid = max(1, min(total_m, int(mission_id)))
        self.story_mission = mid
        self.story_max_mission = max(self.story_max_mission, min(total_m, mid if max_mission is None else max(mid, int(max_mission))))
        if completed:
            self.story_completed, self.story_max_mission = True, total_m
        self.save()

    def set_story_current_mission(self, mission_id: int):
        self.story_mission = max(1, min(story_bridge.TOTAL_MISSIONS, int(mission_id)))
        self.save()

    def get_story_completed_count(self) -> int:
        return story_bridge.TOTAL_MISSIONS if self.story_completed else max(0, min(story_bridge.TOTAL_MISSIONS - 1, self.story_max_mission - 1))

    def is_collected(self, world_id: int, level_id: int) -> bool:
        return level_id in self.collected.get(str(world_id), [])

    def collect(self, world_id: int, level_id: int, completion_time: float = None):
        w_key = str(world_id)
        self.collected.setdefault(w_key, [])
        if level_id not in self.collected[w_key]:
            self.collected[w_key].append(level_id)
        if completion_time is not None:
            tk = f"{world_id}_{level_id}"
            if completion_time < self.best_times.get(tk, 999999.0):
                self.best_times[tk] = round(completion_time, 2)
        self.save()

    def get_collected_count(self, world_id: int) -> int:
        return len(self.collected.get(str(world_id), []))

    def is_card_unlocked(self, card_name: str) -> bool:
        return card_name in self.unlocked_cards

    def unlock_card(self, card_name: str) -> bool:
        if card_name and card_name not in self.unlocked_cards:
            self.unlocked_cards.append(card_name)
            self.save()
            return True
        return False

    def get_char_xp(self, char_name: str) -> int:
        return self.char_xp.get(char_name, 0)

    def get_char_level(self, char_name: str) -> int:
        return min(self.MAX_CHAR_LEVEL, 1 + self.get_char_xp(char_name) // self.XP_PER_LEVEL)

    def add_char_xp(self, char_name: str, amount: int = 1):
        if char_name:
            self.char_xp[char_name] = self.get_char_xp(char_name) + amount
            self.save()

    def xp_in_current_level(self, char_name: str) -> int:
        return self.XP_PER_LEVEL if self.get_char_level(char_name) >= self.MAX_CHAR_LEVEL else (self.get_char_xp(char_name) % self.XP_PER_LEVEL)


# ==============================================================================
# ЗВУК, АССЕТЫ, КНОПКА, ЧАСТИЦЫ, ИГРОК
# ==============================================================================
class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        try:
            buf_size = 1024 if mobile_controls.IS_ANDROID else 512
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=buf_size)
            self._generate_sfx()
            self._load_custom_sfx()
        except Exception:
            self.enabled = False

    def _create_wav(self, fs: float, fe: float, dur: float, vol: float = 0.30, sq: bool = True) -> bytes:
        rate = 22050
        n = int(rate * dur)
        buf = bytearray(b'RIFF')
        buf.extend(struct.pack('<I', 36 + n * 2))
        buf.extend(b'WAVEfmt ')
        buf.extend(struct.pack('<IHHIIHH', 16, 1, 1, rate, rate * 2, 2, 16))
        buf.extend(b'data')
        buf.extend(struct.pack('<I', n * 2))
        phase = 0.0
        for i in range(n):
            t = i / max(1, n)
            phase += 2.0 * math.pi * (fs + (fe - fs) * t) / rate
            w = (1.0 if math.sin(phase) >= 0 else -1.0) if sq else math.sin(phase)
            buf.extend(struct.pack('<h', int(max(-32767, min(32767, vol * (1.0 - t) * w * (0.65 if sq else 1.0) * 32767)))))
        return bytes(buf)

    def _generate_sfx(self):
        try:
            for k, args in (
                ("jump", (260, 620, 0.10, 0.22, True)), ("land", (140, 70, 0.06, 0.18, False)),
                ("dash", (520, 220, 0.12, 0.22, True)), ("checkpoint", (440, 880, 0.20, 0.28, True)),
                ("collect", (520, 1180, 0.34, 0.30, True)), ("death", (320, 80, 0.24, 0.28, True)),
                ("click", (460, 640, 0.035, 0.14, True)), ("crumble", (180, 65, 0.14, 0.22, False)),
            ):
                self.sounds[k] = pygame.mixer.Sound(io.BytesIO(self._create_wav(*args)))
        except Exception:
            self.enabled = False

    def _load_custom_sfx(self):
        for cand in ("Assets/boing.mp3", "assets/boing.mp3", "Assets/sounds/boing.mp3", "assets/sounds/boing.mp3", "boing.mp3"):
            p = find_media_path(os.path.basename(cand)) or resource_path(cand)
            if p and os.path.exists(p):
                try:
                    self.sounds["boing"] = pygame.mixer.Sound(p)
                    return
                except Exception:
                    pass
        if "boing" not in self.sounds:
            try:
                self.sounds["boing"] = pygame.mixer.Sound(io.BytesIO(self._create_wav(220, 680, 0.22, 0.32, False)))
            except Exception:
                pass

    def play(self, name: str):
        if self.enabled and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass

    def play_file(self, filename: str):
        if not self.enabled or not filename:
            return
        if filename in self.sounds:
            try:
                self.sounds[filename].play()
                return
            except Exception:
                pass
        p = find_media_path(filename)
        if p and os.path.exists(p):
            try:
                snd = pygame.mixer.Sound(p)
                self.sounds[filename] = snd
                snd.play()
            except Exception:
                pass


class AssetManager:
    def __init__(self):
        self.player_img: Optional[pygame.Surface] = None
        self.bg_worlds: Dict[int, pygame.Surface] = {}
        self.jungle_img = self.heavenbox_img = self.rog_img = None
        self.matrix_img = self.labyrinth_img = self.darkness_img = None
        self.speedycover_img = self.icegun_img = self.listik_img = self.icecream_img = None
        self.loop_caps: Dict[int, Dict[str, Any]] = {}
        self._card_cache: Dict[str, pygame.Surface] = {}
        self._card_gray_cache: Dict[str, pygame.Surface] = {}
        self.tileset = PixelTileset()
        self._load_all_assets()

    def _load_img(self, candidates: List[str], target_size: Optional[Tuple[int, int]] = None,
                  alpha: bool = True, pixel_scale: bool = True) -> Optional[pygame.Surface]:
        for path_name in candidates:
            p = resource_path(path_name)
            if not os.path.exists(p):
                p = os.path.abspath(path_name)
                if not os.path.exists(p):
                    continue
            try:
                loaded = pygame.image.load(p)
                loaded = loaded.convert_alpha() if alpha else loaded.convert()
                if target_size:
                    loaded = pygame.transform.scale(loaded, target_size) if pixel_scale else pygame.transform.smoothscale(loaded, target_size)
                return loaded
            except Exception:
                pass
        return None

    def _load_all_assets(self):
        raw_p = self._load_img(["Assets/personash.png", "personash.png", "Assets/personash.jpg", "personash.jpg"], (38, 48), True, True)
        self.player_img = story_bridge.apply_subtle_dark_separation(raw_p if raw_p else self._create_procedural_player())
        self.bg_worlds[1] = self._load_img(["Assets/bg1.png", "Assets/bg1.jpg", "bg1.png", "bg1.jpg", "Assets/bg.png", "Assets/bg.jpg"], (INTERNAL_WIDTH, INTERNAL_HEIGHT), False, False) or self._create_pixel_space_bg()
        self.bg_worlds[2] = self._load_img(["Assets/bg2.png", "Assets/bg2.jpg", "bg2.png", "bg2.jpg"], (INTERNAL_WIDTH, INTERNAL_HEIGHT), False, False) or self._create_pixel_jungle_bg()
        self.bg_worlds[3] = self._load_img(["Assets/bg3.png", "Assets/bg3.jpg", "bg3.png", "bg3.jpg"], (INTERNAL_WIDTH, INTERNAL_HEIGHT), False, False) or self._create_pixel_heaven_bg()
        self.bg_worlds[4] = self._load_img(["Assets/bg4.png", "Assets/bg4.jpg", "bg4.png", "bg4.jpg"], (INTERNAL_WIDTH, INTERNAL_HEIGHT), False, False) or self._create_pixel_inferno_bg()
        self.bg_worlds[8] = extra_worlds.create_matrix_bg()
        self.bg_worlds[9] = extra_worlds.create_labyrinth_bg()
        self.bg_worlds[10] = extra_worlds.create_darkness_bg()
        self.matrix_img = extra_worlds.create_matrix_reward()
        self.labyrinth_img = extra_worlds.create_labyrinth_reward()
        self.darkness_img = extra_worlds.create_darkness_reward()
        self.jungle_img = self._load_img(["Assets/jungle.png", "jungle.png", "Assets/jungle.jpg"], (64, 64), True) or self._create_pixel_jungle_reward()
        self.heavenbox_img = self._load_img(["Assets/heavenbox.png", "heavenbox.png", "Assets/heavenbox.jpg"], (64, 64), True) or self._create_pixel_heavenbox_reward()
        self.rog_img = self._load_img(["Assets/rog.png", "rog.png", "Assets/rog.jpg"], (64, 64), True) or self._create_pixel_rog_reward()
        self.speedycover_img = self._load_img(["Assets/speedycover.png", "speedycover.png", "Assets/speedycover.jpg"], None, True)
        self.icegun_img = self._load_img(["Assets/icegun.png", "icegun.png"], (72, 72), True) or self._create_pixel_cannon()
        self.listik_img = self._load_img(["Assets/listik.png", "listik.png"], (74, 54), True) or self._create_pixel_helicopter()
        self.icecream_img = self._load_img(["Assets/icecream.png", "icecream.png"], (78, 46), True) or self._create_pixel_icecream()
        self._init_loop_video(5, "winter.mp4", [(46, 86, 146), (82, 134, 194), (132, 182, 228), (192, 224, 248)])
        self._init_loop_video(6, "autumn.mp4", [(68, 34, 38), (118, 56, 36), (174, 92, 42), (222, 146, 68)])
        self._init_loop_video(7, "summer.mp4", [(36, 128, 212), (76, 174, 240), (146, 214, 250), (244, 216, 146)])

    def _init_loop_video(self, wid: int, filename: str, fallback_bands: List[Tuple[int, int, int]]):
        path = find_media_path(filename)
        cap, fps = None, 24.0
        if path and cv2 is not None:
            try:
                c = cv2.VideoCapture(path)
                if c.isOpened():
                    cap = c
                    fps = c.get(cv2.CAP_PROP_FPS) or 24.0
                    if fps <= 0 or math.isnan(fps):
                        fps = 24.0
            except Exception:
                cap = None
        self.loop_caps[wid] = {"cap": cap, "fps": fps, "acc": 0.0}
        if cap is not None:
            self._advance_loop_frame(wid)
        if wid not in self.bg_worlds:
            surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
            draw_dithered_sky(surf, fallback_bands, INTERNAL_HEIGHT)
            self.bg_worlds[wid] = surf

    def _advance_loop_frame(self, wid: int):
        info = self.loop_caps.get(wid)
        if not info or info["cap"] is None:
            return
        cap = info["cap"]
        ret, frame = cap.read()
        if not ret:
            try:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            except Exception:
                pass
            ret, frame = cap.read()
            if not ret:
                return
        try:
            rgb = cv2.cvtColor(cv2.resize(frame, (INTERNAL_WIDTH, INTERNAL_HEIGHT)), cv2.COLOR_BGR2RGB)
            self.bg_worlds[wid] = pygame.image.frombuffer(rgb.tobytes(), (INTERNAL_WIDTH, INTERNAL_HEIGHT), 'RGB').convert()
        except Exception:
            pass

    def update_loop_bg(self, wid: int, dt: float):
        info = self.loop_caps.get(wid)
        if not info or info["cap"] is None:
            return
        info["acc"] += dt
        delay = 1.0 / max(1.0, info["fps"])
        while info["acc"] >= delay:
            info["acc"] -= delay
            self._advance_loop_frame(wid)

    def get_bg(self, wid: int) -> pygame.Surface:
        return self.bg_worlds.get(wid, self.bg_worlds[1])

    def load_character_sprite(self, filename: str) -> Optional[pygame.Surface]:
        return self._load_img([f"Assets/{filename}", f"assets/{filename}", filename], None, True, True) if filename else None

    def get_gameplay_sprite(self, full_sprite: Optional[pygame.Surface]) -> pygame.Surface:
        if full_sprite is None:
            return self.player_img
        try:
            return story_bridge.apply_subtle_dark_separation(pygame.transform.scale(full_sprite, (38, 48)))
        except Exception:
            return self.player_img

    def get_reward_image(self, wid: int) -> Optional[pygame.Surface]:
        return {2: self.jungle_img, 3: self.heavenbox_img, 4: self.rog_img, 8: self.matrix_img, 9: self.labyrinth_img, 10: self.darkness_img}.get(wid)

    def get_card_art(self, image_name: str, card_title: str, is_unlocked: bool) -> pygame.Surface:
        k = f"{image_name}_{card_title}"
        if k not in self._card_cache:
            loaded = self._load_img([f"Assets/pictures/{image_name}", f"assets/pictures/{image_name}", f"pictures/{image_name}", f"Assets/{image_name}", image_name], (320, 200), False, False) or self._create_pixel_card_art(card_title)
            self._card_cache[k], self._card_gray_cache[k] = loaded, make_surface_grayscale(loaded)
        return self._card_cache[k] if is_unlocked else self._card_gray_cache[k]

    def _create_pixel_card_art(self, title: str) -> pygame.Surface:
        sw, sh = 80, 50
        small = pygame.Surface((sw, sh))
        rng = random.Random(hash(title) & 0xFFFF)
        for y in range(sh):
            pygame.draw.line(small, (14 + (y // 12) * 4, 16 + (y // 10) * 6, 38 + (y // 8) * 10), (0, y), (sw, y))
        for _ in range(28):
            small.set_at((rng.randint(0, sw - 1), rng.randint(0, sh - 1)), (240, 244, 255))
        pygame.draw.rect(small, CLR_CYAN, (26, 23, 28, 4))
        pygame.draw.rect(small, CLR_AMBER, (34, 19, 12, 12))
        return pygame.transform.scale(small, (320, 200))

    def _create_procedural_player(self) -> pygame.Surface:
        s = pygame.Surface((19, 24), pygame.SRCALPHA)
        pygame.draw.rect(s, CLR_INK, (3, 2, 13, 20))
        pygame.draw.rect(s, CLR_CYAN, (4, 3, 11, 18))
        pygame.draw.rect(s, (186, 246, 255), (4, 3, 11, 3))
        pygame.draw.rect(s, (255, 255, 255), (6, 6, 8, 4))
        pygame.draw.rect(s, CLR_INK, (8, 7, 2, 2))
        pygame.draw.rect(s, CLR_INK, (12, 7, 2, 2))
        pygame.draw.rect(s, CLR_AMBER, (4, 14, 11, 2))
        return pygame.transform.scale(s, (38, 48))

    def _create_pixel_space_bg(self) -> pygame.Surface:
        s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        draw_dithered_sky(s, [(10, 10, 24), (16, 16, 38), (22, 20, 52), (28, 24, 66)], INTERNAL_HEIGHT)
        rng = random.Random(42)
        for _ in range(110):
            sz = 4 if rng.random() > 0.7 else 2
            pygame.draw.rect(s, rng.choice([(255, 255, 245), (176, 224, 255), (255, 224, 168)]), (rng.randint(0, 319) * 4, rng.randint(0, 179) * 4, sz, sz))
        s.blit(get_pixel_icon("w1_cosmos", 10, (68, 92, 152), (118, 174, 222)), (940, 90))
        return s

    def _create_pixel_jungle_bg(self) -> pygame.Surface:
        s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        draw_dithered_sky(s, [(14, 42, 34), (18, 62, 42), (26, 84, 48), (38, 108, 56)], INTERNAL_HEIGHT)
        rng = random.Random(102)
        for x in range(0, INTERNAL_WIDTH, 48):
            h = rng.randint(140, 280)
            pygame.draw.rect(s, (14, 46, 30), (x + 16, INTERNAL_HEIGHT - h, 16, h))
            pygame.draw.rect(s, (18, 58, 36), (x, INTERNAL_HEIGHT - h - 24, 48, 36))
        return s

    def _create_pixel_heaven_bg(self) -> pygame.Surface:
        s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        draw_dithered_sky(s, [(64, 118, 206), (92, 152, 230), (138, 188, 246), (192, 222, 255)], INTERNAL_HEIGHT)
        cl = get_pixel_icon("cloud", 6, (255, 252, 244), (206, 224, 248))
        for cx, cy in ((120, 110), (540, 76), (960, 148), (320, 230), (820, 250)):
            s.blit(cl, (cx, cy))
        return s

    def _create_pixel_inferno_bg(self) -> pygame.Surface:
        s = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        draw_dithered_sky(s, [(24, 8, 18), (44, 12, 22), (76, 18, 24), (116, 32, 26)], INTERNAL_HEIGHT)
        rng = random.Random(666)
        for x in range(0, INTERNAL_WIDTH, 64):
            h = rng.randint(100, 240)
            pygame.draw.rect(s, (22, 8, 14), (x, INTERNAL_HEIGHT - h, 64, h))
            pygame.draw.rect(s, (220, 72, 34), (x + 28, INTERNAL_HEIGHT - h + 20, 4, h - 20))
        return s

    def _create_pixel_jungle_reward(self) -> pygame.Surface:
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        for y in range(2, 14):
            half = 6 - abs(y - 8)
            for x in range(8 - half, 9 + half):
                s.set_at((x, y), CLR_INK if (x in (8 - half, 8 + half) or y in (2, 13)) else ((144, 246, 152) if x < 8 else (44, 186, 86)))
        s.set_at((6, 6), (255, 255, 255))
        return pygame.transform.scale(s, (64, 64))

    def _create_pixel_heavenbox_reward(self) -> pygame.Surface:
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.rect(s, CLR_INK, (2, 4, 12, 10))
        pygame.draw.rect(s, CLR_AMBER, (3, 5, 10, 8))
        pygame.draw.rect(s, CLR_AMBER_HI, (3, 5, 10, 2))
        pygame.draw.rect(s, (255, 255, 255), (7, 7, 2, 4))
        return pygame.transform.scale(s, (64, 64))

    def _create_pixel_rog_reward(self) -> pygame.Surface:
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pts = [(4, 14), (5, 9), (8, 5), (12, 2), (11, 6), (8, 11), (6, 14)]
        pygame.draw.polygon(s, CLR_ROSE, pts)
        pygame.draw.polygon(s, CLR_AMBER, pts, 1)
        return pygame.transform.scale(s, (64, 64))

    def _create_pixel_cannon(self) -> pygame.Surface:
        s = pygame.Surface((18, 18), pygame.SRCALPHA)
        pygame.draw.rect(s, CLR_INK, (3, 6, 10, 9))
        pygame.draw.rect(s, (124, 182, 232), (4, 7, 8, 7))
        pygame.draw.rect(s, CLR_INK, (8, 2, 8, 8))
        pygame.draw.rect(s, (180, 224, 252), (9, 3, 6, 6))
        return pygame.transform.scale(s, (72, 72))

    def _create_pixel_helicopter(self) -> pygame.Surface:
        s = pygame.Surface((18, 14), pygame.SRCALPHA)
        pygame.draw.rect(s, CLR_INK, (2, 1, 14, 2))
        pygame.draw.rect(s, CLR_AMBER, (3, 5, 10, 7))
        pygame.draw.rect(s, CLR_CYAN, (8, 6, 4, 3))
        return pygame.transform.scale(s, (74, 54))

    def _create_pixel_icecream(self) -> pygame.Surface:
        s = pygame.Surface((20, 12), pygame.SRCALPHA)
        pygame.draw.rect(s, CLR_INK, (2, 2, 16, 8))
        pygame.draw.rect(s, (255, 240, 214), (3, 3, 14, 6))
        pygame.draw.rect(s, (214, 158, 96), (3, 6, 6, 4))
        pygame.draw.rect(s, CLR_ROSE, (15, 2, 3, 3))
        return pygame.transform.scale(s, (78, 46))


def draw_country_silhouette(surface: pygame.Surface, points: List[Tuple[int, int]],
                            rect: Tuple[int, int, int, int], is_collected: bool,
                            alpha: int = 255, pulse: float = 0.0):
    if not points:
        return
    rx, ry, rw, rh = rect
    lw, lh = max(8, rw // 2), max(8, rh // 2)
    pts = [(int((px / 100.0) * lw), int((py / 100.0) * lh)) for px, py in points]
    if len(pts) < 3:
        return
    fill_c = (56, max(0, min(255, 192 + int(math.sin(pulse) * 18))), 104, min(255, alpha)) if is_collected else (34, 32, 54, min(255, alpha))
    bord_c = (224, 255, 224, min(255, alpha)) if is_collected else (82, 78, 118, min(255, alpha))
    small = pygame.Surface((lw, lh), pygame.SRCALPHA)
    pygame.draw.polygon(small, fill_c, pts)
    pygame.draw.polygon(small, bord_c, pts, 1)
    surface.blit(pygame.transform.scale(small, (rw, rh)), (rx, ry))


class Button:
    def __init__(self, rect: Tuple[int, int, int, int], text: str, font: pygame.font.Font,
                 callback=None, tag: Any = None, is_primary: bool = False,
                 icon: Optional[str] = None, disabled: bool = False):
        self.rect = pygame.Rect(rect)
        self.text, self.font, self.callback, self.tag = text, font, callback, tag
        self.is_primary, self.icon, self.disabled = is_primary, icon, disabled
        self.hovered = self.pressed = False
        self.focus_anim = 0.0

    def update(self, mouse_pos: Tuple[int, int], dt: float):
        if self.disabled:
            self.hovered = self.pressed = False
            self.focus_anim = 0.0
            return
        self.hovered = self.rect.collidepoint(mouse_pos)
        if not self.hovered:
            self.pressed = False
        self.focus_anim += ((1.0 if self.hovered else 0.0) - self.focus_anim) * min(1.0, dt * 20.0)

    def draw(self, surface: pygame.Surface, custom_border=None, custom_bg=None,
             sub_label: str = None, is_active: bool = False, badge_icon: str = None):
        y_off = 2 if (self.hovered and not sub_label and not self.disabled) else 0
        dr = pygame.Rect(self.rect.x, self.rect.y + y_off, self.rect.w, self.rect.h)
        if self.disabled:
            bg, hi, lo = custom_bg or (24, 22, 34), (52, 50, 68), (14, 12, 22)
        elif custom_bg:
            bg = custom_bg
            hi = tuple(min(255, bg[i] + (36 if i < 2 else 42)) for i in range(3))
            lo = tuple(max(0, bg[i] - 22) for i in range(3))
        elif is_active or self.is_primary:
            bg, hi, lo = ((242, 168, 38), (255, 236, 134), (162, 92, 16)) if self.hovered else ((196, 126, 28), (252, 206, 78), (118, 66, 16))
        else:
            bg, hi, lo = ((54, 48, 88), (112, 104, 164), (26, 22, 48)) if self.hovered else (CLR_PANEL, CLR_PANEL_HI, CLR_PANEL_LO)
        draw_pixel_box(surface, dr, bg=bg, outline=custom_border or CLR_INK, bevel_hi=hi, bevel_lo=lo, px=3, shadow=(y_off == 0))
        tc = CLR_TEXT_FAINT if self.disabled else (((255, 255, 240) if self.hovered else (255, 248, 224)) if (is_active or self.is_primary) else (CLR_AMBER_HI if self.hovered else CLR_TEXT_PRIMARY))
        ipad = 0
        if self.icon:
            ic = get_pixel_icon(self.icon, 2, CLR_TEXT_FAINT if self.disabled else (CLR_INK if (self.is_primary or is_active) else (CLR_AMBER if self.hovered else CLR_CYAN)), (255, 255, 255))
            surface.blit(ic, (dr.x + 14, dr.centery - ic.get_height() // 2))
            ipad = ic.get_width() + 12
        if self.hovered and not sub_label and self.text and not self.disabled and int(time.time() * 6) % 2 == 0:
            arr = get_pixel_icon("play", 2, CLR_TEXT_PRIMARY if not self.is_primary else CLR_INK)
            surface.blit(arr, (dr.right - arr.get_width() - 12, dr.centery - arr.get_height() // 2))
        if sub_label:
            mw = dr.width - 28 - (22 if badge_icon else 0)
            draw_pixel_text(surface, self.font, self.text, tc, pos=(dr.x + 12, dr.y + 8), max_width=mw)
            su = sub_label.upper()
            sc = CLR_TEXT_FAINT if self.disabled else (CLR_EMERALD if ("КАТАЛ" in su or "ПРОЙД" in su) else (CLR_AMBER_HI if "ТЕКУЩ" in su else CLR_TEXT_MUTED))
            draw_pixel_text(surface, _load_font(13, False, False), sub_label, sc, pos=(dr.x + 12, dr.y + 33), max_width=mw)
            if badge_icon:
                bs = get_pixel_icon(badge_icon, 2, CLR_EMERALD if badge_icon == "check" else CLR_TEXT_FAINT)
                surface.blit(bs, (dr.right - bs.get_width() - 10, dr.y + 10))
        elif self.text:
            mw = dr.width - 24 - ipad
            draw_pixel_text(surface, self.font, self.text, tc, midleft=(dr.x + 14 + ipad, dr.centery), max_width=mw) if ipad > 0 else draw_pixel_text(surface, self.font, self.text, tc, center=dr.center, max_width=mw)

    def handle_event(self, event: pygame.event.Event, sound_mgr: SoundManager) -> bool:
        if self.disabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hovered:
            self.pressed = True
            sound_mgr.play("click")
            if self.callback:
                self.callback(self.tag) if self.tag is not None else self.callback()
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pressed = False
        return False


class Particle:
    def __init__(self, x: float, y: float, vx: float, vy: float, color: Tuple[int, int, int],
                 lifetime: float, size: float = 4.0, gravity: float = 0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.color, self.lifetime, self.max_life, self.size, self.gravity = color, lifetime, max(0.01, lifetime), size, gravity

    def update(self, dt: float) -> bool:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        return self.lifetime > 0.0

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float):
        sz = max(2, int((self.size * max(0.0, self.lifetime / self.max_life)) // 2) * 2 or 2)
        pygame.draw.rect(surface, self.color, (int(self.x - cam_x) - sz // 2, int(self.y - cam_y) - sz // 2, sz, sz))


class Player:
    def __init__(self, x: float, y: float, asset_mgr: AssetManager):
        self.x, self.y, self.vx, self.vy = x, y, 0.0, 0.0
        self.width, self.height, self.asset_mgr = 34.0, 44.0, asset_mgr
        self.speed = self.base_speed = levels.PLAYER_SPEED
        self.acceleration = levels.PLAYER_ACCELERATION
        self.jump_force = self.base_jump = levels.JUMP_FORCE
        self.gravity, self.flight_speed = levels.GRAVITY, 300.0
        self.coyote_timer, self.jump_buffer = 0.12, 0.0
        self.on_ground, self.standing_platform, self.facing_right, self.dead = False, None, True, False
        self.respawn_pos, self.death_sound_file = (x, y), ""
        self.vehicle: Optional[str] = None
        self.in_cannon: Optional[Dict[str, Any]] = None
        self.icecream_buff = self.has_dash = self.has_revive = self.is_dashing = self.revive_used = False
        self.dash_cooldown = self.dash_duration = self._run_dust_acc = 0.0
        self.dash_trails: List[Dict[str, Any]] = []

    def enter_cannon(self, cannon: Dict[str, Any]):
        if self.in_cannon is not None:
            return
        self.in_cannon = cannon
        cx, cy = cannon["pos"]
        self.x, self.y, self.vx, self.vy = cx - self.width / 2.0, cy - self.height / 2.0, 0.0, 0.0

    def launch_from_cannon(self, particles: List[Particle]):
        if self.in_cannon is None:
            return
        d = self.in_cannon.get("dir", 1)
        cx, cy = self.in_cannon["pos"]
        self.in_cannon, self.vx, self.vy, self.facing_right, self.on_ground = None, d * 560.0, -360.0, d > 0, False
        for _ in range(14):
            particles.append(Particle(cx, cy, d * (80.0 + random.random() * 180.0), -60.0 + (random.random() - 0.5) * 140.0,
                                      random.choice([(255, 255, 255), (170, 230, 255), CLR_AMBER]), 0.35, 6.0, 200.0))

    def perform_dash(self, particles: List[Particle], sound_mgr: SoundManager):
        self.vx = 700.0 if self.facing_right else -700.0
        self.vy, self.is_dashing, self.dash_duration, self.dash_cooldown = min(self.vy, 0.0), True, 0.14, 1.2
        sound_mgr.play("dash")
        for i in range(4):
            self.dash_trails.append({"x": self.x + self.width / 2.0 + ((-12 if self.facing_right else 12) * (i + 1)), "y": self.y + self.height / 2.0,
                                     "vx": (-70.0 - i * 25) if self.facing_right else (70.0 + i * 25), "vy": (random.random() - 0.5) * 30.0,
                                     "life": 0.22 + i * 0.04, "max_life": 0.26 + i * 0.04, "w": max(4, 24 - i * 5), "h": 6})
        for _ in range(6):
            particles.append(Particle(self.x + self.width / 2.0, self.y + self.height / 2.0, (-1 if self.facing_right else 1) * (60 + random.random() * 100), (random.random() - 0.5) * 80, CLR_CYAN, 0.25, 4.0))

    def update_dash(self, dt: float):
        if self.dash_cooldown > 0:
            self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        if self.is_dashing:
            self.dash_duration = max(0.0, self.dash_duration - dt)
            if self.dash_duration <= 0:
                self.is_dashing = False
        kept = []
        for t in self.dash_trails:
            t["life"] -= dt
            if t["life"] > 0:
                t["x"] += t["vx"] * dt
                t["y"] += t["vy"] * dt
                kept.append(t)
        self.dash_trails = kept

    def update(self, dt: float, move_axis: float, jump_pressed: bool,
               platforms: List[Dict[str, Any]], sound_mgr: SoundManager,
               particles: List[Particle], vertical_axis: float = 0.0) -> Tuple[bool, float]:
        if self.dead:
            return False, 0.0
        if self.in_cannon is not None:
            self.vx = self.vy = 0.0
            self.standing_platform = None
            return False, 0.0
        if self.vehicle:
            tvx, tvy, accel = move_axis * self.flight_speed, vertical_axis * self.flight_speed, 1600.0
            self.vx = min(tvx, self.vx + accel * dt) if self.vx < tvx else max(tvx, self.vx - accel * dt)
            self.vy = min(tvy, self.vy + accel * dt) if self.vy < tvy else max(tvy, self.vy - accel * dt)
            if move_axis != 0:
                self.facing_right = move_axis > 0
            self.x += self.vx * dt
            pr_p = pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))
            for plat in platforms:
                if plat.get("crumbled") or plat.get("opened"):
                    continue
                pr = pygame.Rect(*[int(v) for v in plat["rect"]])
                if pr_p.colliderect(pr):
                    self.x, self.vx = (pr.left - self.width) if self.vx > 0 else pr.right, 0.0
                    pr_p.x = int(self.x)
            self.y += self.vy * dt
            pr_p = pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))
            for plat in platforms:
                if plat.get("crumbled") or plat.get("opened"):
                    continue
                pr = pygame.Rect(*[int(v) for v in plat["rect"]])
                if pr_p.colliderect(pr):
                    self.y, self.vy = (pr.top - self.height) if self.vy > 0 else pr.bottom, 0.0
                    pr_p.y = int(self.y)
            self.on_ground, self.standing_platform = False, None
            if self.y > 950.0 or self.y < -400.0:
                self.trigger_death(sound_mgr, particles)
                return self.dead, 0.0
            return False, 0.0

        if not self.is_dashing:
            tvx = move_axis * self.speed
            ar = self.acceleration if move_axis != 0 else self.acceleration * 1.5
            if move_axis != 0:
                self.facing_right = move_axis > 0
            self.vx = min(tvx, self.vx + ar * dt) if self.vx < tvx else max(tvx, self.vx - ar * dt)

        if self.on_ground:
            self.coyote_timer = 0.12
            if abs(self.vx) > 120.0:
                self._run_dust_acc += dt
                if self._run_dust_acc >= 0.11:
                    self._run_dust_acc = 0.0
                    particles.append(Particle(self.x + self.width / 2.0, self.y + self.height - 2, -self.vx * 0.12, -20.0 - random.random() * 20.0, (210, 210, 224), 0.22, 4.0))
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        self.jump_buffer = 0.12 if jump_pressed else max(0.0, self.jump_buffer - dt)
        if self.jump_buffer > 0.0 and self.coyote_timer > 0.0:
            self.vy, self.coyote_timer, self.jump_buffer, self.on_ground = -self.jump_force, 0.0, 0.0, False
            sound_mgr.play("jump")
            for _ in range(6):
                particles.append(Particle(self.x + self.width / 2.0, self.y + self.height, (random.random() - 0.5) * 90.0, -random.random() * 50.0, (230, 240, 255), 0.24, 4.0))

        self.vy = 0.0 if self.is_dashing else (self.vy + self.gravity * dt)
        self.x += self.vx * dt
        pr_p = pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))
        for plat in platforms:
            if plat.get("crumbled") or plat.get("opened"):
                continue
            pr = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr_p.colliderect(pr):
                self.x, self.vx = (pr.left - self.width) if self.vx > 0 else pr.right, 0.0
                pr_p.x = int(self.x)

        pre_vy = self.vy
        self.y += self.vy * dt
        pr_p = pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))
        was_g, self.on_ground, self.standing_platform, impact = self.on_ground, False, None, 0.0
        for plat in platforms:
            if plat.get("crumbled") or plat.get("opened"):
                continue
            pr = pygame.Rect(*[int(v) for v in plat["rect"]])
            if pr_p.colliderect(pr):
                if self.vy > 0:
                    self.y, self.vy, self.on_ground, self.standing_platform = pr.top - self.height, 0.0, True, plat
                    if not was_g:
                        sound_mgr.play("land")
                        impact = pre_vy
                        for _ in range(5):
                            particles.append(Particle(self.x + self.width / 2.0, self.y + self.height, (random.random() - 0.5) * 110.0, -random.random() * 45.0, (220, 224, 236), 0.20, 4.0))
                elif self.vy < 0:
                    self.y, self.vy = pr.bottom, 0.0
                pr_p.y = int(self.y)
        if self.y > 950.0:
            self.trigger_death(sound_mgr, particles)
            return self.dead, 0.0
        return False, impact

    def trigger_death(self, sound_mgr: SoundManager, particles: List[Particle]) -> bool:
        if self.has_revive and not self.revive_used:
            self.revive_used, self.is_dashing, self.dash_duration = True, False, 0.0
            sound_mgr.play("checkpoint")
            for _ in range(28):
                ang, spd = random.random() * math.pi * 2, 70.0 + random.random() * 190.0
                particles.append(Particle(self.x + self.width / 2.0, self.y + self.height / 2.0, math.cos(ang) * spd, math.sin(ang) * spd, random.choice([CLR_AMBER, CLR_AMBER_HI, (255, 255, 255)]), 0.55, 6.0))
            self.x, self.y = self.respawn_pos
            self.vx = self.vy = 0.0
            return False
        self.dead, self.is_dashing, self.in_cannon = True, False, None
        if self.death_sound_file:
            sound_mgr.play_file(self.death_sound_file)
        for _ in range(24):
            ang, spd = random.random() * math.pi * 2, 60.0 + random.random() * 220.0
            particles.append(Particle(self.x + self.width / 2.0, self.y + self.height / 2.0, math.cos(ang) * spd, math.sin(ang) * spd - 50.0, random.choice([CLR_ROSE, (255, 160, 120), (255, 255, 255)]), 0.50, 6.0, 420.0))
        return True

    def respawn(self):
        self.x, self.y = self.respawn_pos
        self.vx = self.vy = 0.0
        self.dead, self.on_ground, self.is_dashing, self.dash_duration, self.in_cannon = False, True, False, 0.0, None

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float):
        if self.dead or self.in_cannon is not None:
            return
        for t in self.dash_trails:
            ar = max(0.0, t["life"] / t["max_life"])
            ts = pygame.Surface((int(t["w"]), int(t["h"])), pygame.SRCALPHA)
            ts.fill((int(72 + 183 * ar), int(200 + 55 * ar), 255, int(210 * ar)))
            surface.blit(ts, (int(t["x"] - cam_x) - int(t["w"]) // 2, int(t["y"] - cam_y) - int(t["h"]) // 2))
        sx, sy = int(self.x - cam_x), int(self.y - cam_y)
        if self.vehicle == "helicopter" and self.asset_mgr.listik_img is not None:
            spr = pygame.transform.scale(self.asset_mgr.listik_img, (int(self.width) + 40, int(self.height) + 26))
            surface.blit(spr if self.facing_right else pygame.transform.flip(spr, True, False), (sx - 20, sy - 12))
        else:
            spr = self.asset_mgr.player_img
            surface.blit(spr if self.facing_right else pygame.transform.flip(spr, True, False), (sx, sy))
        if self.icecream_buff and self.asset_mgr.icecream_img is not None:
            surface.blit(pygame.transform.scale(self.asset_mgr.icecream_img, (int(self.width) + 30, int(self.height) + 10)), (sx - 15, sy - 4))
            # ==============================================================================
# ГЛАВНЫЙ КЛАСС ИГРЫ
# ==============================================================================
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        flags = pygame.FULLSCREEN if mobile_controls.IS_ANDROID else pygame.RESIZABLE
        self.screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), flags)
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        if mobile_controls.IS_ANDROID:
            try:
                pygame.mouse.set_visible(False)
            except Exception:
                pass

        self.save_mgr = SaveManager()
        self.sound_mgr = SoundManager()
        self.asset_mgr = AssetManager()
        self.touch_pad = mobile_controls.TouchGamepad(story_mode=False)
        self.osk = mobile_controls.OnScreenKeyboard()

        self.font_logo = _load_font(44, True, False)
        self.font_head = _load_font(24, True, False)
        self.font_sub  = _load_font(17, True, False)
        self.font_body = _load_font(15, False, False)
        self.font_mono = _load_font(15, True, True)

        self.state = "MAIN_MENU"
        self.menu_clouds = [
            {"x": 80.0, "y": 54.0, "speed": 14.0, "scale": 5},
            {"x": 420.0, "y": 124.0, "speed": 9.0, "scale": 4},
            {"x": 810.0, "y": 42.0, "speed": 18.0, "scale": 6},
            {"x": 1120.0, "y": 152.0, "speed": 11.0, "scale": 4},
        ]
        self._menu_speedy_rect = pygame.Rect(520, 444, 38, 48)
        self._menu_title_rect = pygame.Rect(60, 16, 380, 96)

        # Персонажи + встроенные промокод-скины (updated, matrix)
        char_file = resource_path("Assets/characters.txt")
        if not os.path.exists(char_file):
            char_file = resource_path("characters.txt")
        _all_parsed = parse_characters_file(char_file) or [{"name": "Классик Speedy", "desc": "Стандартный Speedy.", "sprite": "personash.png", "code": ""}]
        self._all_code_chars = [c for c in _all_parsed if c.get("code")]
        self.characters = [c for c in _all_parsed if not c.get("code")]

        builtin_code_chars = [
            {"name": "Speedy New", "desc": "Символ Updated Edition.", "sprite": "speedynew.png", "code": "updated"},
            {"name": "Matrix Speedy", "desc": "Speedy из Матрицы.", "sprite": "matrix.png", "code": "matrix"},
        ]
        existing_code_names = {c["name"].lower() for c in self._all_code_chars}
        for bc in builtin_code_chars:
            if bc["name"].lower() not in existing_code_names:
                self._all_code_chars.append(bc)
                existing_code_names.add(bc["name"].lower())

        unlocked_lower = {x.lower() for x in self.save_mgr.unlocked_codes}
        for cc in self._all_code_chars:
            if cc["name"].lower() in unlocked_lower and not any(c["name"].lower() == cc["name"].lower() for c in self.characters):
                self.characters.append(cc)
        if "spidey" in unlocked_lower and not any(c["name"].lower() == "spidey" for c in self.characters):
            self.characters.append({"name": "Spidey", "desc": "Speedy или Spidey?", "sprite": "spidey.png", "code": ""})

        self._char_sprites: Dict[int, Optional[pygame.Surface]] = {}
        self.char_page, self.chars_per_page = 0, 4

        parsed_ds = parse_death_sounds_file(find_death_sounds_txt_file()) or list(DEFAULT_DEATH_SOUNDS)
        self.death_sounds = [{"name": "Не выбрано", "desc": "Тишина при гибели персонажа.", "file": ""}] + parsed_ds
        if "снежинка" in unlocked_lower and not any(s["name"] == "Снежинка" for s in self.death_sounds):
            self.death_sounds.append({"name": "Снежинка", "desc": "Снежинка. Просто снежинка.", "file": "winter.mp3"})

        self.char_tab, self.death_sound_page, self.death_sounds_per_page = "SKINS", 0, 4

        self.cards = parse_pictures_file(find_pictures_txt_file())
        if not self.cards:
            self.cards = list(DEFAULT_CARDS)
        else:
            ex = {c["name"] for c in self.cards}
            for dc in DEFAULT_CARDS:
                if dc["name"] not in ex:
                    self.cards.append(dc)
        for card in self.cards:
            cn = card.get("name", "")
            if cn in _STORY_CARD_DESC_OVERRIDES and "ролик" in card.get("desc", "").lower():
                card["desc"] = _STORY_CARD_DESC_OVERRIDES[cn]
        self.card_page, self.cards_per_page = 0, 3

        self.story_missions = story_bridge.get_missions()
        self._story_missing_timer = self._extra_world_time = 0.0

        self.current_world, self.current_level_id, self.current_seed = 1, 1, 0
        self.level_page = self.map_page = self.selected_item_idx = 0
        self.levels_per_page = self.map_per_page = 20
        self.level_data: Optional[Dict[str, Any]] = None
        self.player: Optional[Player] = None
        self.camera_x = self.camera_y = 0.0
        self.particles: List[Particle] = []
        self.ambient_particles: List[Dict[str, Any]] = []
        self.active_checkpoints: List[bool] = []
        self.shake_timer = self.shake_intensity = 0.0
        self._speedy2_title_clicks = self.death_count = 0
        self._spidey_notif_timer = self._char_level_up_timer = self._speedy2_intro_timer = 0.0
        self._char_level_up_notif: Optional[Tuple[str, int]] = None
        self._speedy2_channel = None
        self._code_input_text = self._code_input_result = ""
        self._code_input_result_timer = self.level_timer = self.complete_anim_timer = self.respawn_delay = 0.0
        self.buttons: List[Button] = []

        saved_idx = self.save_mgr.selected_character
        if 0 <= saved_idx < len(self.characters):
            spr = self.asset_mgr.load_character_sprite(self.characters[saved_idx]["sprite"])
            self._char_sprites[saved_idx] = spr
            if spr is not None:
                self.asset_mgr.player_img = self.asset_mgr.get_gameplay_sprite(spr)
            cname = self.characters[saved_idx].get("name", "")
            if cname and cname not in self.save_mgr.tried_characters:
                self.save_mgr.tried_characters.append(cname)
                self.save_mgr.save()

        self._check_automatic_card_unlocks(False)
        self._init_main_menu()

    def _trigger_shake(self, duration: float = 0.18, intensity: float = 6.0):
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def get_current_death_sound_file(self) -> str:
        idx = getattr(self.save_mgr, "selected_death_sound", 0)
        return self.death_sounds[idx].get("file", "") if 0 <= idx < len(self.death_sounds) else ""

    def _check_automatic_card_unlocks(self, play_sound: bool = False):
        newly = False
        sel_idx = self.save_mgr.selected_character
        if 0 <= sel_idx < len(self.characters):
            cn = self.characters[sel_idx].get("name", "").lower()
            if ("brooklyn" in cn or "бруклин" in cn) and self.save_mgr.unlock_card("Назад в Бруклин"):
                newly = True
        all_names = {c["name"] for c in self.characters if c.get("name")}
        if all_names and all_names.issubset(set(self.save_mgr.tried_characters)) and self.save_mgr.unlock_card("Готов ко всему"):
            newly = True
        w1 = self.save_mgr.get_collected_count(1) >= levels.WORLDS_CONFIG[1]["total_levels"]
        w2 = self.save_mgr.get_collected_count(2) >= levels.WORLDS_CONFIG[2]["total_levels"]
        w3 = self.save_mgr.get_collected_count(3) >= levels.WORLDS_CONFIG[3]["total_levels"]
        if w1 and self.save_mgr.unlock_card("Высший уровень туризма"):
            newly = True
        if w2 and self.save_mgr.unlock_card("Конец?"):
            newly = True
        if w3 and self.save_mgr.unlock_card("Ангел"):
            newly = True
        if w1 and w2 and w3 and self.save_mgr.unlock_card("После полевых испытаний"):
            newly = True
        if self.save_mgr.get_collected_count(4) >= levels.WORLDS_CONFIG[4]["total_levels"] and self.save_mgr.unlock_card("Последний рывок"):
            newly = True
        sm, sd = self.save_mgr.story_max_mission, self.save_mgr.story_completed
        if (sm >= 2 or sd) and self.save_mgr.unlock_card("Quicksilver!"):
            newly = True
        if (sm >= 9 or sd) and self.save_mgr.unlock_card("Устрой дестрой"):
            newly = True
        if (sm >= 12 or sd) and self.save_mgr.unlock_card("Проблемы в Джунглях"):
            newly = True
        if sd and self.save_mgr.unlock_card("Кинотеатр"):
            newly = True
        others = [c["name"] for c in self.cards if c.get("name") and c["name"] != "Безумный безумец"]
        if others and all(self.save_mgr.is_card_unlocked(n) for n in others) and self.save_mgr.unlock_card("Безумный безумец"):
            newly = True
        if newly and play_sound:
            self.sound_mgr.play("collect")

    def _update_menu_backdrop(self, dt: float):
        for cl in self.menu_clouds:
            cl["x"] += cl["speed"] * dt
            if cl["x"] > INTERNAL_WIDTH + 60:
                cl["x"] = -140.0

    def _draw_pixel_menu_backdrop(self):
        draw_dithered_sky(self.canvas, SKY_BANDS, INTERNAL_HEIGHT - 52)
        for peaks, col in (
            ([(0, 580), (140, 460), (290, 560), (460, 420), (650, 550), (840, 440), (1050, 530), (1280, 450)], (44, 108, 178)),
            ([(0, 620), (200, 540), (420, 620), (680, 520), (920, 610), (1140, 540), (1280, 600)], (34, 86, 146)),
        ):
            for i in range(len(peaks) - 1):
                x0, y0 = peaks[i]
                x1, y1 = peaks[i + 1]
                for sx in range(x0, x1, 8):
                    sy = int((y0 + (y1 - y0) * ((sx - x0) / max(1, x1 - x0))) // 8) * 8
                    pygame.draw.rect(self.canvas, col, (sx, sy, 8, INTERNAL_HEIGHT - sy))
        for cl in self.menu_clouds:
            self.canvas.blit(get_pixel_icon("cloud", cl["scale"], (248, 252, 255), (186, 218, 248)), (int(cl["x"]), int(cl["y"])))
        self.canvas.blit(self.asset_mgr.tileset.get_menu_ground(), (-4, INTERNAL_HEIGHT - 56))

    # ==========================================================================
    # ГЛАВНОЕ МЕНЮ И СЮЖЕТ
    # ==========================================================================
    def _init_main_menu(self):
        if self.current_world in (5, 6, 7):
            self.current_world = 1
        self.touch_pad.clear_state()
        self.state = "MAIN_MENU"
        bx, by, bw, bh = 68, 224, 354, 52
        self.buttons = [
            Button((bx, by, bw, bh), loc.t("BTN_START_EXPEDITION"), self.font_sub, self._open_level_select, is_primary=True, icon="play"),
            Button((bx, by + 64, bw, bh), loc.t("BTN_CARTOGRAPHIC_ATLAS"), self.font_sub, self._open_my_map, icon="map"),
            Button((bx, by + 128, bw, bh), "Персонажи", self.font_sub, self._open_character_select, icon="hero"),
            Button((bx, by + 192, bw, 44), loc.t("BTN_FIELD_TELEGRAM"), self.font_body, self._open_telegram, icon="tele"),
            Button((bx, by + 246, bw, 44), loc.t("BTN_QUIT_EXPEDITION"), self.font_body, self._exit_game, icon="quit"),
            Button((24, INTERNAL_HEIGHT - 114, 210, 44), "Story Mode", self.font_sub, self._open_story_mode, icon="story"),
            Button((INTERNAL_WIDTH - 84, 16, 68, 68), "", self.font_body, self._open_gamejolt, tag="cover"),
        ]

    def _open_gamejolt(self, _tag=None):
        mobile_controls.open_url_crossplatform(GAMEJOLT_URL)

    def _open_telegram(self):
        mobile_controls.open_url_crossplatform(TELEGRAM_URL)

    def _exit_game(self):
        self.running = False

    def _open_story_mode(self):
        self.state, self.story_missions, self._story_missing_timer = "STORY_MODE", story_bridge.get_missions(), 0.0
        self._refresh_story_mode_ui()

    def _refresh_story_mode_ui(self):
        cur_m, max_m = self.save_mgr.story_mission, self.save_mgr.story_max_mission
        has_prog = (cur_m > 1 or max_m > 1 or self.save_mgr.story_completed)
        self.buttons = [
            Button((18, 12, 120, 40), "< Меню", self.font_body, self._init_main_menu),
            Button((56, 412, 326, 52), f"Продолжить (М.{cur_m})" if has_prog else "Начать сюжет", self.font_sub, self._start_story_continue, is_primary=True, icon="play"),
            Button((56, 478, 326, 46), "Сначала (Миссия 1)", self.font_body, self._start_story_from_beginning, icon="story"),
        ]
        for mid in range(1, story_bridge.TOTAL_MISSIONS + 1):
            raw = self.story_missions.get(mid, {}).get("title", f"Миссия {mid}")
            short = raw.split(":", 1)[1].strip() if ":" in raw else raw
            self.buttons.append(Button((438 + ((mid - 1) % 4) * 206, 148 + ((mid - 1) // 4) * 86, 194, 72),
                                       f"{mid}. {fit_text_to_bounds(short, 13)}", self.font_body,
                                       self._start_story_mission, tag=mid, disabled=(mid > max_m)))

    def _start_story_continue(self):
        self._launch_story_campaign(self.save_mgr.story_mission)

    def _start_story_from_beginning(self):
        self.save_mgr.set_story_current_mission(1)
        self._launch_story_campaign(1)

    def _start_story_mission(self, mission_id: int):
        mid = max(1, min(story_bridge.TOTAL_MISSIONS, int(mission_id)))
        if mid <= self.save_mgr.story_max_mission:
            self.save_mgr.set_story_current_mission(mid)
            self._launch_story_campaign(mid)

    def _launch_story_campaign(self, start_mission: int):
        self.touch_pad.clear_state()
        ui_helpers = {
            "draw_pixel_box": draw_pixel_box, "get_chunky_pixel_title": get_chunky_pixel_title,
            "draw_pixel_text": draw_pixel_text, "Button": Button,
            "font_sub": self.font_sub, "font_body": self.font_body, "font_mono": self.font_mono,
            "sound_mgr": self.sound_mgr, "CLR_PANEL": CLR_PANEL, "CLR_AMBER": CLR_AMBER,
            "CLR_AMBER_HI": CLR_AMBER_HI, "CLR_TEXT_MUTED": CLR_TEXT_MUTED,
        }
        sprite_names = ["personash.png", "personash.jpg"] + [c.get("sprite", "") for c in self.characters if c.get("sprite")]
        res = story_bridge.run_story_campaign(
            screen=pygame.display.get_surface() or self.screen,
            start_mission=start_mission, ui_helpers=ui_helpers,
            speedy_sprite_names=sprite_names, on_progress=self.save_mgr.update_story_progress,
        )
        self.screen = pygame.display.get_surface() or self.screen
        pygame.display.set_caption(TITLE)
        pygame.event.clear()
        self.clock.tick()
        self._check_automatic_card_unlocks(res == "completed")
        if res == "quit":
            self.running = False
        elif res == "missing":
            self._story_missing_timer, self.state = 4.0, "STORY_MODE"
            self._refresh_story_mode_ui()
        else:
            self._init_main_menu()

    # ==========================================================================
    # ВЫБОР УРОВНЕЙ, КОДЫ, АТЛАС, КАРТОЧКИ, ПЕРСОНАЖИ
    # ==========================================================================
    def _open_level_select(self):
        if self.current_world in (5, 6, 7):
            self._open_speedy2_level_select()
            return
        self.state, self.level_page = "LEVEL_SELECT", 0
        self._refresh_level_select_ui()

    def _back_to_world4_select(self):
        self.current_world, self.state, self.level_page = 4, "LEVEL_SELECT", 0
        self._refresh_level_select_ui()

    def _switch_world_level_select(self, world_id: int):
        self.current_world, self.level_page = world_id, 0
        self._refresh_level_select_ui()

    def _refresh_level_select_ui(self):
        total_levels = levels.WORLDS_CONFIG[self.current_world]["total_levels"]
        total_pages = math.ceil(total_levels / self.levels_per_page)
        self.buttons = [Button((16, 9, 110, 40), "< Меню", self.font_body, self._init_main_menu)]
        if self.current_world in extra_worlds.NEW_WORLD_IDS:
            self.buttons.append(Button((134, 9, 104, 40), "< 1–4", self.font_body, self._switch_world_level_select, tag=1))
            for i, wid in enumerate(extra_worlds.NEW_WORLD_IDS):
                self.buttons.append(Button((266 + i * 250, 9, 240, 40), loc.t(f"TAB_WORLD_{wid}"), self.font_sub, self._switch_world_level_select, tag=wid, is_primary=(wid == self.current_world)))
        else:
            for wid in (1, 2, 3, 4):
                self.buttons.append(Button((136 + (wid - 1) * 198, 9, 188, 40), loc.t(f"TAB_WORLD_{wid}"), self.font_sub, self._switch_world_level_select, tag=wid, is_primary=(wid == self.current_world)))
            self.buttons.append(Button((136 + 4 * 198, 9, 132, 40), "Новые >", self.font_sub, self._switch_world_level_select, tag=8))

        start_idx = self.level_page * self.levels_per_page
        grid_x = (INTERNAL_WIDTH - (4 * 290 - 16)) // 2
        for i, lid in enumerate(range(start_idx + 1, min(total_levels, start_idx + self.levels_per_page) + 1)):
            self.buttons.append(Button((grid_x + (i % 4) * 290, 74 + (i // 4) * 80, 274, 66),
                                       f"{lid}. {fit_text_to_bounds(levels.get_level_info(self.current_world, lid)['name'], 16)}",
                                       self.font_sub, self._start_level_from_btn, tag=lid))
        if self.level_page > 0:
            self.buttons.append(Button((grid_x, INTERNAL_HEIGHT - 56, 160, 42), loc.t("BTN_PREV_SECTOR"), self.font_body, self._prev_level_page))
        if self.level_page < total_pages - 1:
            self.buttons.append(Button((grid_x + 4 * 290 - 176, INTERNAL_HEIGHT - 56, 160, 42), loc.t("BTN_NEXT_SECTOR"), self.font_body, self._next_level_page))
        if self.current_world == 4:
            self.buttons.append(Button((INTERNAL_WIDTH - 236, INTERNAL_HEIGHT - 56, 214, 42), "???", self.font_sub, self._start_speedy2_transition, is_primary=True))
        self._level_select_page_info = (self.level_page + 1, total_pages, self.save_mgr.get_collected_count(self.current_world), total_levels)

    def _start_level_from_btn(self, lid: int):
        self._start_level(self.current_world, lid)

    def _prev_level_page(self):
        if self.level_page > 0:
            self.level_page -= 1
            self._refresh_level_select_ui()

    def _next_level_page(self):
        if self.level_page < math.ceil(levels.WORLDS_CONFIG[self.current_world]["total_levels"] / self.levels_per_page) - 1:
            self.level_page += 1
            self._refresh_level_select_ui()

    def _start_speedy2_transition(self):
        self.state, self._speedy2_intro_timer, self._speedy2_channel, self.buttons = "SPEEDY2_INTRO", 0.0, None, []
        p = find_media_path("skrip.mp3")
        if p:
            try:
                self._speedy2_channel = pygame.mixer.Sound(p).play()
            except Exception:
                self._speedy2_channel = None

    def _update_speedy2_intro(self, dt: float):
        self._speedy2_intro_timer += dt
        if (self._speedy2_channel is not None and not self._speedy2_channel.get_busy()) or (self._speedy2_channel is None and self._speedy2_intro_timer >= 1.6):
            self._init_code_input()

    def _skip_speedy2_intro(self):
        if self._speedy2_channel is not None:
            try:
                self._speedy2_channel.stop()
            except Exception:
                pass
        self._init_code_input()

    def _init_code_input(self):
        self.state, self._code_input_text, self._code_input_result, self._code_input_result_timer = "CODE_INPUT", "", "", 0.0
        btn_y = 252 if mobile_controls.IS_MOBILE_MODE else (INTERNAL_HEIGHT // 2 + 28)
        self.buttons = [
            Button((18, 12, 150, 40), "< НАЗАД", self.font_body, self._back_to_world4_select),
            Button((INTERNAL_WIDTH // 2 - 115, btn_y, 230, 48), "ОТПРАВИТЬ", self.font_sub, self._submit_code_input, is_primary=True),
        ]

    def _submit_code_input(self):
        raw = self._code_input_text.strip().lower()
        if raw in ("speedy2", "around", "aroundtheworld"):
            self._init_speedy2_menu()
            return
        result = "err"
        skin_codes = {"blackpeedy": "Black Peedy", "mutant": "Мутант", "updated": "Speedy New", "matrix": "Matrix Speedy"}
        sound_codes = {"winter": {"name": "Снежинка", "desc": "Снежинка. Просто снежинка.", "file": "winter.mp3"}}
        if raw in skin_codes:
            cn = skin_codes[raw]
            if any(c["name"].lower() == cn.lower() for c in self.characters):
                result = "already"
            else:
                fc = next((c for c in self._all_code_chars if c["name"].lower() == cn.lower()), None)
                if fc:
                    self.characters.append(fc)
                    self.save_mgr.unlocked_codes.append(cn)
                    self.save_mgr.save()
                    self.sound_mgr.play("collect")
                    result = "ok"
        elif raw in sound_codes:
            sd = sound_codes[raw]
            if any(s["name"] == sd["name"] for s in self.death_sounds):
                result = "already"
            else:
                self.death_sounds.append(sd)
                self.save_mgr.unlocked_codes.append(sd["name"])
                self.save_mgr.save()
                self.sound_mgr.play_file(sd["file"])
                result = "ok"
        self._code_input_result, self._code_input_result_timer = result, 3.0

    def _init_speedy2_menu(self):
        self.state = "SPEEDY2_MENU"
        bx, by = INTERNAL_WIDTH // 2 - 220, 290
        self.buttons = [
            Button((bx, by, 440, 62), "Зима -- 50 уровней", self.font_sub, self._open_speedy2_level_select, tag=5, is_primary=True, icon="play"),
            Button((bx, by + 80, 440, 62), "Осень -- 50 уровней", self.font_sub, self._open_speedy2_level_select, tag=6, is_primary=True, icon="play"),
            Button((bx, by + 160, 440, 62), "Лето -- 50 уровней", self.font_sub, self._open_speedy2_level_select, tag=7, is_primary=True, icon="play"),
            Button((18, 12, 190, 42), "< Доп. уровни", self.font_body, self._back_to_world4_select),
        ]

    def _unlock_spidey(self):
        if any(c["name"].lower() == "spidey" for c in self.characters):
            return
        self.characters.append({"name": "Spidey", "desc": "Speedy или Spidey?", "sprite": "spidey.png", "code": ""})
        self.save_mgr.unlocked_codes.append("Spidey")
        self.save_mgr.save()
        self.sound_mgr.play("collect")
        self._spidey_notif_timer = 4.0

    def _open_speedy2_level_select(self, world_id: int = None):
        if world_id is not None:
            self.current_world = world_id
        elif self.current_world not in (5, 6, 7):
            self.current_world = 5
        self.state, self.level_page = "SPEEDY2_LEVEL_SELECT", 0
        self._refresh_speedy2_level_select_ui()

    def _switch_world_speedy2(self, world_id: int):
        self.current_world, self.level_page = world_id, 0
        self._refresh_speedy2_level_select_ui()

    def _refresh_speedy2_level_select_ui(self):
        total_levels = levels.WORLDS_CONFIG[self.current_world]["total_levels"]
        total_pages = math.ceil(total_levels / self.levels_per_page)
        sx = (INTERNAL_WIDTH - (3 * 200 + 20)) // 2
        self.buttons = [Button((18, 9, 130, 40), "< Миры", self.font_body, self._init_speedy2_menu)] + [
            Button((sx + i * 210, 9, 200, 40), lbl, self.font_sub, self._switch_world_speedy2, tag=wid, is_primary=(wid == self.current_world))
            for i, (wid, lbl) in enumerate(((5, "Зима"), (6, "Осень"), (7, "Лето")))
        ]
        start_idx, grid_x = self.level_page * self.levels_per_page, (INTERNAL_WIDTH - (4 * 290 - 16)) // 2
        for i, lid in enumerate(range(start_idx + 1, min(total_levels, start_idx + self.levels_per_page) + 1)):
            self.buttons.append(Button((grid_x + (i % 4) * 290, 74 + (i // 4) * 80, 274, 66),
                                       f"{lid}. {fit_text_to_bounds(levels.get_level_info(self.current_world, lid)['name'], 16)}",
                                       self.font_sub, self._start_level_from_btn, tag=lid))
        if self.level_page > 0:
            self.buttons.append(Button((grid_x, INTERNAL_HEIGHT - 56, 160, 42), loc.t("BTN_PREV_SECTOR"), self.font_body, self._prev_speedy2_page))
        if self.level_page < total_pages - 1:
            self.buttons.append(Button((grid_x + 4 * 290 - 176, INTERNAL_HEIGHT - 56, 160, 42), loc.t("BTN_NEXT_SECTOR"), self.font_body, self._next_speedy2_page))
        self._level_select_page_info = (self.level_page + 1, total_pages, self.save_mgr.get_collected_count(self.current_world), total_levels)

    def _prev_speedy2_page(self):
        if self.level_page > 0:
            self.level_page -= 1
            self._refresh_speedy2_level_select_ui()

    def _next_speedy2_page(self):
        if self.level_page < math.ceil(levels.WORLDS_CONFIG[self.current_world]["total_levels"] / self.levels_per_page) - 1:
            self.level_page += 1
            self._refresh_speedy2_level_select_ui()

    def _open_my_map(self):
        self.state, self.map_page, self.selected_item_idx = "MY_MAP", 0, 0
        self._check_automatic_card_unlocks(False)
        self._refresh_my_map_ui()

    def _switch_world_map(self, world_id: int):
        self.current_world, self.map_page, self.selected_item_idx = world_id, 0, 0
        self._refresh_my_map_ui()

    def _refresh_my_map_ui(self):
        total_items = levels.WORLDS_CONFIG[self.current_world]["total_levels"]
        total_pages = math.ceil(total_items / self.map_per_page)
        self.buttons = [Button((16, 9, 102, 40), "< Меню", self.font_body, self._init_main_menu)]
        if self.current_world in extra_worlds.NEW_WORLD_IDS:
            self.buttons.append(Button((126, 9, 92, 40), "< 1–4", self.font_body, self._switch_world_map, tag=1))
            tabs_cfg, cx = [(8, loc.t("TAB_WORLD_8"), 190), (9, loc.t("TAB_WORLD_9"), 190), (10, loc.t("TAB_WORLD_10"), 190)], 226
        else:
            tabs_cfg, cx = [(1, loc.t("TAB_WORLD_1"), 150), (2, loc.t("TAB_WORLD_2"), 184), (3, loc.t("TAB_WORLD_3"), 118), (4, loc.t("TAB_WORLD_4"), 150)], 126
        for wid, wlbl, ww in tabs_cfg:
            self.buttons.append(Button((cx, 9, ww, 40), wlbl, self.font_sub, self._switch_world_map, tag=wid, is_primary=(wid == self.current_world)))
            cx += ww + 8
        if self.current_world not in extra_worlds.NEW_WORLD_IDS:
            self.buttons.append(Button((cx, 9, 114, 40), "Новые >", self.font_body, self._switch_world_map, tag=8))
            cx += 122
        self.buttons.append(Button((cx, 9, 142, 40), "КАРТОЧКИ", self.font_sub, self._open_cards_view, icon="trophy"))
        start_idx = self.map_page * self.map_per_page
        for i, lid in enumerate(range(start_idx + 1, min(total_items, start_idx + self.map_per_page) + 1)):
            self.buttons.append(Button((18 + (i % 4) * 182, 72 + (i // 4) * 72, 172, 60),
                                       f"#{lid:03d} {levels.get_level_info(self.current_world, lid).get('code', '')}",
                                       self.font_body, self._select_item_inspect, tag=lid - 1))
        if self.map_page > 0:
            self.buttons.append(Button((18, INTERNAL_HEIGHT - 56, 148, 40), loc.t("BTN_PREV_PAGE"), self.font_body, self._prev_map_page))
        if self.map_page < total_pages - 1:
            self.buttons.append(Button((18 + 4 * 182 - 158, INTERNAL_HEIGHT - 56, 148, 40), loc.t("BTN_NEXT_PAGE"), self.font_body, self._next_map_page))
        self._map_page_info = (self.map_page + 1, total_pages, self.save_mgr.get_collected_count(self.current_world), total_items)

    def _select_item_inspect(self, idx: int):
        self.selected_item_idx = idx

    def _prev_map_page(self):
        if self.map_page > 0:
            self.map_page -= 1
            self._refresh_my_map_ui()

    def _next_map_page(self):
        if self.map_page < math.ceil(levels.WORLDS_CONFIG[self.current_world]["total_levels"] / self.map_per_page) - 1:
            self.map_page += 1
            self._refresh_my_map_ui()

    def _open_cards_view(self):
        self.state, self.card_page = "CARDS_VIEW", 0
        self._check_automatic_card_unlocks(False)
        self._refresh_cards_ui()

    def _prev_card_page(self):
        if self.card_page > 0:
            self.card_page -= 1
            self._refresh_cards_ui()

    def _next_card_page(self):
        if self.card_page < max(1, math.ceil(len(self.cards) / self.cards_per_page)) - 1:
            self.card_page += 1
            self._refresh_cards_ui()

    def _refresh_cards_ui(self):
        self.buttons = [Button((18, 9, 120, 40), "< Атлас", self.font_body, self._open_my_map)]
        tot_p = max(1, math.ceil(len(self.cards) / self.cards_per_page))
        if self.card_page > 0:
            self.buttons.append(Button((50, INTERNAL_HEIGHT - 56, 150, 40), "< Назад", self.font_body, self._prev_card_page))
        if self.card_page < tot_p - 1:
            self.buttons.append(Button((INTERNAL_WIDTH - 200, INTERNAL_HEIGHT - 56, 150, 40), "Вперёд >", self.font_body, self._next_card_page))

    def _open_character_select(self):
        self.state, self.char_tab, self.char_page, self.death_sound_page = "CHARACTER_SELECT", "SKINS", 0, 0
        for i, ch in enumerate(self.characters):
            if i not in self._char_sprites:
                self._char_sprites[i] = self.asset_mgr.load_character_sprite(ch["sprite"])
        self._refresh_char_ui()

    def _switch_char_tab(self, tab: str):
        self.char_tab = tab
        self._refresh_char_ui()

    def _refresh_char_ui(self):
        self.buttons = [
            Button((18, 10, 114, 40), "< Меню", self.font_body, self._init_main_menu),
            Button((INTERNAL_WIDTH // 2 - 194, 10, 186, 40), "Костюмы", self.font_sub, self._switch_char_tab, tag="SKINS", is_primary=(self.char_tab == "SKINS"), icon="hero"),
            Button((INTERNAL_WIDTH // 2 + 8, 10, 186, 40), "Звуки смерти", self.font_sub, self._switch_char_tab, tag="DEATH_SOUNDS", is_primary=(self.char_tab == "DEATH_SOUNDS"), icon="speaker"),
        ]
        if self.char_tab == "SKINS":
            tot, per_p, page, cb, pcb, ncb = len(self.characters), self.chars_per_page, self.char_page, self._select_character, self._prev_char_page, self._next_char_page
        else:
            tot, per_p, page, cb, pcb, ncb = len(self.death_sounds), self.death_sounds_per_page, self.death_sound_page, self._select_death_sound, self._prev_death_sound_page, self._next_death_sound_page
        si, ei = page * per_p, min(tot, (page + 1) * per_p)
        sx = (INTERNAL_WIDTH - ((ei - si) * 292 - 26)) // 2
        for i, idx in enumerate(range(si, ei)):
            self.buttons.append(Button((sx + i * 292, 82, 266, 430), "", self.font_sub, cb, tag=idx))
        if page > 0:
            self.buttons.append(Button((60, INTERNAL_HEIGHT - 56, 150, 40), "< Назад", self.font_body, pcb))
        if page < max(1, math.ceil(tot / per_p)) - 1:
            self.buttons.append(Button((INTERNAL_WIDTH - 210, INTERNAL_HEIGHT - 56, 150, 40), "Вперёд >", self.font_body, ncb))

    def _select_character(self, idx: int):
        self.save_mgr.selected_character = idx
        cn = self.characters[idx].get("name", "")
        if cn and cn not in self.save_mgr.tried_characters:
            self.save_mgr.tried_characters.append(cn)
        self.save_mgr.save()
        if idx not in self._char_sprites:
            self._char_sprites[idx] = self.asset_mgr.load_character_sprite(self.characters[idx]["sprite"])
        self.asset_mgr.player_img = self.asset_mgr.get_gameplay_sprite(self._char_sprites.get(idx))
        self._refresh_char_ui()
        self._check_automatic_card_unlocks(True)

    def _select_death_sound(self, idx: int):
        self.save_mgr.selected_death_sound = idx
        self.save_mgr.save()
        sf = self.death_sounds[idx].get("file", "") if 0 <= idx < len(self.death_sounds) else ""
        self.sound_mgr.play_file(sf) if sf else self.sound_mgr.play("click")
        self._refresh_char_ui()

    def _prev_char_page(self):
        if self.char_page > 0:
            self.char_page -= 1
            self._refresh_char_ui()

    def _next_char_page(self):
        if self.char_page < max(1, math.ceil(len(self.characters) / self.chars_per_page)) - 1:
            self.char_page += 1
            self._refresh_char_ui()

    def _prev_death_sound_page(self):
        if self.death_sound_page > 0:
            self.death_sound_page -= 1
            self._refresh_char_ui()

    def _next_death_sound_page(self):
        if self.death_sound_page < max(1, math.ceil(len(self.death_sounds) / self.death_sounds_per_page)) - 1:
            self.death_sound_page += 1
            self._refresh_char_ui()

    # ==========================================================================
    # ГЕЙМПЛЕЙ: СОБЫТИЯ, ОБНОВЛЕНИЕ, ОТРИСОВКА
    # ==========================================================================
    def _init_ambient_particles(self):
        self.ambient_particles = [{"x": random.uniform(0, INTERNAL_WIDTH), "y": random.uniform(44, INTERNAL_HEIGHT), "sz": random.choice([2, 4, 4, 6]), "phase": random.uniform(0.0, math.pi * 2)} for _ in range(36)]

    def _update_ambient_particles(self, dt: float):
        w = self.current_world
        for ap in self.ambient_particles:
            ap["phase"] += dt * 3.0
            if w in (1, 8):
                ap["x"] -= 14.0 * dt
            elif w == 2:
                ap["x"] += (math.sin(ap["phase"]) * 28.0 - 14.0) * dt; ap["y"] += 26.0 * dt
            elif w in (3, 9):
                ap["x"] += math.sin(ap["phase"]) * 14.0 * dt; ap["y"] -= 18.0 * dt
            elif w == 4:
                ap["x"] += math.sin(ap["phase"] * 1.5) * 24.0 * dt; ap["y"] -= 52.0 * dt
            elif w == 5:
                ap["x"] += (math.sin(ap["phase"]) * 18.0 - 20.0) * dt; ap["y"] += 48.0 * dt
            elif w == 6:
                ap["x"] += (math.sin(ap["phase"]) * 36.0 - 30.0) * dt; ap["y"] += 38.0 * dt
            else:
                ap["x"] += math.cos(ap["phase"]) * 12.0 * dt; ap["y"] -= 12.0 * dt
            ap["x"] = INTERNAL_WIDTH + 8 if ap["x"] < -10 else (-8 if ap["x"] > INTERNAL_WIDTH + 10 else ap["x"])
            ap["y"] = INTERNAL_HEIGHT + 6 if ap["y"] < 44 else (48 if ap["y"] > INTERNAL_HEIGHT + 10 else ap["y"])

    def _draw_ambient_particles(self):
        pal = {1: [(255, 255, 240), (168, 224, 255)], 2: [(84, 212, 92), (162, 242, 112)], 3: [(255, 244, 178), (255, 255, 255)],
               4: [(255, 114, 42), (255, 206, 68)], 5: [(240, 250, 255), (186, 226, 255)], 6: [(236, 114, 40), (252, 192, 62)],
               7: [(255, 246, 176), (176, 246, 255)], 8: [(52, 232, 112), (176, 255, 198)], 9: [(218, 168, 86), (168, 146, 128)], 10: [(128, 152, 198), (76, 86, 122)]}.get(self.current_world, [(255, 255, 255)])
        for idx, ap in enumerate(self.ambient_particles):
            if self.current_world == 1 and math.sin(ap["phase"]) < -0.2:
                continue
            pygame.draw.rect(self.canvas, pal[idx % len(pal)], (int(ap["x"]), int(ap["y"]), ap["sz"], ap["sz"]))

    def _reset_dynamic_platforms(self):
        if not self.level_data:
            return
        ck = {k["id"] for k in self.level_data.get("keys", []) if k.get("collected")}
        for plat in self.level_data.get("platforms", []):
            if plat.get("type") == "door":
                plat["opened"] = plat.get("door_id") in ck
                continue
            plat["crumbled"], plat["touch_timer"], plat["regen_timer"] = False, 0.0, 0.0

    def _start_level(self, world_id: int, level_id: int):
        self.touch_pad.clear_state()
        self.current_world, self.current_level_id, self.current_seed = world_id, level_id, random.randint(1000, 999999)
        self.level_data = levels.generate_level(world_id, level_id, seed=self.current_seed)
        self.player = Player(self.level_data["start_pos"][0], self.level_data["start_pos"][1], self.asset_mgr)
        self.player.death_sound_file, self.player.vehicle = self.get_current_death_sound_file(), self.level_data.get("vehicle")
        cn = self.characters[self.save_mgr.selected_character].get("name", "") if 0 <= self.save_mgr.selected_character < len(self.characters) else ""
        cl = self.save_mgr.get_char_level(cn) if cn else 1
        self.player.has_dash, self.player.has_revive = cl >= 5, cl >= 10
        self.active_checkpoints = [False] * len(self.level_data["checkpoints"])
        self.particles.clear()
        self._init_ambient_particles()
        self._extra_world_time = self.level_timer = self.respawn_delay = self.shake_timer = self.shake_intensity = 0.0
        self.camera_x, self.camera_y, self.death_count, self.state = max(0.0, self.player.x - 300.0), 0.0, 0, "GAMEPLAY"

    def _open_pause_menu(self):
        self.touch_pad.clear_state()
        self.state = "PAUSE"
        cx, cy = INTERNAL_WIDTH // 2 - 150, 248
        self.buttons = [
            Button((cx, cy, 300, 48), loc.t("BTN_RESUME_EXPEDITION"), self.font_sub, self._resume_game, is_primary=True, icon="play"),
            Button((cx, cy + 62, 300, 48), loc.t("BTN_RESTART_SECTOR"), self.font_body, self._restart_current_level),
            Button((cx, cy + 124, 300, 48), loc.t("BTN_EXPEDITION_LEDGER"), self.font_body, self._open_level_select, icon="map"),
            Button((cx, cy + 186, 300, 48), loc.t("BTN_ABORT_TO_MAIN"), self.font_body, self._init_main_menu, icon="quit"),
        ]

    def _resume_game(self):
        self.touch_pad.clear_state()
        self.state = "GAMEPLAY"

    def _restart_current_level(self):
        self._start_level(self.current_world, self.current_level_id)

    def _trigger_level_complete(self):
        self.touch_pad.clear_state()
        self.state, self.complete_anim_timer = "LEVEL_COMPLETE", 0.0
        self.sound_mgr.play("collect")
        self.save_mgr.collect(self.current_world, self.current_level_id, self.level_timer)
        if 0 <= self.save_mgr.selected_character < len(self.characters):
            cn = self.characters[self.save_mgr.selected_character].get("name", "")
            if cn:
                ol = self.save_mgr.get_char_level(cn)
                self.save_mgr.add_char_xp(cn, 1)
                nl = self.save_mgr.get_char_level(cn)
                if nl > ol:
                    self._char_level_up_notif, self._char_level_up_timer = (cn, nl), 3.5
        self._check_automatic_card_unlocks(False)
        cx, cy = INTERNAL_WIDTH // 2, 576
        if self.current_level_id < levels.WORLDS_CONFIG[self.current_world]["total_levels"]:
            self.buttons = [Button((cx - 264, cy, 250, 48), loc.t("BTN_NEXT_EXPEDITION"), self.font_sub, self._next_level_flow, is_primary=True, icon="play"),
                            Button((cx + 14, cy, 250, 48), loc.t("BTN_EXPEDITION_LEDGER"), self.font_body, self._open_level_select, icon="map")]
        else:
            self.buttons = [Button((cx - 125, cy, 250, 48), loc.t("BTN_EXPEDITION_ARCHIVE"), self.font_sub, self._open_level_select, is_primary=True, icon="trophy")]

    def _next_level_flow(self):
        self._start_level(self.current_world, self.current_level_id + 1) if self.current_level_id < levels.WORLDS_CONFIG[self.current_world]["total_levels"] else self._open_level_select()

    def _get_logical_mouse_pos(self) -> Tuple[int, int]:
        return mobile_controls.screen_to_logical(self.screen, pygame.mouse.get_pos())

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == _APP_BG_EVENT and _APP_BG_EVENT != -1:
                if self.state == "GAMEPLAY":
                    self._open_pause_menu()
                if pygame.mixer.get_init():
                    try:
                        pygame.mixer.music.pause()
                    except Exception:
                        pass
                self.save_mgr.save()
                continue
            if event.type == _APP_FG_EVENT and _APP_FG_EVENT != -1:
                if pygame.mixer.get_init() and self.state != "PAUSE":
                    try:
                        pygame.mixer.music.unpause()
                    except Exception:
                        pass
                continue

            # Мультитач-геймпад в игровом процессе
            if self.state == "GAMEPLAY" and self.player:
                if self.touch_pad.handle_event(event, self.screen, bool(self.player.vehicle), bool(self.player.has_dash)):
                    if self.touch_pad.consume_pause():
                        self._open_pause_menu()
                    elif self.touch_pad.consume_restart():
                        self._restart_current_level()
                    elif self.touch_pad.consume_action() and self.player.in_cannon is not None:
                        self.player.launch_from_cannon(self.particles)
                        self._trigger_shake(0.16, 6.0)
                    continue

            # Экранная клавиатура промокодов на мобильном
            if self.state == "CODE_INPUT" and mobile_controls.IS_MOBILE_MODE:
                tap = mobile_controls.finger_to_logical(self.screen, event.x, event.y) if event.type == pygame.FINGERDOWN else (mobile_controls.screen_to_logical(self.screen, event.pos) if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not mobile_controls.IS_ANDROID) else None)
                if tap is not None:
                    pk = self.osk.handle_tap(tap[0], tap[1])
                    if pk == "BS":
                        self._code_input_text = self._code_input_text[:-1]; self.sound_mgr.play("click"); continue
                    if pk == "OK":
                        self.sound_mgr.play("click"); self._submit_code_input(); continue
                    if pk and len(self._code_input_text) < 32:
                        self._code_input_text += pk.lower(); self.sound_mgr.play("click"); continue

            # Преобразуем тач в клик мыши для всех меню
            if event.type in (pygame.FINGERDOWN, pygame.FINGERUP) and self.state != "GAMEPLAY":
                syn = mobile_controls.touch_to_mouse_event(event, self.screen)
                if syn is not None:
                    event = syn

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = mobile_controls.screen_to_logical(self.screen, event.pos)
                if self.state == "GAMEPLAY" and self.player and not self.player.dead:
                    if pygame.Rect(int(self.player.x - self.camera_x), int(self.player.y - self.camera_y), int(self.player.width), int(self.player.height)).collidepoint((mx, my)):
                        self.sound_mgr.play("boing")
                elif self.state == "MAIN_MENU":
                    if self._menu_speedy_rect.collidepoint((mx, my)):
                        self.sound_mgr.play("boing")
                    if self._menu_title_rect.collidepoint((mx, my)):
                        self._speedy2_title_clicks += 1
                        if self._speedy2_title_clicks >= 10:
                            self._speedy2_title_clicks = 0
                            self._unlock_spidey()

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_F11, pygame.K_f) and self.state != "CODE_INPUT" and not mobile_controls.IS_ANDROID:
                    is_fs = bool(self.screen.get_flags() & pygame.FULLSCREEN)
                    self.screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE) if is_fs else pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                if event.key in mobile_controls.BACK_KEYS:
                    if self.state == "GAMEPLAY": self._open_pause_menu()
                    elif self.state == "PAUSE": self._resume_game()
                    elif self.state == "CARDS_VIEW": self._open_my_map()
                    elif self.state == "SPEEDY2_INTRO": self._skip_speedy2_intro()
                    elif self.state == "SPEEDY2_LEVEL_SELECT": self._init_speedy2_menu()
                    elif self.state in ("SPEEDY2_MENU", "CODE_INPUT"): self._back_to_world4_select()
                    elif self.state in ("LEVEL_SELECT", "MY_MAP", "LEVEL_COMPLETE", "CHARACTER_SELECT", "STORY_MODE"): self._init_main_menu()
                if event.key == pygame.K_SPACE and self.state == "GAMEPLAY" and self.player and self.player.in_cannon is not None:
                    self.player.launch_from_cannon(self.particles); self._trigger_shake(0.16, 6.0)
                if event.key == pygame.K_r and self.state == "GAMEPLAY":
                    self._restart_current_level()
                if self.state == "CARDS_VIEW":
                    if event.key in (pygame.K_LEFT, pygame.K_a): self._prev_card_page()
                    elif event.key in (pygame.K_RIGHT, pygame.K_d): self._next_card_page()
                if self.state == "CHARACTER_SELECT":
                    if event.key in (pygame.K_LEFT, pygame.K_a): self._prev_char_page() if self.char_tab == "SKINS" else self._prev_death_sound_page()
                    elif event.key in (pygame.K_RIGHT, pygame.K_d): self._next_char_page() if self.char_tab == "SKINS" else self._next_death_sound_page()
                if self.state == "CODE_INPUT":
                    if event.key == pygame.K_BACKSPACE: self._code_input_text = self._code_input_text[:-1]
                    elif event.key == pygame.K_RETURN: self._submit_code_input()
                    elif event.unicode and event.unicode.isprintable() and len(self._code_input_text) < 32: self._code_input_text += event.unicode

            if self.state in ("MAIN_MENU", "LEVEL_SELECT", "MY_MAP", "PAUSE", "LEVEL_COMPLETE",
                              "CHARACTER_SELECT", "STORY_MODE", "CARDS_VIEW",
                              "SPEEDY2_MENU", "SPEEDY2_LEVEL_SELECT", "CODE_INPUT"):
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    lpos = mobile_controls.screen_to_logical(self.screen, event.pos)
                    for btn in list(self.buttons):
                        btn.update(lpos, 0.0)
                        if btn.handle_event(event, self.sound_mgr):
                            break
                else:
                    for btn in list(self.buttons):
                        if btn.handle_event(event, self.sound_mgr):
                            break

    def update_gameplay(self, dt: float):
        self.level_timer += dt; self._extra_world_time += dt; self._update_ambient_particles(dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0.0: self.shake_intensity = 0.0
        if self.current_world in (5, 6, 7):
            self.asset_mgr.update_loop_bg(self.current_world, dt)
        if self.player.dead:
            self.respawn_delay += dt
            if self.respawn_delay >= 0.70:
                self.respawn_delay = 0.0; self.death_count += 1; self._reset_dynamic_platforms(); self.player.respawn()

        if self.current_world == 8:
            extra_worlds.matrix_rain.update(dt)
            for plat in self.level_data.get("platforms", []):
                if plat.get("type") == "glitch":
                    cy = float(plat.get("cycle", 3.2))
                    sd = cy * float(plat.get("solid_ratio", 0.65))
                    pt = (self._extra_world_time + float(plat.get("phase", 0.0))) % cy
                    plat["crumbled"], plat["glitch_warn"] = (pt >= sd), ((sd - 0.45) <= pt < sd)

        keys = pygame.key.get_pressed()
        tx, ty = self.touch_pad.get_axes()
        move_axis = max(-1.0, min(1.0, (-1.0 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else 0.0) + (1.0 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0.0) + tx))
        if self.player.vehicle:
            vertical_axis = max(-1.0, min(1.0, (-1.0 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0.0) + (1.0 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0.0) + ty))
            jump_pressed = False
        else:
            vertical_axis = 0.0
            jump_pressed = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP] or self.touch_pad.is_jump_held()

        died_now, impact = self.player.update(dt, move_axis, jump_pressed, self.level_data["platforms"], self.sound_mgr, self.particles, vertical_axis)
        if died_now: self._trigger_shake(0.24, 9.0)
        elif impact > 520.0: self._trigger_shake(0.08, 3.0)

        if self.player.has_dash and not self.player.dead and not self.player.is_dashing and self.player.dash_cooldown <= 0 and self.player.in_cannon is None and not self.player.vehicle and (keys[pygame.K_q] or self.touch_pad.is_dash_held()):
            self.player.perform_dash(self.particles, self.sound_mgr); self._trigger_shake(0.10, 4.0)
        self.player.update_dash(dt)

        if self.current_world == 8 and not self.player.dead and self.player.in_cannon is None:
            pr_p = pygame.Rect(int(self.player.x), int(self.player.y), int(self.player.width), int(self.player.height))
            for bst in self.level_data.get("boosts", []):
                br = pygame.Rect(*[int(v) for v in bst["rect"]])
                if pr_p.colliderect(br) and self.player.vy >= -80.0:
                    self.player.vy, self.player.on_ground = -float(bst.get("force", 780.0)), False
                    self.sound_mgr.play("boing"); self._trigger_shake(0.10, 4.0)
                    for _ in range(10):
                        self.particles.append(Particle(br.centerx, br.top, random.uniform(-110, 110), random.uniform(-220, -60), random.choice([(72, 255, 128), (186, 255, 206), (255, 255, 255)]), 0.35, 5.0, 260.0))

        if self.current_world == 9 and not self.player.dead:
            pr_p = pygame.Rect(int(self.player.x), int(self.player.y), int(self.player.width), int(self.player.height))
            for ki in self.level_data.get("keys", []):
                if not ki.get("collected") and pr_p.colliderect(pygame.Rect(int(ki["pos"][0] - 20), int(ki["pos"][1] - 20), 40, 40)):
                    ki["collected"] = True; self.sound_mgr.play("collect")
                    for plat in self.level_data.get("platforms", []):
                        if plat.get("type") == "door" and plat.get("door_id") == ki["id"]:
                            plat["opened"] = True; dx, dy, dw, dh = plat["rect"]
                            for _ in range(16):
                                self.particles.append(Particle(dx + dw / 2.0, dy + random.uniform(0, dh), random.uniform(-130, 130), random.uniform(-140, 40), random.choice([CLR_AMBER, CLR_AMBER_HI, (255, 255, 255)]), 0.45, 5.0, 320.0))

        for plat in self.level_data.get("platforms", []):
            pt = plat.get("type")
            if pt not in ("ice", "crumble"): continue
            if plat.get("crumbled"):
                plat["regen_timer"] = plat.get("regen_timer", 0.0) + dt
                if plat["regen_timer"] >= 2.2: plat["crumbled"], plat["touch_timer"], plat["regen_timer"] = False, 0.0, 0.0
                continue
            if not self.player.dead and self.player.in_cannon is None:
                px, py, pw, ph = plat["rect"]
                if self.player.x + self.player.width > px + 2.0 and self.player.x < px + pw - 2.0 and abs((self.player.y + self.player.height) - py) <= 6.0:
                    plat["touch_timer"] = plat.get("touch_timer", 0.0) + dt
                    if random.random() < 0.25:
                        self.particles.append(Particle(px + random.uniform(4, max(5, pw - 4)), py + ph, random.uniform(-20, 20), random.uniform(20, 70), (200, 238, 255) if pt == "ice" else CLR_AMBER, 0.35, 4.0, 260.0))
                    if plat["touch_timer"] >= (1.0 if pt == "ice" else 1.15):
                        plat["crumbled"], plat["regen_timer"] = True, 0.0; self.sound_mgr.play("crumble")
                        for _ in range(14):
                            a, s = random.random() * math.pi * 2, 40.0 + random.random() * 160.0
                            self.particles.append(Particle(px + pw / 2.0, py + ph / 2.0, math.cos(a) * s, math.sin(a) * s - 60.0, (210, 240, 255) if pt == "ice" else (188, 134, 82), 0.5, 6.0, 380.0))
                else:
                    plat["touch_timer"] = max(0.0, plat.get("touch_timer", 0.0) - dt * 0.6)

        if not self.player.dead and self.player.in_cannon is None and not self.player.vehicle:
            pr_p = pygame.Rect(int(self.player.x), int(self.player.y), int(self.player.width), int(self.player.height))
            for c in self.level_data.get("cannons", []):
                if pr_p.colliderect(pygame.Rect(int(c["pos"][0] - 28), int(c["pos"][1] - 46), 56, 92)):
                    self.player.enter_cannon(c); break
        if not self.player.dead:
            pr_p = pygame.Rect(int(self.player.x), int(self.player.y), int(self.player.width), int(self.player.height))
            for ic in self.level_data.get("icecreams", []):
                if not ic.get("consumed") and pr_p.colliderect(pygame.Rect(int(ic["pos"][0] - 35), int(ic["pos"][1] - 22), 70, 44)):
                    ic["consumed"] = True
                    if not self.player.icecream_buff:
                        self.player.icecream_buff, self.player.speed, self.player.jump_force = True, self.player.base_speed * 0.6, self.player.base_jump * 1.35
                    self.sound_mgr.play("collect")
        if not self.player.dead and self.player.in_cannon is None:
            pr_p = pygame.Rect(int(self.player.x + 3), int(self.player.y + 3), int(self.player.width - 6), int(self.player.height - 4))
            for haz in self.level_data["hazards"]:
                if pr_p.colliderect(pygame.Rect(*[int(v) for v in haz["rect"]])):
                    self._trigger_shake(0.24, 9.0) if self.player.trigger_death(self.sound_mgr, self.particles) else self._trigger_shake(0.14, 5.0); break
        if not self.player.dead:
            pr_p = pygame.Rect(int(self.player.x), int(self.player.y), int(self.player.width), int(self.player.height))
            for idx, (cx, cy) in enumerate(self.level_data["checkpoints"]):
                if not self.active_checkpoints[idx] and pr_p.colliderect(pygame.Rect(int(cx - 15), int(cy - 20), 40, 60)):
                    self.active_checkpoints[idx], self.player.respawn_pos = True, (cx, cy - 8.0); self.sound_mgr.play("checkpoint")
                    for _ in range(16):
                        self.particles.append(Particle(cx, cy, (random.random() - 0.5) * 120.0, -40.0 - random.random() * 90.0, random.choice([CLR_EMERALD, CLR_AMBER_HI, (255, 255, 255)]), 0.55, 6.0))
            rx, ry = self.level_data["reward_pos"]
            if pr_p.colliderect(pygame.Rect(int(rx - 35), int(ry - 45), 70, 70)):
                self._trigger_level_complete()

        self.camera_x = max(0.0, min(self.camera_x + ((self.player.x - 400.0 + self.player.vx * 0.35) - self.camera_x) * min(1.0, dt * 6.0), max(0.0, self.level_data["total_width"] - INTERNAL_WIDTH)))
        self.particles = [p for p in self.particles if p.update(dt)]

    def draw(self):
        self.canvas.fill(CLR_BG_DARK)
        if self.state == "MAIN_MENU": self._render_main_menu()
        elif self.state == "STORY_MODE": self._render_story_mode()
        elif self.state in ("LEVEL_SELECT", "SPEEDY2_LEVEL_SELECT"): self._render_level_select()
        elif self.state == "MY_MAP": self._render_my_map()
        elif self.state == "CARDS_VIEW": self._render_cards_view()
        elif self.state == "CHARACTER_SELECT": self._render_character_select()
        elif self.state == "GAMEPLAY": self._render_gameplay()
        elif self.state == "PAUSE": self._render_gameplay(); self._render_pause_overlay()
        elif self.state == "LEVEL_COMPLETE": self._render_gameplay(); self._render_level_complete_overlay()
        elif self.state == "SPEEDY2_INTRO": self.canvas.fill((0, 0, 0))
        elif self.state == "CODE_INPUT": self._render_code_input()
        elif self.state == "SPEEDY2_MENU": self._render_speedy2_menu()

        ww, wh = self.screen.get_size()
        if ww <= 0 or wh <= 0:
            return
        sc = min(ww / INTERNAL_WIDTH, wh / INTERNAL_HEIGHT)
        sw, sh = max(1, int(INTERNAL_WIDTH * sc)), max(1, int(INTERNAL_HEIGHT * sc))
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        if ox > 0 or oy > 0:
            self.screen.fill((0, 0, 0))
        self.screen.blit(pygame.transform.scale(self.canvas, (sw, sh)) if (sw != INTERNAL_WIDTH or sh != INTERNAL_HEIGHT) else self.canvas, (ox, oy))
        pygame.display.flip()

    def _draw_cover_button(self, btn: Button):
        r, cov = btn.rect, self.asset_mgr.speedycover_img
        draw_pixel_box(self.canvas, r, bg=(28, 24, 48), outline=CLR_AMBER if btn.hovered else CLR_INK, bevel_hi=CLR_AMBER_HI if btn.hovered else CLR_PANEL_HI, bevel_lo=CLR_PANEL_LO, px=3)
        if cov:
            sc = min((r.width - 12) / cov.get_width(), (r.height - 12) / cov.get_height())
            im = pygame.transform.scale(cov, (max(1, int(cov.get_width() * sc)), max(1, int(cov.get_height() * sc))))
            self.canvas.blit(im, im.get_rect(center=r.center))
        else:
            draw_pixel_text(self.canvas, self.font_body, "SP1", CLR_AMBER, center=r.center)

    def _render_main_menu(self):
        self._draw_pixel_menu_backdrop()
        logo = get_chunky_pixel_title(loc.t("MENU_TITLE_MAIN").upper(), 24, 3, CLR_AMBER_HI, (244, 146, 36), CLR_INK, (18, 12, 34))
        lx, ly = 60, 16
        self.canvas.blit(logo, (lx, ly))
        self._menu_title_rect = pygame.Rect(lx, ly, logo.get_width(), logo.get_height())

        sub_logo = get_chunky_pixel_title("UPDATED EDITION", 11, 2, (255, 252, 232), CLR_AMBER, CLR_INK, (18, 12, 34))
        if sub_logo.get_width() > 354:
            rt = 354 / sub_logo.get_width()
            sub_logo = pygame.transform.scale(sub_logo, (354, max(12, int(sub_logo.get_height() * rt))))
        sub_y = ly + logo.get_height() - 10
        self.canvas.blit(sub_logo, (68 + max(0, (354 - sub_logo.get_width()) // 2), sub_y))

        t_now = time.time()
        for sx, sy, ph in ((lx - 16, ly + 12, 0.0), (lx + 4 + logo.get_width(), ly + 18, 1.8), (lx + 190, ly - 4, 3.4)):
            if math.sin(t_now * 4.5 + ph) > -0.1:
                self.canvas.blit(get_pixel_icon("star", 2, CLR_AMBER, (255, 255, 255)), (sx, sy))

        tag_y = min(156, max(132, sub_y + sub_logo.get_height() + 2))
        draw_pixel_box(self.canvas, pygame.Rect(68, tag_y, 354, 54), bg=(26, 22, 46), bevel_hi=(68, 62, 108), bevel_lo=(16, 14, 30), px=3)
        draw_pixel_text(self.canvas, self.font_sub, loc.t("MENU_BRAND_TAG"), CLR_AMBER, pos=(82, tag_y + 6), max_width=326)
        draw_pixel_text(self.canvas, self.font_body, loc.t("MENU_DESCRIPTION"), CLR_TEXT_MUTED, pos=(82, tag_y + 29), max_width=326)

        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID:
                btn.update(mp, 1.0 / FPS)
            self._draw_cover_button(btn) if btn.tag == "cover" else btn.draw(self.canvas)

        sr = pygame.Rect(486, 36, 688, 616)
        draw_pixel_box(self.canvas, sr, bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_AMBER)
        draw_pixel_text(self.canvas, self.font_sub, "ЖУРНАЛ ЭКСПЕДИЦИИ // МИРЫ", CLR_AMBER_HI, pos=(sr.x + 24, sr.y + 16))
        pygame.draw.rect(self.canvas, CLR_INK, (sr.x + 12, sr.y + 46, sr.w - 24, 3))
        cy = sr.y + 56
        for w_id, wt, tot_l, wd, ac, icn, ic2 in (
            (1, "МИР 1: КОСМОС", 193, "Карта World Journey", CLR_CYAN, "w1_cosmos", (188, 242, 255)),
            (2, "МИР 2: ЗЕЛЕНАЯ ТРОПА", 78, "Джунгли. Словно Рэмбо!", CLR_EMERALD, "w2_jungle", (212, 148, 76)),
            (3, "МИР 3: РАЙ", 50, "Рай... Пейзаж... Speedy...", CLR_AMBER, "w3_heaven", CLR_AMBER_HI),
            (4, "МИР 4: ДОП. УРОВНИ", 20, "Хардкор! Шипы и тайминги.", CLR_ROSE, "w4_hell", (255, 166, 72)),
        ):
            cr = pygame.Rect(sr.x + 20, cy, sr.w - 40, 56)
            draw_pixel_box(self.canvas, cr, bg=CLR_PANEL_ALT, bevel_hi=(50, 46, 80), bevel_lo=(14, 12, 26), px=2, shadow=False)
            sk = pygame.Rect(cr.x + 8, cr.y + 8, 40, 40)
            pygame.draw.rect(self.canvas, CLR_INK, sk); pygame.draw.rect(self.canvas, (18, 16, 32), sk.inflate(-4, -4))
            ic_s = get_pixel_icon(icn, 3, ac, ic2); self.canvas.blit(ic_s, ic_s.get_rect(center=sk.center))
            draw_pixel_text(self.canvas, self.font_sub, wt, CLR_TEXT_PRIMARY, pos=(sk.right + 12, cr.y + 7))
            draw_pixel_text(self.canvas, self.font_body, wd, CLR_TEXT_MUTED, pos=(sk.right + 12, cr.y + 30))
            d = self.save_mgr.get_collected_count(w_id)
            draw_pixel_text(self.canvas, self.font_mono, f"{d}/{tot_l} ({d / tot_l * 100:.0f}%)", ac, right_x=cr.right - 14, top_y=cr.y + 8)
            draw_pixel_progress_bar(self.canvas, (cr.right - 174, cr.y + 31, 160, 14), d / tot_l, ac, tuple(min(255, c + 60) for c in ac), segs=8)
            cy += 61

        nw_w, nw_x = (sr.w - 60) // 3, sr.x + 20
        for w_id, wn, tot_l, ac, icn, ic2 in ((8, "МАТРИЦА", 150, (56, 236, 118), "w8_matrix", (196, 255, 214)), (9, "ЛАБИРИНТ", 150, CLR_AMBER, "w9_labyrinth", CLR_AMBER_HI), (10, "ТЕМНОТА", 150, (164, 198, 255), "w10_darkness", (255, 255, 255))):
            nr = pygame.Rect(nw_x, sr.y + 304, nw_w, 60)
            draw_pixel_box(self.canvas, nr, bg=CLR_PANEL_ALT, bevel_hi=(50, 46, 80), bevel_lo=(14, 12, 26), px=2, shadow=False)
            self.canvas.blit(get_pixel_icon(icn, 2, ac, ic2), (nr.x + 10, nr.y + 10))
            d = self.save_mgr.get_collected_count(w_id)
            draw_pixel_text(self.canvas, self.font_body, wn, CLR_TEXT_PRIMARY, pos=(nr.x + 40, nr.y + 8))
            draw_pixel_text(self.canvas, self.font_mono, f"{d}/{tot_l}", ac, right_x=nr.right - 10, top_y=nr.y + 10)
            draw_pixel_progress_bar(self.canvas, (nr.x + 10, nr.y + 36, nr.w - 20, 12), d / tot_l, ac, tuple(min(255, c + 55) for c in ac), segs=6)
            nw_x += nw_w + 10

        by = sr.y + 374
        pygame.draw.rect(self.canvas, CLR_INK, (sr.x + 12, by, sr.w - 24, 3))
        spx, spy = sr.x + 36, by + 16 + int(math.sin(t_now * 4.0) * 3)
        self.canvas.blit(self.asset_mgr.tileset.get_platform_surface(2, "safe", 64, 16, 1), (spx - 13, by + 62))
        self.canvas.blit(self.asset_mgr.player_img, (spx, spy))
        self._menu_speedy_rect = pygame.Rect(spx, spy, self.asset_mgr.player_img.get_width(), self.asset_mgr.player_img.get_height())
        ta, am = sum(self.save_mgr.get_collected_count(w) for w in (1, 2, 3, 4)), 341
        draw_pixel_text(self.canvas, self.font_sub, f"ОСНОВНЫЕ МИРЫ: {ta} / {am} ({ta / am * 100:.1f}%)", CLR_TEXT_PRIMARY, pos=(sr.x + 114, by + 16))
        draw_pixel_progress_bar(self.canvas, (sr.x + 114, by + 44, 540, 18), ta / am, CLR_EMERALD, (164, 250, 174), segs=15)
        draw_pixel_text(self.canvas, self.font_body, "«Играть» → «Новые >» — ещё 450 уровней!", CLR_TEXT_FAINT, pos=(sr.x + 114, by + 68))

        cd, sd = sum(1 for c in self.cards if self.save_mgr.is_card_unlocked(c["name"])), self.save_mgr.get_story_completed_count()
        ci = [c["name"] for c in self._all_code_chars] + ["Снежинка", "Spidey"]
        cod = sum(1 for nm in ci if nm.lower() in {x.lower() for x in self.save_mgr.unlocked_codes})
        chn = [c["name"] for c in self.characters if c.get("name")]
        chd = sum(1 for n in chn if self.save_mgr.get_char_level(n) >= SaveManager.MAX_CHAR_LEVEL)
        _r = lambda d, m: (d / m) if m > 0 else 1.0
        pct = (_r(ta, am) + _r(cd, len(self.cards)) + _r(sd, story_bridge.TOTAL_MISSIONS) + _r(cod, len(ci)) + _r(chd, len(chn))) * 20.0
        i100 = pct >= 99.99
        tr = pygame.Rect(sr.x + 20, by + 98, sr.w - 40, 124)
        draw_pixel_box(self.canvas, tr, bg=(48, 36, 16) if i100 else CLR_PANEL_ALT, outline=CLR_AMBER if i100 else CLR_INK, bevel_hi=CLR_AMBER_HI if i100 else CLR_CYAN_LO, bevel_lo=CLR_AMBER_LO if i100 else (14, 12, 26), px=3, shadow=False)
        self.canvas.blit(get_pixel_icon("trophy", 4, CLR_AMBER if i100 else CLR_CYAN, CLR_AMBER_HI), (tr.x + 18, tr.y + 18))
        pc = CLR_AMBER_HI if i100 else CLR_CYAN
        draw_pixel_text(self.canvas, self.font_sub, "ПРОХОЖДЕНИЕ НА 100%", CLR_TEXT_PRIMARY, pos=(tr.x + 64, tr.y + 12))
        draw_pixel_text(self.canvas, self.font_head, f"{pct:.1f}%", pc, right_x=tr.right - 18, top_y=tr.y + 10)
        draw_pixel_progress_bar(self.canvas, (tr.x + 64, tr.y + 40, tr.w - 84, 16), pct / 100.0, pc, (255, 255, 240), segs=16)
        draw_pixel_text(self.canvas, self.font_body, f"Ур.: {ta}/{am}  |  Карты: {cd}/{len(self.cards)}  |  Сюжет: {sd}/{story_bridge.TOTAL_MISSIONS}", CLR_TEXT_MUTED, pos=(tr.x + 20, tr.y + 66))
        draw_pixel_text(self.canvas, self.font_body, f"Коды: {cod}/{len(ci)}  |  Персонажи Lv.10: {chd}/{len(chn)}", CLR_TEXT_MUTED, pos=(tr.x + 20, tr.y + 90))
        if i100: draw_pixel_text(self.canvas, self.font_body, "100% ЗАВЕРШЕНО!", CLR_AMBER_HI, right_x=tr.right - 18, top_y=tr.y + 90)
        if self._spidey_notif_timer > 0:
            bx_n = pygame.Rect(INTERNAL_WIDTH - 340, INTERNAL_HEIGHT - 112, 320, 46)
            draw_pixel_box(self.canvas, bx_n, bg=(26, 62, 36), bevel_hi=CLR_EMERALD, bevel_lo=(16, 36, 22), px=3)
            draw_pixel_text(self.canvas, self.font_sub, "НОВЫЙ ПЕРСОНАЖ: SPIDEY!", (196, 255, 206), center=bx_n.center)

    def _render_story_mode(self):
        self._draw_pixel_menu_backdrop()
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 64))
        pygame.draw.rect(self.canvas, CLR_INK, (0, 61, INTERNAL_WIDTH, 3))
        t = get_chunky_pixel_title("STORY MODE", 16, 2, CLR_AMBER_HI, CLR_AMBER)
        self.canvas.blit(t, t.get_rect(centerx=INTERNAL_WIDTH // 2, centery=32))
        cm, mm, cp = self.save_mgr.story_mission, self.save_mgr.story_max_mission, self.save_mgr.story_completed
        dc, tm = self.save_mgr.get_story_completed_count(), story_bridge.TOTAL_MISSIONS
        draw_pixel_text(self.canvas, self.font_mono, f"ПРОГРЕСС: {dc}/{tm}" + ("  [ПРОЙДЕНО!]" if cp else ""), CLR_EMERALD if cp else CLR_AMBER_HI, right_x=INTERNAL_WIDTH - 22, top_y=21)
        lp = pygame.Rect(34, 86, 370, 560)
        draw_pixel_box(self.canvas, lp, bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_AMBER)
        draw_pixel_text(self.canvas, self.font_mono, "СЮЖЕТНАЯ КАМПАНИЯ // 19 МИССИЙ", CLR_CYAN, pos=(lp.x + 22, lp.y + 20))
        pygame.draw.rect(self.canvas, CLR_INK, (lp.x + 16, lp.y + 48, lp.w - 32, 3))
        pb = pygame.Rect(lp.x + 22, lp.y + 66, lp.w - 44, 118)
        draw_pixel_box(self.canvas, pb, bg=(0, 0, 0), bevel_hi=(56, 52, 86), bevel_lo=CLR_INK, px=2, shadow=False)
        sp = pygame.transform.scale(self.asset_mgr.player_img, (58, 74))
        self.canvas.blit(sp, sp.get_rect(center=(pb.centerx, pb.centery + int(math.sin(time.time() * 3.5) * 4))))
        draw_pixel_text(self.canvas, self.font_body, "ТЕКУЩАЯ МИССИЯ:", CLR_TEXT_FAINT, pos=(lp.x + 22, lp.y + 198))
        draw_pixel_text(self.canvas, self.font_sub, self.story_missions.get(cm, {}).get("title", f"Миссия {cm}"), CLR_AMBER_HI, pos=(lp.x + 22, lp.y + 220), max_width=lp.w - 44)
        draw_pixel_progress_bar(self.canvas, (lp.x + 22, lp.y + 258, lp.w - 44, 18), dc / tm, CLR_EMERALD if cp else CLR_AMBER, (176, 255, 196) if cp else CLR_AMBER_HI, segs=19)
        draw_pixel_text(self.canvas, self.font_mono, f"Открыто: {mm}/{tm}   |   {int(dc / tm * 100)}%", CLR_TEXT_MUTED, pos=(lp.x + 22, lp.y + 286))
        pygame.draw.rect(self.canvas, CLR_INK, (lp.x + 16, lp.y + 464, lp.w - 32, 3))
        draw_pixel_text(self.canvas, self.font_body, "Пауза: «II» / Back" if mobile_controls.IS_MOBILE_MODE else "ESC — пауза  |  F11 — полный экран", CLR_TEXT_MUTED, center=(lp.centerx, lp.y + 498))

        rp = pygame.Rect(422, 86, 824, 560)
        draw_pixel_box(self.canvas, rp, bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_CYAN)
        draw_pixel_text(self.canvas, self.font_sub, "ВЫБОР МИССИИ (ОТКРЫТЫЕ)", CLR_TEXT_PRIMARY, pos=(rp.x + 20, rp.y + 20))
        pygame.draw.rect(self.canvas, CLR_INK, (rp.x + 16, rp.y + 48, rp.w - 32, 3))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            cb = bg = sub = badge = None
            if btn.callback == self._start_story_mission:
                mid = int(btn.tag)
                if mid > mm: sub, bg, badge = "Закрыто", (22, 20, 32), "lock"
                elif mid == cm:
                    d = cp or mid < mm
                    sub, cb, bg, badge = ("Пройдена • Тек." if d else "Текущая"), CLR_AMBER, ((88, 66, 32) if btn.hovered else (68, 50, 26)), ("check" if d else None)
                elif cp or mid < mm:
                    sub, bg, cb, badge = "Пройдена", ((36, 92, 56) if btn.hovered else (24, 62, 40)), (CLR_EMERALD if btn.hovered else CLR_INK), "check"
            btn.draw(self.canvas, custom_border=cb, custom_bg=bg, sub_label=sub, badge_icon=badge)
        if self._story_missing_timer > 0:
            bx_m = pygame.Rect(INTERNAL_WIDTH // 2 - 280, INTERNAL_HEIGHT - 64, 560, 44)
            draw_pixel_box(self.canvas, bx_m, bg=(76, 22, 32), outline=CLR_ROSE, bevel_hi=(255, 134, 146), px=3)
            draw_pixel_text(self.canvas, self.font_sub, "Файл story/full_story.py не найден!", (255, 224, 228), center=bx_m.center)

    def _wrap_text(self, text: str, font: pygame.font.Font, max_w: int) -> List[str]:
        lines, cur = [], ""
        for w in text.split():
            test = (cur + " " + w).strip()
            if font.size(test)[0] <= max_w: cur = test
            else:
                if cur: lines.append(cur)
                cur = w
        if cur: lines.append(cur)
        return lines

    def _render_character_select(self):
        self._draw_pixel_menu_backdrop()
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 62)); pygame.draw.rect(self.canvas, CLR_INK, (0, 59, INTERNAL_WIDTH, 3))
        mp, cw, ch_h, cy = self._get_logical_mouse_pos(), 266, 430, 82
        if self.char_tab == "SKINS":
            si, tot = self.save_mgr.selected_character, len(self.characters)
            draw_pixel_text(self.canvas, self.font_body, f"Стр. {self.char_page + 1}/{max(1, math.ceil(tot / self.chars_per_page))} | Скинов: {tot}", CLR_AMBER_HI, right_x=INTERNAL_WIDTH - 18, top_y=21)
            for btn, idx in zip([b for b in self.buttons if b.callback == self._select_character], range(self.char_page * self.chars_per_page, min(tot, (self.char_page + 1) * self.chars_per_page))):
                ch, is_s, cx = self.characters[idx], (idx == si), btn.rect.x
                if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
                draw_pixel_box(self.canvas, btn.rect, bg=(52, 38, 22) if is_s else ((46, 42, 76) if btn.hovered else CLR_PANEL), outline=CLR_AMBER if is_s else CLR_INK, bevel_hi=CLR_AMBER_HI if is_s else (CLR_CYAN if btn.hovered else CLR_PANEL_HI), bevel_lo=CLR_AMBER_LO if is_s else CLR_PANEL_LO, px=3, rivets=True, stripe_top=CLR_AMBER if is_s else None)
                pb = pygame.Rect(cx + 18, cy + 20, cw - 36, 152)
                draw_pixel_box(self.canvas, pb, bg=CLR_PANEL_ALT, bevel_hi=(48, 44, 76), bevel_lo=(12, 10, 22), px=2, shadow=False)
                spr = self._char_sprites.get(idx)
                if spr:
                    sf = min((pb.w - 24) / spr.get_width(), (pb.h - 24) / spr.get_height())
                    big = pygame.transform.scale(spr, (max(1, int(spr.get_width() * sf)), max(1, int(spr.get_height() * sf))))
                    self.canvas.blit(big, big.get_rect(center=(pb.centerx, pb.centery + (int(math.sin(time.time() * 4.0) * 4) if is_s else 0))))
                draw_pixel_text(self.canvas, self.font_mono, "[ ВЫБРАН ]" if is_s else "ВЫБРАТЬ", CLR_AMBER_HI if is_s else (CLR_CYAN if btn.hovered else CLR_TEXT_FAINT), center=(pb.centerx, pb.bottom + 15))
                pygame.draw.rect(self.canvas, CLR_INK, (cx + 14, cy + 198, cw - 28, 3))
                draw_pixel_text(self.canvas, self.font_sub, fit_text_to_bounds(ch["name"], 19), CLR_AMBER_HI if is_s else CLR_TEXT_PRIMARY, center=(cx + cw // 2, cy + 216))
                dy = cy + 236
                for dl in self._wrap_text(ch.get("desc", ""), self.font_body, cw - 30)[:3]: draw_pixel_text(self.canvas, self.font_body, dl, CLR_TEXT_MUTED, center=(cx + cw // 2, dy)); dy += 20
                cn = ch.get("name", "")
                lvl, xpc, xpm, is_m, div_y = self.save_mgr.get_char_level(cn), self.save_mgr.xp_in_current_level(cn), SaveManager.XP_PER_LEVEL, self.save_mgr.get_char_level(cn) >= SaveManager.MAX_CHAR_LEVEL, cy + ch_h - 114
                pygame.draw.rect(self.canvas, CLR_INK, (cx + 14, div_y, cw - 28, 3))
                draw_pixel_text(self.canvas, self.font_head, f"LV.{lvl}", CLR_AMBER_HI if is_m else CLR_CYAN, pos=(cx + 16, div_y + 10))
                draw_pixel_text(self.canvas, self.font_mono, "MAX!" if is_m else f"{xpc}/{xpm} XP", CLR_AMBER if is_m else CLR_TEXT_MUTED, right_x=cx + cw - 16, top_y=div_y + 16)
                draw_pixel_progress_bar(self.canvas, (cx + 16, div_y + 42, cw - 32, 16), 1.0 if is_m else xpc / max(1, xpm), CLR_AMBER if is_m else CLR_CYAN, CLR_AMBER_HI if is_m else (196, 246, 255), segs=xpm)
                ay = div_y + 66
                if lvl >= 5: self.canvas.blit(get_pixel_icon("bolt", 2, CLR_CYAN), (cx + 20, ay)); draw_pixel_text(self.canvas, self.font_body, "[Q] DASH", CLR_CYAN, pos=(cx + 40, ay)); ay += 20
                if lvl >= 10: self.canvas.blit(get_pixel_icon("heart", 2, CLR_AMBER), (cx + 20, ay)); draw_pixel_text(self.canvas, self.font_body, "REVIVE (1x)", CLR_AMBER_HI, pos=(cx + 40, ay))
        else:
            si, tot = self.save_mgr.selected_death_sound, len(self.death_sounds)
            draw_pixel_text(self.canvas, self.font_body, f"Стр. {self.death_sound_page + 1}/{max(1, math.ceil(tot / self.death_sounds_per_page))} | Звуков: {tot}", CLR_AMBER_HI, right_x=INTERNAL_WIDTH - 18, top_y=21)
            for btn, idx in zip([b for b in self.buttons if b.callback == self._select_death_sound], range(self.death_sound_page * self.death_sounds_per_page, min(tot, (self.death_sound_page + 1) * self.death_sounds_per_page))):
                snd, is_s, cx = self.death_sounds[idx], (idx == si), btn.rect.x
                if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
                draw_pixel_box(self.canvas, btn.rect, bg=(52, 38, 22) if is_s else ((46, 42, 76) if btn.hovered else CLR_PANEL), outline=CLR_AMBER if is_s else CLR_INK, bevel_hi=CLR_AMBER_HI if is_s else (CLR_CYAN if btn.hovered else CLR_PANEL_HI), bevel_lo=CLR_AMBER_LO if is_s else CLR_PANEL_LO, px=3, rivets=True, stripe_top=CLR_AMBER if is_s else None)
                pb = pygame.Rect(cx + 18, cy + 20, cw - 36, 152)
                draw_pixel_box(self.canvas, pb, bg=CLR_PANEL_ALT, bevel_hi=(48, 44, 76), bevel_lo=(12, 10, 22), px=2, shadow=False)
                ic = get_pixel_icon("mute" if not snd.get("file") else "speaker", 8, CLR_AMBER if is_s else (CLR_TEXT_MUTED if not snd.get("file") else (CLR_CYAN if btn.hovered else CLR_TEXT_PRIMARY)), CLR_ROSE)
                self.canvas.blit(ic, ic.get_rect(center=(pb.centerx, pb.centery - 10)))
                draw_pixel_text(self.canvas, self.font_mono, "ТИШИНА" if not snd.get("file") else ("[>] ПРОСЛУШАТЬ" if btn.hovered else "ЗВУК СМЕРТИ"), CLR_AMBER_HI if btn.hovered else CLR_TEXT_FAINT, center=(pb.centerx, pb.bottom - 20))
                draw_pixel_text(self.canvas, self.font_mono, "[ ВЫБРАН ]" if is_s else "ВЫБРАТЬ", CLR_AMBER_HI if is_s else (CLR_CYAN if btn.hovered else CLR_TEXT_FAINT), center=(pb.centerx, pb.bottom + 15))
                pygame.draw.rect(self.canvas, CLR_INK, (cx + 14, cy + 198, cw - 28, 3))
                draw_pixel_text(self.canvas, self.font_sub, fit_text_to_bounds(snd["name"], 19), CLR_AMBER_HI if is_s else CLR_TEXT_PRIMARY, center=(cx + cw // 2, cy + 216))
                dy = cy + 240
                for dl in self._wrap_text(snd.get("desc", ""), self.font_body, cw - 30)[:4]: draw_pixel_text(self.canvas, self.font_body, dl, CLR_TEXT_MUTED, center=(cx + cw // 2, dy)); dy += 20
        for btn in self.buttons:
            if btn.callback not in (self._select_character, self._select_death_sound):
                if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
                btn.draw(self.canvas)

    def _render_level_select(self):
        self.canvas.blit(self.asset_mgr.get_bg(self.current_world), (0, 0))
        v = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA); v.fill((10, 8, 22, 110)); self.canvas.blit(v, (0, 0))
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 60)); pygame.draw.rect(self.canvas, CLR_INK, (0, 57, INTERNAL_WIDTH, 3))
        cfg, done = levels.WORLDS_CONFIG[self.current_world], self.save_mgr.get_collected_count(self.current_world)
        cp, tp, _, _ = getattr(self, "_level_select_page_info", (1, 1, done, cfg["total_levels"]))
        draw_pixel_text(self.canvas, self.font_mono, f"{done}/{cfg['total_levels']} | Стр.{cp}/{tp}", CLR_AMBER_HI, right_x=INTERNAL_WIDTH - 16, top_y=20)
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            cb = bg = sub = badge = None
            if btn.callback == self._start_level_from_btn:
                ok = self.save_mgr.is_collected(self.current_world, btn.tag)
                sub = loc.t("LVL_STATUS_CATALOGED") if ok else loc.t("LVL_STATUS_UNEXPLORED")
                bg, cb, badge = ((36, 92, 56) if btn.hovered else (24, 64, 40), CLR_EMERALD if btn.hovered else CLR_INK, "check") if ok else ((52, 48, 86) if btn.hovered else CLR_PANEL, CLR_AMBER if btn.hovered else CLR_INK, None)
            btn.draw(self.canvas, custom_border=cb, custom_bg=bg, sub_label=sub, badge_icon=badge)

    def _render_my_map(self):
        self.canvas.blit(self.asset_mgr.get_bg(self.current_world), (0, 0))
        v = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA); v.fill((10, 8, 22, 120)); self.canvas.blit(v, (0, 0))
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 60)); pygame.draw.rect(self.canvas, CLR_INK, (0, 57, INTERNAL_WIDTH, 3))
        cfg, done = levels.WORLDS_CONFIG[self.current_world], self.save_mgr.get_collected_count(self.current_world)
        tot, w_name = cfg["total_levels"], loc.t(cfg["name_key"])
        draw_pixel_text(self.canvas, self.font_mono, f"{done}/{tot} ({done / tot * 100:.0f}%)", CLR_AMBER_HI, right_x=INTERNAL_WIDTH - 16, top_y=20)
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            cb = bg = sub = badge = None
            if btn.callback == self._select_item_inspect:
                lid = btn.tag + 1; ok = self.save_mgr.is_collected(self.current_world, lid)
                sub = fit_text_to_bounds(levels.get_level_info(self.current_world, lid)["name"], 14)
                cb, bg, badge = (CLR_AMBER, (68, 50, 26), None) if btn.tag == self.selected_item_idx else ((None, (24, 62, 40), "check") if ok else (None, CLR_PANEL, None))
            btn.draw(self.canvas, custom_border=cb, custom_bg=bg, sub_label=sub, badge_icon=badge)
        dr = pygame.Rect(758, 70, 504, INTERNAL_HEIGHT - 86)
        draw_pixel_box(self.canvas, dr, bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_AMBER)
        sl = self.selected_item_idx + 1; ok = self.save_mgr.is_collected(self.current_world, sl); info = levels.get_level_info(self.current_world, sl)
        draw_pixel_text(self.canvas, self.font_mono, loc.t("DOSSIER_HEADER", world_name=w_name, lid=sl), CLR_AMBER_HI, pos=(dr.x + 20, dr.y + 18))
        pygame.draw.rect(self.canvas, CLR_INK, (dr.x + 12, dr.y + 44, dr.w - 24, 3))
        draw_pixel_text(self.canvas, self.font_head, fit_text_to_bounds(info["name"], 22), CLR_TEXT_PRIMARY, pos=(dr.x + 20, dr.y + 56))
        draw_pixel_text(self.canvas, self.font_body, loc.t("DOSSIER_ASSIGNED_SECTOR", lid=sl), CLR_TEXT_MUTED, pos=(dr.x + 20, dr.y + 88))
        sb = pygame.Rect(dr.x + 20, dr.y + 116, dr.w - 40, 224)
        draw_pixel_box(self.canvas, sb, bg=CLR_PANEL_ALT, bevel_hi=(48, 44, 78), bevel_lo=(10, 8, 20), px=2, shadow=False)
        if self.current_world == 1: draw_country_silhouette(self.canvas, info["silhouette"], sb, ok, 255, time.time() * 3.0)
        else:
            ri = self.asset_mgr.get_reward_image(self.current_world)
            if ri is not None:
                sc = pygame.transform.scale(ri, (128, 128)); (sc.set_alpha(70) if not ok else None); self.canvas.blit(sc, sc.get_rect(center=sb.center))
        sy = sb.bottom + 20
        if ok:
            bt = self.save_mgr.best_times.get(f"{self.current_world}_{sl}")
            draw_pixel_text(self.canvas, self.font_sub, loc.t("DOSSIER_STATUS_CATALOGED"), CLR_EMERALD, pos=(dr.x + 20, sy))
            draw_pixel_text(self.canvas, self.font_mono, loc.t("DOSSIER_RECORD_TIME", time=bt) if bt else loc.t("DOSSIER_RECORD_UNTRACKED"), CLR_TEXT_MUTED, pos=(dr.x + 20, sy + 30))
        else:
            draw_pixel_text(self.canvas, self.font_sub, loc.t("DOSSIER_STATUS_UNEXPLORED"), CLR_ROSE, pos=(dr.x + 20, sy))
            draw_pixel_text(self.canvas, self.font_body, loc.t("DOSSIER_HINT_UNEXPLORED"), CLR_TEXT_FAINT, pos=(dr.x + 20, sy + 30))
        draw_pixel_text(self.canvas, self.font_mono, loc.t("DOSSIER_COORDINATES", lid=sl, world_id=self.current_world), CLR_TEXT_FAINT, pos=(dr.x + 20, dr.bottom - 30))

    def _render_cards_view(self):
        self.canvas.fill((18, 16, 32))
        for y in range(60, INTERNAL_HEIGHT, 32):
            for x in range(0, INTERNAL_WIDTH, 32):
                if ((x // 32) + (y // 32)) % 2 == 0: pygame.draw.rect(self.canvas, (22, 20, 38), (x, y, 32, 32))
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 60)); pygame.draw.rect(self.canvas, CLR_INK, (0, 57, INTERNAL_WIDTH, 3))
        t = get_chunky_pixel_title("КАРТОЧКИ", 15, 2, CLR_AMBER_HI, CLR_AMBER); self.canvas.blit(t, t.get_rect(centerx=INTERNAL_WIDTH // 2, centery=30))
        un, tot = sum(1 for c in self.cards if self.save_mgr.is_card_unlocked(c["name"])), len(self.cards)
        draw_pixel_text(self.canvas, self.font_mono, f"Стр.{self.card_page + 1}/{max(1, math.ceil(tot / self.cards_per_page))} | Открыто: {un}/{tot}", CLR_EMERALD if un == tot else CLR_TEXT_MUTED, right_x=INTERNAL_WIDTH - 22, top_y=20)
        pc = self.cards[self.card_page * self.cards_per_page:min(tot, (self.card_page + 1) * self.cards_per_page)]
        sx = (INTERNAL_WIDTH - (len(pc) * 364 + max(0, len(pc) - 1) * 34)) // 2
        for i, card in enumerate(pc):
            cx, ok = sx + i * 398, self.save_mgr.is_card_unlocked(card["name"])
            draw_pixel_box(self.canvas, pygame.Rect(cx, 94, 364, 496), bg=CLR_PANEL if ok else (26, 26, 36), outline=CLR_AMBER if ok else CLR_INK, bevel_hi=CLR_AMBER_HI if ok else (68, 68, 86), bevel_lo=CLR_AMBER_LO if ok else (16, 16, 24), px=3, rivets=True, stripe_top=CLR_AMBER if ok else (76, 76, 94))
            if ok: draw_pixel_text(self.canvas, self.font_mono, "[ ПОЛУЧЕНО ]", CLR_EMERALD, pos=(cx + 22, 112))
            else: self.canvas.blit(get_pixel_icon("lock", 2, (144, 144, 168), (92, 92, 114)), (cx + 22, 114)); draw_pixel_text(self.canvas, self.font_mono, "[ ЗАКРЫТО ]", (148, 148, 168), pos=(cx + 46, 112))
            ar = pygame.Rect(cx + 20, 140, 324, 204); draw_pixel_box(self.canvas, ar, bg=CLR_INK, px=2, shadow=False)
            self.canvas.blit(pygame.transform.scale(self.asset_mgr.get_card_art(card.get("image", ""), card["name"], ok), (316, 196)), (ar.x + 4, ar.y + 4))
            draw_pixel_text(self.canvas, self.font_head, card["name"], CLR_AMBER_HI if ok else (168, 168, 184), pos=(cx + 22, 360), max_width=320)
            pygame.draw.rect(self.canvas, CLR_INK, (cx + 20, 396, 324, 3))
            dy = 414
            if ok:
                for dl in self._wrap_text(card.get("desc", ""), self.font_sub, 320)[:4]: draw_pixel_text(self.canvas, self.font_sub, dl, CLR_TEXT_MUTED, pos=(cx + 22, dy)); dy += 24
            else: draw_pixel_text(self.canvas, self.font_sub, "(Описание скрыто)", CLR_TEXT_FAINT, pos=(cx + 22, dy))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            btn.draw(self.canvas)

    def _render_code_input(self):
        draw_dithered_sky(self.canvas, [(14, 12, 28), (22, 20, 44), (30, 26, 62), (20, 18, 38)], INTERNAL_HEIGHT)
        panel_y = 82 if mobile_controls.IS_MOBILE_MODE else (INTERNAL_HEIGHT // 2 - 154)
        panel = pygame.Rect(INTERNAL_WIDTH // 2 - 270, panel_y, 540, 290)
        draw_pixel_box(self.canvas, panel, bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_CYAN)
        t = get_chunky_pixel_title("ВВЕДИ КОД", 16, 2, CLR_CYAN, (132, 234, 255)); self.canvas.blit(t, t.get_rect(center=(INTERNAL_WIDTH // 2, panel.y + 46)))
        box = pygame.Rect(INTERNAL_WIDTH // 2 - 210, panel.y + 96, 420, 52)
        draw_pixel_box(self.canvas, box, bg=CLR_PANEL_ALT, bevel_hi=CLR_CYAN_LO, bevel_lo=CLR_INK, px=3, shadow=False)
        draw_pixel_text(self.canvas, self.font_head, self._code_input_text + ("_" if int(time.time() * 3) % 2 == 0 else ""), CLR_AMBER_HI, midleft=(box.x + 16, box.centery))
        if self._code_input_result:
            msg, col = ("[OK] РАЗБЛОКИРОВАНО!", CLR_EMERALD) if self._code_input_result == "ok" else (("УЖЕ РАЗБЛОКИРОВАНО.", CLR_AMBER) if self._code_input_result == "already" else ("НЕВЕРНЫЙ КОД.", CLR_ROSE))
            draw_pixel_text(self.canvas, self.font_sub, msg, col, center=(INTERNAL_WIDTH // 2, panel.bottom - 26))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            btn.draw(self.canvas)
        if mobile_controls.IS_MOBILE_MODE:
            self.osk.draw(self.canvas)

    def _render_speedy2_menu(self):
        draw_dithered_sky(self.canvas, [(16, 22, 46), (26, 36, 72), (38, 52, 98), (22, 30, 58)], INTERNAL_HEIGHT)
        t = get_chunky_pixel_title("SPEEDY 2: AROUND THE WORLD", 16, 2, CLR_AMBER_HI, (244, 146, 36)); self.canvas.blit(t, t.get_rect(center=(INTERNAL_WIDTH // 2, 128)))
        draw_pixel_text(self.canvas, self.font_sub, "By Hyker Games и другие!", CLR_AMBER, center=(INTERNAL_WIDTH // 2, 182))
        draw_pixel_text(self.canvas, self.font_body, "Выберите сезонный мир", CLR_TEXT_MUTED, center=(INTERNAL_WIDTH // 2, 214))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            btn.draw(self.canvas)

    def _render_gameplay(self):
        mag = (self.shake_intensity * (self.shake_timer / 0.25)) if self.shake_timer > 0.0 else 0.0
        cx, cy = self.camera_x + (random.uniform(-mag, mag) if mag > 0 else 0.0), self.camera_y + (random.uniform(-mag, mag) if mag > 0 else 0.0)
        bg = self.asset_mgr.get_bg(self.current_world); bo = int(-cx * 0.20) % INTERNAL_WIDTH
        self.canvas.blit(bg, (bo, 0)); self.canvas.blit(bg, (bo - INTERNAL_WIDTH if bo > 0 else bo + INTERNAL_WIDTH, 0))
        if self.current_world == 8: extra_worlds.matrix_rain.draw(self.canvas, cx)
        self._draw_ambient_particles()
        vl, vr = cx - 140, cx + INTERNAL_WIDTH + 140
        for pi, plat in enumerate(self.level_data["platforms"]):
            if plat.get("opened"): continue
            px, py, pw, ph = plat["rect"]
            if px + pw < vl or px > vr: continue
            pt = plat.get("type", "normal")
            if pt == "glitch" and plat.get("crumbled"):
                gx, gy, gw, gh = int(px - cx), int(py - cy), int(pw), int(ph)
                pygame.draw.rect(self.canvas, (22, 118, 56), (gx, gy, gw, gh), 2)
                for dx in range(gx + 6, gx + gw - 6, 16): pygame.draw.rect(self.canvas, (38, 178, 86), (dx, gy + 2, 8, 2))
                continue
            if plat.get("crumbled"): continue
            if pt == "door":
                dx, dy, dw, dh = int(px - cx), int(py - cy), int(pw), int(ph)
                pygame.draw.rect(self.canvas, (18, 14, 22), (dx, dy, dw, dh)); pygame.draw.rect(self.canvas, (112, 88, 62), (dx + 3, dy + 3, dw - 6, dh - 6))
                for by in range(dy + 10, dy + dh - 10, 18): pygame.draw.rect(self.canvas, (28, 24, 34), (dx + 4, by, dw - 8, 6))
                pygame.draw.rect(self.canvas, CLR_AMBER, (dx + dw // 2 - 5, dy + dh // 2 - 7, 10, 14)); pygame.draw.rect(self.canvas, CLR_INK, (dx + dw // 2 - 2, dy + dh // 2 - 3, 4, 6))
                continue
            if pt == "glitch" and plat.get("glitch_warn") and int(time.time() * 18) % 2 == 0: continue
            tt = plat.get("touch_timer", 0.0)
            cr = min(3, 1 + int(tt * 2.5)) if (pt in ("ice", "crumble") and tt > 0.08) else 0
            jx = int(math.sin(time.time() * 55.0 + pi) * 2.5) if (pt in ("ice", "crumble") and tt > 0.08) else 0
            self.canvas.blit(self.asset_mgr.tileset.get_platform_surface(self.current_world, pt, int(pw), int(ph), pi, cr), (int(px - cx) + jx, int(py - cy)))
        for haz in self.level_data["hazards"]:
            hx, hy, hw, hh = haz["rect"]
            if hx + hw < vl or hx > vr: continue
            sx, sy = int(hx - cx), int(hy - cy)
            if haz.get("subtype") == "gap": self.canvas.blit(self.asset_mgr.tileset.get_platform_surface(self.current_world, "normal", int(hw) + 32, 26, 2), (sx - 16, sy + int(hh) - 2))
            self.canvas.blit(self.asset_mgr.tileset.get_spike_surface(self.current_world, int(hw), int(hh), haz.get("dir") == "down"), (sx, sy))
        for b in self.level_data.get("boosts", []):
            bx, by, bw, bh = b["rect"]
            if bx + bw >= vl and bx <= vr:
                sx, sy = int(bx - cx), int(by - cy)
                pygame.draw.rect(self.canvas, (6, 22, 12), (sx - 2, sy - 2, int(bw) + 4, int(bh) + 4))
                pygame.draw.rect(self.canvas, (44, 255 if int(time.time() * 10) % 2 == 0 else 190, 112), (sx, sy, int(bw), int(bh)))
                pygame.draw.rect(self.canvas, (196, 255, 214), (sx + 4, sy + 2, int(bw) - 8, 3))
        ks = extra_worlds.get_key_sprite()
        for ki in self.level_data.get("keys", []):
            if not ki.get("collected") and vl <= ki["pos"][0] <= vr:
                self.canvas.blit(ks, ks.get_rect(center=(int(ki["pos"][0] - cx), int(ki["pos"][1] - cy) + int(math.sin(time.time() * 4.5 + ki["id"]) * 5))))
        for c in self.level_data.get("cannons", []):
            if vl <= c["pos"][0] <= vr:
                sx, sy = int(c["pos"][0] - cx), int(c["pos"][1] - cy)
                im = pygame.transform.flip(self.asset_mgr.icegun_img, True, False) if c.get("dir", 1) < 0 else self.asset_mgr.icegun_img
                self.canvas.blit(im, im.get_rect(center=(sx, sy)))
                if self.player and self.player.in_cannon is c: draw_pixel_text(self.canvas, self.font_mono, "[FIRE]" if mobile_controls.IS_MOBILE_MODE else "[SPACE]", CLR_AMBER_HI, center=(sx, sy - 46))
        for ic in self.level_data.get("icecreams", []):
            if not ic.get("consumed") and vl <= ic["pos"][0] <= vr:
                self.canvas.blit(self.asset_mgr.icecream_img, self.asset_mgr.icecream_img.get_rect(center=(int(ic["pos"][0] - cx), int(ic["pos"][1] - cy + math.sin(time.time() * 4.0) * 4.0))))
        wv = int(time.time() * 6) % 2
        for idx, (fx, fy) in enumerate(self.level_data["checkpoints"]):
            if vl <= fx <= vr:
                sx, sy, act = int(fx - cx), int(fy - cy), self.active_checkpoints[idx]
                fc, fh = (CLR_EMERALD, (176, 255, 196)) if act else (CLR_ROSE, (255, 168, 176))
                pygame.draw.rect(self.canvas, CLR_INK, (sx - 10, sy + 32, 22, 10)); pygame.draw.rect(self.canvas, (112, 114, 144), (sx - 8, sy + 34, 18, 6))
                pygame.draw.rect(self.canvas, CLR_INK, (sx - 2, sy - 14, 6, 48)); pygame.draw.rect(self.canvas, (218, 222, 240), (sx, sy - 12, 2, 44)); pygame.draw.rect(self.canvas, CLR_AMBER, (sx - 2, sy - 18, 6, 6))
                pygame.draw.rect(self.canvas, CLR_INK, (sx + 4, sy - 12, 24, 16)); pygame.draw.rect(self.canvas, fc, (sx + 4, sy - 10, 12, 12)); pygame.draw.rect(self.canvas, fh, (sx + 4, sy - 10, 12, 3)); pygame.draw.rect(self.canvas, fc, (sx + 16, sy - 10 + (-2 if wv == 0 else 2), 10, 10))
        rwx, rwy = self.level_data["reward_pos"]
        if vl <= rwx <= vr:
            rx, ry, p = int(rwx - cx), int(rwy - cy), math.sin(time.time() * 3.5) * 6.0
            for k in range(4): a = time.time() * 2.2 + k * 1.5708; pygame.draw.rect(self.canvas, CLR_AMBER_HI, (int(rx + math.cos(a) * 40) - 2, int(ry + math.sin(a) * 32 + p) - 2, 4, 4))
            if self.current_world == 1: draw_country_silhouette(self.canvas, levels.get_level_info(1, self.current_level_id)["silhouette"], (rx - 32, ry - 32 + int(p), 64, 64), self.save_mgr.is_collected(1, self.current_level_id), pulse=time.time() * 3.0)
            else:
                ri = self.asset_mgr.get_reward_image(self.current_world)
                if ri is not None: self.canvas.blit(ri, ri.get_rect(center=(rx, ry + int(p))))
                else: draw_pixel_box(self.canvas, pygame.Rect(rx - 22, ry - 22 + int(p), 44, 44), bg={5: (170, 224, 255), 6: (236, 148, 64), 7: (255, 198, 114)}.get(self.current_world, CLR_AMBER), bevel_hi=(255, 255, 255), bevel_lo=CLR_INK, px=3)
        for p in self.particles: p.draw(self.canvas, cx, cy)
        self.player.draw(self.canvas, cx, cy)
        if self.current_world == 10 and not self.player.dead:
            extra_worlds.darkness_fx.draw(self.canvas, (self.player.x + self.player.width / 2.0, self.player.y + self.player.height / 2.0), cx, cy, int(self.level_data.get("light_radius", 220)), self.level_data.get("lanterns", []), self.level_data.get("checkpoints", []), self.active_checkpoints, self.level_data["reward_pos"], time.time())
        self._render_gameplay_hud()
        self.touch_pad.draw(self.canvas, bool(self.player.vehicle), bool(self.player.has_dash), (self.player.in_cannon is not None))

    def _render_gameplay_hud(self):
        info, w_name = levels.get_level_info(self.current_world, self.current_level_id), loc.t(levels.WORLDS_CONFIG[self.current_world]["name_key"])
        pygame.draw.rect(self.canvas, CLR_PANEL_ALT, (0, 0, INTERNAL_WIDTH, 48)); pygame.draw.rect(self.canvas, CLR_PANEL_HI, (0, 42, INTERNAL_WIDTH, 3)); pygame.draw.rect(self.canvas, CLR_INK, (0, 45, INTERNAL_WIDTH, 3))
        draw_pixel_text(self.canvas, self.font_sub, loc.t("HUD_SECTOR", world_name=w_name, lid=self.current_level_id, name=info["name"]), CLR_TEXT_PRIMARY, pos=(18, 12), max_width=480)
        prog, bx = max(0.0, min(1.0, self.player.x / max(1.0, self.level_data["reward_pos"][0]))), INTERNAL_WIDTH // 2 - 120
        draw_pixel_progress_bar(self.canvas, (bx, 15, 240, 18), prog, CLR_AMBER, CLR_AMBER_HI, segs=12)
        draw_pixel_text(self.canvas, self.font_mono, f"{int(prog * 100)}%", CLR_AMBER_HI, pos=(bx + 250, 14))
        m, s, ms = int(self.level_timer // 60), int(self.level_timer % 60), int((self.level_timer * 100) % 100)
        self.canvas.blit(get_pixel_icon("clock", 2, CLR_CYAN), (INTERNAL_WIDTH - 270, 14))
        draw_pixel_text(self.canvas, self.font_mono, f"{m:02d}:{s:02d}.{ms:02d}", CLR_TEXT_PRIMARY, pos=(INTERNAL_WIDTH - 248, 14))
        self.canvas.blit(get_pixel_icon("skull", 2, CLR_ROSE), (INTERNAL_WIDTH - 110, 14))
        draw_pixel_text(self.canvas, self.font_mono, f"x{self.death_count}", CLR_ROSE, pos=(INTERNAL_WIDTH - 86, 14))
        ay = 56
        if self.player.has_dash:
            cd = self.player.dash_cooldown
            draw_pixel_box(self.canvas, pygame.Rect(16, ay, 142, 30), bg=(20, 44, 62) if cd <= 0 else CLR_PANEL_ALT, bevel_hi=CLR_CYAN if cd <= 0 else CLR_BORDER, px=2, shadow=False)
            self.canvas.blit(get_pixel_icon("bolt", 2, CLR_CYAN if cd <= 0 else CLR_TEXT_FAINT), (24, ay + 8))
            draw_pixel_text(self.canvas, self.font_mono, "[Q] DASH" if cd <= 0 else f"[Q] {cd:.1f}s", CLR_CYAN if cd <= 0 else CLR_TEXT_FAINT, pos=(46, ay + 6)); ay += 36
        if self.player.has_revive:
            ok = not self.player.revive_used
            draw_pixel_box(self.canvas, pygame.Rect(16, ay, 166, 30), bg=(54, 40, 18) if ok else CLR_PANEL_ALT, bevel_hi=CLR_AMBER if ok else CLR_BORDER, px=2, shadow=False)
            self.canvas.blit(get_pixel_icon("heart", 2, CLR_AMBER if ok else CLR_TEXT_FAINT), (24, ay + 8))
            draw_pixel_text(self.canvas, self.font_mono, "REVIVE OK" if ok else "REVIVE --", CLR_AMBER_HI if ok else CLR_TEXT_FAINT, pos=(46, ay + 6)); ay += 36
        if self.current_world == 9 and self.level_data.get("keys"):
            tk, gk = len(self.level_data["keys"]), sum(1 for k in self.level_data["keys"] if k.get("collected"))
            draw_pixel_box(self.canvas, pygame.Rect(16, ay, 148, 30), bg=(46, 36, 16), bevel_hi=CLR_AMBER, px=2, shadow=False)
            self.canvas.blit(pygame.transform.scale(extra_worlds.get_key_sprite(), (20, 20)), (22, ay + 5))
            draw_pixel_text(self.canvas, self.font_mono, f"КЛЮЧ {gk}/{tk}", CLR_AMBER_HI, pos=(46, ay + 6))
        if self._char_level_up_timer > 0 and self._char_level_up_notif:
            cn, nl = self._char_level_up_notif
            parts = (["Дэш [Q]"] if nl >= 5 else []) + (["Воскрешение"] if nl >= 10 else [])
            box = pygame.Rect(INTERNAL_WIDTH // 2 - 200, 64, 400, 62)
            draw_pixel_box(self.canvas, box, bg=(56, 38, 16), outline=CLR_AMBER, bevel_hi=CLR_AMBER_HI, bevel_lo=CLR_AMBER_LO, px=3)
            draw_pixel_text(self.canvas, self.font_sub, f"LEVEL UP! {cn}", CLR_AMBER_HI, center=(box.centerx, box.y + 20))
            draw_pixel_text(self.canvas, self.font_body, " + ".join(parts) if parts else f"Уровень {nl}", CLR_TEXT_PRIMARY, center=(box.centerx, box.y + 44))

    def _render_pause_overlay(self):
        ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA); ov.fill((10, 8, 22, 195)); self.canvas.blit(ov, (0, 0))
        draw_pixel_box(self.canvas, pygame.Rect(INTERNAL_WIDTH // 2 - 210, 146, 420, 386), bg=CLR_PANEL, rivets=True, px=3, stripe_top=CLR_AMBER)
        t = get_chunky_pixel_title(loc.t("PAUSE_HEADER").upper(), 16, 2, CLR_AMBER_HI, CLR_AMBER); self.canvas.blit(t, t.get_rect(center=(INTERNAL_WIDTH // 2, 196)))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            btn.draw(self.canvas)

    def _render_level_complete_overlay(self):
        ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA); ov.fill((10, 8, 22, 210)); self.canvas.blit(ov, (0, 0))
        self.complete_anim_timer += 1.0 / FPS
        pr = pygame.Rect(INTERNAL_WIDTH // 2 - 290, 56, 580, 594)
        draw_pixel_box(self.canvas, pr, bg=CLR_PANEL, outline=CLR_AMBER, bevel_hi=CLR_AMBER_HI, bevel_lo=CLR_PANEL_LO, px=3, rivets=True, stripe_top=CLR_EMERALD)
        hdr = get_chunky_pixel_title(loc.t("COMPLETE_REPORT_HEADER").upper(), 14, 2, CLR_EMERALD, (164, 252, 186)); self.canvas.blit(hdr, hdr.get_rect(center=(pr.centerx, pr.y + 38)))
        pygame.draw.rect(self.canvas, CLR_INK, (pr.x + 16, pr.y + 66, pr.w - 32, 3))
        info, w_name = levels.get_level_info(self.current_world, self.current_level_id), loc.t(levels.WORLDS_CONFIG[self.current_world]["name_key"])
        draw_pixel_text(self.canvas, self.font_sub, loc.t("COMPLETE_TERRITORY_SECURED", world_name=w_name), CLR_TEXT_MUTED, pos=(pr.x + 28, pr.y + 80))
        draw_pixel_text(self.canvas, self.font_sub, loc.t("COMPLETE_MAP_FRAGMENT", name=info["name"]), CLR_AMBER_HI, pos=(pr.x + 28, pr.y + 106))
        sb = pygame.Rect(pr.x + 28, pr.y + 138, 524, 258); draw_pixel_box(self.canvas, sb, bg=CLR_PANEL_ALT, bevel_hi=(48, 44, 78), bevel_lo=(10, 8, 20), px=3, shadow=False)
        p = math.sin(self.complete_anim_timer * 3.5) * 8.0
        if self.current_world == 1: draw_country_silhouette(self.canvas, info["silhouette"], sb, True, pulse=p)
        else:
            ri = self.asset_mgr.get_reward_image(self.current_world)
            if ri is not None: sc = pygame.transform.scale(ri, (152, 152)); self.canvas.blit(sc, sc.get_rect(center=(sb.centerx, sb.centery + int(p))))
            else: draw_pixel_box(self.canvas, pygame.Rect(sb.centerx - 52, sb.centery - 52 + int(p), 104, 104), bg={5: (170, 224, 255), 6: (236, 148, 64), 7: (255, 198, 114)}.get(self.current_world, CLR_AMBER), bevel_hi=(255, 255, 255), px=4)
        m, s, ms = int(self.level_timer // 60), int(self.level_timer % 60), int((self.level_timer * 100) % 100)
        draw_pixel_text(self.canvas, self.font_mono, loc.t("COMPLETE_STATS", m=m, s=s, ms=ms, deaths=self.death_count), CLR_TEXT_PRIMARY, pos=(pr.x + 28, pr.y + 416))
        draw_pixel_text(self.canvas, self.font_body, loc.t("COMPLETE_SYNC_MSG"), CLR_TEXT_FAINT, pos=(pr.x + 28, pr.y + 444))
        mp = self._get_logical_mouse_pos()
        for btn in self.buttons:
            if not mobile_controls.IS_ANDROID: btn.update(mp, 1.0 / FPS)
            btn.draw(self.canvas)

    def run(self):
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            if self.state in ("MAIN_MENU", "STORY_MODE", "CHARACTER_SELECT"): self._update_menu_backdrop(dt)
            if self.state == "GAMEPLAY": self.update_gameplay(dt)
            elif self.state == "SPEEDY2_INTRO": self._update_speedy2_intro(dt)
            elif self.state == "SPEEDY2_LEVEL_SELECT": self.asset_mgr.update_loop_bg(self.current_world, dt)
            elif self.state == "CODE_INPUT" and self._code_input_result_timer > 0:
                self._code_input_result_timer = max(0.0, self._code_input_result_timer - dt)
                if self._code_input_result_timer <= 0: self._code_input_result = ""
            if self.state == "MAIN_MENU" and self._spidey_notif_timer > 0: self._spidey_notif_timer = max(0.0, self._spidey_notif_timer - dt)
            if self._story_missing_timer > 0: self._story_missing_timer = max(0.0, self._story_missing_timer - dt)
            if self._char_level_up_timer > 0: self._char_level_up_timer = max(0.0, self._char_level_up_timer - dt)
            self.draw()
        pygame.quit()
        sys.exit(0)


if __name__ == "__main__":
    Game().run()

            