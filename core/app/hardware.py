"""Détection matérielle locale, sans dépendance externe ni modification du système."""
import os
import platform
import shutil
from pathlib import Path


def _memory_total_mb():
    """Lit la mémoire totale sous Linux ; retourne None ailleurs si indisponible."""
    meminfo = Path("/proc/meminfo")
    try:
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def _cpu_model():
    """Retourne le premier modèle CPU lisible sous Linux."""
    cpuinfo = Path("/proc/cpuinfo")
    try:
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            if line.lower().startswith(("model name", "hardware")) and ":" in line:
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or None


def _gpu_devices():
    """Détecte les périphériques graphiques PCI sous Linux sans lancer de commande."""
    devices = []
    root = Path("/sys/class/drm")
    if not root.is_dir():
        return devices
    seen = set()
    for card in sorted(root.glob("card[0-9]*")):
        device = card / "device"
        try:
            vendor = (device / "vendor").read_text().strip().lower()
            product = (device / "device").read_text().strip().lower()
            key = (vendor, product)
            if key in seen:
                continue
            seen.add(key)
            names = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}
            devices.append({
                "vendor": names.get(vendor, vendor),
                "vendor_id": vendor,
                "device_id": product,
            })
        except OSError:
            continue
    return devices


def get_hardware_info():
    """Retourne un rapport matériel descriptif ; ne prédit pas la compatibilité d'un jeu."""
    return {
        "platform": platform.system(),
        "platform_release": platform.release(),
        "architecture": platform.machine(),
        "cpu": _cpu_model(),
        "logical_cores": os.cpu_count() or 1,
        "memory_total_mb": _memory_total_mb(),
        "gpus": _gpu_devices(),
        "rpcs3_note": (
            "La compatibilité et les performances PS3 dépendent du jeu, du CPU, du GPU "
            "et de la configuration. Ce rapport matériel ne certifie aucun titre."
        ),
    }
