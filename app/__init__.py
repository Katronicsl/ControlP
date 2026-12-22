
from flask import Flask
from flask_wtf.csrf import CSRFProtect, generate_csrf

from config import Config
from db import get_database_url
from app.models import db

from app.routes.admin import admin
from app.routes.auth import auth
from app.routes.main import main
from app.routes.operator import operator


csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)
    app.config['SQLALCHEMY_DATABASE_URI'] = get_database_url()
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_timeout': 30,
        'connect_args': {
            'options': '-c search_path=coursework',
            'connect_timeout': 10
        }
    }

    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_COOKIE_SECURE'] = False
    app.config['PERMANENT_SESSION_LIFETIME'] = 1800

    db.init_app(app)

    csrf.init_app(app)
    app.jinja_env.globals['csrf_token'] = generate_csrf

    app.register_blueprint(auth)
    app.register_blueprint(main)
    app.register_blueprint(admin)
    app.register_blueprint(operator)

    return app
