"""
extra_worlds.py — 3 новых мира по 150 уровней для Speedy 2:
  - Мир 8: Матрица   (150 уровней) — глитч-платформы, boost-панели, цифровой дождь
  - Мир 9: Лабиринт  (150 уровней) — двухъярусные коридоры, ключи и запертые двери
  - Мир 10: Темнота  (150 уровней) — динамический фонарь, маяки и сужающийся свет
"""

import math
import random
from typing import Any, Dict, List, Optional, Tuple

import pygame

INTERNAL_WIDTH = 1280
INTERNAL_HEIGHT = 720

WORLD_ID_MATRIX = 8
WORLD_ID_LABYRINTH = 9
WORLD_ID_DARKNESS = 10
NEW_WORLD_IDS = (WORLD_ID_MATRIX, WORLD_ID_LABYRINTH, WORLD_ID_DARKNESS)
LEVELS_PER_NEW_WORLD = 150

# Базовые параметры физики из levels.py (для расчёта гарантированной проходимости)
MAX_SAFE_HEIGHT_DIFF = 102.0
MAX_SAFE_GAP_FLAT = 195.0

# ==============================================================================
# ЛОКАЛИЗАЦИЯ И КОНФИГУРАЦИЯ МИРОВ 8–10
# ==============================================================================
EXTRA_LOC_STRINGS: Dict[str, str] = {
    "TAB_WORLD_8": "МАТРИЦА",
    "TAB_WORLD_9": "ЛАБИРИНТ",
    "TAB_WORLD_10": "ТЕМНОТА",
    "WORLD_8_NAME": "Матрица",
    "WORLD_9_NAME": "Лабиринт",
    "WORLD_10_NAME": "Темнота",
}

EXTRA_WORLDS_CONFIG: Dict[int, Dict[str, Any]] = {
    8: {
        "id": 8,
        "name_key": "WORLD_8_NAME",
        "tab_key": "TAB_WORLD_8",
        "total_levels": LEVELS_PER_NEW_WORLD,
        "reward_type": "matrix_cube",
        "bg_theme": "matrix",
    },
    9: {
        "id": 9,
        "name_key": "WORLD_9_NAME",
        "tab_key": "TAB_WORLD_9",
        "total_levels": LEVELS_PER_NEW_WORLD,
        "reward_type": "labyrinth_rune",
        "bg_theme": "labyrinth",
    },
    10: {
        "id": 10,
        "name_key": "WORLD_10_NAME",
        "tab_key": "TAB_WORLD_10",
        "total_levels": LEVELS_PER_NEW_WORLD,
        "reward_type": "light_orb",
        "bg_theme": "darkness",
    },
}

# Темы тайлсета для PixelTileset.THEMES
EXTRA_TILESET_THEMES: Dict[int, Dict[str, Any]] = {
    8: {  # Матрица: чёрный обсидиан + неоново-зелёный код
        "style": "metal",
        "outline": (4, 14, 8),
        "top": (32, 224, 96), "top_hi": (176, 255, 198), "top_lo": (14, 118, 48),
        "body": (10, 26, 16), "body_hi": (20, 62, 34), "body_lo": (4, 12, 8),
        "accent": (72, 255, 128), "spike": (232, 66, 98), "spike_hi": (255, 192, 206),
    },
    9: {  # Лабиринт: древняя тёпло-серая кладка с янтарными факелами
        "style": "labyrinth",
        "outline": (14, 12, 18),
        "top": (148, 132, 118), "top_hi": (208, 192, 174), "top_lo": (84, 72, 66),
        "body": (66, 58, 68), "body_hi": (98, 88, 96), "body_lo": (36, 30, 40),
        "accent": (252, 184, 62), "spike": (214, 178, 128), "spike_hi": (255, 240, 204),
    },
    10: {  # Темнота: холодный графитовый камень с едва заметным сине-серебряным кантом
        "style": "darkness",
        "outline": (24, 28, 42),
        "top": (64, 72, 98), "top_hi": (132, 148, 184), "top_lo": (32, 36, 54),
        "body": (22, 24, 36), "body_hi": (38, 42, 60), "body_lo": (10, 12, 20),
        "accent": (196, 224, 255), "spike": (196, 108, 132), "spike_hi": (255, 220, 232),
    },
}

# Пиксельные иконки 12x9 для меню
EXTRA_PIXEL_ICONS: Dict[str, List[str]] = {
    "w8_matrix": [
        "011001011010",
        "010101001010",
        "011001011010",
        "000000000000",
        "010110101100",
        "010101100100",
        "010110101100",
        "000000000000",
        "001101001010",
    ],
    "w9_labyrinth": [
        "111111111111",
        "100000100001",
        "101110101101",
        "101000001001",
        "101011111011",
        "100010000001",
        "111010111101",
        "100000000201",
        "111111111111",
    ],
    "w10_darkness": [
        "000011110000",
        "001112211100",
        "011222222110",
        "012221122210",
        "112211112211",
        "012221122210",
        "011222222110",
        "001112211100",
        "000011110000",
    ],
}

