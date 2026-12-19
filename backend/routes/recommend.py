from flask import Blueprint, jsonify, request
from ml_engine.engine import recommend_movies, search_movies,get_tv_series

recommend_bp = Blueprint("recommend", __name__, url_prefix="/api")


@recommend_bp.route("/recommend")
def recommend():
    mood = request.args.get("mood", "stressed")
    lang = request.args.get("lang", "All")
    genre = request.args.get("genre", "All")
    media_type = request.args.get("type", "all").lower()
    query_text = request.args.get("q", "").strip()
    try:
        top_n = max(3, min(18, int(request.args.get("top_n", 9))))
    except ValueError:
        top_n = 9

    pool_size = top_n * 3 if media_type != "all" else top_n
    if media_type == "tv":
            movies = get_tv_series(language=lang, genre=genre, top_n=top_n)
            return jsonify({
                "mood": mood,
                "lang": lang,
                "genre": genre,
                "type": media_type,
                "q": query_text,
                "movies": movies,
            })
    movies = recommend_movies(
        mood,
        language=lang,
        genre=genre,
        top_n=pool_size,
        query_text=query_text,
    )
    
    if media_type in ("movie", "tv"):
        movies = [
            m for m in movies
            if str(m.get("media_type", "movie")).lower() == media_type
        ]

    movies = movies[:top_n]

    return jsonify({
        "mood": mood,
        "lang": lang,
        "genre": genre,
        "type": media_type,
        "q": query_text,
        "movies": movies,
    })


@recommend_bp.route("/search", methods=["GET"])
def api_search():
    q = request.args.get("q", "")
    results = search_movies(q, limit=12)
    return jsonify({"results": results})