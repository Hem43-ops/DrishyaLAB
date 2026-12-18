from flask import Flask
from backend.config import Config
from backend.routes.pages import pages_bp
from backend.routes.recommend import recommend_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.register_blueprint(pages_bp)
    app.register_blueprint(recommend_bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=Config.DEBUG, port=5000)