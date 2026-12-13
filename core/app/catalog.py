"""Catalogue éditorial de jeux réels et récupération facultative d'illustrations."""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

CATALOG = [
 {"id":"grand-theft-auto-v","title":"Grand Theft Auto V","year":2013,"genres":["Action","Aventure","Monde ouvert"],"platforms":["PC","PlayStation 3","PlayStation 4","PlayStation 5","Xbox 360","Xbox One","Xbox Series X|S"],"description":"Une aventure en monde ouvert dans la ville de Los Santos."},
 {"id":"ea-sports-fc-24","title":"EA SPORTS FC 24","year":2023,"genres":["Sport","Football"],"platforms":["PC","PlayStation 4","PlayStation 5","Xbox One","Xbox Series X|S","Nintendo Switch"],"description":"Un jeu de football avec clubs, compétitions et modes solo ou en ligne."},
 {"id":"fifa-23","title":"FIFA 23","year":2022,"genres":["Sport","Football"],"platforms":["PC","PlayStation 4","PlayStation 5","Xbox One","Xbox Series X|S","Nintendo Switch"],"description":"Un épisode de simulation de football avec plusieurs compétitions et modes de jeu."},
 {"id":"minecraft","title":"Minecraft","year":2011,"genres":["Sandbox","Survie","Création"],"platforms":["PC","PlayStation 3","PlayStation 4","PlayStation 5","Xbox","Nintendo Switch","Mobile"],"description":"Explore, construis et façonne des mondes composés de blocs."},
 {"id":"red-dead-redemption-2","title":"Red Dead Redemption 2","year":2018,"genres":["Action","Aventure","Monde ouvert"],"platforms":["PC","PlayStation 4","Xbox One"],"description":"Une aventure western en monde ouvert dans l'Amérique de la fin du XIXe siècle."},
 {"id":"sonic-mania","title":"Sonic Mania","year":2017,"genres":["Plateforme","Action"],"platforms":["PC","PlayStation 4","Xbox One","Nintendo Switch"],"description":"Un jeu de plateforme rapide qui reprend l'esprit des épisodes classiques de Sonic."},
 {"id":"celeste","title":"Celeste","year":2018,"genres":["Plateforme","Indépendant"],"platforms":["PC","PlayStation 4","Xbox One","Nintendo Switch"],"description":"Un jeu de plateforme précis construit autour d'une ascension exigeante."},
 {"id":"super-mario-odyssey","title":"Super Mario Odyssey","year":2017,"genres":["Plateforme","Aventure"],"platforms":["Nintendo Switch"],"description":"Une aventure de plateforme en 3D à travers plusieurs royaumes."}
]

_ART_CACHE = {}
_CACHE_SECONDS = 43200

def _steamgriddb_cover(title):
    api_key = os.environ.get("MV_STEAMGRIDDB_API_KEY", "").strip()
    if not api_key:
        return None
    cached = _ART_CACHE.get(title)
    if cached and time.monotonic() - cached[0] < _CACHE_SECONDS:
        return cached[1]
    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": "MULTIVERSE-local/0.1"}
    try:
        search_url = "https://www.steamgriddb.com/api/v2/search/autocomplete/" + quote(title, safe="")
        with urlopen(Request(search_url, headers=headers), timeout=3) as response:
            matches = json.loads(response.read().decode("utf-8")).get("data", [])
        cover_url = None
        if matches:
            game_id = matches[0].get("id")
            grids_url = f"https://www.steamgriddb.com/api/v2/grids/game/{game_id}?dimensions=600x900&types=static&limit=1"
            with urlopen(Request(grids_url, headers=headers), timeout=3) as response:
                grids = json.loads(response.read().decode("utf-8")).get("data", [])
            if grids:
                cover_url = grids[0].get("thumb") or grids[0].get("url")
        _ART_CACHE[title] = (time.monotonic(), cover_url)
        return cover_url
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError):
        return None

def list_catalog():
    """Fiches de découverte uniquement : aucune promesse d'installation ou de lancement."""
    result = []
    for item in CATALOG:
        game = dict(item)
        game["cover_url"] = _steamgriddb_cover(item["title"])
        game["library_status"] = "catalogue_only"
        result.append(game)
    return result
