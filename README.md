# DrishyaLAB

An AI-powered mood-based **Movie & TV Series Recommender** supporting **Hindi**, **Nepali**, and **English** titles. Combines a local scikit-learn clustering pipeline with live TMDB discovery, smart caching, and a responsive web UI.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?style=flat&logo=flask&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.10.0-F7931E?style=flat&logo=scikit-learn&logoColor=white)
![Render](https://img.shields.io/badge/Deployed_on-Render-46E3B7?style=flat&logo=render&logoColor=white)

## Live Demo
-App:https://drishyalab.onrender.com

## Key Features
- **Mood-Based Movie Recommendations:** Uses a trained scikit-learn clustering pipeline (`drishyalab_mood_pipeline.pkl`) across a curated catalog of **4,858+ titles** with an *All Vibes* mode.
- **Live TV Series Discovery:** Integrates TMDB's `/discover/tv` endpoint with in-memory caching (`_tv_cache`) keyed by language and genre/mood to minimize API calls.
- **Multi-Language Filtering:** Filter seamlessly across **All**, **Hindi**, **Nepali**, and **English** for both movies and TV series, with graceful fallbacks when strict filter combinations return empty.
- **Unified Detail Modal:** Click any movie or series card to inspect its poster and full overview (closes via button, backdrop click, or `Esc`).
- **Search & Genre Controls:** Fast client-side interaction backed by `/api/recommend`, `/api/search`, and `/api/movie/<id>` endpoints.

## Tech Stack
- **Backend:** Flask, Gunicorn, Python-dotenv, Requests
- **ML / Data:** scikit-learn (`1.10.0`), pandas, NumPy, joblib
- **External API:** TMDB API (posters, metadata, TV discovery)
- **Frontend:** Jinja2 templates, vanilla JavaScript, CSS3
- **Deployment:** Render (Gunicorn WSGI server)

## Project Structure
```text
DrishyaLAB/
├── backend/
│   ├── routes/
│   │   ├── movies.py         # /api/movie/<id> detail & modal data
│   │   └── recommend.py      # /api/recommend & /api/search endpoints
│   └── config.py             # Environment & app configuration
├── ml_engine/
│   └── engine.py             # Mood pipeline loading, filtering, TMDB TV discovery
├── models/
│   └── drishyalab_mood_pipeline.pkl
├── static/
│   ├── css/
│   └── js/app.js             # Frontend filtering, search, and modal logic
├── templates/                # Jinja2 HTML views
├── app.py                    # Flask entry point
├── requirements.txt          # Pinned dependencies (UTF-8)
└── .env.example              # Environment variable template
