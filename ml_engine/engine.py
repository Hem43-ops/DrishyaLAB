import pickle
import os
import requests
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize
from backend.config import Config
from ml_engine.poster import fetch_poster_url
from ml_engine.relief_mapper import apply_relief_mapping

_artifacts = None
_latent_matrix = None

DEFAULT_CLUSTER_LABELS = {
    0: "Family Drama",
    1: "Romance & Rom-Com",
    2: "War & History",
    3: "Spy & Action Thriller",
    4: "Superhero & Fantasy",
    5: "Sci-Fi & Space",
    6: "Crime & Police Thriller",
    7: "Animation & Family Adventure",
    8: "Music & Musical",
    9: "New York Comedy & Romance",
    10: "Small-Town & Western",
    11: "Horror & Mystery",
    12: "Drama & Slice of Life",
    13: "Action & Adventure",
    14: "Comedy & Feel-Good",
    15: "Mystery & Suspense",
}

DEFAULT_LIFE_STATE_MAP = {
    "stressed": [7, 1, 8, 14],       # Animation, Rom-Com, Music, Feel-Good
    "sad": [1, 7, 8, 14],            # Uplifting & Warm
    "bored": [3, 4, 5, 13],          # Spy, Superhero, Sci-Fi, Action
    "lonely": [0, 1, 9, 12],         # Family, Romance, Slice of Life
    "inspired": [2, 4, 5, 8],        # History, Fantasy, Sci-Fi, Music
    "adventurous": [4, 5, 7, 13],    # Adventure & Fantasy
    "thrill": [3, 6, 11, 15],        # Spy, Crime, Horror, Suspense
    "chill": [0, 7, 9, 10],          # Easygoing & Small-Town
}


def load_pipeline():
    global _artifacts, _latent_matrix
    if _artifacts is None:
        with open(Config.MODEL_PATH, "rb") as f:
            _artifacts = pickle.load(f)

        # Use precomputed X_latent from V2 pickle for faster startup
        if "X_latent" in _artifacts and _artifacts["X_latent"] is not None:
            _latent_matrix = _artifacts["X_latent"]
        else:
            all_movies = _artifacts["all_movies"]
            tfidf = _artifacts["tfidf"]
            svd = _artifacts["svd"]

            if "tags" in all_movies.columns:
                corpus = all_movies["tags"].fillna("").astype(str)
            elif "overview" in all_movies.columns:
                corpus = all_movies["overview"].fillna("").astype(str)
            else:
                corpus = all_movies["title"].fillna("").astype(str)

            _latent_matrix = normalize(svd.transform(tfidf.transform(corpus)))

    return _artifacts, _latent_matrix


def get_available_moods():
    artifacts, _ = load_pipeline()
    life_state_map = artifacts.get("life_state_map") or DEFAULT_LIFE_STATE_MAP
    return list(life_state_map.keys())


def _format_movie_row(row, similarity_score=None):
    overview = row.get("overview", "")
    if not isinstance(overview, str) or not overview.strip():
        overview = "A curated match for your current vibe."

    match_score = None
    if similarity_score is not None:
        match_score = int(round(max(0.0, min(1.0, float(similarity_score))) * 100))

    return {
        "movie_id": int(row["movie_id"]),
        "title": str(row["title"]),
        "language": str(row.get("language", "en")).upper(),
        "mood_label": str(row.get("mood_label", "Curated Pick")),
        "match_score": match_score,
        "poster_url": fetch_poster_url(str(row["title"]), int(row["movie_id"])),
        "overview": overview[:180] + ("..." if len(overview) > 180 else ""),
    }


