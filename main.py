import os
import sys
import traceback

# Отключаем дублирование touch -> mouse в SDL2 на Android (чтобы не было двойных кликов)
if "ANDROID_ARGUMENT" in os.environ or "P4A_BOOTSTRAP" in os.environ:
    os.environ.setdefault("SDL_HINT_TOUCH_MOUSE_EVENTS", "0")
    os.environ.setdefault("SDL_HINT_MOUSE_TOUCH_EVENTS", "0")
    os.environ.setdefault("SDL_HINT_ORIENTATIONS", "LandscapeLeft LandscapeRight")

# Позволяет тестить мобильный интерфейс прямо на ПК: python main.py --mobile
if "--mobile" in sys.argv:
    os.environ["SPEEDY_MOBILE"] = "1"


def _write_crash_log(text: str):
    candidates = []
    if os.environ.get("ANDROID_PRIVATE"):
        candidates.append(os.path.join(os.environ["ANDROID_PRIVATE"], "speedy2_crash.log"))
    candidates.append(os.path.join(os.path.abspath("."), "speedy2_crash.log"))
    for path in candidates:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return
        except Exception:
            pass


def main():
    try:
        import game
        app = game.Game()
        app.run()
    except Exception:
        err = traceback.format_exc()
        print(err)
        _write_crash_log(err)
        raise


if __name__ == "__main__":
    main()