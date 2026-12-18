import requests
from backend.config import Config

_poster_cache = {}
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w500"
PLACEHOLDER = ""


def fetch_poster_url(movie_id: int) -> str:
    if not Config.TMDB_API_KEY:
        return PLACEHOLDER

    if movie_id in _poster_cache:
        return _poster_cache[movie_id]

    url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    try:
        res = requests.get(
            url,
            params={"api_key": Config.TMDB_API_KEY},
            timeout=4,
        )
        if res.status_code == 200:
            poster_path = res.json().get("poster_path")
            full_url = f"{TMDB_IMG_BASE}{poster_path}" if poster_path else PLACEHOLDER
        else:
            full_url = PLACEHOLDER
    except requests.RequestException:
        full_url = PLACEHOLDER

    _poster_cache[movie_id] = full_url
    return full_url