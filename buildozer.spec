
[app]

title = My Calculator
package.name = mycalculator
package.domain = org.mycalculator

source.dir = .
source.include_exts = py

version = 1.2

requirements = python3,kivy

orientation = portrait
fullscreen = 0

# 64-bit Android only
android.archs = arm64-v8a

# Android settings
android.minapi = 24
android.api = 36
android.ndk = 29

android.accept_sdk_license = True

# No permissions required
android.permissions =

# Use updated Python-for-Android
p4a.branch = develop

[buildozer]

log_level = 2
warn_on_root = 1
