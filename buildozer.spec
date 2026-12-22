[app]
title = AM to CapCut
package.name = am2capcut
package.domain = com.am2capcut
source.dir = .
source.include_exts = py,xml,json
version = 0.2
requirements = python3,kivy==2.3.0,pyjnius

android.api = 33
android.minapi = 24
android.ndk = 23c
android.ndk_api = 24
android.build_tools_version = 33.0.2
android.accept_sdk_license = True
android.skip_update = True
android.archs = arm64-v8a, armeabi-v7a

android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE,QUERY_ALL_PACKAGES

android.allow_backup = True
android.copy_libs = 1

[buildozer]
log_level = 2
warn_on_root = 1
