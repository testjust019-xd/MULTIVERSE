"""Registre des consoles nécessitant un moteur externe à Libretro.

Ces entrées rendent les plateformes visibles dans MULTIVERSE sans prétendre
qu'un émulateur est intégré ou qu'un jeu est lançable.
"""

EXTERNAL_CONSOLES = [
    {"id": "saturn", "name": "Sega Saturn", "short_name": "Saturn", "manufacturer": "Sega", "engine": "external", "engine_candidates": ["Mednafen / Beetle Saturn"], "status": "integration_required"},
    {"id": "ps2", "name": "Sony PlayStation 2", "short_name": "PS2", "manufacturer": "Sony", "engine": "external", "engine_candidates": ["PCSX2"], "status": "integration_required"},
    {"id": "gamecube", "name": "Nintendo GameCube", "short_name": "GameCube", "manufacturer": "Nintendo", "engine": "external", "engine_candidates": ["Dolphin"], "status": "integration_required"},
    {"id": "wii", "name": "Nintendo Wii", "short_name": "Wii", "manufacturer": "Nintendo", "engine": "external", "engine_candidates": ["Dolphin"], "status": "integration_required"},
    {"id": "3ds", "name": "Nintendo 3DS", "short_name": "Nintendo 3DS", "manufacturer": "Nintendo", "engine": "external", "engine_candidates": ["Azahar"], "status": "integration_required"},
    {"id": "wiiu", "name": "Nintendo Wii U", "short_name": "Wii U", "manufacturer": "Nintendo", "engine": "external", "engine_candidates": ["Cemu"], "status": "integration_required"},
    {"id": "switch", "name": "Nintendo Switch", "short_name": "Nintendo Switch", "manufacturer": "Nintendo", "engine": "external", "engine_candidates": ["Compatible Switch emulator"], "status": "integration_required"},
    {"id": "xbox", "name": "Microsoft Xbox", "short_name": "Xbox", "manufacturer": "Microsoft", "engine": "external", "engine_candidates": ["xemu"], "status": "integration_required"},
    {"id": "xbox360", "name": "Microsoft Xbox 360", "short_name": "Xbox 360", "manufacturer": "Microsoft", "engine": "external", "engine_candidates": ["Xenia"], "status": "integration_required"},
    {"id": "ps4", "name": "Sony PlayStation 4", "short_name": "PS4", "manufacturer": "Sony", "engine": "external", "engine_candidates": ["Experimental compatibility layer"], "status": "research_required"},
    {"id": "xboxone", "name": "Microsoft Xbox One", "short_name": "Xbox One", "manufacturer": "Microsoft", "engine": "external", "engine_candidates": [], "status": "research_required"},
    {"id": "ps5", "name": "Sony PlayStation 5", "short_name": "PS5", "manufacturer": "Sony", "engine": "external", "engine_candidates": [], "status": "research_required"},
    {"id": "xboxseries", "name": "Microsoft Xbox Series X|S", "short_name": "Xbox Series X|S", "manufacturer": "Microsoft", "engine": "external", "engine_candidates": [], "status": "research_required"},
]


def list_external_console_status():
    """Retourne les plateformes externes comme entrées planifiées, jamais comme prêtes."""
    return [
        {
            **console,
            "supported": False,
            "core_installed": False,
            "core": None,
            "status": console["status"],
        }
        for console in EXTERNAL_CONSOLES
    ]
