[app]
title = Xiaomi Sploit
package.name = xiaomisploit
package.domain = com.sonu

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,txt

version = 1.0.0

requirements = python3,kivy,requests,certifi,urllib3

p4a.branch = develop

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
