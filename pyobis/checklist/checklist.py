"""
/checklist/ API endpoints as documented on https://api.obis.org/.
"""

import pandas as pd

from ..obisutils import (
    build_api_url,
    handle_arrint,
    handle_arrstr,
    logger,
    obis_baseurl,
    obis_GET,
)


class ChecklistResponse:
    """
    An OBIS Checklist Response Object
    """

    def __init__(self, url, args, paginate, cache=True):
        """
        Initialise the object parameters
        """
        self.api_url = build_api_url(url, args)
        self.mapper_url = None
        self.data = None

        # private members
        self.__url = url
        self.__args = args
        self.__paginate = paginate
        self.__cache = cache

    def execute(self):
        """
        Execute or fetch the data based on the query
        """
        args = self.__args
        out = obis_GET(
            self.__url,
            args,
            "application/json; charset=utf-8",
            cache=self.__cache,
        )
        if self.__paginate:
            if "error" in out:
                return out["error"]

            total = out["total"]
            logger.info("Estimated records: %s", total)
            page = out["results"]
            while page:
                fetched = len(out["results"])
                progress = min(100, fetched * 100 // total) if total else 0
                logger.info(
                    "Fetching: [%s%s] %d",
                    "█" * progress,
                    "." * (100 - progress),
                    fetched,
                )

                skip = args["skip"] + len(page)
                # The total is an estimate. A full page may have more records
                # after it even if the estimate has already been reached.
                if len(page) < args["size"] and skip >= total:
                    break
                args = {**args, "skip": skip, "size": 5000}
                response = obis_GET(
                    self.__url,
                    args,
                    "application/json; charset=utf-8",
                    cache=self.__cache,
                )
                if "error" in response:
                    return response["error"]
                page = response["results"]
                out["results"].extend(page)
            logger.info("Fetched %d records.", len(out["results"]))
        self.data = out

    def to_pandas(self):
        """
        Convert the results into a pandas DataFrame
        """
        return pd.DataFrame(self.data["results"])


def list(
    scientificname=None,
    taxonid=None,
    nodeid=None,
    startdate=None,
    enddate=None,
    startdepth=None,
    enddepth=None,
    geometry=None,
    flags=None,
    cache=True,
    **kwargs,
):
    """
    Generate an OBIS checklist

    :param taxonid: [Fixnum] A obis occurrence identifier
    :param scientificname: [String,Array] One or more scientific names from
        the OBIS backbone. All included and synonym taxa are included in
        the search.
    :param geometry: [String] Well Known Text (WKT). A WKT shape written as
        either POINT, LINESTRING, LINEARRING
        or POLYGON.
        Example of a polygon: ((30.1 10.1, 10 20, 20 40, 40 40, 30.1 10.1)) would
        be queried as https://api.obis.org/v3/occurrence?geometry=POLYGON%28%2830.1+10.1%2C+10+20%2C+20+40%2C+40+40%2C+30.1+10.1%29%29
    :param nodeid: [Fixnum] Node UUID.
    :param startdate: [String] Start date YYYY-MM-DD
    :param enddate: [String] End date YYYY-MM-DD
    :param startdepth: [Fixnum] Start depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param enddepth: [Fixnum] End depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param flags: [String] Comma separated list of quality flags which need
        to be set
    :param cache: [bool, optional] Whether to use caching. Defaults to True.

    :return: A dictionary

    Usage::

        from pyobis import checklist
        checklist.list(scientificname = 'Mola mola').execute()

        # taxonid of 3013
        checklist.list(taxonid = 3013).execute()
    """  # noqa: E501
    url = obis_baseurl + "checklist"
    scientificname = handle_arrstr(scientificname)
    taxonid = handle_arrint(taxonid)
    args = {
        "taxonid": taxonid,
        "nodeid": nodeid,
        "scientificname": scientificname,
        "startdate": startdate,
        "enddate": enddate,
        "startdepth": startdepth,
        "enddepth": enddepth,
        "geometry": geometry,
        "flags": flags,
        "skip": 0,
        "size": 10,
    }

    return ChecklistResponse(url, {**args, **kwargs}, paginate=True, cache=cache)


def redlist(
    scientificname=None,
    taxonid=None,
    nodeid=None,
    startdate=None,
    enddate=None,
    startdepth=None,
    enddepth=None,
    geometry=None,
    flags=None,
    cache=True,
    **kwargs,
):
    """
    Generate a checklist of IUCN Red List species.

    :param scientificname: [String] Scientific name. Leave empty to include
        all taxa.
    :param taxonid: [String] Taxon AphiaID.
    :param nodeid: [String] Node UUID.
    :param startdate: [String] Start date formatted as YYYY-MM-DD.
    :param enddate: [String] End date formatted as YYYY-MM-DD.
    :param startdepth: [Fixnum] Start depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param enddepth: [Fixnum] End depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param geometry: [String] Geometry, formatted as WKT or GeoHash.
    :param flags: [String] Comma separated list of quality flags which need
        to be set.
    :param cache: [bool, optional] Whether to use caching. Defaults to True.

    :return: A dictionary

    Usage::

        from pyobis import checklist
        checklist.redlist(scientificname='Abra Alba').execute()
    """
    url = obis_baseurl + "checklist/redlist"
    scientificname = handle_arrstr(scientificname)
    taxonid = handle_arrint(taxonid)
    args = {
        "taxonid": taxonid,
        "nodeid": nodeid,
        "scientificname": scientificname,
        "startdate": startdate,
        "enddate": enddate,
        "startdepth": startdepth,
        "enddepth": enddepth,
        "geometry": geometry,
        "flags": flags,
    }

    return ChecklistResponse(url, {**args, **kwargs}, paginate=False, cache=cache)


def newest(
    scientificname=None,
    taxonid=None,
    nodeid=None,
    startdate=None,
    enddate=None,
    startdepth=None,
    enddepth=None,
    geometry=None,
    flags=None,
    cache=True,
    **kwargs,
):
    """
    Generate a checklist of most recently added species.

    :param scientificname: [String] Scientific name. Leave empty to include
        all taxa.
    :param taxonid: [String] Taxon AphiaID.
    :param nodeid: [String] Node UUID.
    :param startdate: [String] Start date formatted as YYYY-MM-DD.
    :param enddate: [String] End date formatted as YYYY-MM-DD.
    :param startdepth: [Fixnum] Start depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param enddepth: [Fixnum] End depth, in meters. Depth below sea level are treated as
        positive numbers.
    :param geometry: [String] Geometry, formatted as WKT or GeoHash.
    :param flags: [String] Comma separated list of quality flags which need to
        be set.
    :param cache: [bool, optional] Whether to use caching. Defaults to True.

    :return: A dictionary

    Usage::

        from pyobis import checklist
        checklist.newest(scientificname='Abra Alba')
    """
    url = obis_baseurl + "checklist/newest"
    scientificname = handle_arrstr(scientificname)
    taxonid = handle_arrint(taxonid)
    args = {
        "taxonid": taxonid,
        "nodeid": nodeid,
        "scientificname": scientificname,
        "startdate": startdate,
        "enddate": enddate,
        "startdepth": startdepth,
        "enddepth": enddepth,
        "geometry": geometry,
        "flags": flags,
    }

    return ChecklistResponse(url, {**args, **kwargs}, paginate=False, cache=cache)
