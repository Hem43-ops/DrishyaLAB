import pickle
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

    if raw_query:
        raw_vec = normalize(svd.transform(tfidf.transform([raw_query])))
        q_vec = apply_relief_mapping(raw_query, raw_vec, tfidf, svd)
        predicted_cluster = int(kmeans.predict(q_vec)[0])
        target_clusters = [predicted_cluster]
    else:
        if state and state in life_state_map:
            target_clusters = life_state_map[state]
        else:
            target_clusters = list(range(kmeans.n_clusters))
        q_vec = normalize(kmeans.cluster_centers_[target_clusters].mean(axis=0, keepdims=True))

    scores = cosine_similarity(q_vec, latent_matrix).flatten()

    pool = all_movies.copy()
    pool["similarity"] = scores

    # Support both old ('mood_cluster') and V2 ('cluster') column names
    cluster_col = "mood_cluster" if "mood_cluster" in pool.columns else "cluster"
    pool = pool[pool[cluster_col].isin(target_clusters)]

    if pool.empty:
        pool = all_movies.copy()
        pool["similarity"] = scores

    # Optional genre filter
    if genre and genre.strip().lower() != "all":
        g_lower = genre.strip().lower()
        if "genres" in pool.columns:
            genre_filtered = pool[pool["genres"].fillna("").astype(str).str.lower().str.contains(g_lower, regex=False)]
        elif "tags" in pool.columns:
            genre_filtered = pool[pool["tags"].fillna("").astype(str).str.lower().str.contains(g_lower, regex=False)]
        else:
            genre_filtered = pool
        if not genre_filtered.empty:
            pool = genre_filtered

    if language and language != "All":
        pool = pool[pool["language"] == language]
        picks = pool.sort_values("similarity", ascending=False).head(top_n)
    else:
        parts = []
        per_lang = max(1, top_n // 3)
        for lang in ["hi", "ne", "en"]:
            sub = pool[pool["language"] == lang]
            if not sub.empty:
                parts.append(sub.sort_values("similarity", ascending=False).head(per_lang))
        picks = (
            pd.concat(parts).sort_values("similarity", ascending=False).head(top_n)
            if parts
            else pool.sort_values("similarity", ascending=False).head(top_n)
        )

    if picks.empty:
        return []

    picks = picks.copy()
    picks["mood_label"] = picks[cluster_col].map(cluster_labels).fillna("Curated Pick")

    return [_format_movie_row(row, row["similarity"]) for _, row in picks.iterrows()]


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

    cluster_col = "mood_cluster" if "mood_cluster" in matches.columns else "cluster"
    matches["mood_label"] = matches[cluster_col].map(cluster_labels).fillna("Curated Pick")

    return [_format_movie_row(row, similarity_score=None) for _, row in matches.iterrows()]