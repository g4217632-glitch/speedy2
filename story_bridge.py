"""
story_bridge.py — мост между Speedy 2 (game.py) и сюжетной кампанией (story/full_story.py).

Возможности (без правки ни одного из 19 встроенных файлов миссий):
- Бесшовный запуск миссий 1..19 на существующем окне Pygame (с сохранением F11).
- Меню паузы в точном визуальном стиле game.py по ESC / Android Back / кнопке «II»:
    «Продолжить», «Заново», «В меню».
- Полная заморозка dt / pygame.time.get_ticks / time.* / физики / волн / музыки во время паузы.
- Полная мобильная поддержка (мультитач-геймпад, скольжение пальцем, синтетические KEYDOWN/KEYUP
  и прокси pygame.key.get_pressed, тач-клики в меню паузы, сворачивание приложения).
- Корректное масштабирование кликов мыши и тача под resizable/fullscreen окно (1280x720 + letterbox).
- Защита от залипания клавиш и тач-кнопок после снятия с паузы.
- Ультратонкое отделение спрайта Speedy (и экипированного скина) от чисто чёрного фона
  без изменения цветов самого спрайта.
- Автосохранение прогресса после каждой миссии, при выходе в меню, сворачивании и закрытии окна.
"""

import importlib
import importlib.util
import os
import sys
import time as _real_time
import types
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

import pygame

import mobile_controls

INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720
TOTAL_MISSIONS = 19

_APP_BG_EVENT = getattr(pygame, "APP_WILLENTERBACKGROUND", -1)
_APP_FG_EVENT = getattr(pygame, "APP_DIDENTERFOREGROUND", -1)

FALLBACK_MISSIONS: Dict[int, Dict[str, str]] = {
    1: {"module": "story.1", "title": "Миссия 1: Побег из Матрицы"},
    2: {"module": "story.2", "title": "Миссия 2: Матричные осколки"},
    3: {"module": "story.3", "title": "Миссия 3: Возвращение домой"},
    4: {"module": "story.4", "title": "Миссия 4: Дискач"},
    5: {"module": "story.5", "title": "Миссия 5: Диск-босс"},
    6: {"module": "story.6", "title": "Миссия 6: Скрытое лицо"},
    7: {"module": "story.7", "title": "Миссия 7: Д.Р.У.Г."},
    8: {"module": "story.8", "title": "Миссия 8: Ад"},
    9: {"module": "story.9", "title": "Миссия 9: Душа"},
    10: {"module": "story.10", "title": "Миссия 10: Чёрный мир"},
    11: {"module": "story.11", "title": "Миссия 11: Погоня в Джунглях"},
    12: {"module": "story.12", "title": "Миссия 12: Три бомбы"},
    13: {"module": "story.13", "title": "Миссия 13: Бомбопад"},
    14: {"module": "story.14", "title": "Миссия 14: Любовное Измерение"},
    15: {"module": "story.15", "title": "Миссия 15: Белая кошка"},
    16: {"module": "story.16", "title": "Миссия 16: Тир и золотая сфера"},
    17: {"module": "story.17", "title": "Миссия 17: Королевская погоня"},
    18: {"module": "story.18", "title": "Миссия 18: Финал"},
    19: {"module": "story.19", "title": "Миссия 19: Титры"},
}

_FULL_STORY_MOD: Optional[types.ModuleType] = None
_FULL_STORY_LOADED = False


def _resource_path(rel_path: str) -> str:
    try:
        base = sys._MEIPASS  # type: ignore[attr-defined]
    except AttributeError:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel_path)


def _load_full_story_module() -> Optional[types.ModuleType]:
    global _FULL_STORY_MOD, _FULL_STORY_LOADED
    if _FULL_STORY_LOADED:
        return _FULL_STORY_MOD
    _FULL_STORY_LOADED = True

    root_dir = _resource_path(".")
    story_dir = _resource_path("story")
    for p in (root_dir, story_dir):
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)

    # 1. Стандартный пакетный путь: story/full_story.py
    try:
        _FULL_STORY_MOD = importlib.import_module("story.full_story")
        return _FULL_STORY_MOD
    except Exception:
        pass

    # 2. Прямой импорт, если full_story.py лежит рядом с game.py
    try:
        _FULL_STORY_MOD = importlib.import_module("full_story")
        return _FULL_STORY_MOD
    except Exception:
        pass

    # 3. Загрузка напрямую по пути (например, без story/__init__.py)
    for candidate in (
        os.path.join(story_dir, "full_story.py"),
        os.path.join(root_dir, "full_story.py"),
        os.path.abspath(os.path.join("story", "full_story.py")),
        os.path.abspath("full_story.py"),
    ):
        if os.path.isfile(candidate):
            try:
                spec = importlib.util.spec_from_file_location("story_full_story_direct", candidate)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    _FULL_STORY_MOD = mod
                    return _FULL_STORY_MOD
            except Exception as exc:
                print(f"[story_bridge] Failed to load {candidate}: {exc}")

    return None


