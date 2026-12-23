from models.campaign_model import Campaign
from models.user_model import Users
from models.artist_model import Artists
from flask import current_app, request, jsonify, g
from mongoengine import ValidationError
from firebase_admin import auth
import datetime
import uuid
from bson import ObjectId, Decimal128
from services.campaign_service import CampaignService


def convert_value(v):
    """
    convert value to SON-friendly
    """
    if isinstance(v, ObjectId):
        return str(v)
    elif isinstance(v, datetime.datetime):
        return v.isoformat()
    elif isinstance(v, Decimal128):
        return float(v.to_decimal())
    elif isinstance(v, list):
        return [convert_value(i) for i in v]
    elif isinstance(v, dict):
        return {k: convert_value(val) for k, val in v.items()}
    else:
        return v

def serialize_post(post):
    """
    convert CampaignPost to JSON-friendly dict
    """
    data = post.to_mongo().to_dict()
    data.pop("_id", None)

    return convert_value(data)

def serialize_campaign(campaign):
    """
    serialize CampaignPost
    """
    data = campaign.to_mongo().to_dict()
    data.pop("_id", None)

    data = convert_value(data)

    data["post"] = [serialize_post(p) for p in campaign.post]
    return data

class CampaignController:

    @classmethod
    def create_campaign(cls):
        """
        create new campaign
        :return:
        """
        try:
            # get data
            data = request.get_json()
            # print("Received data: ", data)

            # get user ObjectId
            firebase_id = getattr(g, "firebase_id", None)
            if not firebase_id:
                return jsonify({"error": "Unauthorized"}), 401

            user_objId = Users.objects(firebase_id=firebase_id).first()
            if not user_objId:
                return jsonify({"error": "User not found"}), 404

            # get artist ObjectId
            artist_objId = Artists.objects(id=data.get("artist_id")).first()
            if not artist_objId:
                return jsonify({"error": "Artist not found"}), 404
            # print(artist_objId.id)
            # generate campaign id
            random_uuid = str(uuid.uuid4())
            campaign_id = random_uuid[:8]

            # store data
            new_campaign = Campaign(
                campaign_id = campaign_id,
                user_id = user_objId,
                created_at = datetime.datetime.now(),
                artist_id = artist_objId,
                artist_en_name = data.get("artist_en_name"),
                artist_kr_name = data.get("artist_kr_name"),
                platform = data.get("platform"),
                region = data.get("region"),
                budget = data.get("budget"),
                status = "submitted",
                proposal_type = "online",
                approved_at = None,
                cancelled_at= None,
                cancelled_by = None,
                info = data.get("info"),
                post = [],
                total_cost = None,
                total_reach = None,
                total_platform = [],
                total_country = []
            )

            new_campaign.save()


            return jsonify({
                "status": "success",
                "message": "Campaign created successfully",
            }), 201

        except Exception as e:
            return jsonify({
                "err": str(e)
            }), 500

    @classmethod
    def create_offline_proposal(cls):
        firebase_id = getattr(g, "firebase_id", None)
        if not firebase_id:
            return jsonify({"error": "Unauthorized"}), 401

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "A JSON object is required."}), 400

        artist_id = data.get("artist_id")
        if not isinstance(artist_id, str) or not ObjectId.is_valid(artist_id):
            return jsonify({"error": "Select a valid artist."}), 400

        regions = data.get("region")
        if (
            not isinstance(regions, list)
            or not regions
            or any(not isinstance(name, str) or not name.strip() for name in regions)
        ):
            return jsonify({"error": "Select at least one valid region."}), 400

        try:
            details = CampaignService.build_offline_details(data)
            user = Users.objects(firebase_id=firebase_id).first()
            if not user:
                return jsonify({"error": "User not found"}), 404

            artist = Artists.objects(id=ObjectId(artist_id)).first()
            if not artist:
                return jsonify({"error": "Artist not found"}), 404

            campaign = Campaign(
                campaign_id=uuid.uuid4().hex[:8],
                user_id=user,
                created_at=datetime.datetime.now(datetime.timezone.utc),
                artist_id=artist,
                artist_en_name=artist.english_name,
                artist_kr_name=artist.korean_name,
                status="submitted",
                proposal_type="offline",
                region=list(dict.fromkeys(name.strip() for name in regions)),
                offline_details=details,
            )
            campaign.save()
        except (ValueError, ValidationError) as error:
            return jsonify({"error": str(error)}), 400
        except Exception:
            current_app.logger.exception("Could not create offline campaign proposal")
            return jsonify({"error": "Could not create the offline proposal."}), 500

        return jsonify({
            "status": "success",
            "message": "Offline proposal created successfully",
            "campaign_id": campaign.campaign_id,
            "proposal_type": "offline",
        }), 201

    @classmethod
    def cancel_campaign(cls, campaign_id):
        """
        soft delete campaign
        :return:
        """
        try:
            firebase_id = getattr(g, "firebase_id", None)
            if not firebase_id:
                return jsonify({"error": "Unauthorized"}), 401

            user = Users.objects(firebase_id=firebase_id).first()
            if not user:
                return jsonify({"error": "User not found"}), 404

            # find the campaign
            campaign = Campaign.objects(campaign_id=campaign_id).first()

            if not campaign:
                return jsonify({"error": "Campaign not found"}), 404
            if campaign.user_id != user:
                return jsonify({"error": "Forbidden"}), 403

            if campaign.status != "cancelled":
                changed = Campaign.objects(
                    id=campaign.id, user_id=user, status="submitted",
                ).update_one(
                    set__status="cancelled",
                    set__cancelled_at=datetime.datetime.now(datetime.timezone.utc),
                )
                if not changed:
                    return jsonify({"error": "Only submitted proposals can be cancelled."}), 409

            return jsonify({
                "status": "success",
                "message": "Campaign updated successfully"
            }), 200

        except Exception as e:
            return jsonify({
                "err": str(e)
            }), 500

    @classmethod
    def update_campaign(cls):
        """
        update campaign information
        :return:
        """
        pass

    @classmethod
    def get_all_campaign_by_user_id(cls):
        try:
            firebase_id = getattr(g, "firebase_id", None)
            if not firebase_id:
                return jsonify({"error": "Unauthorized"}), 401

            # get user ObjectId by firebase id
            user_objId = Users.objects(firebase_id=firebase_id).first()
            if not user_objId:
                return jsonify({"error": "User not found"}), 404


            campaigns = list(Campaign.objects(user_id=user_objId).only(
                # keep needed fields
                "campaign_id", "created_at", "artist_id", "artist_en_name", "artist_kr_name",
                "platform", "region", "budget", "info", "status",
                "proposal_type", "offline_details",
            ).order_by("-created_at"))
            artist_ids = {c.artist_id.pk for c in campaigns if c.artist_id is not None}
            artist_images = {}
            if artist_ids:
                artists = Artists.objects(id__in=artist_ids).only("id", "image_url")
                artist_images = {artist.id: artist.image_url or None for artist in artists}

            campaign = [
                {
                    "campaign_id": str(c.campaign_id),
                    "created_at": c.created_at,
                    "artist_en_name": c.artist_en_name,
                    "artist_kr_name": c.artist_kr_name,
                    "platform": c.platform,
                    "region": c.region,
                    "budget": c.budget,
                    "info": c.info,
                    "status": c.status,
                    "proposal_type": c.proposal_type or "online",
                    "artist_image_url": (
                        artist_images.get(c.artist_id.pk) if c.artist_id is not None else None
                    ),
                    "offline_details": (
                        convert_value(c.offline_details.to_mongo().to_dict())
                        if c.offline_details is not None else None
                    ),
                } for c in campaigns
            ]

            return jsonify({
                "status": "success",
                "data": campaign
            }), 200

        except Exception as e:
            return jsonify({
                "error": str(e)
            }), 500

    @classmethod
    def get_per_campaign_by_campaign_id(cls, campaign_id):
        try:
            firebase_id = getattr(g, "firebase_id", None)
            if not firebase_id:
                return jsonify({"error": "Unauthorized"}), 401

            user = Users.objects(firebase_id=firebase_id).first()
            if not user:
                return jsonify({"error": "User not found"}), 404

            campaign = Campaign.objects(
                CampaignService.online_proposals(), campaign_id=campaign_id,
            ).first()

            if not campaign:
                return jsonify({"error": "Campaign not found"}), 404
            if campaign.user_id != user:
                return jsonify({"error": "Forbidden"}), 403

            data = serialize_campaign(campaign)

            # print(data)
            # print(type(data))
            return jsonify({
                "status": "success",
                "data": data
            }), 200
        except Exception as e:
            return jsonify({
                "error": str(e)
            }), 500

    @staticmethod
    def get_campaign_follower_growth(campaign_id):
        if not campaign_id:
            return jsonify({
                "err": "Missing required parameters"
            }), 400

        firebase_id = getattr(g, "firebase_id", None)
        if not firebase_id:
            return jsonify({"error": "Unauthorized"}), 401

        user = Users.objects(firebase_id=firebase_id).first()
        if not user:
            return jsonify({"error": "User not found"}), 404

        try:
            campaign = Campaign.objects(
                CampaignService.online_proposals(), campaign_id=campaign_id,
            ).first()
            if not campaign:
                return jsonify({"error": "Campaign not found"}), 404

            if campaign.user_id != user:
                return jsonify({"error": "Forbidden"}), 403

            result = CampaignService.get_campaign_follower_growth(campaign, user)

            if result is None:
            # free user or insufficient data
                return jsonify({
                    "status": "error",
                    "data": None,
                    "message": "This feature is only available for premium users."
                }), 403
            return jsonify({
                "status": "success",
                "data": result
            }), 200

        except ValueError as ve:
            return jsonify({
                "err": str(ve)
            }), 400

        except Exception as e:
            return jsonify({
                "status": "error",
                "err": str(e)
            }), 500

    @staticmethod
    def get_campaign_list(firebase_uid, artist_id=None):
        user = Users.objects(firebase_id=firebase_uid).first()

        if not user:
            return jsonify({
                "err": "User not found"
            }), 400

        try:
            campaigns = CampaignService.get_campaign_list_by_artist(user.id, artist_id)

            return jsonify({
                "status": "success",
                "data": campaigns
            }), 200

        except Exception as e:
            return jsonify({
                "status": "error",
                "err": str(e)
            }), 500
