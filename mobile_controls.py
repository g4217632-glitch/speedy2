"""
mobile_controls.py — полная мобильная подсистема для Speedy 2 (Android / iOS / PC test).

Запуск в мобильном режиме на ПК для теста управления:
    SPEEDY_MOBILE=1 python game.py
или:
    python main.py --mobile
"""

import os
import sys
import webbrowser
from typing import Any, Dict, List, Optional, Set, Tuple

import pygame

INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720

IS_ANDROID = ("ANDROID_ARGUMENT" in os.environ) or ("P4A_BOOTSTRAP" in os.environ)
IS_IOS = (sys.platform == "ios")
IS_MOBILE_MODE = IS_ANDROID or IS_IOS or (os.environ.get("SPEEDY_MOBILE", "0") == "1")

_K_AC_BACK = getattr(pygame, "K_AC_BACK", -1)
BACK_KEYS = (pygame.K_ESCAPE, _K_AC_BACK) if _K_AC_BACK != -1 else (pygame.K_ESCAPE,)


def enable_mobile_mode(flag: bool = True):
    global IS_MOBILE_MODE
    IS_MOBILE_MODE = bool(flag)


def get_android_save_dir(app_name: str = "Speedy2Journey") -> str:
    """Возвращает записываемую директорию сохранений на Android."""
    try:
        from android.storage import app_storage_path  # type: ignore
        base = app_storage_path()
        target = os.path.join(base, app_name)
        os.makedirs(target, exist_ok=True)
        return target
    except Exception:
        pass

    for env_key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
        base = os.environ.get(env_key)
        if base:
            target = os.path.join(base, app_name)
            try:
                os.makedirs(target, exist_ok=True)
                return target
            except Exception:
                pass

    target = os.path.join(os.path.expanduser("~"), f".{app_name.lower()}")
    try:
        os.makedirs(target, exist_ok=True)
        return target
    except Exception:
        return os.path.abspath(".")


def open_url_crossplatform(url: str):
    """Открывает ссылку через Android Intent на телефоне или webbrowser на ПК."""
    if IS_ANDROID:
        try:
            from jnius import autoclass  # type: ignore
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
            PythonActivity.mActivity.startActivity(intent)
            return
        except Exception:
            pass
    try:
        webbrowser.open(url)
    except Exception:
        pass


def screen_to_logical(surf: pygame.Surface, raw_pos: Tuple[int, int]) -> Tuple[int, int]:
    """Переводит пиксельные координаты окна в логические 1280x720 (с учётом letterboxing)."""
    win_w, win_h = surf.get_size()
    if win_w <= 0 or win_h <= 0:
        return (0, 0)
    scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
    if scale <= 0:
        return (0, 0)
    sw, sh = int(INTERNAL_WIDTH * scale), int(INTERNAL_HEIGHT * scale)
    ox, oy = (win_w - sw) // 2, (win_h - sh) // 2
    lx = int((raw_pos[0] - ox) / scale)
    ly = int((raw_pos[1] - oy) / scale)
    return (max(0, min(INTERNAL_WIDTH - 1, lx)), max(0, min(INTERNAL_HEIGHT - 1, ly)))


def finger_to_logical(surf: pygame.Surface, fx: float, fy: float) -> Tuple[int, int]:
    """Переводит нормализованные координаты FINGER* (0..1) в логические 1280x720."""
    win_w, win_h = surf.get_size()
    return screen_to_logical(surf, (int(fx * win_w), int(fy * win_h)))


def touch_to_mouse_event(ev: pygame.event.Event, surf: pygame.Surface) -> Optional[pygame.event.Event]:
    """Превращает FINGERDOWN/FINGERUP в MOUSEBUTTONDOWN/UP для всех меню игры."""
    if ev.type == pygame.FINGERDOWN:
        pos = finger_to_logical(surf, ev.x, ev.y)
        win_w, win_h = surf.get_size()
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT) if (win_w and win_h) else 1.0
        ox = (win_w - int(INTERNAL_WIDTH * scale)) // 2
        oy = (win_h - int(INTERNAL_HEIGHT * scale)) // 2
        win_pos = (int(pos[0] * scale + ox), int(pos[1] * scale + oy))
        return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": win_pos, "button": 1})
    if ev.type == pygame.FINGERUP:
        pos = finger_to_logical(surf, ev.x, ev.y)
        win_w, win_h = surf.get_size()
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT) if (win_w and win_h) else 1.0
        ox = (win_w - int(INTERNAL_WIDTH * scale)) // 2
        oy = (win_h - int(INTERNAL_HEIGHT * scale)) // 2
        win_pos = (int(pos[0] * scale + ox), int(pos[1] * scale + oy))
        return pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": win_pos, "button": 1})
    return None


