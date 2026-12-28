"""JWT creation and the login_required decorator."""
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from ..errors import ApiError
from ..models import token as token_model
from ..models import user as user_model

ALGORITHM = "HS256"


def create_token(user_id):
    now = datetime.now(timezone.utc)
    lifetime = timedelta(minutes=current_app.config["TOKEN_EXPIRES_MINUTES"])
    payload = {
        "sub": str(user_id),
        "jti": uuid.uuid4().hex,  # unique id, used for logout
        "iat": now,
        "exp": now + lifetime,
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm=ALGORITHM)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise ApiError(401, "missing_token", "Send the header: Authorization: Bearer <token>")
        try:
            payload = jwt.decode(
                token.strip(),
                current_app.config["SECRET_KEY"],
                algorithms=[ALGORITHM],  # fixed list blocks "alg: none" attacks
                options={"require": ["sub", "jti", "iat", "exp"]},
            )
        except jwt.ExpiredSignatureError:
            raise ApiError(401, "token_expired", "Token has expired. Log in again.") from None
        except jwt.InvalidTokenError:
            raise ApiError(401, "invalid_token", "Token is not valid.") from None

        if token_model.is_revoked(payload["jti"]):
            raise ApiError(401, "token_revoked", "Token was logged out. Log in again.")

        user = user_model.find_by_id(int(payload["sub"]))
        if user is None:
            raise ApiError(401, "invalid_token", "Token is not valid.")

        g.user = user
        g.token = payload
        return view(*args, **kwargs)

    return wrapper
