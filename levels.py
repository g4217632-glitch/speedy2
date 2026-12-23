"""
Speedy 2 - Level Generation, Reachability Engine & Multi-World Registry
Содержит 3 мира:
  - Мир 1 (Космос): 193 страны ООН
  - Мир 2 (Зеленая тропа): 78 повышенно сложных джунглевых секторов
  - Мир 3 (Рай): 50 ультра-сложных небесных секторов
Полный расчет баллистики прыжка и многослойная защита от невозможности.
"""

import math
import random
import hashlib
from typing import Dict, List, Tuple, Any
from localization import get_country_name_ru

# ==============================================================================
# ФИЗИЧЕСКИЕ КОНСТАНТЫ И РАСЧЁТ ДОСЯГАЕМОСТИ
# ==============================================================================
PLAYER_SPEED: float = 320.0
PLAYER_ACCELERATION: float = 2200.0
JUMP_FORCE: float = 580.0
GRAVITY: float = 1200.0

MAX_JUMP_DISTANCE: float = 300.0
MAX_SAFE_GAP: float = 210.0
MAX_SAFE_HEIGHT_DIFFERENCE: float = 105.0

# ==============================================================================
# КОНФИГУРАЦИЯ МИРОВ
# ==============================================================================
WORLDS_CONFIG = {
    1: {
        "id": 1,
        "name_key": "WORLD_1_NAME",
        "tab_key": "TAB_WORLD_1",
        "total_levels": 193,
        "reward_type": "silhouette",
    },
    2: {
        "id": 2,
        "name_key": "WORLD_2_NAME",
        "tab_key": "TAB_WORLD_2",
        "total_levels": 78,
        "reward_type": "jungle",
    },
    3: {
        "id": 3,
        "name_key": "WORLD_3_NAME",
        "tab_key": "TAB_WORLD_3",
        "total_levels": 50,
        "reward_type": "heavenbox",
    }
}

