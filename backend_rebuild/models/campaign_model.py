from mongoengine import *
from models.artist_model import Artists
from models.user_model import Users
from datetime import datetime

class CampaignPost(EmbeddedDocument):
    "Embedded document for post details"
    kol_account = StringField(required=True)
    platform = StringField(required=True)
    status = StringField(required=True)
    type = StringField(required=True)
    artist = StringField(required=True) # promo IP
    content = StringField(required=True)
    used_hashtag = ListField()
    hashtag_reach = IntField()
    target_country = StringField(required=True)
    url = StringField(required=True)
    post_created_at = DateTimeField(required=True)
    cost = IntField(required=True)
    reach = IntField(required=True)
    one_hour_view = IntField()
    twentyfour_hour_view = IntField()
    latest_view = IntField()
    reaction = IntField()
    engagement = StringField()
    cost_per_reach = StringField(null=True)
    cost_per_view = StringField(null=True)
    notes = StringField(null=True)

class CampaignTotalCountry(EmbeddedDocument):
    name = StringField(required=False)
    count = IntField(required=False)
    region = StringField(required=False)

class CampaignTotalRegion(EmbeddedDocument):
    name = StringField(required=False)
    count = IntField(required=False)

class CampaignTotalPlatform(EmbeddedDocument):
    name = StringField(required=False)
    count = IntField(required=False)

class OfflineProposalDetails(EmbeddedDocument):
    availability_months = ListField(DateTimeField(), required=True)
    guarantee = StringField(required=True, min_length=1)
    expected_attendance = IntField(required=True, min_value=1)
    entourage = IntField(required=True, min_value=1)

class Campaign(Document):
    campaign_id = StringField(required=True, unique=True)
    user_id = ReferenceField(Users, required=True)
    created_at = DateTimeField(default=datetime.now)
    approved_at = DateTimeField(null=True)
    status = StringField(required=True)
    cancelled_at = DateTimeField(null=True)
    cancelled_by = StringField()
    artist_id = LazyReferenceField(Artists, required=True)
    artist_en_name = StringField(required=True)
    artist_kr_name = StringField(required=True)
    # offline details
    proposal_type = StringField(
        required=True,
        choices=("online", "offline"),
        default="online",
    )
    offline_details = EmbeddedDocumentField(OfflineProposalDetails)

    platform = ListField(default=list)
    region = ListField(default=list)
    budget = StringField()
    post = ListField(EmbeddedDocumentField(CampaignPost), default=lambda: [])
    info = DictField(default=dict)
    total_cost = FloatField(null=True, required=False)
    total_reach = IntField(null=True, required=False)
    total_country = ListField(EmbeddedDocumentField(CampaignTotalCountry), default=lambda: [])
    total_region = ListField(EmbeddedDocumentField(CampaignTotalRegion), default=lambda: [])
    total_platform = ListField(EmbeddedDocumentField(CampaignTotalPlatform), default=lambda: [])

    def clean(self):
        if self.proposal_type == "offline":
            if self.offline_details is None:
                raise ValidationError("offline_details is required for offline proposals.")
            return

        if self.proposal_type == "online":
            missing_fields = [
                field
                for field in ("platform", "region", "info")
                if not getattr(self, field)
            ]
            if self.budget is None:
                missing_fields.append("budget")

            if missing_fields:
                raise ValidationError(
                    f"Missing online proposal fields: {', '.join(missing_fields)}."
                )
