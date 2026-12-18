from flask import Blueprint, jsonify, request
from ml_engine.engine import recommend_movies

recommend_bp = Blueprint("recommend", __name__, url_prefix="/api")


@recommend_bp.route("/recommend")
def recommend():
    mood = request.args.get("mood", "stressed")
    lang = request.args.get("lang", "All")
    query_text = request.args.get("q", "").strip()
    try:
        top_n = max(3, min(18, int(request.args.get("top_n", 9))))
    except ValueError:
        top_n = 9

    movies = recommend_movies(mood, language=lang, top_n=top_n, query_text=query_text)
    return jsonify({"mood": mood, "lang": lang, "q": query_text, "movies": movies})