#!/usr/bin/env python3
"""Creates the demo users (used by init_all.py; run with --list to print all users)."""

import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import get_db
from app.db.models import UserModel, UserRole
from app.services.auth_service import auth_service

DEMO_USERS = [
    ("anna_kowalska", "Anna Kowalska", "editor123", UserRole.EDITOR),
    ("piotr_nowak", "Piotr Nowak", "editor123", UserRole.EDITOR),
    ("maria_wisniewska", "Maria Wisniewska", "admin123", UserRole.ADMINISTRATOR),
    ("jan_kowalczyk", "Jan Kowalczyk", "reader123", UserRole.USER),
    ("katarzyna_zielinska", "Katarzyna Zielinska", "reader123", UserRole.USER),
    ("tomasz_lewandowski", "Tomasz Lewandowski", "editor123", UserRole.EDITOR),
    ("agnieszka_dabrowska", "Agnieszka Dabrowska", "reader123", UserRole.USER),
    ("marcin_wojcik", "Marcin Wojcik", "admin123", UserRole.ADMINISTRATOR),
]


def create_sample_users():
    """Creates the demo users that do not exist yet."""
    db = next(get_db())
    created, errors = [], []

    for username, full_name, password, role in DEMO_USERS:
        email = f"{username.replace('_', '.')}@example.com"
        try:
            if auth_service.get_user_by_username(db, username) or auth_service.get_user_by_email(db, email):
                print(f"User {username} already exists, skipping")
                continue
            user = UserModel(
                username=username,
                email=email,
                full_name=full_name,
                hashed_password=auth_service.get_password_hash(password),
                role=role.value,
                is_active=True,
                is_verified=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.add(user)
            db.commit()
            created.append(f"{username} ({role.value})")
            print(f"Created user: {username} ({full_name}) - {role.value}")
        except Exception as exc:
            errors.append(f"{username}: {exc}")
            print(f"Error creating {username}: {exc}")
            db.rollback()

    db.close()
    print(f"Created users: {len(created)}, errors: {len(errors)}")
    return created, errors


def list_all_users():
    """Prints every user."""
    db = next(get_db())
    users = db.query(UserModel).all()
    for user in users:
        status = "active" if user.is_active else "inactive"
        print(f"- {user.username} ({user.full_name}) - {user.role} - {status}")
    db.close()
    return users


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        list_all_users()
    else:
        create_sample_users()
