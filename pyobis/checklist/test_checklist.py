"""Tests for checklist module"""

import logging

import pytest
import requests

from pyobis import checklist


@pytest.mark.vcr
def test_checklist():
    """
    checklist.list - basic test for data, check type, size and other methods
    """
    query = checklist.list(scientificname="Mola mola", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert dict == query.data["results"][0].__class__
    assert int == query.data["results"][0]["taxonID"].__class__
    assert "Mola mola" == query.data["results"][0]["species"]
    assert requests.get(query.api_url).status_code == 200


@pytest.mark.parametrize(
    ("count", "estimate", "skip", "size", "offsets"),
    [
        (0, 0, 0, 10, [0]),
        (11, 10, 0, 10, [0, 10]),
        (9, 9, 2, 3, [2, 5]),
        (5014, 5005, 2, 3, [2, 5, 5005]),
        (3, 5, 0, 10, [0, 3]),
    ],
)
def test_checklist_pages(monkeypatch, caplog, count, estimate, skip, size, offsets):
    """Fetching another page or reusing the query must not lose any rows."""
    records = [{"taxonID": i} for i in range(count)]
    calls = []

    def get_page(url, args, ctype, cache):
        start = args["skip"]
        stop = start + args["size"]
        calls.append(start)
        assert args["scientificname"] == "Mola"
        assert cache is False
        return {"total": estimate, "results": records[start:stop]}

    monkeypatch.setattr(checklist, "obis_GET", get_page)
    caplog.set_level(logging.INFO, logger=checklist.logger.name)
    query = checklist.list(scientificname="Mola", skip=skip, size=size, cache=False)
    for _ in range(2):
        query.execute()
        assert query.data == {"total": estimate, "results": records[skip:]}
    assert calls == offsets * 2


def test_checklist_page_error(monkeypatch):
    """A failed later page must not leave a partial checklist in query.data."""
    pages = iter([{"total": 2, "results": [{"taxonID": 1}]}, {"error": "unavailable"}])
    monkeypatch.setattr(checklist, "obis_GET", lambda *args, **kwargs: next(pages))
    query = checklist.list(size=1)
    assert query.execute() == "unavailable"
    assert query.data is None


@pytest.mark.vcr
def test_checklist_redlist():
    """
    checklist.redlist - basic test for data, check type, size and other methods
    """
    query = checklist.redlist(scientificname="Mola mola", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert dict == query.data["results"][0].__class__
    assert int == query.data["results"][0]["taxonID"].__class__
    assert "Mola mola" == query.data["results"][0]["species"]
    assert requests.get(query.api_url).status_code == 200


@pytest.mark.vcr
def test_checklist_newest():
    """
    checklist.newest - basic test for data, check type, size and other methods
    """
    query = checklist.newest(scientificname="Mola mola", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 1 == len(query.data)
    assert dict == query.data["results"][0].__class__
    assert int == query.data["results"][0]["taxonID"].__class__
    assert "Mola mola" == query.data["results"][0]["species"]
    assert requests.get(query.api_url).status_code == 200
    assert query.to_pandas().__class__.__name__ == "DataFrame"


def test_cache_parameter_functionality():
    """
    checklist.list - test cache parameter functionality
    """
    query_with_cache = checklist.list(scientificname="Mola mola", cache=True)
    query_without_cache = checklist.list(scientificname="Mola mola", cache=False)

    assert query_with_cache is not None
    assert query_without_cache is not None
    assert not query_with_cache.data
    assert not query_without_cache.data

    #  post-execution state
    query_with_cache.execute()
    query_without_cache.execute()

    assert query_with_cache.data is not None
    assert query_without_cache.data is not None
    assert "dict" == query_with_cache.data.__class__.__name__
    assert "dict" == query_without_cache.data.__class__.__name__
