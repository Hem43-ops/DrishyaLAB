import os
import requests

try:
    from backend.config import Config
    _CONFIG_KEY = getattr(Config, "TMDB_API_KEY", "") or ""
except Exception:
    _CONFIG_KEY = ""

TMDB_API_KEY = _CONFIG_KEY or os.getenv("TMDB_API_KEY", "")
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = "https://image.tmdb.org/t/p/w500"

# Simple in-memory cache to avoid repeat TMDB calls
_POSTER_CACHE: dict[tuple, str | None] = {}

GENRE_ID_MAP = {
    "Action": 28,
    "Adventure": 12,
    "Animation": 16,
    "Comedy": 35,
    "Crime": 80,
    "Drama": 18,
    "Family": 10751,
    "Fantasy": 14,
    "Horror": 27,
    "Music": 10402,
    "Mystery": 9648,
    "Romance": 10749,
    "Science Fiction": 878,
    "Thriller": 53,
    "War": 10752,
    "Western": 37,
}


def fetch_poster_url(title: str, movie_id: int | None = None, media_type: str = "movie") -> str | None:
    """Fetch a TMDB poster URL by ID first, falling back to title search."""
    if not TMDB_API_KEY:
        return None

    cache_key = (media_type, movie_id, (title or "").strip().lower())
    if cache_key in _POSTER_CACHE:
        return _POSTER_CACHE[cache_key]

    endpoint = "tv" if media_type == "tv" else "movie"
    poster_url = None

    # 1. Try direct lookup by TMDB ID
    if movie_id:
        try:
            res = requests.get(
                f"{TMDB_BASE}/{endpoint}/{int(movie_id)}",
                params={"api_key": TMDB_API_KEY},
                timeout=5,
            )
            if res.status_code == 200:
                path = res.json().get("poster_path")
                if path:
                    poster_url = f"{IMG_BASE}{path}"
        except Exception:
            pass

    # 2. Fallback: search by title if ID lookup didn't return a poster
    if not poster_url and title:
        try:
            res = requests.get(
                f"{TMDB_BASE}/search/{endpoint}",
                params={"api_key": TMDB_API_KEY, "query": title.strip()},
                timeout=5,
            )
            if res.status_code == 200:
                results = res.json().get("results", [])
                if results and results[0].get("poster_path"):
                    poster_url = f"{IMG_BASE}{results[0]['poster_path']}"
        except Exception:
            pass

    _POSTER_CACHE[cache_key] = poster_url
    return poster_url


def fetch_cast_and_details(tmdb_id: int, media_type: str = "movie", cast_limit: int = 8) -> dict:
    """Fetch full overview, genres, poster URL, and top cast from TMDB."""
    empty = {"cast": [], "overview": "", "genres": "", "poster_url": None}
    if not TMDB_API_KEY or not tmdb_id:
        return empty

    endpoint = "tv" if media_type == "tv" else "movie"
    try:
        res = requests.get(
            f"{TMDB_BASE}/{endpoint}/{int(tmdb_id)}",
            params={"api_key": TMDB_API_KEY, "append_to_response": "credits"},
            timeout=6,
        )
        if res.status_code != 200:
            return empty
        data = res.json()

        cast_list = []
        for member in data.get("credits", {}).get("cast", [])[:cast_limit]:
            profile = member.get("profile_path")
            cast_list.append({
                "name": member.get("name", ""),
                "character": member.get("character", ""),
                "profile_url": f"{IMG_BASE}{profile}" if profile else None,
            })

        poster_path = data.get("poster_path")
        genres_str = ", ".join(g.get("name", "") for g in data.get("genres", []) if g.get("name"))

        return {
            "overview": data.get("overview", "") or "",
            "genres": genres_str,
            "poster_url": f"{IMG_BASE}{poster_path}" if poster_path else None,
            "cast": cast_list,
        }
    except Exception:
        return empty


def discover_tv_series(
    language: str = "All",
    genre: str = "All",
    sub_genre: str = "All",
    limit: int = 9,
) -> list[dict]:
    """Fetch popular TV series from TMDB matching language and genres."""
    if not TMDB_API_KEY:
        return []

    params = {
        "api_key": TMDB_API_KEY,
        "sort_by": "popularity.desc",
        "page": 1,
    }
    if language and language != "All":
        params["with_original_language"] = language

    genre_ids = []
    for g in (genre, sub_genre):
        if g and g != "All" and g in GENRE_ID_MAP:
            genre_ids.append(str(GENRE_ID_MAP[g]))
    if genre_ids:
        params["with_genres"] = ",".join(dict.fromkeys(genre_ids))

    try:
        res = requests.get(f"{TMDB_BASE}/discover/tv", params=params, timeout=6)
        if res.status_code != 200:
            return []
        items = res.json().get("results", [])[:limit]
        return [
            {
                "movie_id": int(s["id"]),
                "media_type": "tv",
                "title": s.get("name", "Untitled Series"),
                "language": str(s.get("original_language", "en")).upper(),
                "mood_label": "TV Series",
                "match_score": int(round(min(100, float(s.get("vote_average", 7.0)) * 10))),
                "poster_url": f"{IMG_BASE}{s['poster_path']}" if s.get("poster_path") else None,
                "overview": (s.get("overview") or "Popular TV series match.")[:180],
            }
            for s in items
        ]
    except Exception:
        return []