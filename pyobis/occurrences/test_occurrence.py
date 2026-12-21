"""Tests for occurrences module methods"""

import pytest
import requests

from pyobis import occurrences


@pytest.mark.parametrize(
    ("options", "error"),
    [
        ({"taxonid": 42, "limit": 10}, "unexpected keyword argument 'limit'.*'size'"),
        (
            {"scientificname": "Example species", "size": 3, "limit": 10},
            "unexpected keyword argument 'limit'.*'size'",
        ),
        ({"areaid": 17, "szie": 10}, "unexpected keyword argument 'szie'"),
    ],
)
def test_search_rejects_unknown_keyword_before_request(monkeypatch, options, error):
    """An invalid filter must not trigger a lookup or an unbounded download."""

    def unexpected_request(*args, **kwargs):
        pytest.fail("search sent a request before validating its keywords")

    monkeypatch.setattr(occurrences, "obis_GET", unexpected_request)
    monkeypatch.setattr(occurrences, "lookup_taxon", unexpected_request)
    with pytest.raises(TypeError, match=error):
        occurrences.search(**options)


def test_search_accepts_additional_occurrence_filters(monkeypatch):
    """Valid API filters must reach both the estimate and the bounded data request."""
    calls = []

    def fake_get(url, args, content_type, **kwargs):
        calls.append(args.copy())
        rows = [{"id": str(i)} for i in range(args["size"])]
        return {"total": 3, "results": rows}

    monkeypatch.setattr(occurrences, "obis_GET", fake_get)
    filters = {"areaid": 17, "exclude_tags": "example:tag", "measurementunit": "m"}
    result = occurrences.search(taxonid=42, size=2, **filters).execute()

    assert list(result["id"]) == ["0", "1"]
    assert [args["size"] for args in calls] == [1, 2]
    for args in calls:
        assert all(args[key] == value for key, value in filters.items())


@pytest.mark.vcr
def test_occurrences_search():
    """
    occurrences.search - basic test for data, check type, size and other methods
    """
    size = 10100
    query = occurrences.search(scientificname="Mola mola", size=size, cache=False)
    assert not query.data  # the data is none after query building but before executing
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert size == len(query.to_pandas())
    assert "Mola mola" == query.to_pandas().scientificName[0]


@pytest.mark.vcr
def test_occurrence_search_mof():
    """
    occurrences.search - basic test for data with MoF extension, check type, size and other methods
    """
    query = occurrences.search(
        scientificname="Abra alba",
        mof=True,
        size=100,
        hasextensions="MeasurementOrFact",
        cache=False,
    )
    assert not query.data
    query.execute()
    assert "Abra alba" == query.to_pandas().scientificName[0]
    assert requests.get(query.api_url).status_code == 200
    assert requests.get(query.mapper_url).status_code == 200


@pytest.mark.vcr
def test_occurrences_search_61():
    """
    Search returns same object-type regardless of mof=True or mof=False.
    Tests for https://github.com/iobis/pyobis/issues/61.
    """
    TEST_QUERY = dict(
        scientificname="Mola mola",
        size=2,
        cache=False,
    )
    q1 = occurrences.search(mof=True, **TEST_QUERY).execute()
    q2 = occurrences.search(mof=False, **TEST_QUERY).execute()

    assert isinstance(q1, type(q2))


@pytest.mark.vcr
def test_occurrences_get():
    """
    occurrences.get - basic test for data, check type, size and other methods
    """
    query = occurrences.get(
        id=occurrences.search(size=1, cache=False).execute()["id"].values[0],
        cache=False,
    )
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    assert requests.get(query.api_url).status_code == 200
    assert query.to_pandas().__class__.__name__ == "DataFrame"


