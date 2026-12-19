from flask import Blueprint, jsonify, request

watchlog_bp = Blueprint("watchlog", __name__, url_prefix="/api")


@watchlog_bp.route("/rate", methods=["POST"])
def api_rate_movie():
    data = request.get_json() or {}
    movie_id = data.get("movie_id")
    rating = data.get("rating")
    note = data.get("note", "")

    if not movie_id or not rating:
        return jsonify({"error": "Missing movie_id or rating"}), 400

    # Ready to persist to SQLite / SQLAlchemy next
    return jsonify({
        "status": "saved",
        "movie_id": movie_id,
        "rating": rating,
        "note": note,
    })