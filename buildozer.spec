[app]
title = AM to CapCut
package.name = am2capcut
package.domain = com.am2capcut
source.dir = .
source.include_exts = py,xml,json
version = 0.2
requirements = python3,kivy,pyjnius

android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a

android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE,QUERY_ALL_PACKAGES

android.allow_backup = True
android.copy_libs = 1

[buildozer]
log_level = 2
warn_on_root = 1
