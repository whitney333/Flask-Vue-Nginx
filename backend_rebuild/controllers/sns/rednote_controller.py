import datetime
from flask import jsonify
from services.rednote_service import RednoteService
from libs.utils import get_current_user


class RednoteController:

    @staticmethod
    def get_rednote_follower(artist_id, date_end, range):
        return RednoteController._get_chart(
            RednoteService.get_chart_follower, artist_id, date_end, range
        )

    @staticmethod
    def get_rednote_following(artist_id, date_end, range):
        return RednoteController._get_chart(
            RednoteService.get_chart_following, artist_id, date_end, range
        )

    @staticmethod
    def _get_chart(get_chart, artist_id, date_end, range):
        # validate
        if not artist_id or not date_end or not range:
            return jsonify({
                "err": "Missing required parameters"
            }), 400

        try:
            date_end = datetime.datetime.strptime(date_end, "%Y-%m-%d")
        except ValueError:
            return jsonify({
                "err": "Invalid date format. Use YYYY-MM-DD"
            }), 400

        # get user
        user = get_current_user(optional=True)

        try:
            result = get_chart(
                user=user,
                artist_id=artist_id,
                date_end=date_end,
                range_key=range
            )
        except ValueError as e:
            return jsonify({"err": str(e)}), 404

        # response
        return jsonify({
            "status": "locked" if result["locked"] else "success",
            "data": result["data"],
            "meta": result["meta"]
        }), 200
