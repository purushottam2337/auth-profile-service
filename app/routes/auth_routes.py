from flask import Blueprint

from ..controllers import auth_controller
from ..middleware.auth import login_required

auth_bp = Blueprint("auth", __name__)

auth_bp.post("/register")(auth_controller.register)
auth_bp.post("/login")(auth_controller.login)
auth_bp.post("/logout")(login_required(auth_controller.logout))
auth_bp.get("/me")(login_required(auth_controller.me))
