from datetime import timedelta
from models.sns.rednote_model import Rednote
from rules.rednote_chart import FOLLOWER_RANGE_RULES, RANGE_DAYS
from .artist_service import ArtistService
from .user_service import UserService


class RednoteService:

    @staticmethod
    def get_chart_follower(user, artist_id, date_end, range_key):
        return RednoteService._get_chart(user, artist_id, date_end, range_key, "follower")

    @staticmethod
    def get_chart_following(user, artist_id, date_end, range_key):
        return RednoteService._get_chart(user, artist_id, date_end, range_key, "following")

    @staticmethod
    def _get_chart(user, artist_id, date_end, range_key, field):
        """
        Get the daily values of one Rednote metric, oldest first
        :param field: "follower" or "following"
        """
        # ---------- check if user is premium or not ----------
        is_premium = UserService.is_active_premium(user)
        allowed_ranges = FOLLOWER_RANGE_RULES["premium" if is_premium else "free"]

        meta = {
            "is_premium": is_premium,
            "range": range_key,
            "days": None,
            "allowed_ranges": allowed_ranges
        }

        if range_key not in allowed_ranges:
            return {"locked": True, "data": [], "meta": meta}

        # ---------- calculate date ----------
        days = RANGE_DAYS[range_key]
        start_date = date_end - timedelta(days=days)

        # ---------- get rednote id ----------
        rednote_id = ArtistService.get_rednote_id(artist_id)

        records = (
            Rednote.objects(
                rednote_id=rednote_id,
                datetime__gt=start_date,
                datetime__lte=date_end
            )
            .order_by("datetime")
            .only("datetime", field)
        )

        # ---------- format response ----------
        # skip records without this metric, so the chart does not drop to 0
        data = [
            {
                "datetime": r.datetime.strftime("%Y-%m-%d"),
                field: r[field]
            }
            for r in records
            if r[field] is not None
        ]

        return {"locked": False, "data": data, "meta": {**meta, "days": days}}
