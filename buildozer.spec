[app]
title = DexVideo
package.name = dexvideo
package.domain = org.dex
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy,yt-dlp,certifi,openssl,charset-normalizer==3.4.2
orientation = portrait
android.permissions = INTERNET
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
