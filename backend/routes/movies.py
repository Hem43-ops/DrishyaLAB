import pandas as pd
from flask import Blueprint, jsonify, request
from ml_engine.engine import _format_movie_row, get_tv_series, load_pipeline

movies_bp = Blueprint("movies", __name__, url_prefix="/api")


@movies_bp.route("/movie/<int:movie_id>", methods=["GET"])
def api_movie_detail(movie_id):
    media_type = request.args.get("type", "movie").lower()

    # Handle clicks on TV series cards
    if media_type == "tv":
        for show in get_tv_series(top_n=50):
            if int(show["movie_id"]) == movie_id:
                return jsonify({
                    **show,
                    "genres": "TV Series",
                    "cast": [],
                    "user_rating": 0,
                    "user_note": "",
                })

    artifacts, _ = load_pipeline()
    df = artifacts.get("all_movies")

    if df is None:
        return jsonify({"error": "all_movies DataFrame not found in pipeline"}), 500

    id_col = "movie_id" if "movie_id" in df.columns else "id"
    row = df[df[id_col] == movie_id]

    if row.empty:
        return jsonify({"error": "Title not found"}), 404

    m = row.iloc[0]
    formatted = _format_movie_row(m)

    # Keep the full overview inside the modal (instead of 180-char preview)
    full_overview = m.get("overview", "")
    if isinstance(full_overview, str) and full_overview.strip():
        formatted["overview"] = full_overview.strip()

    def clean(val, default=""):
        return default if pd.isna(val) else str(val)

    return jsonify({
        **formatted,
        "genres": clean(m.get("genres") or m.get("genre"), ""),
        "media_type": clean(m.get("media_type"), media_type),
        "cast": [],
        "user_rating": 0,
        "user_note": "",
    })