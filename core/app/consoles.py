"""Registre central des consoles et de leurs extensions/moteurs."""

CONSOLES = [
    {"id": "nes", "name": "Nintendo Entertainment System", "short_name": "NES", "generation": "8-bit", "engine": "libretro", "extensions": [".nes"], "cores": ["fceumm_libretro.so", "nestopia_libretro.so", "mesen_libretro.so"]},
    {"id": "sg1000", "name": "Sega SG-1000", "short_name": "SG-1000", "generation": "8-bit", "engine": "libretro", "extensions": [".sg"], "cores": ["genesis_plus_gx_libretro.so"]},
    {"id": "pokemonmini", "name": "Pokémon Mini", "short_name": "Pokémon Mini", "generation": "portable", "engine": "libretro", "extensions": [".min"], "cores": ["pokemini_libretro.so"]},
    {"id": "atari5200", "name": "Atari 5200", "short_name": "Atari 5200", "generation": "8-bit", "engine": "libretro", "extensions": [".a52"], "cores": ["atari800_libretro.so"]},
    {"id": "vectrex", "name": "Vectrex", "short_name": "Vectrex", "generation": "8-bit", "engine": "libretro", "extensions": [".vec"], "cores": ["vecx_libretro.so"]},
    {"id": "colecovision", "name": "ColecoVision", "short_name": "ColecoVision", "generation": "8-bit", "engine": "libretro", "extensions": [".col"], "cores": ["gearcoleco_libretro.so", "bluemsx_libretro.so"]},
    {"id": "intellivision", "name": "Intellivision", "short_name": "Intellivision", "generation": "16-bit", "engine": "libretro", "extensions": [".int"], "cores": ["freeintv_libretro.so"]},
    {"id": "msx", "name": "MSX", "short_name": "MSX", "generation": "8-bit computer", "engine": "libretro", "extensions": [".mx1", ".mx2"], "cores": ["bluemsx_libretro.so", "fmsx_libretro.so"]},
    {"id": "zxspectrum", "name": "ZX Spectrum", "short_name": "ZX Spectrum", "generation": "8-bit computer", "engine": "libretro", "extensions": [".z80", ".tap", ".tzx"], "cores": ["fuse_libretro.so"]},
    {"id": "c64", "name": "Commodore 64", "short_name": "Commodore 64", "generation": "8-bit computer", "engine": "libretro", "extensions": [".d64", ".t64", ".prg"], "cores": ["vice_x64sc_libretro.so", "vice_x64_libretro.so"]},
    {"id": "fds", "name": "Famicom Disk System", "short_name": "FDS", "generation": "8-bit", "engine": "libretro", "extensions": [".fds"], "cores": ["nestopia_libretro.so", "fceumm_libretro.so"]},
    {"id": "snes", "name": "Super Nintendo Entertainment System", "short_name": "SNES", "generation": "16-bit", "engine": "libretro", "extensions": [".sfc", ".smc"], "cores": ["snes9x_libretro.so", "snes9x2010_libretro.so"]},
    {"id": "gb", "name": "Nintendo Game Boy", "short_name": "Game Boy", "generation": "8-bit", "engine": "libretro", "extensions": [".gb"], "cores": ["gambatte_libretro.so", "mgba_libretro.so"]},
    {"id": "gbc", "name": "Nintendo Game Boy Color", "short_name": "Game Boy Color", "generation": "8-bit", "engine": "libretro", "extensions": [".gbc"], "cores": ["gambatte_libretro.so", "mgba_libretro.so"]},
    {"id": "gba", "name": "Nintendo Game Boy Advance", "short_name": "GBA", "generation": "32-bit", "engine": "libretro", "extensions": [".gba"], "cores": ["mgba_libretro.so", "vbam_libretro.so"]},
    {"id": "nds", "name": "Nintendo DS", "short_name": "Nintendo DS", "generation": "dual-screen handheld", "engine": "libretro", "extensions": [".nds"], "cores": ["melondsds_libretro.so", "desmume_libretro.so"]},
    {"id": "vb", "name": "Nintendo Virtual Boy", "short_name": "Virtual Boy", "generation": "32-bit handheld", "engine": "libretro", "extensions": [".vb", ".vboy"], "cores": ["mednafen_vb_libretro.so"]},
    {"id": "ps1", "name": "Sony PlayStation", "short_name": "PlayStation", "generation": "32-bit", "engine": "libretro", "extensions": [".cue", ".chd"], "cores": ["swanstation_libretro.so", "pcsx_rearmed_libretro.so", "mednafen_psx_hw_libretro.so"]},
    {"id": "psp", "name": "Sony PlayStation Portable", "short_name": "PSP", "generation": "portable", "engine": "libretro", "extensions": [".iso", ".cso"], "cores": ["ppsspp_libretro.so"]},
    {"id": "n64", "name": "Nintendo 64", "short_name": "Nintendo 64", "generation": "64-bit", "engine": "libretro", "extensions": [".z64", ".n64", ".v64"], "cores": ["mupen64plus_next_libretro.so", "parallel_n64_libretro.so"]},
    {"id": "megadrive", "name": "Sega Mega Drive / Genesis", "short_name": "Mega Drive", "generation": "16-bit", "engine": "libretro", "extensions": [".md", ".gen", ".smd"], "cores": ["genesis_plus_gx_libretro.so", "picodrive_libretro.so"]},
    {"id": "mastersystem", "name": "Sega Master System", "short_name": "Master System", "generation": "8-bit", "engine": "libretro", "extensions": [".sms"], "cores": ["genesis_plus_gx_libretro.so"]},
    {"id": "gamegear", "name": "Sega Game Gear", "short_name": "Game Gear", "generation": "portable", "engine": "libretro", "extensions": [".gg"], "cores": ["genesis_plus_gx_libretro.so"]},
    {"id": "atari2600", "name": "Atari 2600", "short_name": "Atari 2600", "generation": "8-bit", "engine": "libretro", "extensions": [".a26"], "cores": ["stella_libretro.so"]},
    {"id": "atari7800", "name": "Atari 7800", "short_name": "Atari 7800", "generation": "8-bit", "engine": "libretro", "extensions": [".a78"], "cores": ["prosystem_libretro.so"]},
    {"id": "lynx", "name": "Atari Lynx", "short_name": "Atari Lynx", "generation": "portable", "engine": "libretro", "extensions": [".lnx"], "cores": ["handy_libretro.so"]},
    {"id": "jaguar", "name": "Atari Jaguar", "short_name": "Atari Jaguar", "generation": "64-bit", "engine": "libretro", "extensions": [".j64", ".jag"], "cores": ["virtualjaguar_libretro.so"]},
    {"id": "pce", "name": "NEC PC Engine / TurboGrafx-16", "short_name": "PC Engine", "generation": "16-bit", "engine": "libretro", "extensions": [".pce"], "cores": ["mednafen_pce_fast_libretro.so"]},
    {"id": "wswan", "name": "Bandai WonderSwan", "short_name": "WonderSwan", "generation": "portable", "engine": "libretro", "extensions": [".ws"], "cores": ["mednafen_wswan_libretro.so"]},
    {"id": "wswancolor", "name": "Bandai WonderSwan Color", "short_name": "WonderSwan Color", "generation": "portable", "engine": "libretro", "extensions": [".wsc"], "cores": ["mednafen_wswan_libretro.so"]},
    {"id": "ngp", "name": "Neo Geo Pocket", "short_name": "Neo Geo Pocket", "generation": "portable", "engine": "libretro", "extensions": [".ngp"], "cores": ["mednafen_ngp_libretro.so"]},
    {"id": "ngpc", "name": "Neo Geo Pocket Color", "short_name": "Neo Geo Pocket Color", "generation": "portable", "engine": "libretro", "extensions": [".ngc"], "cores": ["mednafen_ngp_libretro.so"]},
    {"id": "dreamcast", "name": "Sega Dreamcast", "short_name": "Dreamcast", "generation": "128-bit", "engine": "libretro", "extensions": [".gdi", ".cdi"], "cores": ["flycast_libretro.so"]},
]

EXTENSIONS = {
    extension: console["short_name"]
    for console in CONSOLES
    for extension in console["extensions"]
}


def list_console_status(cores_dirs):
    """Retourne l'état de détection de chaque console Libretro."""
    from .cores import find_core

    result = []
    for console in CONSOLES:
        core = find_core(console["short_name"], cores_dirs)
        result.append({
            "id": console["id"],
            "name": console["name"],
            "short_name": console["short_name"],
            "generation": console["generation"],
            "engine": console["engine"],
            "supported": True,
            "core_installed": core is not None,
            "core": core.name if core else None,
            "status": "ready_to_configure" if core else "core_missing",
        })
    return result
