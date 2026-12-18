import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "drishyalab-dev-secret")
    TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
    MODEL_PATH = os.path.join("models", "drishyalab_mood_pipeline.pkl")
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() == "true"