# ==============================================================================
# ДАННЫЕ ДЛЯ МИРА 1: 193 СТРАНЫ ООН
# ==============================================================================
COUNTRY_RAW_DATA = [
    ("Afghanistan", "AFG"), ("Albania", "ALB"), ("Algeria", "DZA"), ("Andorra", "AND"), ("Angola", "AGO"),
    ("Antigua and Barbuda", "ATG"), ("Argentina", "ARG"), ("Armenia", "ARM"), ("Australia", "AUS"), ("Austria", "AUT"),
    ("Azerbaijan", "AZE"), ("Bahamas", "BHS"), ("Bahrain", "BHR"), ("Bangladesh", "BGD"), ("Barbados", "BRB"),
    ("Belarus", "BLR"), ("Belgium", "BEL"), ("Belize", "BLZ"), ("Benin", "BEN"), ("Bhutan", "BTN"),
    ("Bolivia", "BOL"), ("Bosnia and Herzegovina", "BIH"), ("Botswana", "BWA"), ("Brazil", "BRA"), ("Brunei", "BRN"),
    ("Bulgaria", "BGR"), ("Burkina Faso", "BFA"), ("Burundi", "BDI"), ("Cabo Verde", "CPV"), ("Cambodia", "KHM"),
    ("Cameroon", "CMR"), ("Canada", "CAN"), ("Central African Republic", "CAF"), ("Chad", "TCD"), ("Chile", "CHL"),
    ("China", "CHN"), ("Colombia", "COL"), ("Comoros", "COM"), ("Congo (Congo-Brazzaville)", "COG"), ("Costa Rica", "CRI"),
    ("Croatia", "HRV"), ("Cuba", "CUB"), ("Cyprus", "CYP"), ("Czechia", "CZE"), ("Democratic Republic of the Congo", "COD"),
    ("Denmark", "DNK"), ("Djibouti", "DJI"), ("Dominica", "DMA"), ("Dominican Republic", "DOM"), ("Ecuador", "ECU"),
    ("Egypt", "EGY"), ("El Salvador", "SLV"), ("Equatorial Guinea", "GNQ"), ("Eritrea", "ERI"), ("Estonia", "EST"),
    ("Eswatini", "SWZ"), ("Ethiopia", "ETH"), ("Fiji", "FJI"), ("Finland", "FIN"), ("France", "FRA"),
    ("Gabon", "GAB"), ("Gambia", "GMB"), ("Georgia", "GEO"), ("Germany", "DEU"), ("Ghana", "GHA"),
    ("Greece", "GRC"), ("Grenada", "GRD"), ("Guatemala", "GTM"), ("Guinea", "GIN"), ("Guinea-Bissau", "GNB"),
    ("Guyana", "GUY"), ("Haiti", "HTI"), ("Honduras", "HND"), ("Hungary", "HUN"), ("Iceland", "ISL"),
    ("India", "IND"), ("Indonesia", "IDN"), ("Iran", "IRN"), ("Iraq", "IRQ"), ("Ireland", "IRL"),
    ("Israel", "ISR"), ("Italy", "ITA"), ("Ivory Coast", "CIV"), ("Jamaica", "JAM"), ("Japan", "JPN"),
    ("Jordan", "JOR"), ("Kazakhstan", "KAZ"), ("Kenya", "KEN"), ("Kiribati", "KIR"), ("Kuwait", "KWT"),
    ("Kyrgyzstan", "KGZ"), ("Laos", "LAO"), ("Latvia", "LVA"), ("Lebanon", "LBN"), ("Lesotho", "LSO"),
    ("Liberia", "LBR"), ("Libya", "LBY"), ("Liechtenstein", "LIE"), ("Lithuania", "LTU"), ("Luxembourg", "LUX"),
    ("Madagascar", "MDG"), ("Malawi", "MWI"), ("Malaysia", "MYS"), ("Maldives", "MDV"), ("Mali", "MLI"),
    ("Malta", "MLT"), ("Marshall Islands", "MHL"), ("Mauritania", "MRT"), ("Mauritius", "MUS"), ("Mexico", "MEX"),
    ("Micronesia", "FSM"), ("Moldova", "MDA"), ("Monaco", "MCO"), ("Mongolia", "MNG"), ("Montenegro", "MNE"),
    ("Morocco", "MAR"), ("Mozambique", "MOZ"), ("Myanmar", "MMR"), ("Namibia", "NAM"), ("Nauru", "NRU"),
    ("Nepal", "NPL"), ("Netherlands", "NLD"), ("New Zealand", "NZL"), ("Nicaragua", "NIC"), ("Niger", "NER"),
    ("Nigeria", "NGA"), ("North Korea", "PRK"), ("North Macedonia", "MKD"), ("Norway", "NOR"), ("Oman", "OMN"),
    ("Pakistan", "PAK"), ("Palau", "PLW"), ("Panama", "PAN"), ("Papua New Guinea", "PNG"), ("Paraguay", "PRY"),
    ("Peru", "PER"), ("Philippines", "PHL"), ("Poland", "POL"), ("Portugal", "PRT"), ("Qatar", "QAT"),
    ("Romania", "ROU"), ("Russia", "RUS"), ("Rwanda", "RWA"), ("Saint Kitts and Nevis", "KNA"), ("Saint Lucia", "LCA"),
    ("Saint Vincent and the Grenadines", "VCT"), ("Samoa", "WSM"), ("San Marino", "SMR"), ("Sao Tome and Principe", "STP"), ("Saudi Arabia", "SAU"),
    ("Senegal", "SEN"), ("Serbia", "SRB"), ("Seychelles", "SYC"), ("Sierra Leone", "SLE"), ("Singapore", "SGP"),
    ("Slovakia", "SVK"), ("Slovenia", "SVN"), ("Solomon Islands", "SLB"), ("Somalia", "SOM"), ("South Africa", "ZAF"),
    ("South Korea", "KOR"), ("South Sudan", "SSD"), ("Spain", "ESP"), ("Sri Lanka", "LKA"), ("Sudan", "SDN"),
    ("Suriname", "SUR"), ("Sweden", "SWE"), ("Switzerland", "CHE"), ("Syria", "SYR"), ("Tajikistan", "TJK"),
    ("Tanzania", "TZA"), ("Thailand", "THA"), ("Timor-Leste", "TLS"), ("Togo", "TGO"), ("Tonga", "TON"),
    ("Trinidad and Tobago", "TTO"), ("Tunisia", "TUN"), ("Turkey", "TUR"), ("Turkmenistan", "TKM"), ("Tuvalu", "TUV"),
    ("Uganda", "UGA"), ("Ukraine", "UKR"), ("United Arab Emirates", "ARE"), ("United Kingdom", "GBR"), ("United States", "USA"),
    ("Uruguay", "URY"), ("Uzbekistan", "UZB"), ("Vanuatu", "VUT"), ("Venezuela", "VEN"), ("Vietnam", "VNM"),
    ("Yemen", "YEM"), ("Zambia", "ZMB"), ("Zimbabwe", "ZWE")
]