# ==============================================================================
# ВИРТУАЛЬНЫЙ ПРОКСИ КЛАВИАТУРЫ (ДЛЯ 19 МИССИЙ СЮЖЕТКИ)
# ==============================================================================
class _VirtualKeyStateProxy:
    """Подменяет результат pygame.key.get_pressed(), подмешивая зажатые тач-кнопки."""
    def __init__(self, real_state: Any, extra_keys: Set[int]):
        self._real = real_state
        self._extra = extra_keys

    def __getitem__(self, key: int) -> bool:
        if key in self._extra:
            return True
        try:
            return bool(self._real[key])
        except Exception:
            return False

    def __len__(self) -> int:
        try:
            return len(self._real)
        except Exception:
            return 512


# ==============================================================================
# МУЛЬТИТАЧ-ГЕЙМПАД (ОСНОВНАЯ ИГРА + ВСЕ 19 СЮЖЕТНЫХ МИССИЙ)
# ==============================================================================
_BUTTON_TO_KEYS: Dict[str, Tuple[int, ...]] = {
    "left":  (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "up":    (pygame.K_UP, pygame.K_w),
    "down":  (pygame.K_DOWN, pygame.K_s),
    "jump":  (pygame.K_SPACE, pygame.K_UP, pygame.K_w),
    "dash":  (pygame.K_q,),
    "enter": (pygame.K_RETURN,),
}


class TouchGamepad:
    def __init__(self, story_mode: bool = False):
        self.story_mode = story_mode
        self.enabled = IS_MOBILE_MODE
        self.active_fingers: Dict[Any, str] = {}
        self.held_names: Set[str] = set()
        self._pending_events: List[pygame.event.Event] = []
        self._pause_clicked = False
        self._restart_clicked = False
        self._action_clicked = False
        self._font: Optional[pygame.font.Font] = None
        self._overlay_surf: Optional[pygame.Surface] = None

    def _get_font(self, size: int = 22) -> pygame.font.Font:
        if self._font is None:
            try:
                self._font = pygame.font.SysFont("DejaVu Sans", size, bold=True)
            except Exception:
                self._font = pygame.font.Font(None, size)
        return self._font

    def get_layout(self, show_vertical: bool = False, show_dash: bool = True) -> Dict[str, Tuple[pygame.Rect, str, Tuple[int, int, int]]]:
        """Возвращает словарь {id: (Rect_1280x720, label, accent_color)}."""
        layout: Dict[str, Tuple[pygame.Rect, str, Tuple[int, int, int]]] = {}

        if show_vertical or self.story_mode:
            layout["left"]  = (pygame.Rect(28, 526, 88, 88), "◄", (226, 232, 248))
            layout["right"] = (pygame.Rect(212, 526, 88, 88), "►", (226, 232, 248))
            layout["up"]    = (pygame.Rect(120, 438, 88, 88), "▲", (226, 232, 248))
            layout["down"]  = (pygame.Rect(120, 610, 88, 88), "▼", (226, 232, 248))
        else:
            layout["left"]  = (pygame.Rect(34, 554, 112, 112), "◄", (226, 232, 248))
            layout["right"] = (pygame.Rect(166, 554, 112, 112), "►", (226, 232, 248))

        jump_lbl = "ACT" if self.story_mode else "▲"
        layout["jump"] = (pygame.Rect(1112, 536, 128, 128), jump_lbl, (252, 196, 56))

        if show_dash or self.story_mode:
            layout["dash"] = (pygame.Rect(982, 564, 108, 108), "Q", (72, 218, 248))

        if self.story_mode:
            layout["enter"] = (pygame.Rect(982, 456, 108, 88), "OK", (72, 208, 104))
        else:
            layout["restart"] = (pygame.Rect(1134, 58, 58, 50), "RES", (220, 224, 240))

        layout["pause"] = (pygame.Rect(1202, 58, 58, 50), "II", (252, 196, 56))
        return layout

    def _hit_test(self, lx: int, ly: int, layout: Dict[str, Tuple[pygame.Rect, str, Tuple[int, int, int]]]) -> Optional[str]:
        # Небольшой допуск вокруг кнопки для удобства игры пальцами
        pad = 10
        for name, (rect, _, _) in layout.items():
            if rect.inflate(pad * 2, pad * 2).collidepoint((lx, ly)):
                return name
        return None

    def _recompute_held(self):
        new_held = set(self.active_fingers.values())
        if self.story_mode:
            for name in new_held - self.held_names:
                for kc in _BUTTON_TO_KEYS.get(name, ()):
                    self._pending_events.append(pygame.event.Event(pygame.KEYDOWN, {"key": kc, "mod": 0, "unicode": ""}))
            for name in self.held_names - new_held:
                for kc in _BUTTON_TO_KEYS.get(name, ()):
                    self._pending_events.append(pygame.event.Event(pygame.KEYUP, {"key": kc, "mod": 0}))
        self.held_names = new_held

    def clear_state(self):
        if self.story_mode:
            for name in list(self.held_names):
                for kc in _BUTTON_TO_KEYS.get(name, ()):
                    self._pending_events.append(pygame.event.Event(pygame.KEYUP, {"key": kc, "mod": 0}))
        self.active_fingers.clear()
        self.held_names.clear()
        self._pause_clicked = False
        self._restart_clicked = False
        self._action_clicked = False

    def handle_event(
        self,
        ev: pygame.event.Event,
        surf: pygame.Surface,
        show_vertical: bool = False,
        show_dash: bool = True,
    ) -> bool:
        """Возвращает True, если событие было поглощено виртуальным геймпадом."""
        if not self.enabled:
            return False

        layout = self.get_layout(show_vertical=show_vertical, show_dash=show_dash)

        # Настоящие тач-события (Android / iOS)
        if ev.type == pygame.FINGERDOWN:
            lx, ly = finger_to_logical(surf, ev.x, ev.y)
            hit = self._hit_test(lx, ly, layout)
            if hit is None:
                return False
            if hit == "pause":
                self._pause_clicked = True
                return True
            if hit == "restart":
                self._restart_clicked = True
                return True
            if hit == "jump":
                self._action_clicked = True
            self.active_fingers[ev.finger_id] = hit
            self._recompute_held()
            return True

        if ev.type == pygame.FINGERMOTION:
            fid = ev.finger_id
            lx, ly = finger_to_logical(surf, ev.x, ev.y)
            hit = self._hit_test(lx, ly, layout)
            if hit in ("pause", "restart"):
                return fid in self.active_fingers
            if fid in self.active_fingers:
                if hit is None:
                    del self.active_fingers[fid]
                    self._recompute_held()
                elif hit != self.active_fingers[fid]:
                    if hit == "jump":
                        self._action_clicked = True
                    self.active_fingers[fid] = hit
                    self._recompute_held()
                return True
            if hit is not None:
                if hit == "jump":
                    self._action_clicked = True
                self.active_fingers[fid] = hit
                self._recompute_held()
                return True
            return False

        if ev.type == pygame.FINGERUP:
            if ev.finger_id in self.active_fingers:
                del self.active_fingers[ev.finger_id]
                self._recompute_held()
                return True
            return False

        # Фолбэк мышью для теста на ПК (когда SPEEDY_MOBILE=1)
        if not IS_ANDROID and not IS_IOS:
            mid = "__mouse__"
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                lx, ly = screen_to_logical(surf, ev.pos)
                hit = self._hit_test(lx, ly, layout)
                if hit is None:
                    return False
                if hit == "pause":
                    self._pause_clicked = True
                    return True
                if hit == "restart":
                    self._restart_clicked = True
                    return True
                if hit == "jump":
                    self._action_clicked = True
                self.active_fingers[mid] = hit
                self._recompute_held()
                return True
            if ev.type == pygame.MOUSEMOTION and mid in self.active_fingers:
                lx, ly = screen_to_logical(surf, ev.pos)
                hit = self._hit_test(lx, ly, layout)
                if hit is None:
                    del self.active_fingers[mid]
                    self._recompute_held()
                elif hit not in ("pause", "restart") and hit != self.active_fingers[mid]:
                    self.active_fingers[mid] = hit
                    self._recompute_held()
                return True
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and mid in self.active_fingers:
                del self.active_fingers[mid]
                self._recompute_held()
                return True

        return False

    def get_axes(self) -> Tuple[float, float]:
        mx = (-1.0 if "left" in self.held_names else 0.0) + (1.0 if "right" in self.held_names else 0.0)
        my = (-1.0 if "up" in self.held_names else 0.0) + (1.0 if "down" in self.held_names else 0.0)
        return (mx, my)

    def is_jump_held(self) -> bool:
        return "jump" in self.held_names

    def is_dash_held(self) -> bool:
        return "dash" in self.held_names

    def consume_pause(self) -> bool:
        if self._pause_clicked:
            self._pause_clicked = False
            return True
        return False

    def consume_restart(self) -> bool:
        if self._restart_clicked:
            self._restart_clicked = False
            return True
        return False

    def consume_action(self) -> bool:
        if self._action_clicked:
            self._action_clicked = False
            return True
        return False

    def pop_synthetic_events(self, eventtype: Any = None) -> List[pygame.event.Event]:
        if not self._pending_events:
            return []
        if eventtype is None:
            out = self._pending_events[:]
            self._pending_events.clear()
            return out
        kept, out = [], []
        for ev in self._pending_events:
            allowed = (ev.type == eventtype) if isinstance(eventtype, int) else (ev.type in eventtype)
            (out if allowed else kept).append(ev)
        self._pending_events = kept
        return out

    def make_key_state_proxy(self, real_state: Any) -> Any:
        if not self.enabled or not self.held_names:
            return real_state
        extra: Set[int] = set()
        for name in self.held_names:
            extra.update(_BUTTON_TO_KEYS.get(name, ()))
        return _VirtualKeyStateProxy(real_state, extra)

    def draw(
        self,
        surface: pygame.Surface,
        show_vertical: bool = False,
        show_dash: bool = True,
        in_cannon: bool = False,
    ):
        """Отрисовывает полупрозрачный 16-битный геймпад прямо на 1280x720 поверхности."""
        if not self.enabled:
            return
        if self._overlay_surf is None:
            self._overlay_surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        ov = self._overlay_surf
        ov.fill((0, 0, 0, 0))

        layout = self.get_layout(show_vertical=show_vertical, show_dash=show_dash)
        font = self._get_font(26)
        small_font = self._get_font(20)

        for name, (r, label, accent) in layout.items():
            pressed = name in self.held_names
            if name == "jump" and in_cannon:
                label = "FIRE"
            bg_alpha = 148 if pressed else 78
            border_alpha = 235 if pressed else 145
            bg = (accent[0], accent[1], accent[2], bg_alpha) if pressed else (18, 16, 32, bg_alpha)
            border = (255, 255, 255, border_alpha) if pressed else (*accent, border_alpha)
            txt_col = (12, 10, 22, 240) if pressed else (*accent, 220)

            pygame.draw.rect(ov, bg, r, border_radius=14)
            pygame.draw.rect(ov, border, r, width=3, border_radius=14)

            use_f = small_font if len(label) > 2 else font
            lbl_s = use_f.render(label, True, txt_col[:3])
            lbl_s.set_alpha(txt_col[3])
            ov.blit(lbl_s, lbl_s.get_rect(center=r.center))

        # Если surface имеет размер отличный от 1280x720 (например, внутри Story Mode на fullscreen)
        if surface.get_size() == (INTERNAL_WIDTH, INTERNAL_HEIGHT):
            surface.blit(ov, (0, 0))
        else:
            win_w, win_h = surface.get_size()
            scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
            sw, sh = max(1, int(INTERNAL_WIDTH * scale)), max(1, int(INTERNAL_HEIGHT * scale))
            ox, oy = (win_w - sw) // 2, (win_h - sh) // 2
            surface.blit(pygame.transform.scale(ov, (sw, sh)), (ox, oy))


# ==============================================================================
# ЭКРАННАЯ КЛАВИАТУРА ДЛЯ ПРОМОКОДОВ (CODE_INPUT)
# ==============================================================================
class OnScreenKeyboard:
    ROWS = [
        list("1234567890"),
        list("QWERTYUIOP"),
        list("ASDFGHJKL"),
        list("ZXCVBNM") + ["BS", "OK"],
    ]

    def __init__(self):
        self._font: Optional[pygame.font.Font] = None
        self._keys: List[Tuple[pygame.Rect, str]] = []
        self._build_layout()

    def _build_layout(self):
        self._keys.clear()
        kw, kh, gap = 76, 58, 8
        y0 = 408
        for r_idx, row in enumerate(self.ROWS):
            row_w = sum((126 if k in ("BS", "OK") else kw) + gap for k in row) - gap
            x = (INTERNAL_WIDTH - row_w) // 2
            y = y0 + r_idx * (kh + gap)
            for k in row:
                w = 126 if k in ("BS", "OK") else kw
                self._keys.append((pygame.Rect(x, y, w, kh), k))
                x += w + gap

    def handle_tap(self, lx: int, ly: int) -> Optional[str]:
        for rect, key in self._keys:
            if rect.collidepoint((lx, ly)):
                return key
        return None

    def draw(self, surface: pygame.Surface):
        if self._font is None:
            try:
                self._font = pygame.font.SysFont("DejaVu Sans", 22, bold=True)
            except Exception:
                self._font = pygame.font.Font(None, 24)
        for rect, key in self._keys:
            if key == "OK":
                bg, border, txt_c, lbl = (34, 114, 58), (72, 208, 104), (240, 255, 244), "OK"
            elif key == "BS":
                bg, border, txt_c, lbl = (112, 34, 48), (236, 72, 88), (255, 232, 236), "⌫"
            else:
                bg, border, txt_c, lbl = (32, 28, 52), (104, 98, 148), (248, 246, 238), key
            pygame.draw.rect(surface, bg, rect, border_radius=8)
            pygame.draw.rect(surface, border, rect, width=2, border_radius=8)
            s = self._font.render(lbl, True, txt_c)
            surface.blit(s, s.get_rect(center=rect.center))