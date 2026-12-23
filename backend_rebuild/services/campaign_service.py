from .instagram_service import InstagramService
from .youtube_service import YoutubeService
from .tiktok_service import TiktokService
from .spotify_service import SpotifyService
from .bilibili_service import BilibiliService
from .weibo_service import WeiboService
from .user_service import UserService
from models.artist_model import Artists
from models.campaign_model import Campaign, OfflineProposalDetails
from datetime import datetime, timedelta, timezone
from mongoengine.queryset.visitor import Q


class CampaignService:

    @staticmethod
    def online_proposals():
        return Q(proposal_type="online") | Q(proposal_type__exists=False)

    @staticmethod
    def build_offline_details(data):
        selections = data.get("availability_months")
        if not isinstance(selections, list) or not selections:
            raise ValueError("Select at least one available month.")

        current_month = datetime.now(timezone.utc).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0,
        )
        months = set()
        for selection in selections:
            if not isinstance(selection, str):
                raise ValueError("Each month must be a UTC ISO date.")
            try:
                date = datetime.fromisoformat(selection.replace("Z", "+00:00"))
            except ValueError as error:
                raise ValueError("Each month must be a UTC ISO date.") from error
            month_start = datetime(date.year, date.month, 1, tzinfo=timezone.utc)
            if date != month_start or date.utcoffset() != timedelta(0):
                raise ValueError("Use the first day of each month at 00:00 UTC.")
            if month_start < current_month:
                raise ValueError("Choose this month or a future month (UTC).")
            months.add(month_start)

        guarantee = data.get("guarantee")
        if not isinstance(guarantee, dict) or guarantee.get("currency", "USD") != "USD":
            raise ValueError("Guarantee must contain a minimum and maximum in USD.")
        lowest, highest = guarantee.get("min"), guarantee.get("max")
        if type(lowest) is not int or type(highest) is not int or not 0 <= lowest <= highest:
            raise ValueError("Choose a valid USD range using whole dollar amounts.")

        counts = {}
        # New proposals require an artist and at least one accompanying person.
        for key, minimum in (("expected_attendance", 1), ("entourage", 2)):
            value = data.get(key)
            if type(value) is not int or value < minimum or value > 2**53 - 1:
                raise ValueError(f"{key} must be a whole number of at least {minimum}.")
            counts[key] = value

        return OfflineProposalDetails(
            availability_months=sorted(months),
            guarantee=f"US${lowest:,} - US${highest:,}",
            **counts,
        )

    @staticmethod
    def get_campaign_list_by_artist(user_id, artist_id=None):
        """
            Get campaigns for a specific user, optionally filtered by artist
            :param user_id: Firebase user id
            :param artist_id: optional artist id to filter campaigns
            :return: list of campaigns
        """
        query = {
            "user_id": user_id,
            "status__in": ["approved"]
        }

        if artist_id:
            query["artist_id"] = artist_id

        campaigns = Campaign.objects(CampaignService.online_proposals(), **query).order_by("-approved_at")

        result = []
        for c in campaigns:
            result.append({
                "id": str(c.id),
                "campaign_name": c.campaign_id,
                "campaign_id": c.campaign_id,
                "title": (c.info or {}).get("title"),
                "approved_at": c.approved_at.isoformat() if c.approved_at else None,
                "status": c.status
            })

        return result

    @staticmethod
    def get_campaign_follower_growth(campaign, user):
        """
        :param campaign:
        :return:
        """
        # check if user is premium
        # ---------- check if user is premium or not ----------
        is_premium = UserService.is_active_premium(user)
        if not is_premium:
            # free user, return None to lock page
            return None

        if not campaign.approved_at:
            return None

        start = campaign.approved_at
        end = campaign.approved_at + timedelta(days=14)

        # query artist
        artist = campaign.artist_id.fetch()
        artist_name = f"{artist['english_name']} ({artist['korean_name']})"

        # default value
        spotify_result = None
        youtube_result = None
        tiktok_result = None
        instagram_result = None
        instagram_threads_result = None
        bilibili_result = None
        weibo_result = None

        # spotify
        if artist.spotify_id:
            spotify_result = SpotifyService.get_follower_growth(
                spotify_id=artist.spotify_id,
                campaign_start=start
            )

        # youtube
        if artist.youtube_id:
            youtube_result = YoutubeService.get_follower_growth(
                youtube_id=artist.youtube_id,
                campaign_start=start
            )

        # tiktok
        if artist.tiktok_id:
            tiktok_result = TiktokService.get_follower_growth(
                tiktok_id=artist.tiktok_id,
                campaign_start=start
            )

        # instagram
        if artist.instagram_id:
            instagram_result = InstagramService.get_follower_growth(
                instagram_id=artist.instagram_id,
                campaign_start=start
            )
            instagram_threads_result = InstagramService.get_threads_follower_growth(
                instagram_id=artist.instagram_id,
                campaign_start=start
            )

        # bilibili
        if artist.bilibili_id:
            bilibili_result = BilibiliService.get_follower_growth(
                bilibili_id=artist.bilibili_id,
                campaign_start=start
            )

        # weibo
        if artist.weibo_id:
            weibo_result = WeiboService.get_follower_growth(
                weibo_id=artist.weibo_id,
                campaign_start=start
            )

        return {
            "campaign_id": str(campaign.campaign_id),
            "artist": artist_name,
            "spotify_id": artist.spotify_id,
            "period": {
                "start": start.isoformat(),
                "end": end.isoformat()
            },
            "followers_growth": {
                "spotify": spotify_result,
                "youtube": youtube_result,
                "tiktok": tiktok_result,
                "instagram": instagram_result,
                "threads": instagram_threads_result,
                "bilibili": bilibili_result,
                "weibo": weibo_result
            }
        }
