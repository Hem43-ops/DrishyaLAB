import pandas as pd
from flask import Blueprint, jsonify, request
from ml_engine.engine import load_pipeline, _format_movie_row

movies_bp = Blueprint("movies", __name__, url_prefix="/api")


@movies_bp.route("/movie/<int:movie_id>", methods=["GET"])
def api_movie_detail(movie_id):
    media_type = request.args.get("type", "movie")
    artifacts, _ = load_pipeline()
    df = artifacts.get("all_movies")

    if df is None:
        return jsonify({"error": "all_movies DataFrame not found in pipeline"}), 500

    # Support either "movie_id" or "id" column name
    id_col = "movie_id" if "movie_id" in df.columns else "id"
    row = df[df[id_col] == movie_id]

    if row.empty:
        return jsonify({"error": "Title not found"}), 404

    m = row.iloc[0]

    formatted = _format_movie_row(m)
    def clean(val,default=" "):
        return default if pd.isna(val) else str(val)

    return jsonify({
        **formatted,
        "genres": clean(m.get("genres") or m.get("genre"), ""),
        "media_type": clean(m.get("media_type"), media_type),
        "cast": [],
        "user_rating": 0,
        "user_note": "",
    })

    def clean(val, default=""):
        if pd.isna(val):
            return default
        return str(val)

    return jsonify({
        "movie_id": int(m[id_col]),
        "title": clean(m.get("title"), "Untitled"),
        "overview": clean(m.get("overview"), "No description available."),
        "language": clean(m.get("language"), "EN"),
        "genres": clean(m.get("genres"), ""),
        "poster_url": m.get("poster_url") if pd.notna(m.get("poster_url")) and m.get("poster_url") else None,
        "media_type": clean(m.get("media_type"), media_type),
        "cast": [],
        "user_rating": 0,
        "user_note": "",
    })