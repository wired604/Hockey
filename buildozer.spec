# NITRO-TUNNELS : configuration Buildozer pour l'APK Android.
# A lancer sous Linux ou WSL (pas sous Windows directement) :
#     rm -rf .buildozer
#     buildozer android debug 2>&1 | tee build.log
# L'APK sort dans ./bin/
#
# Pourquoi tout est epingle : la recette "pygame" de python-for-android ne compile pas
# contre un Python recent (erreur "longintrepr.h file not found"). On force donc
# Python 3.10 dans l'APK, avec la version de python-for-android et le NDK de la meme epoque.

[app]
title = Lancer Frappe Sous-Monde
package.name = lancerfrappesm
package.domain = ca.psdigital
source.dir = .
source.include_exts = py

# Icone de l'application (generee par make_icon.py)
icon.filename = %(source.dir)s/icon.png
source.exclude_dirs = assets, bin, build, dist, .buildozer, __pycache__
version = 0.9

# Python 3.10 dans l'APK (et pour l'outil de build), sinon pygame ne compile pas.
requirements = python3==3.10.12,hostpython3==3.10.12,pygame

orientation = landscape
fullscreen = 1

android.archs = arm64-v8a
# Réseau local : sockets UDP + réception des annonces wifi
android.accept_sdk_license = True
android.api = 34
android.minapi = 21
android.build_tools_version = 34.0.0
android.ndk = 25b
p4a.branch = v2024.01.21
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
