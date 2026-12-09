"""Command-line helpers: ``flask create-admin`` and ``flask seed-demo``."""

from datetime import date

import click
from flask import Flask
from sqlalchemy import func, select

from . import demo
from .extensions import db
from .models import User


def register_cli(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt=True)
    @click.password_option()
    def create_admin(email: str, name: str, password: str) -> None:
        """Create an admin account, or make an existing account admin."""
        user = db.session.scalar(select(User).where(func.lower(User.email) == email.lower()))
        if user is None:
            user = User(email=email, name=name)
            db.session.add(user)
        user.is_admin = True
        user.active = True
        user.must_change_password = False
        user.set_password(password)
        db.session.commit()
        click.echo(f"Admin ready: {email}")

    @app.cli.command("seed-demo")
    @click.option("--reset", is_flag=True, help="Delete ALL existing data first.")
    def seed_demo(reset: bool) -> None:
        """Fill the database with demo accounts, camps and measurements."""
        if reset:
            click.confirm(
                "This deletes ALL accounts, camps and measurements. Continue?", abort=True
            )
            demo.reset()
        elif db.session.scalar(select(User.id).limit(1)) is not None:
            raise click.ClickException(
                "The database is not empty. Use --reset to wipe it and load the demo data."
            )
        demo.seed(date.today())
        click.echo(f"Demo data created. Every account uses the password {demo.PASSWORD!r}:")
        for email, (*_, description) in demo.DEMO_USERS.items():
            click.echo(f"  {email:<18} {description}")
