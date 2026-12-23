import importlib
from typing import Optional

MISSIONS = {
    1: {
        "module": "story.1",
        "title": "Миссия 1: Побег из Матрицы",
    },
    2: {
        "module": "story.2",
        "title": "Миссия 2: Матричные осколки",
    },
    3: {
        "module": "story.3",
        "title": "Миссия 3: Возвращение домой",
    },
    4: {
        "module": "story.4",
        "title": "Миссия 4: Дискач",
    },
    5: {
        "module": "story.5",
        "title": "Миссия 5: Диск-босс",
    },
    6: {
        "module": "story.6",
        "title": "Миссия 6: Скрытое лицо",
    },
    7: {
        "module": "story.7",
        "title": "Миссия 7: Д.Р.У.Г.",
    },
    8: {
        "module": "story.8",
        "title": "Миссия 8: Ад",
    },
    9: {
        "module": "story.9",
        "title": "Миссия 9: Душа",
    },
    10: {
        "module": "story.10",
        "title": "Миссия 10: Чёрный мир",
    },
    11: {
        "module": "story.11",
        "title": "Миссия 11: Погоня в Джунглях",
    },
    12: {
        "module": "story.12",
        "title": "Миссия 12: Три бомбы",
    },
    13: {
        "module": "story.13",
        "title": "Миссия 13: Бомбопад",
    },
    14: {
        "module": "story.14",
        "title": "Миссия 14: Любовное Измерение",
    },
    15: {
        "module": "story.15",
        "title": "Миссия 15: Белая кошка",
    },
    16: {
        "module": "story.16",
        "title": "Миссия 16: Тир и золотая сфера",
    },
    17: {
        "module": "story.17",
        "title": "Миссия 17: Королевская погоня",
    },
    18: {
        "module": "story.18",
        "title": "Миссия 18: Финал",
    },
    19: {
        "module": "story.19",
        "title": "Миссия 19: Титры",
    },
}


def launch_mission(mission_id: int, screen=None, **kwargs) -> Optional[bool]:
    """Запускает сюжетную миссию по её номеру (1 -> story/1.py, 2 -> story/2.py и т.д.)."""
    mod_name = f"story.{mission_id}"
    mod = importlib.import_module(mod_name)
    if hasattr(mod, "run_mission"):
        return mod.run_mission(screen=screen, **kwargs)
    return None