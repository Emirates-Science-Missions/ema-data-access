"""Input/output capabilities for the EMA data-access API."""

import contextlib
import logging
import os
import secrets
from datetime import datetime
from pathlib import Path

import requests

import ema_data_access

logger = logging.getLogger(__name__)


class EmaDataAccessError(Exception):
    """Base class for exceptions in this module."""

    pass


_RETRY_ADAPTER = requests.adapters.HTTPAdapter(max_retries=3)


@contextlib.contextmanager
def _make_request(
    request: requests.PreparedRequest, authenticate: bool = True, stream: bool = False
):
    """Get the response from a URL request using the requests library.

    This is a helper function to handle different types of errors that can
    occur when making HTTP requests and yield the response body. Pass
    ``authenticate=False`` for presigned S3 URLs so the API key isn't sent,
    and ``stream=True`` to read the body in chunks with ``iter_content``
    instead of all at once.
    """
    logger.debug("Making request: %s", request)

    if authenticate and ema_data_access.config["API_KEY"]:
        request.headers["x-api-key"] = ema_data_access.config["API_KEY"]
    try:
        with requests.Session() as session:
            session.mount("https://", _RETRY_ADAPTER)
            response = session.send(request, stream=stream)
            response.raise_for_status()
            yield response
    except requests.exceptions.HTTPError as e:
        error_msg = f"{e.response.status_code} {e.response.reason}: {e.response.text}"
        raise EmaDataAccessError(error_msg) from e
    except requests.exceptions.RequestException as e:
        raise EmaDataAccessError(str(e)) from e


def _get_base_url() -> str:
    """Get the base URL of the EMA data-access API.

    Raises
    ------
    EmaDataAccessError
        If no URL has been configured.
    """
    url = ema_data_access.config["DATA_ACCESS_URL"]
    if not url:
        raise EmaDataAccessError(
            "No data-access URL configured. Set the EMA_DATA_ACCESS_URL "
            "environment variable or pass --url."
        )
    return url


def _normalize_date_param(value: str | None) -> str | None:
    """Convert compact date strings to dashed form for the API.

    The API parses datetime query params with pydantic, which reads a bare
    digit string as Unix epoch seconds. Compact YYYYMMDD and YYYYMMDDHHMM
    inputs are converted to YYYY-MM-DD and YYYY-MM-DDTHH:MM:SS here so they
    filter as the dates the caller meant. Non-digit values pass through
    unchanged.

    Parameters
    ----------
    value : str or None
        The date filter value as given by the caller.

    Returns
    -------
    str or None
        The value to send to the API.
    """
    if value is None or not value.isdigit():
        return value
    if len(value) == 8:
        in_format, out_format = "%Y%m%d", "%Y-%m-%d"
    elif len(value) == 12:
        in_format, out_format = "%Y%m%d%H%M", "%Y-%m-%dT%H:%M:%S"
    else:
        raise EmaDataAccessError(
            f"Ambiguous numeric date {value!r}: use YYYYMMDD, YYYYMMDDHHMM, "
            "or YYYY-MM-DDTHH:MM:SS."
        )
    try:
        parsed = datetime.strptime(value, in_format)
    except ValueError as e:
        raise EmaDataAccessError(f"Invalid date {value!r}: {e}") from e
    return parsed.strftime(out_format)


def _query(endpoint: str, params: dict) -> list[dict]:
    """GET `endpoint` with the non-None `params` and return the JSON rows."""
    params = {k: v for k, v in params.items() if v is not None}
    url = f"{_get_base_url()}/{endpoint}"
    request = requests.Request(method="GET", url=url, params=params).prepare()

    logger.info("Querying %s with url %s", endpoint, request.url)
    with _make_request(request) as response:
        return response.json()


