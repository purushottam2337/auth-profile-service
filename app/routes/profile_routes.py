from flask import Blueprint

from ..controllers import profile_controller
from ..middleware.auth import login_required

profile_bp = Blueprint("profile", __name__)

profile_bp.post("")(login_required(profile_controller.create_profile))
profile_bp.get("")(login_required(profile_controller.get_profile))
profile_bp.patch("")(login_required(profile_controller.update_profile))
