from datetime import datetime

import pytest
from flask import Flask

from libs import utils
from models.artist_model import Artists
from models.sns.rednote_model import Rednote
from models.user_model import Users
from routes.rednote_route import rednote_bp
from services.artist_service import ArtistService

HEADERS = {"Authorization": "Bearer token"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(utils.auth, "verify_id_token", lambda *a, **k: {"uid": "u1"})
    app = Flask(__name__)
    app.register_blueprint(rednote_bp, url_prefix="/api/rednote")
    return app.test_client()


@pytest.fixture
def rednote_artist(artist):
    Artists._get_collection().update_one({"_id": artist.id}, {"$set": {"rednote_id": "red1"}})
    Rednote._get_collection().insert_many([
        {"rednote_id": "red1", "datetime": datetime(2026, 12, 20), "follower": 110, "following": 6},
        {"rednote_id": "red1", "datetime": datetime(2026, 12, 19), "follower": "100", "following": 5},
        {"rednote_id": "red1", "datetime": datetime(2026, 12, 21), "follower": 120},
        {"rednote_id": "red1", "datetime": datetime(2026, 9, 1), "follower": 1, "following": 1},
        {"rednote_id": "other", "datetime": datetime(2026, 12, 20), "follower": 9, "following": 9},
    ])
    return artist


def get(client, metric, artist_id, range_key="28d", date_end="2026-12-23", headers=HEADERS):
    return client.get(
        f"/api/rednote/v1/{metric}",
        query_string={"artist_id": str(artist_id), "date_end": date_end, "range": range_key},
        headers=headers,
    )


def test_follower_is_sorted_and_limited_to_range_and_artist(client, rednote_artist):
    res = get(client, "follower", rednote_artist.id)
    assert res.status_code == 200
    assert res.json["data"] == [
        {"datetime": "2026-12-19", "follower": 100},
        {"datetime": "2026-12-20", "follower": 110},
        {"datetime": "2026-12-21", "follower": 120},
    ]
    assert res.json["meta"]["allowed_ranges"] == ["28d"]


def test_following_skips_records_without_a_value(client, rednote_artist):
    res = get(client, "following", rednote_artist.id)
    assert [r["following"] for r in res.json["data"]] == [5, 6]


def test_long_range_is_locked_for_free_user(client, rednote_artist):
    res = get(client, "follower", rednote_artist.id, "365d")
    assert res.status_code == 200
    assert res.json["status"] == "locked"
    assert res.json["data"] == []


def test_long_range_is_open_for_premium_user(client, rednote_artist):
    Users._get_collection().insert_one({"firebase_id": "u1", "is_premium": True})
    res = get(client, "follower", rednote_artist.id, "365d")
    assert res.json["status"] == "success"
    assert len(res.json["data"]) == 4


def test_errors(client, artist):
    assert get(client, "follower", artist.id).status_code == 404  # no rednote_id
    assert get(client, "follower", "").status_code == 400
    assert get(client, "follower", artist.id, date_end="23-12-2026").status_code == 400
    assert get(client, "follower", artist.id, headers={}).status_code == 401


def test_artist_info_includes_rednote_id(rednote_artist):
    assert ArtistService.get_artist_info(str(rednote_artist.id))[0]["rednote_id"] == "red1"
