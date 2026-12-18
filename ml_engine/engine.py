import pickle
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize
from backend.config import Config
from ml_engine.poster import fetch_poster_url
from ml_engine.relief_mapper import apply_relief_mapping

_artifacts = None
_latent_matrix = None


def load_pipeline():
    global _artifacts, _latent_matrix
    if _artifacts is None:
        with open(Config.MODEL_PATH, "rb") as f:
            _artifacts = pickle.load(f)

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
    return list(artifacts["life_state_map"].keys())


def recommend_movies(life_state: str, language: str = "All", top_n: int = 9, query_text: str = ""):
    artifacts, latent_matrix = load_pipeline()
    all_movies = artifacts["all_movies"]
    tfidf = artifacts["tfidf"]
    svd = artifacts["svd"]
    kmeans = artifacts["kmeans"]
    cluster_labels = artifacts["cluster_labels"]
    life_state_map = artifacts["life_state_map"]

    state = life_state.strip().lower()
    raw_query = (query_text or "").strip()

    if raw_query:
        raw_vec = normalize(svd.transform(tfidf.transform([raw_query])))
        q_vec = apply_relief_mapping(raw_query, raw_vec, tfidf, svd)
        predicted_cluster = int(kmeans.predict(q_vec)[0])
        target_clusters = [predicted_cluster]
    else:
        if state not in life_state_map:
            return []
        target_clusters = life_state_map[state]
        q_vec = normalize(kmeans.cluster_centers_[target_clusters].mean(axis=0, keepdims=True))

    scores = cosine_similarity(q_vec, latent_matrix).flatten()

    pool = all_movies.copy()
    pool["similarity"] = scores
    pool = pool[pool["mood_cluster"].isin(target_clusters)]

    if pool.empty:
        pool = all_movies.copy()
        pool["similarity"] = scores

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
            else pd.DataFrame()
        )

    if picks.empty:
        return []

    picks["mood_label"] = picks["mood_cluster"].map(cluster_labels)

    results = []
    for _, row in picks.iterrows():
        overview = row.get("overview", "")
        if not isinstance(overview, str) or not overview.strip():
            overview = "A curated match for your current vibe."
        score = float(row["similarity"])
        results.append({
            "movie_id": int(row["movie_id"]),
            "title": str(row["title"]),
            "language": str(row["language"]).upper(),
            "mood_label": str(row["mood_label"]),
            "match_score": int(round(max(0.0, min(1.0, score)) * 100)),
            "poster_url": fetch_poster_url(str(row["title"]), int(row["movie_id"])),
            "overview": overview[:180] + ("..." if len(overview) > 180 else ""),
        })
    return results