def query_ancillary(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    apid: int | None = None,
    timetag_start: str | None = None,
    timetag_end: str | None = None,
    file_extension: str | None = None,
    version: int | None = None,
    md5checksum: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    """Query the ancillary table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    apid : int, optional
        APID to match.
    timetag_start : str, optional
        Only include files with timetag on or after this, in YYYYMMDD or
        YYYY-MM-DD format.
    timetag_end : str, optional
        Only include files with timetag on or before this, in YYYYMMDD or
        YYYY-MM-DD format.
    file_extension : str, optional
        File extension to match, one of "csv", "fits", "cdf", "pkts".
    version : int, optional
        File version to match.
    md5checksum : str, optional
        MD5 checksum to match.
    limit : int, optional
        Max number of rows to return. Defaults to 100 server-side, and is
        a hard cap, not just a suggestion. Narrow `timetag_start`/
        `timetag_end` to page through results larger than `limit`.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_ancillary",
        {
            "file_name": file_name,
            "apid": apid,
            "timetag_start": _normalize_date_param(timetag_start),
            "timetag_end": _normalize_date_param(timetag_end),
            "file_extension": file_extension,
            "version": version,
            "md5checksum": md5checksum,
            "limit": limit,
        },
    )


def query_housekeeping(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    payload: str | None = None,
    timetag_start: str | None = None,
    timetag_end: str | None = None,
    version: int | None = None,
    md5checksum: str | None = None,
    testing: bool | None = None,
) -> list[dict]:
    """Query the housekeeping table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    payload : str, optional
        Payload to match, one of the L0 codes "mista", "embirs", "emacs",
        "rept", "gnc", "prb", "mac".
    timetag_start : str, optional
        Only include files with timetag on or after this, in YYYYMMDD or
        YYYY-MM-DD format.
    timetag_end : str, optional
        Only include files with timetag on or before this, in YYYYMMDD or
        YYYY-MM-DD format.
    version : int, optional
        File version to match.
    md5checksum : str, optional
        MD5 checksum to match.
    testing : bool, optional
        If true, only match files from ground testing (the softsim and
        flatsat sources); if false, only match files from flight. By
        default, match both.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_housekeeping",
        {
            "file_name": file_name,
            "payload": payload,
            "timetag_start": _normalize_date_param(timetag_start),
            "timetag_end": _normalize_date_param(timetag_end),
            "version": version,
            "md5checksum": md5checksum,
            "testing": testing,
        },
    )


