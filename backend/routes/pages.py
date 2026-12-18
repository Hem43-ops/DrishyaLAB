from flask import Blueprint,render_template
from ml_engine.engine import get_available_moods, recommend_movies

pages_bp=Blueprint("pages",__name__)

@pages_bp.route("/")
def index():
    moods=get_available_moods()
    default_mood=moods[0] if moods else "stressed"
    initial_movies=recommend_movies(default_mood,language="All",top_n=9)
    return render_template("index.html",moods=moods, initial_movies=initial_movies)