@pytest.mark.vcr
def test_occurrences_grid():
    """
    occurrences.grid - basic test for data, check type, size and other methods
    """
    query = occurrences.grid(5, geojson=True, scientificname="Abra alba", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    query = occurrences.grid(5, geojson=False, scientificname="Mola mola", cache=False)
    assert requests.get(query.api_url).status_code == 200
    assert not query.mapper_url

    # check for KML formats that to_pandas function is not implemented
    with pytest.raises(
        NotImplementedError,
        match="to_pandas method is not yet available for these query types.",
    ):
        query.to_pandas()


@pytest.mark.vcr
def test_occurrences_getpoints():
    """
    occurrences.getpoints - basic test for data, check type, size and other methods
    """
    query = occurrences.getpoints(
        scientificname=["Mola mola", "Abra alba"],
        cache=False,
    )
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    assert requests.get(query.api_url).status_code == 200
    assert not query.mapper_url


@pytest.mark.vcr
def test_occurrences_point():
    """
    occurrences.point - basic test for data, check type, size and other methods
    """
    query = occurrences.point(x=1.77, y=54.22, scientificname="Mola mola", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    assert requests.get(query.api_url).status_code == 200
    assert not query.mapper_url


@pytest.mark.vcr
def test_occurrences_tile():
    """
    occurrences.tile - basic test for data, check type, size and other methods
    """
    query = occurrences.tile(
        x=1.77,
        y=52.26,
        z=0.5,
        mvt=0,
        scientificname="Mola mola",
        cache=False,
    )
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    query = occurrences.tile(
        x=1.77,
        y=52.26,
        z=0.5,
        mvt=1,
        scientificname="Mola mola",
        cache=False,
    )
    query.execute()
    assert requests.get(query.api_url).status_code == 200

    # check for MVT formats that to_pandas function is not implemented
    with pytest.raises(
        NotImplementedError,
        match="to_pandas method is not yet available for these query types.",
    ):
        query.to_pandas()

    query = occurrences.tile(
        x=1.77,
        y=52.26,
        z=0.5,
        mvt=0,
        scientificname="Mola mola",
        cache=False,
    )
    query.execute()
    assert requests.get(query.api_url).status_code == 200
    assert not query.mapper_url


@pytest.mark.vcr
def test_occurrences_centroid():
    """
    occurrences.centroid - basic test for data, check type, size and other methods
    """
    query = occurrences.centroid(scientificname="Mola mola", cache=False)
    assert not query.data
    query.execute()
    assert "dict" == query.data.__class__.__name__
    assert 2 == len(query.data)
    assert list == list(query.data.keys()).__class__
    assert requests.get(query.api_url).status_code == 200
    assert not query.mapper_url


def test_cache_parameter_functionality():
    """
    occurrences.search, occurrences.get - test cache parameter functionality
    """
    query_with_cache = occurrences.search(
        scientificname="Mola mola",
        size=1,
        cache=True,
    )
    query_without_cache = occurrences.search(
        scientificname="Mola mola",
        size=1,
        cache=False,
    )

    assert query_with_cache is not None
    assert query_without_cache is not None
    assert not query_with_cache.data
    assert not query_without_cache.data

    # post-execution state
    query_with_cache.execute()
    query_without_cache.execute()

    assert query_with_cache.data is not None
    assert query_without_cache.data is not None
    assert "dict" == query_with_cache.data.__class__.__name__
    assert "dict" == query_without_cache.data.__class__.__name__


@pytest.mark.vcr
def test_occurrences_search_multiple_scientific_names():
    """
    occurrences.search - test with multiple scientific names for search.
    """
    expected_names = ["Mola mola", "Gadus morhua"]
    size = 100

    query = occurrences.search(scientificname=expected_names, size=size, cache=False)
    assert not query.data  # before execution, data must be empty

    query.execute()
    assert query.data is not None
    df = query.to_pandas()
    assert not df.empty
    assert "scientificName" in df.columns

    assert len(df) == 100

    unique_names = df["scientificName"].dropna().unique().tolist()
    assert set(unique_names).issubset(expected_names)

    # null check on scientific names
    assert df["scientificName"].notna().all()


@pytest.mark.vcr
def test_occurrences_search_no_scientific_names():
    """
    occurrences.search - test with no scientific names for search.
    """
    size = 100

    query = occurrences.search(size=size, cache=False)
    assert not query.data  # before execution, data must be empty

    query.execute()
    assert query.data is not None
    df = query.to_pandas()
    assert not df.empty
    assert "scientificName" in df.columns

    assert len(df) == 100

    unique_names = df["scientificName"].dropna().unique().tolist()
    assert len(unique_names) > 0

    # null check on scientific names
    assert df["scientificName"].notna().all()


@pytest.mark.vcr
def test_occurrences_search_scientific_names_and_taxonids():
    """
    occurrences.search - test with scientific names and taxonids for search.
    """
    size = 100

    query = occurrences.search(
        scientificname=["Mola mola", "Fish"],
        taxonid=["1234", "2345"],
        size=size,
        cache=False,
    )
    assert not query.data  # before execution, data must be empty

    query.execute()
    assert query.data is not None
    df = query.to_pandas()
    assert not df.empty
    assert "scientificName" in df.columns

    assert len(df) == 100

    unique_names = df["scientificName"].dropna().unique().tolist()
    assert len(unique_names) > 0

    # null check on scientific names
    assert df["scientificName"].notna().all()
