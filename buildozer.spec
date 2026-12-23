[app]
title = Speedy 2
package.name = speedy2
package.domain = org.hykergames
source.dir = .
entrypoint = main.py
source.include_exts = py,png,jpg,jpeg,webp,ttf,otf,wav,ogg,mp3,txt,json
source.exclude_dirs = build,dist,bin,__pycache__,.git,.buildozer,venv
version = 2.0.0

# Рецепта pygame-ce в python-for-android нет, поэтому обычный pygame
requirements = python3,pygame,pyjnius

orientation = landscape
fullscreen = 1

# Если есть иконка игры (512x512 png), раскомментируйте:
# icon.filename = %(source.dir)s/Assets/icon.png

android.permissions = INTERNET
android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.debug_artifact = apk
p4a.bootstrap = sdl2
# Фиксированная версия: Python 3.11, совместим с pygame из рецепта
p4a.branch = v2024.01.21
android.ndk = 25b

[buildozer]
log_level = 2
warn_on_root = 1