ICONIC_SILHOUETTES: Dict[str, List[Tuple[int, int]]] = {
    "ITA": [(25, 10), (55, 12), (58, 25), (60, 45), (82, 58), (95, 72), (85, 82), (72, 75), (62, 92), (50, 88), (56, 72), (40, 58), (32, 38), (18, 25)],
    "CHL": [(60, 5), (68, 8), (52, 30), (45, 55), (38, 75), (32, 95), (22, 96), (28, 75), (35, 52), (42, 30), (50, 10)],
    "FRA": [(45, 5), (75, 15), (92, 45), (82, 80), (50, 95), (20, 82), (10, 48), (25, 18)],
    "USA": [(5, 20), (25, 15), (70, 15), (92, 22), (90, 45), (80, 55), (85, 85), (75, 75), (55, 80), (40, 72), (25, 78), (15, 60), (5, 55)],
    "GBR": [(45, 8), (62, 12), (55, 30), (70, 45), (82, 60), (75, 82), (50, 85), (35, 88), (20, 80), (35, 68), (40, 50), (30, 32), (38, 20)],
    "RUS": [(10, 25), (30, 20), (60, 18), (92, 22), (95, 45), (75, 55), (55, 62), (30, 68), (15, 58), (8, 40)],
    "DEU": [(30, 10), (65, 12), (80, 35), (75, 65), (55, 88), (35, 85), (20, 60), (25, 30)],
}


def synthesize_country_silhouette(name: str, code: str) -> List[Tuple[int, int]]:
    if code in ICONIC_SILHOUETTES:
        return ICONIC_SILHOUETTES[code]
    h = hashlib.sha256(name.encode("utf-8")).digest()
    num_pts = 12 + (h[0] % 7)
    angles = []
    for i in range(num_pts):
        base_angle = (2.0 * math.pi * i) / num_pts
        jitter = ((h[(3 + i) % len(h)] - 128) / 128.0) * (math.pi / num_pts * 0.7)
        angles.append(base_angle + jitter)
    angles.sort()
    raw = []
    for i, ang in enumerate(angles):
        rad = 0.35 + 0.55 * (h[(i * 2 + 5) % len(h)] / 255.0)
        raw.append((0.5 + rad * 0.45 * math.cos(ang), 0.5 + rad * 0.45 * math.sin(ang)))
    min_x = min(p[0] for p in raw)
    max_x = max(p[0] for p in raw)
    min_y = min(p[1] for p in raw)
    max_y = max(p[1] for p in raw)
    dx = max(max_x - min_x, 0.001)
    dy = max(max_y - min_y, 0.001)
    return [(int(10 + ((x - min_x) / dx) * 80), int(10 + ((y - min_y) / dy) * 80)) for x, y in raw]


WORLD_1_REGISTRY = []
for index, (c_name, iso_code) in enumerate(COUNTRY_RAW_DATA, start=1):
    WORLD_1_REGISTRY.append({
        "level_id": index,
        "name": get_country_name_ru(c_name),   # Русское название для отображения
        "name_en": c_name,                      # Английское — для силуэта и отладки
        "code": iso_code,
        "silhouette": synthesize_country_silhouette(c_name, iso_code)  # хэш по English
    })

# ==============================================================================
# ДАННЫЕ ДЛЯ МИРА 2 (78 СЕКТОРОВ) И МИРА 3 (50 СЕКТОРОВ)
# ==============================================================================
JUNGLE_PREFIXES = ["Тропа", "Храм", "Пик", "Водопад", "Пещера", "Овраг", "Чаща", "Руины", "Мост", "Ущелье"]
JUNGLE_SUFFIXES = ["Ягуара", "Лиан", "Древних", "Изумруда", "Теней", "Мхов", "Амазонки", "Обезьян", "Тотемов", "Забытых"]

