from datetime import datetime

import pytest
from bson import ObjectId
from mongoengine import get_db
from pymongo.errors import OperationFailure

from models.drama_model import Drama
from services import drama_service
from services.drama_service import DramaService


@pytest.fixture
def add_drama(artist):
    def _add(name="Drama", year=2026, **fields):
        return Drama._get_collection().insert_one({
            "drama_id": "D001",
            "name": name,
            "broadcast_year": year,
            "starring": [artist.id],
            **fields,
        }).inserted_id
    return _add


def add_score(drama_id, **overrides):
    get_db()["drama_current_score"].insert_one({
        "drama_id": drama_id,
        "status": "ended",
        "as_of": datetime(2026, 12, 29),
        "heat": 51.4,
        "momentum": 0.97,
        "burst": 1.02,
        "burst_lang": "zh",
        "peak": {"heat": 46.3, "week_end": datetime(2026, 10, 9), "lang": "ko"},
        "components": {"en": {"percentile": 42.25}},
        **overrides,
    })


def get_dramas(artist):
    return DramaService.get_dramas_by_artist(str(artist.id))


def test_score_is_merged_into_drama(artist, add_drama):
    drama_id = add_drama()
    add_score(drama_id)

    [drama] = get_dramas(artist)

    assert drama["id"] == str(drama_id)
    assert drama["score"] == {
        "heat": 51.4,
        "peak_heat": 46.3,
        "peak_lang": "ko",
        "peak_week_end": "2026-10-09",
        "momentum": 0.97,
        "burst": 1.02,
        "burst_lang": "zh",
        "as_of": "2026-12-29",
    }


def test_each_drama_gets_its_own_score_and_order_is_kept(artist, add_drama):
    old, new, unscored = add_drama("Old", 2020), add_drama("New", 2026), add_drama("None", 2023)
    add_score(old, heat=10.0)
    add_score(new, heat=90.0)
    add_score(ObjectId(), heat=1.0)  # drama of another artist

    dramas = get_dramas(artist)

    assert [d["id"] for d in dramas] == [str(new), str(unscored), str(old)]
    assert [d["score"] and d["score"]["heat"] for d in dramas] == [90.0, None, 10.0]


def test_drama_without_score_has_null_score(artist, add_drama):
    add_drama()

    [drama] = get_dramas(artist)

    assert drama["score"] is None


def test_missing_metrics_stay_null_and_zero_stays_zero(artist, add_drama):
    add_score(add_drama(), heat=0, momentum=None, burst=None, burst_lang=None, peak=None)

    [drama] = get_dramas(artist)

    assert drama["score"] == {
        "heat": 0,
        "peak_heat": None,
        "peak_lang": None,
        "peak_week_end": None,
        "momentum": None,
        "burst": None,
        "burst_lang": None,
        "as_of": "2026-12-29",
    }


def test_newest_score_wins(artist, add_drama):
    drama_id = add_drama()
    add_score(drama_id, heat=80.0, as_of=datetime(2026, 12, 29))
    add_score(drama_id, heat=20.0, as_of=datetime(2026, 12, 1))

    [drama] = get_dramas(artist)

    assert drama["score"]["heat"] == 80.0


def test_dramas_are_returned_when_scores_cannot_be_read(artist, add_drama, monkeypatch):
    add_score(add_drama())

    def fail():
        raise OperationFailure("not authorized")

    monkeypatch.setattr(drama_service, "get_db", fail)

    [drama] = get_dramas(artist)

    assert drama["name"] == "Drama"
    assert drama["score"] is None


def test_artist_without_dramas(artist):
    assert get_dramas(artist) == []