def query_science(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    payload: str | None = None,
    data_level: str | None = None,
    timetag_start: str | None = None,
    timetag_end: str | None = None,
    target: str | None = None,
    mode: str | None = None,
    descriptor: str | None = None,
    orbit_number: int | None = None,
    pred_rec: str | None = None,
    file_extension: str | None = None,
    major_version: int | None = None,
    minor_version: int | None = None,
    md5checksum: str | None = None,
    testing: bool | None = None,
) -> list[dict]:
    """Query the science table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    payload : str, optional
        Payload to match. L0 files use "mista", "embirs", "emacs", "rept",
        "gnc", "prb", "mac"; upper-level files use "mista", "embirs", "emacs",
        "pnac", "cnac", "irc", "reptile-3", "mac", "prb".
    data_level : str, optional
        Data level to match, one of "l0", "l1", "l1a", "l1b", "l2", "l2a",
        "l2b", "l3", "ql".
    timetag_start : str, optional
        Only include files with timetag on or after this, in YYYYMMDD or
        YYYY-MM-DD format.
    timetag_end : str, optional
        Only include files with timetag on or before this, in YYYYMMDD or
        YYYY-MM-DD format.
    target : str, optional
        Target to match (L1a+ files only), e.g. "a1", "a7iso", "c2".
    mode : str, optional
        Data product mode to match (L1a+ files only), one of "sci", "icu",
        "sky", "flt", "drk", "cal".
    descriptor : str, optional
        Descriptor to match.
    orbit_number : int, optional
        Orbit number to match (L1a+ files only).
    pred_rec : str, optional
        Predicted/reconstructed flag to match, "p", "r", or "na" (no
        ephemeris used).
    file_extension : str, optional
        File extension to match, one of "csv", "fits", "cdf", "pkts", "png",
        "ascii".
    major_version : int, optional
        Major version to match.
    minor_version : int, optional
        Minor version to match.
    md5checksum : str, optional
        MD5 checksum to match.
    testing : bool, optional
        If true, only match files from ground testing (the softsim and
        flatsat sources); if false, only match files from flight,
        which includes every L1a+ file. By default, match both.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_science",
        {
            "file_name": file_name,
            "payload": payload,
            "data_level": data_level,
            "timetag_start": _normalize_date_param(timetag_start),
            "timetag_end": _normalize_date_param(timetag_end),
            "target": target,
            "mode": mode,
            "descriptor": descriptor,
            "orbit_number": orbit_number,
            "pred_rec": pred_rec,
            "file_extension": file_extension,
            "major_version": major_version,
            "minor_version": minor_version,
            "md5checksum": md5checksum,
            "testing": testing,
        },
    )


def query_calibration(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    payload: str | None = None,
    descriptor: str | None = None,
    timetag_start: str | None = None,
    timetag_end: str | None = None,
    file_extension: str | None = None,
    major_version: int | None = None,
    minor_version: int | None = None,
    md5checksum: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    """Query the calibration table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    payload : str, optional
        Payload to match, one of "mista", "embirs", "emacs", "pnac", "cnac",
        "irc", "reptile-3", "mac", "prb".
    descriptor : str, optional
        Descriptor to match, e.g. "dark-frame".
    timetag_start : str, optional
        Only include files whose timetag (the date the calibration applies
        from) is on or after this, in YYYYMMDD or YYYY-MM-DD format.
    timetag_end : str, optional
        Only include files whose timetag is on or before this, in YYYYMMDD
        or YYYY-MM-DD format.
    file_extension : str, optional
        File extension to match, one of "csv", "fits", "cdf", "txt",
        "ascii", "json".
    major_version : int, optional
        Major version to match.
    minor_version : int, optional
        Minor version to match.
    md5checksum : str, optional
        MD5 checksum to match.
    limit : int, optional
        Max number of rows to return. Defaults to 100 server-side, and is
        a hard cap, not just a suggestion. Narrow `timetag_start`/
        `timetag_end` to page through results larger than `limit`.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_calibration",
        {
            "file_name": file_name,
            "payload": payload,
            "descriptor": descriptor,
            "timetag_start": _normalize_date_param(timetag_start),
            "timetag_end": _normalize_date_param(timetag_end),
            "file_extension": file_extension,
            "major_version": major_version,
            "minor_version": minor_version,
            "md5checksum": md5checksum,
            "limit": limit,
        },
    )


def query_mission_events(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    version: int | None = None,
    md5checksum: str | None = None,
    event_type: str | None = None,
    event_source: str | None = None,
    label: str | None = None,
    details: str | None = None,
) -> list[dict]:
    """Query the mission_events table for files matching the given filters.

    Events span a date range, so start_date and end_date define a query
    window and any event whose own range overlaps that window is returned.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    start_date : str, optional
        Start of the query window, in YYYYMMDD or YYYY-MM-DD format. Only
        include events that end on or after this.
    end_date : str, optional
        End of the query window, in YYYYMMDD or YYYY-MM-DD format. Only
        include events that start on or before this.
    version : int, optional
        File version to match.
    md5checksum : str, optional
        MD5 checksum to match.
    event_type : str, optional
        Event type to match.
    event_source : str, optional
        Event source to match.
    label : str, optional
        Event label to match.
    details : str, optional
        Event details to match.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_mission_events",
        {
            "file_name": file_name,
            "start_date": _normalize_date_param(start_date),
            "end_date": _normalize_date_param(end_date),
            "version": version,
            "md5checksum": md5checksum,
            "event_type": event_type,
            "event_source": event_source,
            "label": label,
            "details": details,
        },
    )


def query_manifest(
    *,
    file_name: str | None = None,
    payload: str | None = None,
    timetag_start: str | None = None,
    timetag_end: str | None = None,
) -> list[dict]:
    """Query the manifest table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    payload : str, optional
        Payload to match, one of "mista", "embirs", "emacs", "pnac",
        "cnac", "irc", "reptile-3", "mac", "prb", "moc".
    timetag_start : str, optional
        Only include files with timetag on or after this, in YYYYMMDDHHMM
        or YYYY-MM-DDTHH:MM:SS format.
    timetag_end : str, optional
        Only include files with timetag on or before this, in YYYYMMDDHHMM
        or YYYY-MM-DDTHH:MM:SS format.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_manifest",
        {
            "file_name": file_name,
            "payload": payload,
            "timetag_start": _normalize_date_param(timetag_start),
            "timetag_end": _normalize_date_param(timetag_end),
        },
    )


