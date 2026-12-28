"""A user can only reach their own profile: the user id comes from the token."""
import sqlite3

from flask import g, jsonify

from ..errors import ApiError
from ..models import profile as profile_model
from ..validators import ProfileCreateInput, ProfileUpdateInput, parse_body


def _require_profile():
    profile = profile_model.find_by_user_id(g.user["id"])
    if profile is None:
        raise ApiError(404, "profile_not_found", "You have not created a profile yet.")
    return profile


def create_profile():
    data = parse_body(ProfileCreateInput)
    try:
        profile = profile_model.create(g.user["id"], data.model_dump())
    except sqlite3.IntegrityError:
        raise ApiError(409, "profile_exists", "Profile already exists. Use PATCH to update it.") from None
    return jsonify(profile=profile), 201


def get_profile():
    return jsonify(profile=_require_profile())


def update_profile():
    _require_profile()
    changes = parse_body(ProfileUpdateInput).model_dump(exclude_unset=True)
    if not changes:
        raise ApiError(422, "validation_error", "Send at least one field to update.")
    return jsonify(profile=profile_model.update(g.user["id"], changes))
