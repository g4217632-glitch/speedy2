import os
import sys
import math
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
CLR_WHITE        = (252, 252, 254)
CLR_TEXT_PRIMARY = (242, 244, 250)
CLR_TEXT_SOFT    = (214, 220, 236)
CLR_GOLD         = (255, 214, 68)
CLR_GOLD_SOFT    = (255, 236, 156)


# ==============================================================================
# ПОИСК ФАЙЛОВ И ШРИФТЫ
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


# ==============================================================================
# АУДИО (theend.mp3)
# ==============================================================================
class CreditsAudio:
    def __init__(self):
        self.enabled = True
        self.music_playing = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except Exception:
            self.enabled = False

    def start_music(self):
        if not self.enabled or self.music_playing:
            return
        p = find_file(
            "theend.mp3",
            os.path.join("Assets", "theend.mp3"),
            os.path.join("Assets", "sounds", "theend.mp3"),
            os.path.join("sounds", "theend.mp3"),
            "theend.ogg",
            "theend.wav",
        )
        if p:
            try:
                pygame.mixer.music.load(p)
                pygame.mixer.music.set_volume(0.85)
                pygame.mixer.music.play(-1)
                self.music_playing = True
            except Exception as e:
                print(f"[Story19] Cannot play theend.mp3: {e}")

    def fadeout_music(self, ms: int = 1800):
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
# ДАННЫЕ ТИТРОВ
# ==============================================================================
CREDITS_ROLES: List[Tuple[str, str]] = [
    ("Made by:", "Hykerok and Hyker Games"),
    ("Music by:", "Hykerok"),
    ("Sprites:", "Hyker Games"),
    ("Thanks:", "Bona Games"),
]

CREDITS_PARAGRAPHS: List[str] = [
    "Спасибо тебе, человек, что прошел эту сюжетку. Я над ней долго старался, даже ради этого научился писать музыку!!!",
    "Speedy 2 - игра, которая вышла мягко говоря ужасной. Я делал контент к игре еще с первого полугодия 2026-го, а потом просто выпустил кусок дерьма. Эта игра не могла не получить улучшенное издание. Кстати, помните Escape From Praktikum? Просто спрашиваю (намек понят?). В общем, спасибо что играете в эту игру... Я даже не знаю что сказать... Кстати, у меня есть ТГК: @hykergames . А еще - прошу, подпишитесь на страничку игры на GameJolt. Это нереально продвинет игру и сделает мой день лучше.",
    "Этот реворк - не значит, что я не буду поддерживать игру. Я буду добавлять промокоды, скины, иногда ивенты, ВОЗМОЖНО будут новые миры. Не скучайте.",
]

GOODNIGHT_TEXT = "Спокойной ночи."