def get_missions() -> Dict[int, Dict[str, str]]:
    mod = _load_full_story_module()
    if mod is not None and hasattr(mod, "MISSIONS"):
        return dict(mod.MISSIONS)
    return dict(FALLBACK_MISSIONS)


def get_mission_title(mission_id: int) -> str:
    entry = get_missions().get(mission_id)
    return entry["title"] if (entry and entry.get("title")) else f"Миссия {mission_id}"


def is_story_available() -> bool:
    mod = _load_full_story_module()
    return mod is not None and hasattr(mod, "_load_embedded_module")


# ==============================================================================
# ЕЛЕ ЗАМЕТНОЕ ОТДЕЛЕНИЕ СИЛУЭТА SPEEDY ОТ ЧЁРНОГО ФОНА
# ==============================================================================
def apply_subtle_dark_separation(
    surf: pygame.Surface,
    max_alpha: int = 58,
    rgb: Tuple[int, int, int] = (206, 214, 228),
) -> pygame.Surface:
    """
    Добавляет ультратонкий (1px при игровом размере) полупрозрачный контур
    вокруг альфа-маски спрайта, не изменяя цвета пикселей самого спрайта.
    На светлых/цветных фонах контур практически невиден, а на чисто чёрном
    даёт аккуратно читаемый силуэт (alpha ~58/255, без яркого свечения).
    """
    if surf is None:
        return surf
    w, h = surf.get_size()
    if w < 6 or h < 6:
        return surf

    try:
        src = surf.copy()
        mask = pygame.mask.from_surface(src, 24)
        solid_count = mask.count()
        total_pixels = w * h
        if solid_count == 0 or solid_count >= int(total_pixels * 0.985):
            return surf

        max_dim = max(w, h)
        if max_dim <= 96:
            steps: List[Tuple[int, int, bool]] = [(1, max_alpha, False)]
        elif max_dim <= 200:
            steps = [(2, int(max_alpha * 0.52), True), (1, max_alpha, False)]
        elif max_dim <= 420:
            steps = [
                (3, int(max_alpha * 0.32), True),
                (2, int(max_alpha * 0.58), True),
                (1, max_alpha, False),
            ]
        else:
            steps = [
                (4, int(max_alpha * 0.24), True),
                (3, int(max_alpha * 0.42), True),
                (2, int(max_alpha * 0.68), True),
                (1, max_alpha, False),
            ]

        ring = pygame.Surface((w, h), pygame.SRCALPHA)
        for r, a, diag in steps:
            if a <= 0:
                continue
            layer = mask.to_surface(
                setcolor=(rgb[0], rgb[1], rgb[2], a),
                unsetcolor=(0, 0, 0, 0),
            )
            offsets = [(-r, 0), (r, 0), (0, -r), (0, r)]
            if diag:
                offsets.extend([(-r, -r), (r, -r), (-r, r), (r, r)])
            for dx, dy in offsets:
                ring.blit(layer, (dx, dy), special_flags=pygame.BLEND_RGBA_MAX)

        ring.blit(src, (0, 0))
        return ring
    except Exception:
        return surf


# ==============================================================================
# СЛУЖЕБНЫЕ КЛАССЫ ДЛЯ ПАУЗЫ, ЗАМОРОЗКИ ВРЕМЕНИ И ПЕРЕХВАТА УПРАВЛЕНИЯ
# ==============================================================================
class _MissionSignal(BaseException):
    """Управляющий сигнал выхода из миссии (BaseException, чтобы не перехватился except Exception)."""
    def __init__(self, action: str):
        super().__init__(action)
        self.action = action  # "restart" | "menu" | "quit"