def query_spice(  # noqa: PLR0913
    *,
    file_name: str | None = None,
    file_root: str | None = None,
    min_date_j2000: float | None = None,
    max_date_j2000: float | None = None,
    min_date_datetime: str | None = None,
    max_date_datetime: str | None = None,
    delivery_date_start: str | None = None,
    delivery_date_end: str | None = None,
    od_number: int | None = None,
    version: int | None = None,
    limit: int | None = None,
) -> list[dict]:
    """Query the spice table for files matching the given filters.

    Parameters
    ----------
    file_name : str, optional
        Exact file name to match.
    file_root : str, optional
        Root of the file tree to match.
    min_date_j2000 : float, optional
        Minimum date to match, in J2000 format.
    max_date_j2000 : float, optional
        Maximum date to match, in J2000 format.
    min_date_datetime : str, optional
        Minimum date to match, in YYYYMMDD or YYYY-MM-DD format.
    max_date_datetime : str, optional
        Maximum date to match, in YYYYMMDD or YYYY-MM-DD format.
    delivery_date_start : str, optional
        Only include files delivered on or after this, in YYYYMMDD or
        YYYY-MM-DD format.
    delivery_date_end : str, optional
        Only include files delivered on or before this, in YYYYMMDD or
        YYYY-MM-DD format.
    od_number : int, optional
        OD number to match.
    version : int, optional
        File version to match.
    limit : int, optional
        Max number of rows to return. Defaults to 100 server-side, and is
        a hard cap, not just a suggestion. Narrow `min_date_datetime`/
        `max_date_datetime` to page through results larger than `limit`.

    Returns
    -------
    list
        List of rows matching the query, as dicts.
    """
    return _query(
        "query_spice",
        {
            "file_name": file_name,
            "file_root": file_root,
            "min_date_j2000": min_date_j2000,
            "max_date_j2000": max_date_j2000,
            "min_date_datetime": _normalize_date_param(min_date_datetime),
            "max_date_datetime": _normalize_date_param(max_date_datetime),
            "delivery_date_start": _normalize_date_param(delivery_date_start),
            "delivery_date_end": _normalize_date_param(delivery_date_end),
            "od_number": od_number,
            "version": version,
            "limit": limit,
        },
    )


