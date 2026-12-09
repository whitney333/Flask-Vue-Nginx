from mongoengine import *
from datetime import datetime
from .tenant_model import Tenant
from models.sns.instagram_model import Instagram
from models.sns.youtube_model import Youtube
from models.sns.tiktok_model import Tiktok
from models.sns.bilibili_model import Bilibili
from models.melon_model import Melon
from models.spotify_model import Spotify
from enum import Enum

class Nation(Enum):
    # nation list for selection
    Taiwan = "TW"
    Hong_Kong = "HK"
    Japan = "JP"
    South_Korea = "KR"
    Thailand = "TH"
    Vietnam = "VN"
    Philippines = "PH"
    Indonesia = "ID"
    United_States = "US"
    Canada = "CA"
    Brazil = "BR"
    Mexico = "MX"
    United_Kingdom = "GB"
    Germany = "DE"
    France = "FR"
    Spain = "ES"
    Italy = "IT"
    Australia = "AU"

class Artists(Document):
    tenant_id = ReferenceField(Tenant, required=True)
    artist_id = StringField(required=True)
    english_name = StringField(required=True)
    korean_name = StringField(required=True)
    debut_year = IntField()
    nation = StringField(required=True)
    pronouns = StringField(required=True)
    type = ListField(StringField(), required=True)
    birth = DateTimeField()
    fandom = StringField()
    belong_group = ListField(ReferenceField("Artists"))
    threads = BooleanField()
    instagram_id = StringField(required=False, null=True)
    youtube_id = StringField(required=False, null=True)
    tiktok_id = StringField(required=False, null=True)
    spotify_id = StringField(required=False, null=True)
    melon_id = StringField(required=False, null=True)
    genie_id = StringField(required=False, null=True)
    apple_id =  StringField(required=False, null=True)
    bilibili_id = StringField(required=False, null=True)
    weibo_id = StringField(required=False, null=True)
    image_url = StringField()
    instagram_user = StringField(required=False, null=True)
    is_active = BooleanField(default=True)
    aliases = ListField(StringField(), default=list)
    normalized_aliases = ListField(StringField(), default=list)
    tmdb_person_id = IntField(required=False)
    rednote_id = StringField(required=False, null=True)
    weibo_supertalk_id = StringField(required=False, null=True)