class _TimeState:
    def __init__(self):
        self.paused_total_ms: float = 0.0
        self.paused_total_sec: float = 0.0
        self.just_resumed: bool = False
        self.in_pause: bool = False


class _PausedAwareClock:
    def __init__(self, real_clock: pygame.time.Clock, state: _TimeState):
        self._clock = real_clock
        self._state = state
        self._last_dt_ms = 16

    def tick(self, framerate: float = 0) -> int:
        if self._state.just_resumed:
            self._state.just_resumed = False
            self._clock.tick(0)
            target = int(1000.0 / framerate) if framerate and framerate > 0 else 16
            self._last_dt_ms = max(1, min(33, target))
            return self._last_dt_ms
        val = self._clock.tick(framerate)
        self._last_dt_ms = val
        return val

    def tick_busy_loop(self, framerate: float = 0) -> int:
        if self._state.just_resumed:
            self._state.just_resumed = False
            self._clock.tick_busy_loop(0)
            target = int(1000.0 / framerate) if framerate and framerate > 0 else 16
            self._last_dt_ms = max(1, min(33, target))
            return self._last_dt_ms
        val = self._clock.tick_busy_loop(framerate)
        self._last_dt_ms = val
        return val

    def get_time(self) -> int:
        return self._last_dt_ms

    def get_rawtime(self) -> int:
        return self._last_dt_ms

    def __getattr__(self, name: str) -> Any:
        return getattr(self._clock, name)


class _TimeProxy:
    def __init__(self, orig_time_mod: types.ModuleType, state: _TimeState):
        self._orig = orig_time_mod
        self._state = state

    def time(self) -> float:
        return self._orig.time() - self._state.paused_total_sec

    def monotonic(self) -> float:
        return self._orig.monotonic() - self._state.paused_total_sec

    def perf_counter(self) -> float:
        return self._orig.perf_counter() - self._state.paused_total_sec

    def __getattr__(self, name: str) -> Any:
        return getattr(self._orig, name)


def _logical_mouse_pos(surf: pygame.Surface, raw_pos: Tuple[int, int]) -> Tuple[int, int]:
    return mobile_controls.screen_to_logical(surf, raw_pos)


def _toggle_fullscreen_preserve() -> Optional[pygame.Surface]:
    if mobile_controls.IS_ANDROID:
        return pygame.display.get_surface()
    cur = pygame.display.get_surface()
    if cur is None:
        return None
    if cur.get_flags() & pygame.FULLSCREEN:
        return pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)
    return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)


def _blit_canvas_scaled(target: pygame.Surface, canvas: pygame.Surface, orig_flip: Callable[[], Any]):
    win_w, win_h = target.get_size()
    if win_w <= 0 or win_h <= 0:
        return
    scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
    sw = max(1, int(INTERNAL_WIDTH * scale))
    sh = max(1, int(INTERNAL_HEIGHT * scale))
    ox = (win_w - sw) // 2
    oy = (win_h - sh) // 2
    scaled = pygame.transform.scale(canvas, (sw, sh)) if (sw != INTERNAL_WIDTH or sh != INTERNAL_HEIGHT) else canvas
    if ox > 0 or oy > 0:
        target.fill((0, 0, 0))
    target.blit(scaled, (ox, oy))
    orig_flip()


