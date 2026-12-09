"""Flask application factory."""

from datetime import date

from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.routing import BaseConverter
from werkzeug.routing import ValidationError as RouteMismatch

from .config import Config
from .extensions import db, limiter, login_manager, migrate


class DateConverter(BaseConverter):
    """URL segment in ISO format, e.g. /days/2026-07-14."""

    regex = r"\d{4}-\d{2}-\d{2}"

    def to_python(self, value: str) -> date:
        try:
            return date.fromisoformat(value)
        except ValueError as error:
            raise RouteMismatch from error

    def to_url(self, value: date) -> str:
        return value.isoformat()


def create_app(config: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    if app.config["PRODUCTION"] and app.config["SECRET_KEY"] == "dev-only-change-me":
        raise RuntimeError("Set the SECRET_KEY environment variable in production.")
    if app.config["PRODUCTION"]:
        # Runs behind the frontend's nginx, which sets X-Forwarded-For/-Proto.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)  # type: ignore[method-assign]
    app.url_map.converters["date"] = DateConverter

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    limiter.init_app(app)

    from . import models

    @login_manager.user_loader
    def load_user(user_id: str) -> models.User | None:
        return db.session.get(models.User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():  # type: ignore[no-untyped-def]
        return jsonify(error="Je bent niet aangemeld."), 401

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):  # type: ignore[no-untyped-def]
        return jsonify(error=error.description), error.code

    @app.errorhandler(ValidationError)
    def validation_error(error: ValidationError):  # type: ignore[no-untyped-def]
        fields = {
            ".".join(str(p) for p in e["loc"]) or "_": e["msg"].removeprefix("Value error, ")
            for e in error.errors()
        }
        custom = [
            e["msg"].removeprefix("Value error, ")
            for e in error.errors()
            if e["type"] == "value_error"
        ]
        message = custom[0] if custom else "Controleer de ingevulde gegevens."
        return jsonify(error=message, fields=fields), 422

    from .api import api

    app.register_blueprint(api)

    from .cli import register_cli

    register_cli(app)
    return app
