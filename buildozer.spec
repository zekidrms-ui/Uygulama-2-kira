[app]
title = ZD Kira
package.name = zdkira
package.domain = org.zdkira

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
source.exclude_dirs = .github, .buildozer, bin, venv, __pycache__

version = 1.0
requirements = python3,kivy==2.3.0,pyjnius,android

orientation = portrait
fullscreen = 0

# Android 11+ için MANAGE_EXTERNAL_STORAGE gerekli (yedek klasörü, ZDdrive erişimi)
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE

android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
