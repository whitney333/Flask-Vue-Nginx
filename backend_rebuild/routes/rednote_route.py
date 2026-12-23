from flask import Blueprint, request
from controllers.sns.rednote_controller import RednoteController
from libs.utils import auth_required

rednote_bp = Blueprint('rednote', __name__)

# get rednote followers
@rednote_bp.route('/v1/follower', methods=['GET'])
@auth_required
def get_rednote_follower():
    return RednoteController.get_rednote_follower(
        artist_id=request.args.get("artist_id"),
        date_end=request.args.get("date_end"),
        range=request.args.get("range")
    )

# get rednote following
@rednote_bp.route('/v1/following', methods=['GET'])
@auth_required
def get_rednote_following():
    return RednoteController.get_rednote_following(
        artist_id=request.args.get("artist_id"),
        date_end=request.args.get("date_end"),
        range=request.args.get("range")
    )
