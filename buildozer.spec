[app]
title = Linger Car
package.name = lingercar
package.domain = org.amshulama
icon.filename = %(source.dir)s/icon.png

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,dat,ttf,otf,wav,ogg,mp3

version = 1.0
requirements = python3,pygame,sdl2,sdl2_image,sdl2_mixer,sdl2_ttf
orientation = portrait
fullscreen = 1

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