def metakernel(  # noqa: PLR0913
    *,
    start_time: float | None = None,
    end_time: float | None = None,
    start_datetime: str | None = None,
    end_datetime: str | None = None,
    kernel_types: str | None = None,
    list_files: bool = False,
    require_coverage: bool = False,
    download_to: Path | str | None = None,
    tm_name: str | None = None,
) -> list[str] | str | Path:
    """Build a SPICE metakernel covering [start, end].

    Give each end of the window in seconds past J2000
    (`start_time`/`end_time`) or as a UTC date/time
    (`start_datetime`/`end_datetime`); if both, the date/time wins. The
    two ends may use different forms. Datetimes are converted to seconds
    past J2000 server-side, with the same leapseconds kernel used to index
    the SPICE files.

    With `download_to`, the kernels are downloaded into that directory and
    the metakernel is saved next to them, listing each kernel by its full
    path so it can be furnished from any working directory.

    Parameters
    ----------
    start_time : float, optional
        Start of the coverage window, in seconds past J2000 (TDB).
    end_time : float, optional
        End of the coverage window, in seconds past J2000 (TDB).
    start_datetime : str, optional
        Start of the coverage window in UTC, in YYYYMMDD, YYYY-MM-DD,
        YYYYMMDDHHMM, or YYYY-MM-DDTHH:MM:SS format.
    end_datetime : str, optional
        End of the coverage window in UTC, in the same formats as
        `start_datetime`.
    kernel_types : str, optional
        Comma-separated `kernel_type` names (e.g.
        "ephem_reconstructed,ephem_predicted") to restrict the metakernel
        to. Defaults to every kernel type EMA knows about.
    list_files : bool, optional
        If true, return the list of file names instead of metakernel text.
    require_coverage : bool, optional
        If true, raise `EmaDataAccessError` (422) with the remaining gaps
        instead of returning a partial metakernel when the window isn't
        fully covered.
    download_to : pathlib.Path or str, optional
        Directory to download the kernels and save the metakernel in.
        Created if it doesn't exist.
    tm_name : str, optional
        File name for the saved metakernel. Only used with `download_to`.
        Defaults to ``ema_<start>_<end>.tm``, with each end as the digits
        of its date/time (e.g. 20260101) or whole seconds past J2000.

    Returns
    -------
    list, str, or pathlib.Path
        The ordered list of file names if `list_files` is true; the path
        to the saved metakernel if `download_to` is given; otherwise the
        metakernel file contents as plain text.

    Raises
    ------
    EmaDataAccessError
        404 if `list_files` is true and no files matched; 422 if
        `require_coverage` is true and the window isn't fully covered, or
        if a window end isn't given at all; 503 if a datetime
        was given but the server has no leapseconds kernel to convert it.
        With `download_to`, also raised if any kernel can't be downloaded;
        the metakernel isn't saved then.
    """
    params = {}
    if start_time is not None:
        params["start_time"] = start_time
    if end_time is not None:
        params["end_time"] = end_time
    if start_datetime is not None:
        params["start_datetime"] = _normalize_date_param(start_datetime)
    if end_datetime is not None:
        params["end_datetime"] = _normalize_date_param(end_datetime)
    if kernel_types is not None:
        params["kernel_types"] = kernel_types
    if list_files:
        params["list_files"] = list_files
    if require_coverage:
        params["require_coverage"] = require_coverage
    if download_to is not None:
        download_to = Path(download_to).expanduser().resolve()
        params["download"] = True
        params["base_path"] = str(download_to)

    url = f"{_get_base_url()}/metakernel"
    request = requests.Request(method="GET", url=url, params=params).prepare()

    logger.info("Requesting metakernel with url %s", request.url)
    with _make_request(request) as response:
        if list_files:
            items = response.json()
            logger.debug("Received JSON: %s", items)
            return items
        if download_to is None:
            return response.text
        body = response.json()

    download_to.mkdir(parents=True, exist_ok=True)
    _download_results(body["results"], download_to)

    if tm_name is None:
        start = _window_label(params.get("start_datetime"), start_time)
        end = _window_label(params.get("end_datetime"), end_time)
        tm_name = f"ema_{start}_{end}.tm"
    tm_path = download_to / tm_name
    tm_path.write_text(body["metakernel"])
    return tm_path


def _window_label(window_datetime: str | None, seconds: float | None) -> str:
    """Format one end of a metakernel window for its default file name.

    Parameters
    ----------
    window_datetime : str or None
        The window end as a date/time, as sent to the API. Wins over
        `seconds`, as it does server-side.
    seconds : float or None
        The window end in seconds past J2000.

    Returns
    -------
    str
        The digits of `window_datetime` (e.g. "20260101"), or whole
        `seconds` if no date/time was given.
    """
    if window_datetime is not None:
        return "".join(c for c in window_datetime if c.isdigit())
    return str(int(seconds))


