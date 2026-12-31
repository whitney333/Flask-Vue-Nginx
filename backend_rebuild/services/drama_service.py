import logging
from datetime import date, datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from mongoengine import get_db
from pymongo.errors import PyMongoError

from models.drama_model import Drama
from .artist_service import ArtistService

logger = logging.getLogger(__name__)


class DramaService:
    DEFAULT_TIMEZONE = timezone(timedelta(hours=8))

    # raw MongoDB field names (the thumbnail_url attribute is stored as "thumbnail")
    CARD_FIELDS = [
        "name",
        "name_in_korean",
        "type",
        "genre",
        "country",
        "broadcast_year",
        "onair_date",
        "finale",
        "episode",
        "premiere_channel",
        "streaming",
        "thumbnail",
    ]

    # written by the scoring job, read-only here
    SCORE_COLLECTION = "drama_current_score"
    SCORE_FIELDS = ["drama_id", "heat", "momentum", "burst", "burst_lang", "peak", "as_of"]

    @staticmethod
    def get_dramas_by_artist(artist_id):
        """
        Get the dramas an artist is starring in, newest first
        :param artist_id: MongoDB _id of the artist (not Artists.artist_id)
        raise InvalidId if artist_id is malformed
        raise ValueError if the artist does not exist
        """
        if not ObjectId.is_valid(artist_id):
            raise InvalidId("Invalid artist_id")

        artist = ArtistService.get_artist(artist_id)

        # aggregate returns plain dicts, so the starring artists are never loaded
        dramas = list(Drama.objects.aggregate([
            {"$match": {"starring": artist.id}},
            {"$sort": {"broadcast_year": -1, "onair_date": -1, "drama_sequence": -1}},
            {"$project": {field: 1 for field in DramaService.CARD_FIELDS}},
        ]))
        scores = DramaService._get_scores([drama["_id"] for drama in dramas])

        today = DramaService._today()
        return [
            DramaService._format_drama(drama, today, scores.get(drama["_id"]))
            for drama in dramas
        ]

    @staticmethod
    def _get_scores(drama_ids):
        """
        Get the current scores as {drama _id: score document}
        The scores are optional: if they cannot be read, the dramas are still returned
        """
        if not drama_ids:
            return {}

        try:
            # drama_current_score.drama_id is the _id of the drama, not Drama.drama_id
            scores = get_db()[DramaService.SCORE_COLLECTION].find(
                {"drama_id": {"$in": drama_ids}},
                DramaService.SCORE_FIELDS,
            ).sort("as_of", 1)
            # oldest first, so the newest score wins if a drama has several
            return {score["drama_id"]: score for score in scores}
        except PyMongoError:
            logger.exception("Failed to get drama scores")
            return {}

    @staticmethod
    def _format_drama(drama, today, score=None):
        onair_date = DramaService._to_date(drama.get("onair_date"))
        finale = DramaService._to_date(drama.get("finale"))

        return {
            "id": str(drama["_id"]),
            "name": drama.get("name"),
            "name_in_korean": drama.get("name_in_korean"),
            "type": drama.get("type"),
            "genre": drama.get("genre") or [],
            "country": drama.get("country"),
            "broadcast_year": drama.get("broadcast_year"),
            "onair_date": onair_date.isoformat() if onair_date else None,
            "finale": finale.isoformat() if finale else None,
            "episode": drama.get("episode"),
            "premiere_channel": drama.get("premiere_channel") or [],
            "streaming": drama.get("streaming") or [],
            "thumbnail": drama.get("thumbnail"),
            "status": DramaService._get_status(onair_date, finale, today),
            "score": DramaService._format_score(score),
        }

    @staticmethod
    def _format_score(score):
        """A missing metric stays None, 0 would be a real score"""
        if not score:
            return None

        peak = score.get("peak") or {}
        peak_week_end = DramaService._to_date(peak.get("week_end"))
        as_of = DramaService._to_date(score.get("as_of"))

        return {
            "heat": score.get("heat"),
            "peak_heat": peak.get("heat"),
            "peak_lang": peak.get("lang"),
            "peak_week_end": peak_week_end.isoformat() if peak_week_end else None,
            "momentum": score.get("momentum"),
            "burst": score.get("burst"),
            "burst_lang": score.get("burst_lang"),
            "as_of": as_of.isoformat() if as_of else None,
        }

    @staticmethod
    def _get_status(onair_date, finale, today):
        """The finale day itself still counts as on air"""
        if onair_date and onair_date > today:
            return "upcoming"
        if finale and finale < today:
            return "completed"
        if onair_date and finale:
            return "on_air"
        return "unknown"

    @staticmethod
    def _to_date(value):
        """Accept a datetime or a "YYYY-MM-DD..." string, anything else is None"""
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, str):
            try:
                return date.fromisoformat(value.strip()[:10])
            except ValueError:
                return None
        return None

    @staticmethod
    def _today():
        """Current date in UTC+8, whatever timezone the server runs in"""
        return datetime.now(DramaService.DEFAULT_TIMEZONE).date()