# ==============================================================================
# НАЗВАНИЯ УРОВНЕЙ (ПО 150 УНИКАЛЬНЫХ НАЗВАНИЙ НА КАЖДЫЙ МИР)
# ==============================================================================
_MATRIX_PREFIX = [
    "Цифровой", "Квантовый", "Двоичный", "Шифрованный", "Нейронный",
    "Синтаксический", "Системный", "Пакетный", "Потоковый", "Виртуальный",
    "Глитч", "Векторный", "Регистровый", "Пиксельный", "Терминальный",
]
_MATRIX_SUFFIX = [
    "Узел", "Сектор", "Шлюз", "Буфер", "Стек",
    "Поток", "Кластер", "Сигнал", "Протокол", "Каскад",
]

_LABYRINTH_PREFIX = [
    "Каменный", "Запутанный", "Тайный", "Подземный", "Забытый",
    "Рунный", "Запертый", "Сумрачный", "Арковый", "Эхо",
    "Древний", "Глубокий", "Глухой", "Круговой", "Перекрёстный",
]
_LABYRINTH_SUFFIX = [
    "Коридор", "Зал", "Тупик", "Свод", "Проход",
    "Ярус", "Чертог", "Узел", "Тоннель", "Оплот",
]

_DARKNESS_PREFIX = [
    "Тихий", "Слепой", "Ночной", "Глубокий", "Безлунный",
    "Сумрачный", "Холодный", "Шепчущий", "Зыбкий", "Погасший",
    "Теневой", "Угольный", "Далёкий", "Скрытый", "Тёмный",
]
_DARKNESS_SUFFIX = [
    "Спуск", "Край", "Омут", "Мост", "Разлом",
    "Сектор", "Пролёт", "Провал", "Зазор", "Предел",
]