def download(
    file_names: list[str], destination: Path | str = ".", zip_name: str | None = None
) -> list[Path]:
    """Download files from the EMA data archive.

    Parameters
    ----------
    file_names : list of str
        Exact names of the files to download.
    destination : pathlib.Path or str, optional
        Directory to save the files in. Defaults to the current directory.
    zip_name : str, optional
        If given, download the files as one zip file with this name.

    Returns
    -------
    list of pathlib.Path
        Path to each downloaded file, or to the zip file.

    Raises
    ------
    TypeError
        If `file_names` is a single str rather than a list.
    EmaDataAccessError
        If more than 1000 files are requested, before anything is sent; or
        if the API can't provide any files, raised after the rest are
        downloaded.
    """
    if isinstance(file_names, str):
        raise TypeError("file_names must be a list of file names, not a str")
    if len(file_names) > 1000:
        raise EmaDataAccessError("At most 1000 files can be downloaded per call.")

    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)

    url = f"{_get_base_url()}/download"
    if zip_name is not None:
        request = requests.Request(
            method="POST",
            url=url,
            params={"archive": True},
            json={"filenames": file_names},
        ).prepare()
        path = destination / zip_name
        with _make_request(request, stream=True) as response:
            _stream_to_file(response, path)
        return [path]

    request = requests.Request(
        method="POST", url=url, json={"filenames": file_names}
    ).prepare()
    with _make_request(request) as response:
        results = response.json()["results"]

    return _download_results(results, destination)


def _download_results(results: list[dict], destination: Path) -> list[Path]:
    """Download each file from its presigned URL.

    Parameters
    ----------
    results : list of dict
        Results from ``/download`` or ``/metakernel?download=true``.
    destination : pathlib.Path
        Directory to save the files in.

    Returns
    -------
    list of pathlib.Path
        Path to each downloaded file.

    Raises
    ------
    EmaDataAccessError
        If any files couldn't be downloaded.
    """
    paths = []
    missing = []
    for result in results:
        if result["status_code"] != 200:
            missing.append(f"{result['filename']}: {result['detail']}")
            continue

        get_request = requests.Request(
            method="GET", url=result["download_url"]
        ).prepare()
        logger.info("Downloading %s", result["filename"])
        with _make_request(
            get_request, authenticate=False, stream=True
        ) as file_response:
            path = destination / result["filename"]
            _stream_to_file(file_response, path)
        paths.append(path)

    if missing:
        raise EmaDataAccessError("Files not downloaded: " + "; ".join(missing))
    return paths


def _stream_to_file(response: requests.Response, path: Path) -> None:
    """Write a streamed response body to a file, all or nothing.

    The body goes to a temporary file in the same directory, which replaces
    `path` only once the transfer is complete. If the transfer fails, the
    temporary file is removed and any existing file at `path` is untouched.

    Parameters
    ----------
    response : requests.Response
        A response requested with ``stream=True``.
    path : pathlib.Path
        Where to save the body.
    """
    tmp_path = path.with_name(f".{path.name}.{secrets.token_hex(4)}.part")
    try:
        with open(tmp_path, "xb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def upload(path: Path | str) -> None:
    """Upload a file, or the files in a directory, to the EMA data archive.

    Parameters
    ----------
    path : pathlib.Path or str
        A file to upload, or a directory whose files are uploaded.

    Raises
    ------
    EmaDataAccessError
        If the API rejects any files, raised after the rest are uploaded.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if path.is_file():
        files = [path]
    else:
        files = [
            f for f in path.iterdir() if f.is_file() and not f.name.startswith(".")
        ]
    files = {f.name: f for f in files}

    url = f"{_get_base_url()}/upload"
    request = requests.Request(
        method="POST", url=url, json={"filenames": list(files)}
    ).prepare()

    logger.info("Requesting upload URLs for %d file(s)", len(files))
    with _make_request(request) as response:
        results = response.json()["results"]

    rejected = []
    for result in results:
        name = result["filename"]
        if result["status_code"] != 200:
            rejected.append(f"{name}: {result['detail']}")
            continue

        put_request = requests.Request(
            method="PUT",
            url=result["upload_url"],
            data=files[name].read_bytes(),
            headers={"Content-Type": ""},
        ).prepare()

        logger.info("Uploading %s", name)
        with _make_request(put_request, authenticate=False):
            pass

    if rejected:
        raise EmaDataAccessError("Files not uploaded: " + "; ".join(rejected))
