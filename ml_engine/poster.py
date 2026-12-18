import requests
from backend.config import Config

_poster_cache = {}
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w500"
PLACEHOLDER = ""


def fetch_poster_url(title, movie_id: int | None = None) -> str:
    if not Config.TMDB_API_KEY:
        return PLACEHOLDER

    if isinstance(title, int) and movie_id is None:
        movie_id, title = title, ""
    title = str(title or "").strip()

    cache_key = (title.lower(), movie_id)
    if cache_key in _poster_cache:
        return _poster_cache[cache_key]
    
    full_url = PLACEHOLDER
    try:
        # 1. Try searching by movie title first (works even when dataset IDs aren't TMDB IDs)
        if title:
            res = requests.get(
                "https://api.themoviedb.org/3/search/movie",
                params={"api_key": Config.TMDB_API_KEY, "query": title, "page": 1},
                timeout=5,
            )
            if res.status_code == 200:
                results = res.json().get("results") or []
                for item in results:
                    poster_path = item.get("poster_path")
                    if poster_path:
                        full_url = f"{TMDB_IMG_BASE}{poster_path}"
                        break

        # 2. Fallback to direct movie_id lookup if title search found nothing
        if not full_url and movie_id is not None:
            res = requests.get(
                f"https://api.themoviedb.org/3/movie/{movie_id}",
                params={"api_key": Config.TMDB_API_KEY},
                timeout=5,
            )
            if res.status_code == 200:
                poster_path = res.json().get("poster_path")
                if poster_path:
                    full_url = f"{TMDB_IMG_BASE}{poster_path}"
    except requests.RequestException:
        full_url = PLACEHOLDER

    _poster_cache[cache_key] = full_url
    return full_url