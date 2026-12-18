from flask import Blueprint, jsonify, request
from ml_engine.engine import recommend_movies, search_movies

recommend_bp = Blueprint("recommend", __name__, url_prefix="/api")


@recommend_bp.route("/recommend")
def recommend():
    mood = request.args.get("mood", "stressed")
    lang = request.args.get("lang", "All")
    genre = request.args.get("genre", "All")
    query_text = request.args.get("q", "").strip()
    try:
        top_n = max(3, min(18, int(request.args.get("top_n", 9))))
    except ValueError:
        top_n = 9

    movies = recommend_movies(
        mood,
        language=lang,
        genre=genre,
        top_n=top_n,
        query_text=query_text,
    )
    return jsonify({
        "mood": mood,
        "lang": lang,
        "genre": genre,
        "q": query_text,
        "movies": movies,
    })


@recommend_bp.route("/search", methods=["GET"])
def api_search():
    q = request.args.get("q", "")
    results = search_movies(q, limit=12)
    return jsonify({"results": results})