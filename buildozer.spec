[app]

title = My Calculator
package.name = mycalculator
package.domain = org.mycalculator

source.dir = .
source.include_exts = py

version = 1.1

# Only the Python runtime and Kivy are required.
requirements = python3,kivy

orientation = portrait
fullscreen = 0

# Build only for modern 64-bit Android devices.
android.archs = arm64-v8a
android.minapi = 24
android.api = 33
android.ndk_api = 24
android.accept_sdk_license = True

# No permissions are needed by this calculator.
android.permissions =

# Keep the package lean: do not add unused assets, jars or dependencies.
# Add an icon or other assets only if the app actually uses them.

[buildozer]

log_level = 2
warn_on_root = 1

log_level = 2

warn_on_root = 1