def _build_world_name(world_id: int, level_id: int) -> Tuple[str, str]:
    lid = max(1, min(LEVELS_PER_NEW_WORLD, int(level_id)))
    idx = lid - 1
    if world_id == WORLD_ID_MATRIX:
        p = _MATRIX_PREFIX[idx % len(_MATRIX_PREFIX)]
        s = _MATRIX_SUFFIX[(idx // len(_MATRIX_PREFIX) + idx * 3) % len(_MATRIX_SUFFIX)]
        return f"{p} {s} #{lid}", f"MTX-{lid:03d}"
    if world_id == WORLD_ID_LABYRINTH:
        p = _LABYRINTH_PREFIX[idx % len(_LABYRINTH_PREFIX)]
        s = _LABYRINTH_SUFFIX[(idx // len(_LABYRINTH_PREFIX) + idx * 3) % len(_LABYRINTH_SUFFIX)]
        return f"{p} {s} #{lid}", f"LAB-{lid:03d}"
    p = _DARKNESS_PREFIX[idx % len(_DARKNESS_PREFIX)]
    s = _DARKNESS_SUFFIX[(idx // len(_DARKNESS_PREFIX) + idx * 3) % len(_DARKNESS_SUFFIX)]
    return f"{p} {s} #{lid}", f"DRK-{lid:03d}"


def get_extra_level_info(world_id: int, level_id: int) -> Dict[str, Any]:
    lid = max(1, min(LEVELS_PER_NEW_WORLD, int(level_id)))
    name, code = _build_world_name(world_id, lid)
    return {"id": lid, "level_id": lid, "name": name, "code": code, "silhouette": []}


def register_worlds(worlds_config: Dict[int, Dict[str, Any]],
                    tileset_themes: Dict[int, Dict[str, Any]],
                    pixel_icons_raw: Dict[str, List[str]],
                    extra_loc: Dict[str, str]):
    """Регистрирует миры 8, 9, 10 во всех реестрах game.py / levels.py."""
    for wid, cfg in EXTRA_WORLDS_CONFIG.items():
        worlds_config[wid] = dict(cfg)
    for wid, th in EXTRA_TILESET_THEMES.items():
        tileset_themes[wid] = dict(th)
    for k, v in EXTRA_PIXEL_ICONS.items():
        pixel_icons_raw[k] = list(v)
    extra_loc.update(EXTRA_LOC_STRINGS)


# ==============================================================================
# ПРОЦЕДУРНЫЕ ПИКСЕЛЬНЫЕ ФОНЫ И НАГРАДЫ (БЕЗ ВНЕШНИХ ФАЙЛОВ)
# ==============================================================================
def create_matrix_bg() -> pygame.Surface:
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    surf.fill((3, 10, 6))
    # Тонкая цифровая сетка на фоне
    for x in range(0, INTERNAL_WIDTH, 32):
        pygame.draw.line(surf, (8, 28, 16), (x, 0), (x, INTERNAL_HEIGHT))
    for y in range(0, INTERNAL_HEIGHT, 32):
        pygame.draw.line(surf, (8, 28, 16), (0, y), (INTERNAL_WIDTH, y))
    rng = random.Random(808)
    for _ in range(95):
        bx = rng.randint(0, INTERNAL_WIDTH // 16 - 1) * 16 + 4
        by = rng.randint(0, INTERNAL_HEIGHT // 16 - 1) * 16 + 4
        col = rng.choice([(14, 72, 34), (20, 108, 52), (32, 152, 72)])
        pygame.draw.rect(surf, col, (bx, by, 4, 8))
    return surf


def create_labyrinth_bg() -> pygame.Surface:
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    surf.fill((20, 18, 26))
    bw, bh = 64, 32
    for row in range(0, INTERNAL_HEIGHT // bh + 1):
        y = row * bh
        off = (bw // 2) if (row % 2 == 1) else 0
        for col_i in range(-1, INTERNAL_WIDTH // bw + 2):
            x = col_i * bw + off
            tone = 26 + ((row * 7 + col_i * 13) % 10)
            pygame.draw.rect(surf, (tone, tone - 2, tone + 6), (x + 1, y + 1, bw - 2, bh - 2))
    # Тусклые ниши-арки на дальнем плане
    for ax in range(96, INTERNAL_WIDTH, 256):
        pygame.draw.rect(surf, (14, 12, 20), (ax, 190, 68, 160))
        pygame.draw.rect(surf, (48, 38, 34), (ax - 4, 186, 76, 6))
        # Тёплый огонёк факела на стене
        pygame.draw.rect(surf, (186, 102, 34), (ax + 30, 224, 8, 18))
        pygame.draw.rect(surf, (252, 198, 72), (ax + 32, 218, 4, 8))
    return surf


def create_darkness_bg() -> pygame.Surface:
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    surf.fill((4, 4, 8))
    rng = random.Random(1010)
    for _ in range(70):
        px = rng.randint(0, INTERNAL_WIDTH - 4)
        py = rng.randint(0, INTERNAL_HEIGHT - 4)
        c = rng.randint(14, 32)
        pygame.draw.rect(surf, (c, c + 2, c + 8), (px, py, 2, 2))
    return surf


def create_matrix_reward() -> pygame.Surface:
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.rect(s, (4, 18, 10), (2, 2, 12, 12))
    pygame.draw.rect(s, (26, 214, 92), (3, 3, 10, 10))
    pygame.draw.rect(s, (10, 48, 24), (5, 5, 6, 6))
    pygame.draw.rect(s, (176, 255, 198), (6, 6, 4, 4))
    pygame.draw.rect(s, (255, 255, 255), (7, 7, 2, 2))
    return pygame.transform.scale(s, (64, 64))


def create_labyrinth_reward() -> pygame.Surface:
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    # Золотая руна / ключ-медальон
    pygame.draw.rect(s, (18, 14, 22), (4, 2, 8, 8))
    pygame.draw.rect(s, (252, 198, 56), (5, 3, 6, 6))
    pygame.draw.rect(s, (24, 20, 32), (7, 5, 2, 2))
    pygame.draw.rect(s, (18, 14, 22), (6, 9, 4, 6))
    pygame.draw.rect(s, (244, 168, 42), (7, 9, 2, 5))
    pygame.draw.rect(s, (255, 238, 142), (9, 11, 2, 2))
    pygame.draw.rect(s, (255, 238, 142), (9, 13, 3, 1))
    return pygame.transform.scale(s, (64, 64))


def create_darkness_reward() -> pygame.Surface:
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.circle(s, (168, 212, 255, 90), (8, 8), 7)
    pygame.draw.circle(s, (216, 240, 255, 190), (8, 8), 5)
    pygame.draw.circle(s, (255, 255, 255, 255), (8, 8), 3)
    return pygame.transform.scale(s, (64, 64))


def create_key_icon() -> pygame.Surface:
    s = pygame.Surface((14, 14), pygame.SRCALPHA)
    pygame.draw.rect(s, (18, 12, 10), (2, 4, 5, 5))
    pygame.draw.rect(s, (252, 204, 62), (3, 5, 3, 3))
    pygame.draw.rect(s, (24, 18, 20), (4, 6, 1, 1))
    pygame.draw.rect(s, (252, 204, 62), (6, 6, 6, 2))
    pygame.draw.rect(s, (255, 244, 168), (9, 8, 1, 2))
    pygame.draw.rect(s, (255, 244, 168), (11, 8, 1, 2))
    return pygame.transform.scale(s, (34, 34))


# ==============================================================================
# ПОМОЩНИК РАСЧЁТА ДОСЯГАЕМОСТИ
# ==============================================================================
def _safe_gap(dy: float, max_gap: float = MAX_SAFE_GAP_FLAT) -> float:
    if dy > 0:
        ratio = min(1.0, dy / (MAX_SAFE_HEIGHT_DIFF * 1.35))
        return max_gap * max(0.45, 1.0 - ratio)
    return max_gap + min(abs(dy) * 0.35, 90.0)


# ==============================================================================
# ГЕНЕРАТОР МИРА 8: МАТРИЦА (150 УРОВНЕЙ)
# ==============================================================================
def generate_matrix_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    lid = max(1, min(LEVELS_PER_NEW_WORLD, int(level_id)))
    rng = random.Random(WORLD_ID_MATRIX * 1000003 + lid * 10007 + (seed % 997))
    diff = min(0.95, 0.12 + (lid - 1) / (LEVELS_PER_NEW_WORLD - 1) * 0.83)

    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []
    boosts: List[Dict[str, Any]] = []

    cur_x, cur_y = 90.0, 500.0
    platforms.append({"rect": [cur_x, cur_y, 240.0, 34.0], "type": "safe"})
    start_pos = (cur_x + 65.0, cur_y - 48.0)
    cur_x += 240.0

    num_sections = 8 + int(diff * 9)
    glitch_chance = 0.22 + diff * 0.38
    spike_chance = 0.18 + diff * 0.30
    chk_step = 4 if lid < 90 else 5

    for s_idx in range(num_sections):
        if s_idx > 0 and s_idx % chk_step == 0 and s_idx < num_sections - 1:
            gap = 65.0
            cur_x += gap
            cur_y = max(360.0, min(520.0, cur_y))
            platforms.append({"rect": [cur_x, cur_y, 170.0, 32.0], "type": "safe"})
            checkpoints.append((cur_x + 52.0, cur_y - 40.0))
            cur_x += 170.0
            continue

        pattern = rng.choice(["glitch_run", "boost_jump", "matrix_steps", "data_gap"])

        if pattern == "glitch_run":
            steps = 2 + (1 if diff > 0.45 and rng.random() < 0.6 else 0)
            cycle = max(2.8, 3.6 - diff * 0.65)
            solid_ratio = max(0.58, 0.70 - diff * 0.10)
            for k in range(steps):
                gap = rng.uniform(68.0, min(145.0, 96.0 + diff * 46.0))
                cur_x += gap
                ny = max(280.0, min(540.0, cur_y + rng.uniform(-55.0, 55.0)))
                dy = cur_y - ny
                if dy > MAX_SAFE_HEIGHT_DIFF:
                    ny = cur_y - MAX_SAFE_HEIGHT_DIFF
                cur_y = ny
                w = max(92.0, 148.0 - diff * 42.0)
                platforms.append({
                    "rect": [cur_x, cur_y, w, 28.0],
                    "type": "glitch",
                    "cycle": cycle,
                    "solid_ratio": solid_ratio,
                    "phase": (k * 0.75 + rng.random() * 0.4) % cycle,
                })
                cur_x += w

        elif pattern == "boost_jump" and cur_y > 330.0:
            cur_x += 65.0
            pad_w = 120.0
            platforms.append({"rect": [cur_x, cur_y, pad_w, 30.0], "type": "normal"})
            boosts.append({"rect": [cur_x + pad_w * 0.3, cur_y - 12.0, 48.0, 12.0], "force": 780.0})
            cur_x += pad_w + rng.uniform(70.0, 115.0)
            high_y = max(210.0, cur_y - rng.uniform(135.0, 175.0))
            high_w = max(110.0, 165.0 - diff * 35.0)
            platforms.append({"rect": [cur_x, high_y, high_w, 30.0], "type": "normal"})
            cur_y = high_y
            cur_x += high_w

        elif pattern == "data_gap":
            gap = rng.uniform(85.0, _safe_gap(0.0, 165.0))
            hazards.append({
                "rect": [cur_x + gap * 0.12, cur_y + 110.0, max(24.0, gap * 0.76), 28.0],
                "type": "spikes", "subtype": "gap",
            })
            cur_x += gap
            w = max(100.0, 175.0 - diff * 50.0)
            p_type = "glitch" if rng.random() < glitch_chance * 0.6 else "normal"
            plat: Dict[str, Any] = {"rect": [cur_x, cur_y, w, 30.0], "type": p_type}
            if p_type == "glitch":
                plat.update({"cycle": 3.4, "solid_ratio": 0.66, "phase": rng.random() * 1.8})
            platforms.append(plat)
            if p_type == "normal" and w > 140.0 and rng.random() < spike_chance:
                hazards.append({
                    "rect": [cur_x + w * 0.36, cur_y - 20.0, w * 0.28, 20.0],
                    "type": "spikes", "subtype": "platform",
                })
            cur_x += w

        else:
            steps = 2 + int(rng.random() * 2)
            for _ in range(steps):
                target_dy = rng.uniform(-75.0, 75.0)
                ny = max(250.0, min(550.0, cur_y + target_dy))
                actual_dy = cur_y - ny
                max_g = _safe_gap(actual_dy, 170.0)
                gap = rng.uniform(58.0, max(62.0, max_g * (0.55 + diff * 0.28)))
                cur_x += gap
                cur_y = ny
                w = max(92.0, 170.0 - diff * 52.0)
                is_gl = rng.random() < glitch_chance * 0.5
                plat = {"rect": [cur_x, cur_y, w, 30.0], "type": "glitch" if is_gl else "normal"}
                if is_gl:
                    plat.update({"cycle": max(2.9, 3.6 - diff * 0.5), "solid_ratio": 0.64, "phase": rng.random() * 2.0})
                platforms.append(plat)
                cur_x += w

    cur_x += 80.0
    end_w = 240.0
    end_y = max(340.0, min(500.0, cur_y))
    platforms.append({"rect": [cur_x, end_y, end_w, 36.0], "type": "reward_pedestal"})

    return {
        "world_id": WORLD_ID_MATRIX, "level_id": lid, "seed": seed,
        "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
        "cannons": [], "icecreams": [], "vehicle": None,
        "boosts": boosts, "keys": [], "lanterns": [],
        "start_pos": start_pos,
        "reward_pos": (cur_x + end_w / 2.0, end_y - 62.0),
        "total_width": cur_x + end_w + 300.0,
    }


# ==============================================================================
# ГЕНЕРАТОР МИРА 9: ЛАБИРИНТ (150 УРОВНЕЙ)
# ==============================================================================
def generate_labyrinth_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    lid = max(1, min(LEVELS_PER_NEW_WORLD, int(level_id)))
    rng = random.Random(WORLD_ID_LABYRINTH * 1000003 + lid * 10007 + (seed % 997))
    diff = min(0.95, 0.12 + (lid - 1) / (LEVELS_PER_NEW_WORLD - 1) * 0.83)

    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []
    keys: List[Dict[str, Any]] = []

    cur_x, cur_y = 80.0, 520.0
    platforms.append({"rect": [cur_x, cur_y, 240.0, 36.0], "type": "safe"})
    start_pos = (cur_x + 65.0, cur_y - 48.0)
    cur_x += 240.0

    num_rooms = 5 + int(diff * 6)
    door_counter = 0

    for r_idx in range(num_rooms):
        if r_idx > 0 and r_idx % 3 == 0 and r_idx < num_rooms - 1:
            cur_x += 55.0
            platforms.append({"rect": [cur_x, cur_y, 160.0, 36.0], "type": "safe"})
            checkpoints.append((cur_x + 56.0, cur_y - 40.0))
            cur_x += 160.0

        room_type = rng.choice(["key_chamber", "split_corridor", "pillar_maze", "vault_steps"])

        if room_type == "key_chamber" or (r_idx == num_rooms - 2 and door_counter == 0):
            # Комната с ключом на верхнем уступе и запертой каменной дверью прямо перед выходом!
            door_counter += 1
            key_id = door_counter

            floor_w = 430.0
            platforms.append({"rect": [cur_x, cur_y, floor_w, 36.0], "type": "normal"})
            # Каменная перекладина-стена над дверью (запрещает перепрыгнуть дверь!)
            door_x = cur_x + floor_w - 44.0
            door_h = 132.0
            door_y = cur_y - door_h
            platforms.append({"rect": [door_x, 80.0, 30.0, max(20.0, door_y - 80.0)], "type": "normal"})
            platforms.append({
                "rect": [door_x, door_y, 30.0, door_h],
                "type": "door",
                "door_id": key_id,
                "opened": False,
            })

            # Промежуточный уступ и верхний балкон с ключом (гарантированно достижимый шаг <= 88px!)
            step_x = cur_x + 70.0
            step_y = cur_y - 82.0
            platforms.append({"rect": [step_x, step_y, 96.0, 24.0], "type": "normal"})

            balc_x = step_x + 130.0
            balc_y = step_y - 80.0
            platforms.append({"rect": [balc_x, balc_y, 128.0, 24.0], "type": "normal"})
            keys.append({"id": key_id, "pos": [balc_x + 64.0, balc_y - 30.0], "collected": False})

            # Небольшие шипы на полу под ключом (можно безопасно обойти сверху или перепрыгнуть)
            if rng.random() < 0.35 + diff * 0.45:
                hazards.append({
                    "rect": [cur_x + 175.0, cur_y - 20.0, 56.0, 20.0],
                    "type": "spikes", "subtype": "platform",
                })
            cur_x += floor_w

        elif room_type == "split_corridor":
            # Развилка: нижний (шире, но с шипами) и верхний (уже, но чище) ярусы
            gap = rng.uniform(55.0, 90.0)
            cur_x += gap
            seg_w = 340.0
            platforms.append({"rect": [cur_x, cur_y, seg_w, 34.0], "type": "normal"})
            upper_y = cur_y - 96.0
            platforms.append({"rect": [cur_x + 56.0, upper_y, 224.0, 22.0], "type": "normal"})
            # Шипы внизу, чтобы был стимул идти верхом (но всё ещё перепрыгиваются)
            hazards.append({
                "rect": [cur_x + 115.0, cur_y - 20.0, 62.0, 20.0],
                "type": "spikes", "subtype": "platform",
            })
            if diff > 0.45:
                hazards.append({
                    "rect": [cur_x + 240.0, cur_y - 20.0, 44.0, 20.0],
                    "type": "spikes", "subtype": "platform",
                })
            cur_x += seg_w

        elif room_type == "pillar_maze":
            # Серия колонн с потолочной аркой
            for k in range(2 + (1 if diff > 0.55 else 0)):
                gap = rng.uniform(65.0, 128.0)
                cur_x += gap
                ny = max(310.0, min(550.0, cur_y + rng.uniform(-60.0, 60.0)))
                if cur_y - ny > MAX_SAFE_HEIGHT_DIFF:
                    ny = cur_y - MAX_SAFE_HEIGHT_DIFF
                cur_y = ny
                pw = max(92.0, 145.0 - diff * 36.0)
                platforms.append({"rect": [cur_x, cur_y, pw, 30.0], "type": "normal"})
                # Потолочная плита высоко над головой для ощущения лабиринта
                ceil_y = cur_y - 165.0
                if ceil_y > 90.0:
                    platforms.append({"rect": [cur_x - 10.0, ceil_y, pw + 20.0, 22.0], "type": "normal"})
                cur_x += pw

        else:
            # Каменные ступени со спусками и хрупким мостиком
            steps = 2 + int(diff > 0.4)
            for k in range(steps):
                cur_x += rng.uniform(62.0, 118.0)
                ny = max(300.0, min(550.0, cur_y + (rng.uniform(-75.0, -35.0) if k % 2 == 0 else rng.uniform(25.0, 68.0))))
                if cur_y - ny > MAX_SAFE_HEIGHT_DIFF:
                    ny = cur_y - MAX_SAFE_HEIGHT_DIFF
                cur_y = ny
                w = max(96.0, 152.0 - diff * 38.0)
                pt = "crumble" if (rng.random() < 0.25 + diff * 0.25) else "normal"
                platforms.append({"rect": [cur_x, cur_y, w, 28.0], "type": pt})
                cur_x += w

    cur_x += 75.0
    end_w = 240.0
    end_y = max(360.0, min(520.0, cur_y))
    platforms.append({"rect": [cur_x, end_y, end_w, 36.0], "type": "reward_pedestal"})

    return {
        "world_id": WORLD_ID_LABYRINTH, "level_id": lid, "seed": seed,
        "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
        "cannons": [], "icecreams": [], "vehicle": None,
        "boosts": [], "keys": keys, "lanterns": [],
        "start_pos": start_pos,
        "reward_pos": (cur_x + end_w / 2.0, end_y - 62.0),
        "total_width": cur_x + end_w + 300.0,
    }


# ==============================================================================
# ГЕНЕРАТОР МИРА 10: ТЕМНОТА (150 УРОВНЕЙ)
# ==============================================================================
def generate_darkness_level(level_id: int, seed: int = 0) -> Dict[str, Any]:
    lid = max(1, min(LEVELS_PER_NEW_WORLD, int(level_id)))
    rng = random.Random(WORLD_ID_DARKNESS * 1000003 + lid * 10007 + (seed % 997))
    diff = min(0.95, 0.10 + (lid - 1) / (LEVELS_PER_NEW_WORLD - 1) * 0.85)

    # Радиус фонаря вокруг игрока плавно сужается от 285px на уровне 1 до 165px на уровне 150
    light_radius = max(165, int(285 - diff * 120))

    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []
    lanterns: List[Dict[str, Any]] = []

    cur_x, cur_y = 90.0, 500.0
    platforms.append({"rect": [cur_x, cur_y, 260.0, 36.0], "type": "safe"})
    lanterns.append({"pos": (cur_x + 180.0, cur_y - 44.0), "radius": 115})
    start_pos = (cur_x + 65.0, cur_y - 48.0)
    cur_x += 260.0

    num_sections = 8 + int(diff * 8)
    chk_step = 4 if lid < 85 else 5

    for s_idx in range(num_sections):
        if s_idx > 0 and s_idx % chk_step == 0 and s_idx < num_sections - 1:
            cur_x += 64.0
            cur_y = max(360.0, min(520.0, cur_y))
            platforms.append({"rect": [cur_x, cur_y, 180.0, 34.0], "type": "safe"})
            checkpoints.append((cur_x + 60.0, cur_y - 40.0))
            lanterns.append({"pos": (cur_x + 120.0, cur_y - 48.0), "radius": 120})
            cur_x += 180.0
            continue

        steps = 2 + int(rng.random() * 2)
        for k in range(steps):
            ny = max(290.0, min(550.0, cur_y + rng.uniform(-68.0, 68.0)))
            if cur_y - ny > MAX_SAFE_HEIGHT_DIFF:
                ny = cur_y - MAX_SAFE_HEIGHT_DIFF
            max_g = _safe_gap(cur_y - ny, 152.0)
            gap = rng.uniform(55.0, max(60.0, max_g * (0.55 + diff * 0.28)))
            cur_x += gap
            cur_y = ny

            w = max(106.0, 190.0 - diff * 54.0)
            p_type = "crumble" if (rng.random() < 0.14 + diff * 0.20) else "normal"
            platforms.append({"rect": [cur_x, cur_y, w, 32.0], "type": p_type})

            # Слабый маяк ориентира, чтобы не было несправедливых слепых прыжков
            if k == 0 and rng.random() < (0.85 - diff * 0.35):
                lanterns.append({"pos": (cur_x + w * 0.5, cur_y - 42.0), "radius": max(76, int(112 - diff * 30))})

            # Честные шипы (всегда с огоньком-подсказкой неподалёку)
            if p_type == "normal" and w > 142.0 and rng.random() < (0.16 + diff * 0.28):
                sx = cur_x + w * 0.36
                sw = w * 0.28
                hazards.append({"rect": [sx, cur_y - 20.0, sw, 20.0], "type": "spikes", "subtype": "platform"})
                lanterns.append({"pos": (sx + sw / 2.0, cur_y - 34.0), "radius": 58, "tint": "warn"})

            cur_x += w

    cur_x += 75.0
    end_w = 240.0
    end_y = max(350.0, min(510.0, cur_y))
    platforms.append({"rect": [cur_x, end_y, end_w, 36.0], "type": "reward_pedestal"})
    lanterns.append({"pos": (cur_x + end_w / 2.0, end_y - 62.0), "radius": 180})

    return {
        "world_id": WORLD_ID_DARKNESS, "level_id": lid, "seed": seed,
        "platforms": platforms, "hazards": hazards, "checkpoints": checkpoints,
        "cannons": [], "icecreams": [], "vehicle": None,
        "boosts": [], "keys": [], "lanterns": lanterns,
        "light_radius": light_radius,
        "start_pos": start_pos,
        "reward_pos": (cur_x + end_w / 2.0, end_y - 62.0),
        "total_width": cur_x + end_w + 300.0,
    }


def generate_extra_level(world_id: int, level_id: int, seed: int = 0) -> Dict[str, Any]:
    if world_id == WORLD_ID_MATRIX:
        return generate_matrix_level(level_id, seed)
    if world_id == WORLD_ID_LABYRINTH:
        return generate_labyrinth_level(level_id, seed)
    if world_id == WORLD_ID_DARKNESS:
        return generate_darkness_level(level_id, seed)
    raise ValueError(f"Unknown extra world_id: {world_id}")


# ==============================================================================
# ВИЗУАЛЬНЫЕ ЭФФЕКТЫ И РЕНДЕРЕРЫ СПЕЦМЕХАНИК
# ==============================================================================
class MatrixRainEffect:
    """Лёгкий пиксельный дождь из зелёных символов на фоне мира «Матрица»."""
    def __init__(self, columns: int = 44):
        rng = random.Random(1337)
        self.drops: List[Dict[str, float]] = []
        for i in range(columns):
            self.drops.append({
                "x": (i * (INTERNAL_WIDTH / columns)) + rng.uniform(0, 8),
                "y": rng.uniform(-INTERNAL_HEIGHT, INTERNAL_HEIGHT),
                "speed": rng.uniform(95.0, 230.0),
                "len": rng.randint(5, 13),
            })

    def update(self, dt: float):
        for d in self.drops:
            d["y"] += d["speed"] * dt
            if d["y"] - d["len"] * 14 > INTERNAL_HEIGHT:
                d["y"] = random.uniform(-160.0, -20.0)
                d["speed"] = random.uniform(95.0, 230.0)

    def draw(self, surface: pygame.Surface, cam_x: float):
        t_tick = int(pygame.time.get_ticks() / 120)
        for idx, d in enumerate(self.drops):
            sx = int((d["x"] - cam_x * 0.12) % INTERNAL_WIDTH)
            head_y = int(d["y"])
            length = int(d["len"])
            for k in range(length):
                sy = head_y - k * 14
                if -12 <= sy <= INTERNAL_HEIGHT:
                    if k == 0:
                        col = (182, 255, 198)
                    elif k < 3:
                        col = (52, 214, 102)
                    else:
                        col = (16, 104, 48)
                    # Чередующийся пиксельный глиф 0/1
                    if ((t_tick + idx + k) % 2) == 0:
                        pygame.draw.rect(surface, col, (sx, sy, 6, 8))
                        pygame.draw.rect(surface, (4, 16, 8), (sx + 2, sy + 2, 2, 4))
                    else:
                        pygame.draw.rect(surface, col, (sx + 2, sy, 3, 8))


class DarknessRenderer:
    """Быстрая маска темноты (¼ разрешения) с мягкими кругами света."""
    SCALE = 4  # 320x180 -> масштабируется на 1280x720

    def __init__(self):
        self.lw = INTERNAL_WIDTH // self.SCALE
        self.lh = INTERNAL_HEIGHT // self.SCALE
        self.mask = pygame.Surface((self.lw, self.lh), pygame.SRCALPHA)
        self.light_cache: Dict[Tuple[int, int], pygame.Surface] = {}

    def _punch_light(self, cx: float, cy: float, radius: float, intensity: float = 1.0):
        r = max(8, int(radius / self.SCALE))
        alpha_cut = max(0, min(255, int(248 * intensity)))
        lx = int(cx / self.SCALE)
        ly = int(cy / self.SCALE)
        # Три ступенчатых кольца дают приятный 16-битный переход света без тяжёлого blur
        rings = (
            (r, int(alpha_cut * 0.35)),
            (int(r * 0.72), int(alpha_cut * 0.68)),
            (int(r * 0.44), alpha_cut),
        )
        for rr, cut in rings:
            target_a = max(0, 248 - cut)
            pygame.draw.circle(self.mask, (0, 0, 0, target_a), (lx, ly), rr)

    def draw(
        self,
        surface: pygame.Surface,
        player_center: Tuple[float, float],
        cam_x: float,
        cam_y: float,
        base_radius: int,
        lanterns: List[Dict[str, Any]],
        checkpoints: List[Tuple[float, float]],
        active_checkpoints: List[bool],
        reward_pos: Tuple[float, float],
        t_now: float,
    ):
        self.mask.fill((4, 4, 10, 248))

        # Дышащий фонарь вокруг Speedy
        flicker = math.sin(t_now * 5.2) * 8.0 + math.sin(t_now * 11.7) * 3.0
        self._punch_light(player_center[0] - cam_x, player_center[1] - cam_y, base_radius + flicker, 1.0)

        # Светлячки-маяки вдоль уровня
        for ln in lanterns:
            lx, ly = ln["pos"]
            sx = lx - cam_x
            if -240 <= sx <= INTERNAL_WIDTH + 240:
                rad = ln.get("radius", 95) + math.sin(t_now * 3.6 + lx * 0.05) * 6.0
                self._punch_light(sx, ly - cam_y, rad, 0.78 if ln.get("tint") != "warn" else 0.56)

        # Чекпоинты
        for idx, (cx, cy) in enumerate(checkpoints):
            sx = cx - cam_x
            if -200 <= sx <= INTERNAL_WIDTH + 200:
                is_act = active_checkpoints[idx] if idx < len(active_checkpoints) else False
                self._punch_light(sx, cy - cam_y, 130 if is_act else 76, 0.90 if is_act else 0.52)

        # Финишная сфера
        rx = reward_pos[0] - cam_x
        if -260 <= rx <= INTERNAL_WIDTH + 260:
            self._punch_light(rx, reward_pos[1] - cam_y, 185 + math.sin(t_now * 3.2) * 10.0, 1.0)

        big = pygame.transform.scale(self.mask, (INTERNAL_WIDTH, INTERNAL_HEIGHT))
        surface.blit(big, (0, 0))


# Общие переиспользуемые инстансы эффектов
matrix_rain = MatrixRainEffect()
darkness_fx = DarknessRenderer()
_KEY_ICON_SURF: Optional[pygame.Surface] = None


def get_key_sprite() -> pygame.Surface:
    global _KEY_ICON_SURF
    if _KEY_ICON_SURF is None:
        _KEY_ICON_SURF = create_key_icon()
    return _KEY_ICON_SURF