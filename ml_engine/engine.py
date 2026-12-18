import pickle
import pandas as pd
from backend.config import Config
from ml_engine.poster import fetch_poster_url

_artifacts = None


def load_pipeline():
    global _artifacts
    if _artifacts is None:
        with open(Config.MODEL_PATH, "rb") as f:
            _artifacts = pickle.load(f)
    return _artifacts


def get_available_moods():
    artifacts = load_pipeline()
    return list(artifacts["life_state_map"].keys())


def recommend_movies(life_state: str, language: str = "All", top_n: int = 9):
    artifacts = load_pipeline()
    all_movies = artifacts["all_movies"]
    cluster_labels = artifacts["cluster_labels"]
    life_state_map = artifacts["life_state_map"]

    state = life_state.strip().lower()
    if state not in life_state_map:
        return []

    target_clusters = life_state_map[state]
    pool = all_movies[all_movies["mood_cluster"].isin(target_clusters)].copy()

    if language and language != "All":
        pool = pool[pool["language"] == language]
        picks = pool.sample(min(top_n, len(pool))) if not pool.empty else pool
    else:
        parts = []
        per_lang = max(1, top_n // 3)
        for lang in ["hi", "ne", "en"]:
            sub = pool[pool["language"] == lang]
            if not sub.empty:
                parts.append(sub.sample(min(per_lang, len(sub))))
        picks = pd.concat(parts).sample(frac=1).head(top_n) if parts else pd.DataFrame()

    if picks.empty:
        return []

    picks["mood_label"] = picks["mood_cluster"].map(cluster_labels)

    results = []
    for _, row in picks.iterrows():
        overview = row.get("overview", "")
        if not isinstance(overview, str) or not overview.strip():
            overview = "A curated match for your current vibe."
        results.append({
            "movie_id": int(row["movie_id"]),
            "title": str(row["title"]),
            "language": str(row["language"]).upper(),
            "mood_label": str(row["mood_label"]),
            "overview": overview[:180] + ("..." if len(overview) > 180 else ""),
        })
    return results