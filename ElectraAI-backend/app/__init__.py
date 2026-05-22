import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.models.user import db

jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name='development'):
    """Application factory."""
    app = Flask(__name__)

    backend_root = os.path.dirname(app.root_path)

    # Load backend/.env regardless of the shell working directory.
    load_dotenv(os.path.join(backend_root, '.env'))

    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        # Keep local SQLite outside the synced OneDrive workspace to avoid file locks.
        local_appdata = os.getenv('LOCALAPPDATA') or backend_root
        db_dir = os.path.join(local_appdata, 'ElectraAI')
        os.makedirs(db_dir, exist_ok=True)
        db_path = os.path.join(db_dir, 'batterymate.db')

        print(f"WARNING: DATABASE_URL not found. Falling back to SQLite at {db_path}.")
        db_url = f"sqlite:///{db_path.replace(os.sep, '/')}"

    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-secret-key')

    db.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)

    local_origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
    ]

    CORS(app, resources={
        r"/api/*": {
            "origins": [
                "https://batterymate.netlify.app",
                *local_origins,
            ],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    })

    from app.services.ml_service import ml_service

    with app.app_context():
        ml_service.initialize()

    from app.middleware.error_handler import register_error_handlers
    from app.routes.air_quality import air_quality_bp
    from app.routes.auth import auth_bp
    from app.routes.charging import charging_bp
    from app.routes.chatbot import chatbot_bp
    from app.routes.eco_score import eco_score_bp
    from app.routes.grid_carbon import grid_carbon_bp
    from app.routes.predictions import predictions_bp
    from app.routes.route_service import routes_bp
    from app.routes.trips import trips_bp

    app.register_blueprint(routes_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(trips_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(eco_score_bp)
    app.register_blueprint(charging_bp)
    app.register_blueprint(air_quality_bp)
    app.register_blueprint(grid_carbon_bp)
    app.register_blueprint(chatbot_bp)

    register_error_handlers(app)

    with app.app_context():
        try:
            db.create_all()
            print("Database tables created/verified.")
        except Exception as e:
            print(f"Database connection failed: {e}")

    @app.route('/api/health', methods=['GET'])
    def health():
        from datetime import datetime

        return {'status': 'healthy', 'timestamp': datetime.utcnow()}, 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
