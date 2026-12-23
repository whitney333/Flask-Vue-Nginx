from mongoengine import *
from datetime import datetime

class Rednote(Document):
    datetime = DateTimeField(default=datetime.utcnow)
    rednote_id = StringField(required=True)
    follower = IntField()
    following = IntField()
