"""
capcut_deployer.py — Copy draft ke folder CapCut & restart app
"""

import os
import shutil
import subprocess
from pathlib import Path

CAPCUT_PACKAGES = ["com.lemon.lvoverseas", "com.lemon.lv", "com.lemon.lvoverseas.release"]
CAPCUT_DRAFT_SUBPATH = "files/draft"

def find_capcut_package():
    for pkg in CAPCUT_PACKAGES:
        try:
            result = subprocess.run(["pm", "list", "packages", pkg], capture_output=True, text=True, timeout=5)
            if f"package:{pkg}" in result.stdout:
                return pkg
        except Exception:
            continue
    return None

def get_capcut_draft_dir(pkg=None):
    if not pkg:
        pkg = find_capcut_package()
    if not pkg:
        return None
    candidates = [
        f"/storage/emulated/0/Android/data/{pkg}/{CAPCUT_DRAFT_SUBPATH}",
        f"/sdcard/Android/data/{pkg}/{CAPCUT_DRAFT_SUBPATH}",
    ]
    for p in candidates:
        if os.path.exists(os.path.dirname(p)):
            return p
    return candidates[0]

def deploy_draft(draft_folder, pkg=None, overwrite=True):
    draft_folder = Path(draft_folder)
    if not draft_folder.exists():
        return False, f"Folder draft tidak ada: {draft_folder}", None
    if not pkg:
        pkg = find_capcut_package()
        if not pkg:
            return False, "CapCut tidak terdeteksi. Install CapCut dulu.", None
    target_base = get_capcut_draft_dir(pkg)
    if not target_base:
        return False, "Tidak bisa akses folder CapCut", None
    target = Path(target_base) / draft_folder.name
    try:
        os.makedirs(target_base, exist_ok=True)
        if target.exists():
            if overwrite:
                shutil.rmtree(target)
            else:
                return False, f"Sudah ada: {target}", str(target)
        shutil.copytree(draft_folder, target)
    except PermissionError as e:
        return False, f"Izin ditolak: {e}", None
    except Exception as e:
        return False, f"Error: {e}", None
    return True, f"Draft berhasil disalin ke:\n{target}", str(target)

def restart_capcut(pkg=None):
    if not pkg: pkg = find_capcut_package()
    if not pkg: return False
    try:
        subprocess.run(["am", "force-stop", pkg], check=False, timeout=5)
        return True
    except Exception: return False

def launch_capcut(pkg=None):
    if not pkg: pkg = find_capcut_package()
    if not pkg: return False
    try:
        subprocess.run(["monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"], capture_output=True, check=False, timeout=5)
        return True
    except Exception: return False

def deploy_and_open(draft_folder, overwrite=True):
    ok, msg, target = deploy_draft(draft_folder, overwrite=overwrite)
    if not ok: return False, msg
    pkg = find_capcut_package()
    restart_capcut(pkg)
    launch_capcut(pkg)
    return True, msg + "\n\nCapCut sudah dibuka, cek tab Draft."
