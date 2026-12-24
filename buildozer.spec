[app]
title = Linger Car
package.name = lingercar
package.domain = org.amshulama
source.dir = .
source.include_exts = py,png,jpg,wav,ogg,ttf
version = 0.1
requirements = python3,pygame
orientation = landscape
fullscreen = 1
icon.filename = %(source.dir)s/icon.png

android.api = 34
android.minapi = 21
android.ndk = 25b
android.sdk = 34
android.build_tools = 34.0.0
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