WORLD_2_REGISTRY = []
for i in range(1, 79):
    p = JUNGLE_PREFIXES[(i * 3) % len(JUNGLE_PREFIXES)]
    s = JUNGLE_SUFFIXES[(i * 7) % len(JUNGLE_SUFFIXES)]
    name = f"{p} {s} #{i}"
    code = f"JNG-{i:02d}"
    WORLD_2_REGISTRY.append({
        "level_id": i,
        "name": name,
        "code": code,
        "silhouette": None
    })

HEAVEN_PREFIXES = ["Небесный", "Эфирный", "Священный", "Солнечный", "Астральный", "Ангельский", "Серафимский", "Золотой"]
HEAVEN_SUFFIXES = ["Чертог", "Алтарь", "Предел", "Олимп", "Шпиль", "Оплот", "Эдем", "Зенит"]

WORLD_3_REGISTRY = []
for i in range(1, 51):
    p = HEAVEN_PREFIXES[(i * 5) % len(HEAVEN_PREFIXES)]
    s = HEAVEN_SUFFIXES[(i * 3) % len(HEAVEN_SUFFIXES)]
    name = f"{p} {s} #{i}"
    code = f"HVN-{i:02d}"
    WORLD_3_REGISTRY.append({
        "level_id": i,
        "name": name,
        "code": code,
        "silhouette": None
    })


def get_level_info(world_id: int, level_id: int) -> Dict[str, Any]:
    """Получить информацию об уровне по номеру мира и уровню."""
    if world_id == 1:
        idx = max(1, min(193, level_id)) - 1
        return WORLD_1_REGISTRY[idx]
    elif world_id == 2:
        idx = max(1, min(78, level_id)) - 1
        return WORLD_2_REGISTRY[idx]
    elif world_id == 3:
        idx = max(1, min(50, level_id)) - 1
        return WORLD_3_REGISTRY[idx]
    raise ValueError(f"Unknown world_id: {world_id}")


# Для обратной совместимости
def get_country_by_level(level_id: int) -> Dict[str, Any]:
    info = get_level_info(1, level_id)
    return {
        "level_id": info["level_id"],
        "country_name": info["name"],
        "country_code": info["code"],
        "silhouette": info["silhouette"],
    }


# ==============================================================================
# ПРОВЕРКА ФИЗИЧЕСКОЙ ДОСЯГАЕМОСТИ (REACHABILITY)
# ==============================================================================
def compute_max_safe_gap(dy: float, base_max_gap: float = MAX_SAFE_GAP, max_safe_height: float = MAX_SAFE_HEIGHT_DIFFERENCE) -> float:
    if dy > 0:
        ratio = min(1.0, dy / (max_safe_height * 1.35))
        return base_max_gap * max(0.42, 1.0 - ratio)
    else:
        return base_max_gap + min(abs(dy) * 0.40, 110.0)


def validate_jump(p1: List[float], p2: List[float]) -> Tuple[bool, str]:
    gap = p2[0] - (p1[0] + p1[2])
    dy = p1[1] - p2[1]
    if dy > MAX_SAFE_HEIGHT_DIFFERENCE:
        return False, f"Vertical leap too high ({dy:.1f} > {MAX_SAFE_HEIGHT_DIFFERENCE:.1f})"
    max_allowed = compute_max_safe_gap(dy)
    if gap > max_allowed:
        return False, f"Horizontal gap too wide ({gap:.1f} > {max_allowed:.1f})"
    return True, "OK"


def validate_level(level_data: Dict[str, Any]) -> Tuple[bool, str]:
    platforms = level_data.get("platforms", [])
    hazards = level_data.get("hazards", [])
    checkpoints = level_data.get("checkpoints", [])

    if len(platforms) < 5:
        return False, "Too few platforms"

    start_pos = level_data.get("start_pos")
    if not start_pos:
        return False, "Missing start position"

    for i in range(len(platforms) - 1):
        ok, reason = validate_jump(platforms[i]["rect"], platforms[i + 1]["rect"])
        if not ok:
            return False, f"Jump {i}->{i+1}: {reason}"

    # Проверка, что шипы не перекрывают всю платформу
    for p in platforms:
        px, py, pw, ph = p["rect"]
        for h in hazards:
            hx, hy, hw, hh = h["rect"]
            if abs((hy + hh) - py) < 10.0 or (hy <= py <= hy + hh):
                overlap_start = max(px, hx)
                overlap_end = min(px + pw, hx + hw)
                if overlap_end > overlap_start and (overlap_end - overlap_start) >= pw - 45.0:
                    return False, "Platform blocked by hazard"

    return True, "VALID"