# ==============================================================================
# ГЛАВНЫЙ КЛАСС 19-Й МИССИИ (ТИТРЫ)
# ==============================================================================
class Mission19Runner:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.completed = False

        self.audio = CreditsAudio()
        self.font_role = load_font(26, bold=True, mono=False)
        self.font_name = load_font(38, bold=True, mono=False)
        self.font_body = load_font(23, bold=False, mono=False)
        self.font_end  = load_font(56, bold=True, mono=False)

        # Предрендерим все строки титров в единый список (surface, y_offset)
        self.entries: List[Tuple[pygame.Surface, float]] = []
        self.total_height = 0.0
        self._build_entries()

        # Спокойные еле мерцающие звёздочки на чёрном небе
        self.stars: List[Dict[str, Any]] = [
            {
                "x": random.uniform(20, INTERNAL_WIDTH - 20),
                "y": random.uniform(20, INTERNAL_HEIGHT - 20),
                "ph": random.uniform(0.0, math.pi * 2.0),
                "freq": random.uniform(0.9, 2.4),
                "sz": random.choice([2, 2, 3]),
            }
            for _ in range(60)
        ]

        # Фазы: SCROLL -> PAUSE -> GOODNIGHT -> FADE_OUT
        self.phase = "SCROLL"
        self.scroll_y = float(INTERNAL_HEIGHT + 40)
        self.base_speed = 46.0
        self.fast_speed = 150.0

        self.pause_t = 0.0
        self.gn_t = 0.0
        self.gn_surf = self.font_end.render(GOODNIGHT_TEXT, True, CLR_WHITE)
        self.music_fading = False
        self.fade_alpha = 0.0

        self.audio.start_music()

    def _build_entries(self):
        y = 0.0
        max_text_w = INTERNAL_WIDTH - 220

        # Блоки ролей
        for role, name in CREDITS_ROLES:
            rs = self.font_role.render(role, True, CLR_GOLD)
            ns = self.font_name.render(name, True, CLR_TEXT_PRIMARY)
            self.entries.append((rs, y))
            y += rs.get_height() + 10.0
            self.entries.append((ns, y))
            y += ns.get_height() + 68.0

        # Небольшая пауза перед личным обращением
        y += 80.0

        # Абзацы обращения
        line_h = self.font_body.get_height() + 12.0
        for p_idx, para in enumerate(CREDITS_PARAGRAPHS):
            for ln in wrap_text(para, self.font_body, max_text_w):
                ls = self.font_body.render(ln, True, CLR_TEXT_SOFT)
                self.entries.append((ls, y))
                y += line_h
            if p_idx < len(CREDITS_PARAGRAPHS) - 1:
                y += 28.0

        self.total_height = y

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
                if self.phase == "GOODNIGHT" and self.gn_t >= 1.2 and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._start_fade_out()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.phase == "GOODNIGHT" and self.gn_t >= 1.2:
                    self._start_fade_out()

    def _start_fade_out(self):
        self.phase = "FADE_OUT"
        if not self.music_fading:
            self.music_fading = True
            self.audio.fadeout_music(1400)

    def update(self, dt: float):
        for st in self.stars:
            st["ph"] += dt * st["freq"]

        if self.phase == "SCROLL":
            keys = pygame.key.get_pressed()
            fast = (
                keys[pygame.K_SPACE]
                or keys[pygame.K_RETURN]
                or keys[pygame.K_DOWN]
                or keys[pygame.K_s]
                or pygame.mouse.get_pressed()[0]
            )
            spd = self.fast_speed if fast else self.base_speed
            self.scroll_y -= spd * dt
            if self.scroll_y + self.total_height < -40.0:
                self.phase = "PAUSE"
                self.pause_t = 0.0

        elif self.phase == "PAUSE":
            self.pause_t += dt
            if self.pause_t >= 1.0:
                self.phase = "GOODNIGHT"
                self.gn_t = 0.0

        elif self.phase == "GOODNIGHT":
            self.gn_t += dt
            if self.gn_t >= 2.4 and not self.music_fading:
                self.music_fading = True
                self.audio.fadeout_music(2000)
            if self.gn_t >= 4.2:
                self._start_fade_out()

        elif self.phase == "FADE_OUT":
            self.fade_alpha = min(255.0, self.fade_alpha + 185.0 * dt)
            if self.fade_alpha >= 255.0:
                self.completed = True
                self.running = False

    def draw(self):
        self.canvas.fill(CLR_BLACK)

        # Лёгкие мерцающие звёзды
        star_dim = 1.0 if self.phase != "FADE_OUT" else max(0.0, 1.0 - self.fade_alpha / 255.0)
        for st in self.stars:
            glow = 0.5 + 0.5 * math.sin(st["ph"])
            val = int((18 + (glow ** 2.2) * 95) * star_dim)
            if val > 6:
                pygame.draw.rect(
                    self.canvas,
                    (val, val, min(255, int(val * 1.08))),
                    (int(st["x"]), int(st["y"]), st["sz"], st["sz"]),
                )

        if self.phase == "SCROLL":
            cx = INTERNAL_WIDTH // 2
            for surf, y_off in self.entries:
                sy = int(self.scroll_y + y_off)
                if sy + surf.get_height() < -20 or sy > INTERNAL_HEIGHT + 20:
                    continue
                self.canvas.blit(surf, surf.get_rect(midtop=(cx, sy)))

        elif self.phase in ("GOODNIGHT", "FADE_OUT"):
            # Выскакивающий текст "Спокойной ночи."
            if self.gn_t < 0.28:
                u = self.gn_t / 0.28
                # Лёгкий pop-эффект: быстро увеличивается чуть выше 1.0 и садится на 1.0
                scale = 0.55 + 0.55 * (1.0 - (1.0 - u) ** 2) if u < 0.7 else 1.10 - 0.10 * ((u - 0.7) / 0.3)
                alpha = int(min(255, u * 300))
            else:
                scale = 1.0
                alpha = 255

            gw = max(2, int(self.gn_surf.get_width() * scale))
            gh = max(2, int(self.gn_surf.get_height() * scale))
            drawn = pygame.transform.smoothscale(self.gn_surf, (gw, gh)) if (gw, gh) != self.gn_surf.get_size() else self.gn_surf.copy()
            drawn.set_alpha(alpha)
            self.canvas.blit(drawn, drawn.get_rect(center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2)))

        if self.phase == "FADE_OUT" and self.fade_alpha > 1.0:
            ov = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(self.fade_alpha)))
            self.canvas.blit(ov, (0, 0))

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
        pygame.display.set_caption("Speedy 2 — Story: Титры")
        screen = pygame.display.set_mode((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.RESIZABLE)

    runner = Mission19Runner(screen)
    res = runner.run()

    if created_screen and owns_pygame:
        pygame.quit()
    return res


if __name__ == "__main__":
    run_mission()