def recommend_movies(
    life_state: str,
    language: str = "All",
    genre: str = "All",
    top_n: int = 9,
    query_text: str = "",
):
    artifacts, latent_matrix = load_pipeline()
    all_movies = artifacts["all_movies"]
    tfidf = artifacts["tfidf"]
    svd = artifacts["svd"]
    kmeans = artifacts["kmeans"]

    cluster_labels = artifacts.get("cluster_labels") or DEFAULT_CLUSTER_LABELS
    if not isinstance(cluster_labels, dict):
        cluster_labels = DEFAULT_CLUSTER_LABELS

    life_state_map = artifacts.get("life_state_map") or DEFAULT_LIFE_STATE_MAP

    state = (life_state or "").strip().lower()
    raw_query = (query_text or "").strip()
    has_genre = bool(genre and genre.strip().lower() != "all")

    if raw_query:
        raw_vec = normalize(svd.transform(tfidf.transform([raw_query])))
        q_vec = apply_relief_mapping(raw_query, raw_vec, tfidf, svd)
        predicted_cluster = int(kmeans.predict(q_vec)[0])
        target_clusters = [predicted_cluster]
    elif state in ("", "all") or has_genre:
        target_clusters = list(range(kmeans.n_clusters))
        if has_genre:
            q_vec = normalize(svd.transform(tfidf.transform([genre])))
        else:
            q_vec = normalize(kmeans.cluster_centers_[target_clusters].mean(axis=0, keepdims=True))
    else:
        target_clusters = life_state_map.get(state, list(range(kmeans.n_clusters)))
        q_vec = normalize(kmeans.cluster_centers_[target_clusters].mean(axis=0, keepdims=True))

    scores = cosine_similarity(q_vec, latent_matrix).flatten()

    pool = all_movies.copy()
    pool["similarity"] = scores

    # 1. Genre filter across the full catalog (with aliases)
    if has_genre:
        g_raw = genre.strip().lower()
        aliases = [g_raw]
        if g_raw in ("science fiction", "sci-fi", "scifi"):
            aliases = ["science fiction", "sci-fi", "scifi", "space", "time travel"]
        elif g_raw in ("romance", "love"):
            aliases = ["romance", "love", "romantic"]

        genre_col = "genres" if "genres" in pool.columns else ("tags" if "tags" in pool.columns else None)
        if genre_col:
            col_text = pool[genre_col].fillna("").astype(str).str.lower()
            mask = col_text.apply(lambda t: any(a in t for a in aliases))
            if mask.any():
                pool = pool[mask]

    # 2. Prefer V2 'cluster' column; only restrict by cluster for specific moods with no genre override
    cluster_col = "cluster" if "cluster" in pool.columns else "mood_cluster"
    if not has_genre and state not in ("", "all"):
        mood_pool = pool[pool[cluster_col].isin(target_clusters)]
        if not mood_pool.empty:
            pool = mood_pool

    # 3. Sample from a top-candidate pool so Shuffle returns fresh picks
    if language and language != "All":
        pool = pool[pool["language"] == language]
        candidates = pool.sort_values("similarity", ascending=False).head(max(top_n * 4, 30))
        picks = candidates.sample(n=min(top_n, len(candidates))).sort_values("similarity", ascending=False)
    else:
        parts = []
        per_lang = max(1, top_n // 3)
        for lang in ["hi", "ne", "en"]:
            sub = pool[pool["language"] == lang]
            if not sub.empty:
                candidates = sub.sort_values("similarity", ascending=False).head(max(per_lang * 4, 15))
                parts.append(candidates.sample(n=min(per_lang, len(candidates))))
        if parts:
            picks = pd.concat(parts).sort_values("similarity", ascending=False).head(top_n)
        else:
            candidates = pool.sort_values("similarity", ascending=False).head(max(top_n * 4, 30))
            picks = candidates.sample(n=min(top_n, len(candidates))).sort_values("similarity", ascending=False)

    if picks.empty:
        return []

    picks = picks.copy()
    picks["mood_label"] = picks[cluster_col].map(cluster_labels).fillna("Curated Pick")

    return [_format_movie_row(row, row["similarity"]) for _, row in picks.iterrows()]



_tv_cache = None
def get_tv_series(language: str = "All", genre: str = "All", top_n: int = 9):
    """Fetch trending TV series once from TMDB and cache in memory."""
    global _tv_cache
    if _tv_cache is None:
        api_key = getattr(Config, "TMDB_API_KEY", None) or os.getenv("TMDB_API_KEY")
        if not api_key:
            print("Warning: TMDB_API_KEY not found; returning empty TV list.")
            return []

        url = "https://api.themoviedb.org/3/trending/tv/week"
        try:
            res = requests.get(
                url,
                params={"api_key": api_key, "language": "en-US"},
                timeout=8,
            )
            res.raise_for_status()
            results = res.json().get("results", [])
        except Exception as e:
            print("TMDB TV fetch failed:", e)
            return []

        _tv_cache = []
        for s in results:
            poster = (
                f"https://image.tmdb.org/t/p/w500{s['poster_path']}"
                if s.get("poster_path")
                else None
            )
            overview = s.get("overview") or "No description available."
            _tv_cache.append({
                "movie_id": int(s["id"]),
                "title": s.get("name", "Untitled"),
                "language": (s.get("original_language") or "en").upper(),
                "mood_label": "Trending TV",
                "match_score": None,
                "poster_url": poster,
                "overview": overview,
                "media_type": "tv",
            })

    series = _tv_cache
    if language and language != "All":
        series = [
            s for s in series
            if s["language"].lower() == language.lower()[:2]
        ]

    return series[:top_n]
def search_movies(query: str, limit: int = 12):
    """Case-insensitive substring search by movie title."""
    artifacts, _ = load_pipeline()
    all_movies = artifacts["all_movies"]
    cluster_labels = artifacts.get("cluster_labels") or DEFAULT_CLUSTER_LABELS
    if not isinstance(cluster_labels, dict):
        cluster_labels = DEFAULT_CLUSTER_LABELS

    q = (query or "").strip().lower()
    if not q:
        return []

    matches = all_movies[
        all_movies["title"].fillna("").astype(str).str.lower().str.contains(q, regex=False)
    ].head(limit).copy()

    if matches.empty:
        return []

    cluster_col = "cluster" if "cluster" in matches.columns else "mood_cluster"
    matches["mood_label"] = matches[cluster_col].map(cluster_labels).fillna("Curated Pick")

    return [_format_movie_row(row, similarity_score=None) for _, row in matches.iterrows()]