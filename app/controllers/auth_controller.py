import sqlite3

from flask import current_app, g, jsonify
from werkzeug.security import check_password_hash, generate_password_hash

from ..errors import ApiError
from ..middleware.auth import create_token
from ..models import token as token_model
from ..models import user as user_model
from ..validators import LoginInput, RegisterInput, parse_body

# Checked when the email is unknown, so both login failures take similar time.
DUMMY_HASH = generate_password_hash("not-a-real-password")


def register():
    data = parse_body(RegisterInput)
    try:
        # scrypt with a random salt for every password
        user = user_model.create(data.email, generate_password_hash(data.password))
    except sqlite3.IntegrityError:
        raise ApiError(409, "email_taken", "An account with this email already exists.") from None
    return jsonify(user=user_model.to_public(user)), 201


def login():
    data = parse_body(LoginInput)
    user = user_model.find_by_email(data.email)
    stored_hash = user["password_hash"] if user else DUMMY_HASH
    password_ok = check_password_hash(stored_hash, data.password)
    if not user or not password_ok:
        # Same message for both cases, so attackers cannot discover emails here.
        raise ApiError(401, "invalid_credentials", "Email or password is incorrect.")
    return jsonify(
        access_token=create_token(user["id"]),
        token_type="Bearer",
        expires_in=current_app.config["TOKEN_EXPIRES_MINUTES"] * 60,
    )


def logout():
    token_model.revoke(g.token["jti"], g.token["exp"])
    return "", 204


def me():
    return jsonify(user=user_model.to_public(g.user))
