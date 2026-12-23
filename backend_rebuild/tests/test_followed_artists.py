import pytest

from models.artist_model import Artists
from models.tenant_model import Tenant
from models.user_model import Users
from services.user_service import UserService


@pytest.fixture
def user(artist):
    tenant_id = Tenant._get_collection().insert_one({"tenant_name": "Mishkan"}).inserted_id
    Artists._get_collection().update_one(
        {"_id": artist.id}, {"$set": {"tenant_id": tenant_id, "artist_id": "1001"}}
    )
    Users._get_collection().insert_one({
        "firebase_id": "u1",
        "email": "user@example.com",
        "name": "User",
        "admin": False,
        "tenant": tenant_id,
        "followed_artist": [artist.id],
    })


def test_every_followed_artist_response_has_the_database_id(user, artist):
    expected = [str(artist.id)]
    updated, error = UserService.update_followed_artists("u1", expected)

    assert error is None
    assert [a["id"] for a in updated["followed_artists"]] == expected
    assert [a["id"] for a in UserService.get_me("u1")["followed_artists"]] == expected
    assert [a["id"] for a in UserService.get_followed_artist("u1")] == expected