# ==============================================================================
# ПРОЦЕДУРНЫЙ ГЕНЕРАТОР ПО МИРАМ
# ==============================================================================
def _build_candidate(world_id: int, level_id: int, seed: int, relaxed: bool = False) -> Dict[str, Any]:
    rng = random.Random(seed)

    # Параметры сложности по мирам:
    if world_id == 1:
        # Мир 1: Космос (базовый, прогрессия от 0.1 до 0.7)
        diff = min(0.70, 0.05 + (level_id - 1) / 192.0 * 0.65)
        min_p_width = 130.0
        max_p_width = 220.0
        crumble_chance = 0.15
        spike_prob = 0.22
    elif world_id == 2:
        # Мир 2: Зеленая тропа (заметно сложнее, 78 уровней)
        diff = min(0.88, 0.45 + (level_id - 1) / 77.0 * 0.40)
        min_p_width = 95.0
        max_p_width = 170.0
        crumble_chance = 0.30
        spike_prob = 0.35
    else:
        # Мир 3: Рай (самый сложный, 50 уровней)
        diff = min(0.98, 0.70 + (level_id - 1) / 49.0 * 0.28)
        min_p_width = 80.0
        max_p_width = 145.0
        crumble_chance = 0.42
        spike_prob = 0.46

    if relaxed:
        diff *= 0.50
        min_p_width += 30.0
        max_p_width += 40.0
        spike_prob *= 0.5

    platforms: List[Dict[str, Any]] = []
    hazards: List[Dict[str, Any]] = []
    checkpoints: List[Tuple[float, float]] = []

    cur_x = 100.0
    cur_y = 520.0

    start_w = 380.0
    platforms.append({"rect": [cur_x, cur_y, start_w, 40.0], "type": "ground"})
    start_pos = (cur_x + 80.0, cur_y - 48.0)
    cur_x += start_w

    num_sections = 8 + int(diff * 7)

    for s_idx in range(num_sections):
        # Чекпоинты (в мире 3 они реже, что повышает сложность)
        chk_intervals = (3, 7, 11) if world_id == 3 else (2, 5, 8, 11)
        is_chk = (s_idx in chk_intervals) and (s_idx < num_sections - 1)

        if is_chk:
            target_dy = (rng.random() - 0.5) * 30.0
            next_y = max(320.0, min(540.0, cur_y + target_dy))
            actual_dy = cur_y - next_y
            max_g = compute_max_safe_gap(actual_dy)
            gap = max(40.0, min(70.0, max_g - 40.0))

            cur_x += gap
            cur_y = next_y
            w = 280.0
            platforms.append({"rect": [cur_x, cur_y, w, 40.0], "type": "safe"})
            checkpoints.append((cur_x + 60.0, cur_y - 40.0))
            cur_x += w
        else:
            steps_count = 3 + int(rng.random() * 3)
            for _ in range(steps_count):
                dy_factor = 0.70 if world_id == 3 else 0.50
                target_dy = (rng.random() - 0.5) * (MAX_SAFE_HEIGHT_DIFFERENCE * dy_factor * 2.0)
                if cur_y + target_dy > 580.0:
                    target_dy = -abs(target_dy)
                elif cur_y + target_dy < 240.0:
                    target_dy = abs(target_dy)

                next_y = cur_y + target_dy
                actual_dy = cur_y - next_y
                max_g = compute_max_safe_gap(actual_dy)

                # Ближе к границе физического максимума в Раю
                min_ratio = 0.55 if world_id == 3 else (0.45 if world_id == 2 else 0.35)
                gap_ratio = min_ratio + rng.random() * 0.35 * (0.6 + diff * 0.38)
                gap = max(50.0, min(max_g * gap_ratio, max_g - (20.0 if world_id == 3 else 30.0)))

                # Размещение шипов в ямах (subtype=gap — нужна плита-основание)
                if not relaxed and rng.random() < (spike_prob + 0.15):
                    haz_w = gap * 0.75
                    haz_x = cur_x + (gap - haz_w) / 2.0
                    hazards.append({
                        "rect": [haz_x, max(cur_y, next_y) + 120.0, haz_w, 32.0],
                        "type": "spikes",
                        "subtype": "gap"
                    })

                cur_x += gap
                cur_y = next_y
                w = max(min_p_width, max_p_width - diff * 45.0 + (rng.random() - 0.5) * 20.0)

                p_type = "crumble" if (rng.random() < crumble_chance) else "normal"
                platforms.append({"rect": [cur_x, cur_y, w, 40.0], "type": p_type})

                # Опасности на самой платформе (subtype=platform — плита не нужна)
                if not relaxed and rng.random() < spike_prob and w > 140.0 and p_type != "crumble":
                    hazards.append({
                        "rect": [cur_x + w * 0.35, cur_y - 20.0, w * 0.3, 20.0],
                        "type": "spikes",
                        "subtype": "platform"
                    })

                cur_x += w

    cur_x += 80.0
    end_w = 380.0
    platforms.append({"rect": [cur_x, cur_y, end_w, 40.0], "type": "reward_pedestal"})
    reward_pos = (cur_x + end_w / 2.0, cur_y - 65.0)

    return {
        "world_id": world_id,
        "level_id": level_id,
        "seed": seed,
        "platforms": platforms,
        "hazards": hazards,
        "checkpoints": checkpoints,
        "start_pos": start_pos,
        "reward_pos": reward_pos,
        "total_width": cur_x + end_w + 300.0
    }