def _run_story_pause_menu(
    mission_id: int,
    mission_title: str,
    ui_helpers: Dict[str, Any],
    orig_event_get: Callable[..., List[pygame.event.Event]],
    orig_flip: Callable[[], Any],
    orig_get_ticks: Callable[[], int],
    orig_mouse_get_pos: Callable[[], Tuple[int, int]],
    orig_get_pressed: Callable[[], Any],
    time_state: _TimeState,
    on_save_current: Optional[Callable[[], None]],
) -> Tuple[str, List[int]]:
    """
    Открывает меню паузы в стиле основной игры поверх замороженного кадра миссии.
    Возвращает (action, released_keys_during_pause): "resume" | "restart" | "menu" | "quit".
    """
    time_state.in_pause = True
    pause_start_ticks = orig_get_ticks()
    pause_start_mono = _real_time.monotonic()

    keys_before_raw = orig_get_pressed()
    held_before: List[int] = []
    for k_idx in range(min(512, len(keys_before_raw))):
        try:
            if keys_before_raw[k_idx]:
                held_before.append(k_idx)
        except Exception:
            break

    music_was_active = False
    if pygame.mixer.get_init():
        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.pause()
                music_was_active = True
        except Exception:
            music_was_active = False

    surf = pygame.display.get_surface()
    frozen_frame = surf.copy() if surf is not None else None

    draw_pixel_box = ui_helpers["draw_pixel_box"]
    get_chunky_pixel_title = ui_helpers["get_chunky_pixel_title"]
    draw_pixel_text = ui_helpers["draw_pixel_text"]
    ButtonCls = ui_helpers["Button"]
    font_sub = ui_helpers["font_sub"]
    font_body = ui_helpers["font_body"]
    font_mono = ui_helpers["font_mono"]
    sound_mgr = ui_helpers["sound_mgr"]
    clr_panel = ui_helpers["CLR_PANEL"]
    clr_amber = ui_helpers["CLR_AMBER"]
    clr_amber_hi = ui_helpers["CLR_AMBER_HI"]
    clr_text_muted = ui_helpers["CLR_TEXT_MUTED"]

    canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 8, 22, 195))

    result: Dict[str, Optional[str]] = {"action": None}

    def _do_resume():
        result["action"] = "resume"

    def _do_restart():
        result["action"] = "restart"

    def _do_menu():
        result["action"] = "menu"

    cx = INTERNAL_WIDTH // 2
    p_rect = pygame.Rect(cx - 220, 148, 440, 392)
    btn_w, btn_h, by = 300, 48, 264
    buttons = [
        ButtonCls((cx - btn_w // 2, by, btn_w, btn_h), "Продолжить", font_sub, _do_resume, is_primary=True, icon="play"),
        ButtonCls((cx - btn_w // 2, by + 64, btn_w, btn_h), "Заново", font_body, _do_restart),
        ButtonCls((cx - btn_w // 2, by + 128, btn_w, btn_h), "В меню", font_body, _do_menu, icon="quit"),
    ]
    title_surf = get_chunky_pixel_title("ПАУЗА", 16, 2, clr_amber_hi, clr_amber)
    local_clock = pygame.time.Clock()
    hint_txt = "Тапните кнопку для выбора" if mobile_controls.IS_MOBILE_MODE else "ESC — продолжить  |  F11 — полный экран"

    try:
        while result["action"] is None:
            dt = min(0.05, local_clock.tick(60) / 1000.0)
            surf = pygame.display.get_surface()
            if surf is None:
                result["action"] = "quit"
                break

            for ev in orig_event_get():
                if ev.type == pygame.QUIT:
                    result["action"] = "quit"
                    break
                if ev.type == _APP_BG_EVENT and _APP_BG_EVENT != -1:
                    if on_save_current is not None:
                        on_save_current()
                    continue
                if ev.type == _APP_FG_EVENT and _APP_FG_EVENT != -1:
                    continue
                if ev.type == pygame.KEYDOWN:
                    if ev.key in mobile_controls.BACK_KEYS:
                        sound_mgr.play("click")
                        result["action"] = "resume"
                        break
                    if ev.key == pygame.K_F11:
                        _toggle_fullscreen_preserve()
                        surf = pygame.display.get_surface() or surf
                        continue
                if ev.type in (pygame.FINGERDOWN, pygame.FINGERUP):
                    syn = mobile_controls.touch_to_mouse_event(ev, surf)
                    if syn is not None:
                        log_pos = _logical_mouse_pos(surf, syn.pos)
                        for btn in buttons:
                            btn.update(log_pos, 0.0)
                            if btn.handle_event(syn, sound_mgr):
                                break
                    continue
                if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                    log_pos = _logical_mouse_pos(surf, ev.pos)
                    for btn in buttons:
                        btn.update(log_pos, 0.0)
                        if btn.handle_event(ev, sound_mgr):
                            break

            if result["action"] is not None:
                break

            mouse_pos = _logical_mouse_pos(surf, orig_mouse_get_pos())
            if not mobile_controls.IS_ANDROID:
                for btn in buttons:
                    btn.update(mouse_pos, dt)

            if frozen_frame is not None:
                if frozen_frame.get_size() != (INTERNAL_WIDTH, INTERNAL_HEIGHT):
                    canvas.blit(pygame.transform.scale(frozen_frame, (INTERNAL_WIDTH, INTERNAL_HEIGHT)), (0, 0))
                else:
                    canvas.blit(frozen_frame, (0, 0))
            else:
                canvas.fill((12, 10, 22))

            canvas.blit(overlay, (0, 0))
            draw_pixel_box(canvas, p_rect, bg=clr_panel, rivets=True, px=3, stripe_top=clr_amber)
            canvas.blit(title_surf, title_surf.get_rect(center=(cx, 196)))
            draw_pixel_text(canvas, font_body, mission_title, clr_text_muted, center=(cx, 232), max_width=p_rect.w - 48)
            for btn in buttons:
                btn.draw(canvas)
            draw_pixel_text(canvas, font_mono, hint_txt, clr_text_muted, center=(cx, p_rect.bottom - 30))

            _blit_canvas_scaled(surf, canvas, orig_flip)

        action = result["action"] or "resume"

        if action == "resume":
            paused_ms = max(0, orig_get_ticks() - pause_start_ticks)
            paused_sec = max(0.0, _real_time.monotonic() - pause_start_mono)
            time_state.paused_total_ms += paused_ms
            time_state.paused_total_sec += paused_sec
            time_state.just_resumed = True

            pygame.event.clear()
            pygame.event.pump()
            keys_after_raw = orig_get_pressed()
            released_keys: List[int] = []
            for k_code in held_before:
                try:
                    if not keys_after_raw[k_code]:
                        released_keys.append(k_code)
                except Exception:
                    pass

            if music_was_active and pygame.mixer.get_init():
                try:
                    pygame.mixer.music.unpause()
                except Exception:
                    pass

            return ("resume", released_keys)

        if action in ("menu", "quit") and on_save_current is not None:
            on_save_current()

        if pygame.mixer.get_init():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

        pygame.event.clear()
        return (action, [])
    finally:
        time_state.in_pause = False


# ==============================================================================
# ОСНОВНОЙ ЗАПУСК СЮЖЕТНОЙ КАМПАНИИ С ХУКАМИ
# ==============================================================================
def run_story_campaign(
    screen: pygame.Surface,
    start_mission: int,
    ui_helpers: Dict[str, Any],
    speedy_sprite_names: Optional[Iterable[str]] = None,
    on_progress: Optional[Callable[[int, int, bool], None]] = None,
) -> str:
    """
    Запускает сюжетную кампанию (start_mission..19) на существующем окне Pygame.
    Возвращает: "completed" | "menu" | "quit" | "missing".
    """
    fs_mod = _load_full_story_module()
    if fs_mod is None or not hasattr(fs_mod, "_load_embedded_module"):
        print("[story_bridge] story/full_story.py not found or incompatible.")
        return "missing"

    missions = get_missions()
    default_tr = getattr(fs_mod, "_DEFAULT_TRANSITION", ((0, 0, 0), 0.35, 0.08, (0, 0, 0), 0.32))
    transitions = getattr(fs_mod, "_TRANSITIONS", {})

    tracked_names: Set[str] = {"personash.png", "personash.jpg"}
    if speedy_sprite_names:
        for nm in speedy_sprite_names:
            if nm:
                tracked_names.add(os.path.basename(nm).lower())

    halo_cache: Dict[Tuple[str, float], pygame.Surface] = {}

    orig_event_get = pygame.event.get
    orig_event_poll = pygame.event.poll
    orig_get_ticks = pygame.time.get_ticks
    orig_clock_cls = pygame.time.Clock
    orig_flip = pygame.display.flip
    orig_image_load = pygame.image.load
    orig_mouse_get_pos = pygame.mouse.get_pos
    orig_key_get_pressed = pygame.key.get_pressed

    story_pad = mobile_controls.TouchGamepad(story_mode=True)

    if pygame.mixer.get_init():
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    mid = max(1, min(TOTAL_MISSIONS, int(start_mission)))
    first_in = True

    try:
        while mid <= TOTAL_MISSIONS:
            live_screen = pygame.display.get_surface() or screen
            m_title = missions.get(mid, {}).get("title", f"Миссия {mid}")
            pygame.display.set_caption(f"Speedy 2 — {m_title}")

            if first_in:
                in_col, in_dur = (0, 0, 0), 0.40
                first_in = False
            else:
                _, _, _, in_col, in_dur = transitions.get((mid - 1, mid), default_tr)

            time_state = _TimeState()
            pending_keyups: List[int] = []
            current_mid = mid
            story_pad.clear_state()

            def _save_here():
                if on_progress is not None:
                    on_progress(current_mid, current_mid, False)

            def _trigger_pause():
                nonlocal pending_keyups
                story_pad.clear_state()
                act, rel_keys = _run_story_pause_menu(
                    mission_id=current_mid,
                    mission_title=m_title,
                    ui_helpers=ui_helpers,
                    orig_event_get=orig_event_get,
                    orig_flip=orig_flip,
                    orig_get_ticks=orig_get_ticks,
                    orig_mouse_get_pos=orig_mouse_get_pos,
                    orig_get_pressed=orig_key_get_pressed,
                    time_state=time_state,
                    on_save_current=_save_here,
                )
                story_pad.clear_state()
                if act == "resume":
                    pending_keyups.extend(rel_keys)
                else:
                    raise _MissionSignal(act)

            def _filter_event_allowed(eventtype: Any, ev_type: int) -> bool:
                if eventtype is None:
                    return True
                if isinstance(eventtype, int):
                    return eventtype == ev_type
                try:
                    return ev_type in eventtype
                except Exception:
                    return True

            def _wrapped_event_get(*args, **kwargs):
                if time_state.in_pause:
                    return orig_event_get(*args, **kwargs)
                raw_events = orig_event_get(*args, **kwargs)
                out: List[pygame.event.Event] = []
                eventtype = args[0] if len(args) >= 1 else kwargs.get("eventtype")

                if pending_keyups and _filter_event_allowed(eventtype, pygame.KEYUP):
                    for kc in pending_keyups:
                        out.append(pygame.event.Event(pygame.KEYUP, {"key": kc, "mod": 0}))
                    pending_keyups.clear()

                live_s = pygame.display.get_surface()
                for ev in raw_events:
                    if ev.type == pygame.QUIT:
                        _save_here()
                        raise _MissionSignal("quit")
                    if ev.type == _APP_BG_EVENT and _APP_BG_EVENT != -1:
                        _save_here()
                        _trigger_pause()
                        continue
                    if ev.type == _APP_FG_EVENT and _APP_FG_EVENT != -1:
                        continue
                    if live_s is not None and story_pad.handle_event(ev, live_s, show_vertical=True, show_dash=True):
                        if story_pad.consume_pause():
                            _trigger_pause()
                        continue
                    if ev.type == pygame.KEYDOWN:
                        if ev.key == pygame.K_F11:
                            _toggle_fullscreen_preserve()
                            continue
                        if ev.key in mobile_controls.BACK_KEYS:
                            _trigger_pause()
                            continue
                    out.append(ev)

                out.extend(story_pad.pop_synthetic_events(eventtype))
                return out

            def _wrapped_event_poll():
                if time_state.in_pause:
                    return orig_event_poll()
                if pending_keyups:
                    return pygame.event.Event(pygame.KEYUP, {"key": pending_keyups.pop(0), "mod": 0})
                syn_list = story_pad.pop_synthetic_events()
                if syn_list:
                    return syn_list[0]
                while True:
                    ev = orig_event_poll()
                    if ev.type == pygame.NOEVENT:
                        return ev
                    if ev.type == pygame.QUIT:
                        _save_here()
                        raise _MissionSignal("quit")
                    if ev.type == _APP_BG_EVENT and _APP_BG_EVENT != -1:
                        _save_here()
                        _trigger_pause()
                        continue
                    if ev.type == _APP_FG_EVENT and _APP_FG_EVENT != -1:
                        continue
                    live_s = pygame.display.get_surface()
                    if live_s is not None and story_pad.handle_event(ev, live_s, show_vertical=True, show_dash=True):
                        if story_pad.consume_pause():
                            _trigger_pause()
                        continue
                    if ev.type == pygame.KEYDOWN:
                        if ev.key == pygame.K_F11:
                            _toggle_fullscreen_preserve()
                            continue
                        if ev.key in mobile_controls.BACK_KEYS:
                            _trigger_pause()
                            continue
                    return ev

            def _wrapped_get_ticks() -> int:
                return max(0, int(orig_get_ticks() - time_state.paused_total_ms))

            def _wrapped_clock_factory():
                return _PausedAwareClock(orig_clock_cls(), time_state)

            def _wrapped_key_get_pressed():
                return story_pad.make_key_state_proxy(orig_key_get_pressed())

            def _wrapped_flip_with_pad():
                if not time_state.in_pause and story_pad.enabled:
                    s = pygame.display.get_surface()
                    if s is not None:
                        story_pad.draw(s, show_vertical=True, show_dash=True)
                orig_flip()

            def _wrapped_image_load(fileobj, namehint=""):
                surf = orig_image_load(fileobj, namehint)
                path_str = os.fsdecode(fileobj) if isinstance(fileobj, (str, bytes, os.PathLike)) else (str(namehint) if namehint else "")
                if path_str and os.path.basename(path_str).lower() in tracked_names:
                    try:
                        mtime = os.path.getmtime(path_str) if os.path.exists(path_str) else 0.0
                    except Exception:
                        mtime = 0.0
                    ckey = (os.path.abspath(path_str), mtime)
                    if ckey in halo_cache:
                        return halo_cache[ckey].copy()
                    processed = apply_subtle_dark_separation(surf)
                    if len(halo_cache) > 24:
                        halo_cache.clear()
                    halo_cache[ckey] = processed
                    return processed.copy()
                return surf

            pygame.event.get = _wrapped_event_get
            pygame.event.poll = _wrapped_event_poll
            pygame.time.get_ticks = _wrapped_get_ticks
            pygame.time.Clock = _wrapped_clock_factory
            pygame.key.get_pressed = _wrapped_key_get_pressed
            pygame.display.flip = _wrapped_flip_with_pad
            pygame.image.load = _wrapped_image_load

            signal_action: Optional[str] = None
            mission_ok = False
            try:
                pygame.event.clear()
                mission_mod = fs_mod._load_embedded_module(mid)
                if "time" in mission_mod.__dict__ and mission_mod.__dict__["time"] is _real_time:
                    mission_mod.__dict__["time"] = _TimeProxy(_real_time, time_state)
                mission_ok = bool(fs_mod._run_with_seamless_fade_in(mission_mod, live_screen, in_col, in_dur))
            except _MissionSignal as sig:
                signal_action = sig.action
            finally:
                pygame.event.get = orig_event_get
                pygame.event.poll = orig_event_poll
                pygame.time.get_ticks = orig_get_ticks
                pygame.time.Clock = orig_clock_cls
                pygame.key.get_pressed = orig_key_get_pressed
                pygame.display.flip = orig_flip
                pygame.image.load = orig_image_load
                story_pad.clear_state()

            live_screen = pygame.display.get_surface() or live_screen

            if signal_action == "restart":
                if pygame.mixer.get_init():
                    try:
                        pygame.mixer.music.stop()
                    except Exception:
                        pass
                pygame.event.clear()
                in_col, in_dur = (0, 0, 0), 0.25
                continue

            if signal_action == "menu":
                _save_here()
                return "menu"

            if signal_action == "quit":
                _save_here()
                return "quit"

            if not mission_ok:
                _save_here()
                return "menu"

            if mid >= TOTAL_MISSIONS:
                if on_progress is not None:
                    on_progress(TOTAL_MISSIONS, TOTAL_MISSIONS, True)
                return "completed"

            next_mid = mid + 1
            if on_progress is not None:
                on_progress(next_mid, next_mid, False)

            out_col, out_dur, hold_dur, _, _ = transitions.get((mid, next_mid), default_tr)
            last_frame = live_screen.copy()
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                try:
                    pygame.mixer.music.fadeout(max(120, int(out_dur * 900)))
                except Exception:
                    pass

            try:
                fade_ok = bool(fs_mod._run_fade_out(last_frame, out_col, out_dur, hold_dur))
            except Exception:
                fade_ok = True

            if not fade_ok:
                return "menu"

            mid = next_mid

        return "completed"
    finally:
        pygame.event.get = orig_event_get
        pygame.event.poll = orig_event_poll
        pygame.time.get_ticks = orig_get_ticks
        pygame.time.Clock = orig_clock_cls
        pygame.key.get_pressed = orig_key_get_pressed
        pygame.display.flip = orig_flip
        pygame.image.load = orig_image_load
        story_pad.clear_state()
        if pygame.mixer.get_init():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        pygame.event.clear()