def _build_safe_fallback(world_id: int, level_id: int) -> Dict[str, Any]:
    """Гарантированный безопасный шаблон при любых сбоях сидов."""
    platforms = []
    checkpoints = []
    hazards = []

    cur_x = 100.0
    cur_y = 500.0
    platforms.append({"rect": [cur_x, cur_y, 380.0, 40.0], "type": "ground"})
    start_pos = (cur_x + 80.0, cur_y - 48.0)
    cur_x += 380.0

    steps = 16 if world_id == 1 else (20 if world_id == 2 else 24)
    for i in range(steps):
        gap = 85.0
        cur_x += gap
        cur_y = 500.0 - 30.0 * (i % 3)
        w = 160.0
        p_type = "safe" if i in (5, 12, 18) else "normal"
        platforms.append({"rect": [cur_x, cur_y, w, 40.0], "type": p_type})
        if i in (5, 12, 18):
            checkpoints.append((cur_x + 50.0, cur_y - 40.0))
        cur_x += w

    cur_x += 80.0
    end_w = 380.0
    platforms.append({"rect": [cur_x, 460.0, end_w, 40.0], "type": "reward_pedestal"})
    reward_pos = (cur_x + end_w / 2.0, 460.0 - 65.0)

    return {
        "world_id": world_id,
        "level_id": level_id,
        "seed": 999999,
        "platforms": platforms,
        "hazards": hazards,
        "checkpoints": checkpoints,
        "start_pos": start_pos,
        "reward_pos": reward_pos,
        "total_width": cur_x + end_w + 300.0
    }


def generate_level(world_id: int, level_id: int, seed: int = None) -> Dict[str, Any]:
    """
    Многоуровневый генератор уровней с полной защитой от невозможности прохождения.
    """
    if seed is None:
        seed = world_id * 1000003 + level_id * 10007 + 42

    # Попытка 1: Обычная генерация
    candidate = _build_candidate(world_id, level_id, seed, relaxed=False)
    if validate_level(candidate)[0]:
        return candidate

    # Попытка 2: Перебор детерминированных сидов
    for retry in range(1, 8):
        alt_seed = seed + retry * 7919
        candidate = _build_candidate(world_id, level_id, alt_seed, relaxed=False)
        if validate_level(candidate)[0]:
            return candidate

    # Попытка 3: Смягчённая генерация
    for retry in range(1, 5):
        alt_seed = seed + retry * 31337
        candidate = _build_candidate(world_id, level_id, alt_seed, relaxed=True)
        if validate_level(candidate)[0]:
            return candidate

    # Попытка 4: Гарантированный резервный шаблон
    return _build_safe_fallback(world_id, level_id)