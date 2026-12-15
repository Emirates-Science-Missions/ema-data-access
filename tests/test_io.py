"""Tests for the ``io`` module."""

import json
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import pytest
import requests

import ema_data_access
from ema_data_access.io import (
    EmaDataAccessError,
    _get_base_url,
    _normalize_date_param,
)


def test_base_url(monkeypatch):
    """Test that the base URL is read straight from the config.

    Parameters
    ----------
    monkeypatch : pytest.fixture
        Fixture for monkeypatching module/global state.
    """
    monkeypatch.setitem(
        ema_data_access.config, "DATA_ACCESS_URL", "https://api.test.com"
    )
    assert _get_base_url() == "https://api.test.com"


def test_base_url_missing(monkeypatch):
    """Test that a missing base URL raises a clear error.

    Parameters
    ----------
    monkeypatch : pytest.fixture
        Fixture for monkeypatching module/global state.
    """
    monkeypatch.setitem(ema_data_access.config, "DATA_ACCESS_URL", None)
    with pytest.raises(EmaDataAccessError, match="EMA_DATA_ACCESS_URL"):
        _get_base_url()


def test_redirect(mock_send_request):
    """Verify that we follow a 307 redirect from newly created s3 buckets.

    Since we are mocking here, we just need to make sure that we are getting
    back the correct response and it doesn't raise for status.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_redirect_response = MagicMock()
    mock_redirect_response.status_code = 307
    mock_redirect_response.headers = {"Location": "http://followed-redirect.com"}
    mock_send_request.return_value = mock_redirect_response

    with ema_data_access.io._make_request(
        requests.Request(method="GET", url="http://test-example.com").prepare()
    ) as response:
        assert mock_send_request.call_count == 1
        assert response.status_code == 307


def test_request_errors(mock_send_request):
    """Test that invalid requests raise an appropriate error.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    # Set up the mock to raise an HTTPError with a response
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.reason = "Not Found"
    mock_response.text = "The requested resource was not found."
    mock_send_request.side_effect = requests.exceptions.HTTPError(
        response=mock_response
    )
    with pytest.raises(EmaDataAccessError, match="404 Not Found"):
        ema_data_access.query_ancillary()

    # Set up the mock to raise a RequestException with a response
    mock_send_request.side_effect = requests.exceptions.RequestException(
        "connection error"
    )
    with pytest.raises(EmaDataAccessError, match="connection error"):
        ema_data_access.query_ancillary()


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "test.csv",
            "apid": 123,
            "timetag_start": "2024-01-01",
            "timetag_end": "2024-01-02",
            "file_extension": "csv",
            "version": 1,
            "md5checksum": "abc123",
            "limit": 50,
        },
        # Make sure not all query params are sent if they are missing
        {"apid": 123},
        # No parameters at all
        {},
    ],
)
def test_query_ancillary(mock_send_request, query_params: dict):
    """Test a basic call to the ancillary Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_ancillary(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL was used for the query
    sent_request = mock_send_request.call_args[0][0]
    called_url = sent_request.url
    str_params = "&".join(f"{k}={v}" for k, v in query_params.items())
    expected_url_encoded = "https://api.test.com/query_ancillary"
    if str_params:
        expected_url_encoded += f"?{str_params}"
    assert called_url == expected_url_encoded


def test_query_ancillary_bad_params(mock_send_request):
    """Test a call to query_ancillary with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_ancillary(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "ema_l0_hsk_mista_flight_20240101.pkts",
            "payload": "mista",
            "timetag_start": "2024-01-01",
            "timetag_end": "2024-01-02",
            "version": 1,
            "md5checksum": "abc123",
        },
        # Make sure not all query params are sent if they are missing
        {"payload": "mista"},
        # No parameters at all
        {},
    ],
)
def test_query_housekeeping(mock_send_request, query_params: dict):
    """Test a basic call to the housekeeping Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_housekeeping(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL and query parameters were used
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_housekeeping"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


def test_query_housekeeping_bad_params(mock_send_request):
    """Test a call to query_housekeeping with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_housekeeping(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "ema_reptile-3_l1a_20240101t000000_flux_orbit000_p_v01-00.cdf",
            "payload": "reptile-3",
            "data_level": "l1a",
            "timetag_start": "2024-01-01",
            "timetag_end": "2024-01-02",
            "descriptor": "flux",
            "orbit_number": 0,
            "pred_rec": "p",
            "file_extension": "cdf",
            "major_version": 1,
            "minor_version": 0,
            "md5checksum": "abc123",
        },
        # Make sure not all query params are sent if they are missing
        {"data_level": "l1a"},
        # No parameters at all
        {},
    ],
)
def test_query_science(mock_send_request, query_params: dict):
    """Test a basic call to the science Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_science(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL and query parameters were used
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_science"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


@pytest.mark.parametrize(("testing", "expected"), [(True, "True"), (False, "False")])
@pytest.mark.parametrize("function_name", ["query_housekeeping", "query_science"])
def test_query_testing_filter(
    mock_send_request, function_name: str, testing: bool, expected: str
):
    """Test that the testing filter is sent to the API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    function_name : str
        Name of the query function to call.
    testing : bool
        Value of the testing filter.
    expected : str
        Query string value the API should receive.
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    getattr(ema_data_access, function_name)(testing=testing)

    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert called_url.path == f"/{function_name}"
    assert parse_qs(called_url.query) == {"testing": [expected]}


def test_query_science_bad_params(mock_send_request):
    """Test a call to query_science with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_science(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "ema_cal_mista_dark-frame_20240101_v01-00.fits",
            "payload": "mista",
            "descriptor": "dark-frame",
            "timetag_start": "2024-01-01",
            "timetag_end": "2024-01-02",
            "file_extension": "fits",
            "major_version": 1,
            "minor_version": 0,
            "md5checksum": "abc123",
            "limit": 10,
        },
        # Make sure not all query params are sent if they are missing
        {"payload": "reptile-3"},
        # No parameters at all
        {},
    ],
)
def test_query_calibration(mock_send_request, query_params: dict):
    """Test a basic call to the calibration Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_calibration(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL and query parameters were used
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_calibration"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


def test_query_calibration_compact_dates(mock_send_request):
    """Test that compact YYYYMMDD timetags are sent in dashed form.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    ema_data_access.query_calibration(timetag_start="20240101", timetag_end="20240131")

    sent_request = mock_send_request.call_args[0][0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params == {
        "timetag_start": ["2024-01-01"],
        "timetag_end": ["2024-01-31"],
    }


def test_query_calibration_bad_params(mock_send_request):
    """Test a call to query_calibration with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_calibration(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "ema_mission_events_20240101_20240110.xml",
            "start_date": "2024-01-01",
            "end_date": "2024-01-10",
            "version": 1,
            "md5checksum": "abc123",
            "event_type": "maneuver",
            "event_source": "moc",
            "label": "tcm1",
            "details": "burn",
        },
        # Make sure not all query params are sent if they are missing
        {"start_date": "2024-01-01"},
        # No parameters at all
        {},
    ],
)
def test_query_mission_events(mock_send_request, query_params: dict):
    """Test a basic call to the mission_events Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_mission_events(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL and query parameters were used
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_mission_events"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


def test_query_mission_events_bad_params(mock_send_request):
    """Test a call to query_mission_events with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_mission_events(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "embirs_manifest_202402020000.txt",
            "payload": "embirs",
            "timetag_start": "2024-01-01T00:00:00",
            "timetag_end": "2024-01-02T00:00:00",
        },
        # Make sure not all query params are sent if they are missing
        {"payload": "embirs"},
        # No parameters at all
        {},
    ],
)
def test_query_manifest(mock_send_request, query_params: dict):
    """Test a basic call to the manifest Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_manifest(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL was used for the query
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_manifest"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("20240101", "2024-01-01"),
        ("202401011230", "2024-01-01T12:30:00"),
        ("2024-01-01", "2024-01-01"),
        ("2024-01-01T12:30:00", "2024-01-01T12:30:00"),
        (None, None),
    ],
)
def test_normalize_date_param(value: str | None, expected: str | None):
    """Test compact date conversion and dashed/None pass-through.

    Parameters
    ----------
    value : str or None
        The date filter value as a caller would give it.
    expected : str or None
        The value that should be sent to the API.
    """
    assert _normalize_date_param(value) == expected


@pytest.mark.parametrize("value", ["20241301", "202401011261", "1234567890", "0"])
def test_normalize_date_param_invalid(value: str):
    """Test that invalid or ambiguous digit strings raise a clear error.

    Bare digit strings would otherwise be parsed by the API as Unix epoch
    seconds and silently filter against the wrong dates.

    Parameters
    ----------
    value : str
        An invalid or ambiguous date filter value.
    """
    with pytest.raises(EmaDataAccessError, match="date"):
        _normalize_date_param(value)


def test_query_compact_dates_sent_dashed(mock_send_request):
    """Test that YYYYMMDD filter values reach the API as YYYY-MM-DD.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    ema_data_access.query_housekeeping(timetag_start="20240101", timetag_end="20240102")

    sent_request = mock_send_request.call_args[0][0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params == {
        "timetag_start": ["2024-01-01"],
        "timetag_end": ["2024-01-02"],
    }


def test_query_spice_compact_dates_sent_dashed(mock_send_request):
    """Test that YYYYMMDD spice date filters reach the API as YYYY-MM-DD.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    ema_data_access.query_spice(
        min_date_datetime="20240101",
        delivery_date_start="20240101",
        delivery_date_end="20240102",
    )

    sent_request = mock_send_request.call_args[0][0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params == {
        "min_date_datetime": ["2024-01-01"],
        "delivery_date_start": ["2024-01-01"],
        "delivery_date_end": ["2024-01-02"],
    }


def test_query_manifest_bad_params(mock_send_request):
    """Test a call to query_manifest with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_manifest(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


@pytest.mark.parametrize(
    "query_params",
    [
        # All parameters should send full query
        {
            "file_name": "naif0012.tls",
            "file_root": "naif",
            "min_date_j2000": 1.0,
            "max_date_j2000": 2.0,
            "min_date_datetime": "2024-01-01T00:00:00",
            "max_date_datetime": "2024-01-02T00:00:00",
            "delivery_date_start": "2024-01-01T00:00:00",
            "delivery_date_end": "2024-01-02T00:00:00",
            "od_number": 1,
            "version": 12,
            "limit": 50,
        },
        # Make sure not all query params are sent if they are missing
        {"file_root": "naif"},
        # No parameters at all
        {},
    ],
)
def test_query_spice(mock_send_request, query_params: dict):
    """Test a basic call to the spice Query API.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    query_params : dict
        Dictionary of key/value pairs that set the query parameters
    """
    mock_response = MagicMock()
    mock_response.json.return_value = []
    mock_send_request.return_value = mock_response

    response = ema_data_access.query_spice(**query_params)
    # No data found, and JSON decoding works as expected
    assert response == list()

    # Should have only been one call to send
    mock_send_request.assert_called_once()
    # Assert that the correct URL was used for the query
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/query_spice"
    )
    called_params = parse_qs(called_url.query)
    expected_params = {k: [str(v)] for k, v in query_params.items()}
    assert called_params == expected_params


def test_query_spice_bad_params(mock_send_request):
    """Test a call to query_spice with an invalid parameter.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.session``
    """
    with pytest.raises(TypeError, match="got an unexpected"):
        ema_data_access.query_spice(bad_param="test")
    # Should not have made any calls to send
    assert mock_send_request.call_count == 0


def test_metakernel_text(mock_send_request):
    """Test a basic metakernel call returns the plain-text body.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.text = "\\begindata\nKERNELS_TO_LOAD = ( )\n\\begintext\n"
    mock_send_request.return_value = mock_response

    response = ema_data_access.metakernel(start_time=0, end_time=100000)
    assert response == mock_response.text
    # A plain-text response should never be parsed as JSON
    mock_response.json.assert_not_called()

    mock_send_request.assert_called_once()
    sent_request = mock_send_request.call_args[0][0]
    called_url = urlparse(sent_request.url)
    assert f"{called_url.scheme}://{called_url.netloc}{called_url.path}" == (
        "https://api.test.com/metakernel"
    )
    called_params = parse_qs(called_url.query)
    assert called_params == {"start_time": ["0"], "end_time": ["100000"]}


def test_metakernel_datetimes(mock_send_request):
    """Test that datetime window ends are normalized and sent in place of J2000.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.text = ""
    mock_send_request.return_value = mock_response

    ema_data_access.metakernel(
        start_datetime="20260101", end_datetime="2026-02-01T12:00:00"
    )

    sent_request = mock_send_request.call_args[0][0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params == {
        "start_datetime": ["2026-01-01"],
        "end_datetime": ["2026-02-01T12:00:00"],
    }


def test_metakernel_list_files(mock_send_request):
    """Test that list_files=True returns JSON and is included as a query param.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.json.return_value = ["ema_pred_v001.bsp", "ema_recon_v001.bsp"]
    mock_send_request.return_value = mock_response

    response = ema_data_access.metakernel(
        start_time=0,
        end_time=100000,
        kernel_types="ephem_reconstructed,ephem_predicted",
        list_files=True,
    )
    assert response == ["ema_pred_v001.bsp", "ema_recon_v001.bsp"]

    sent_request = mock_send_request.call_args[0][0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params == {
        "start_time": ["0"],
        "end_time": ["100000"],
        "kernel_types": ["ephem_reconstructed,ephem_predicted"],
        "list_files": ["True"],
    }


def test_metakernel_require_coverage_error(mock_send_request):
    """Test that an incomplete window with require_coverage=True raises.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    """
    mock_response = MagicMock()
    mock_response.status_code = 422
    mock_response.reason = "Unprocessable Entity"
    mock_response.text = (
        '{"detail": {"spacecraft_ephemeris_category": [[100000, 200000]]}}'
    )
    mock_send_request.side_effect = requests.exceptions.HTTPError(
        response=mock_response
    )

    with pytest.raises(EmaDataAccessError, match="422 Unprocessable Entity"):
        ema_data_access.metakernel(start_time=0, end_time=200000, require_coverage=True)

    sent_request = mock_send_request.call_args.args[0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params["require_coverage"] == ["True"]


def _metakernel_download_response(results: list[dict]) -> MagicMock:
    """Build a mock ``/metakernel?download=true`` response.

    Parameters
    ----------
    results : list of dict
        The per-kernel ``results`` entries to return.

    Returns
    -------
    unittest.mock.MagicMock
        A response whose JSON holds the metakernel text and `results`.
    """
    response = MagicMock()
    response.json.return_value = {
        "metakernel": "\\begindata\nKERNELS_TO_LOAD = ( )\n\\begintext\n",
        "results": results,
    }
    return response


def test_metakernel_download_to(mock_send_request, tmp_path):
    """Test download_to fetches each kernel and saves the metakernel beside them.

    The absolute directory is sent as base_path, and the default name is
    built from the window.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    kernel_dir = tmp_path / "kernels"
    mock_send_request.side_effect = [
        _metakernel_download_response(
            [
                {
                    "filename": "naif0012.tls",
                    "status_code": 200,
                    "download_url": "https://s3.example.com/naif0012.tls",
                }
            ]
        ),
        MagicMock(iter_content=MagicMock(return_value=[b"tls"])),
    ]

    tm_path = ema_data_access.metakernel(
        start_datetime="20260101",
        end_datetime="2026-02-01T12:00:00",
        download_to=kernel_dir,
    )

    assert tm_path == kernel_dir.resolve() / "ema_20260101_20260201120000.tm"
    assert "KERNELS_TO_LOAD" in tm_path.read_text()
    assert (kernel_dir / "naif0012.tls").read_bytes() == b"tls"

    sent_request = mock_send_request.call_args_list[0].args[0]
    called_params = parse_qs(urlparse(sent_request.url).query)
    assert called_params["download"] == ["True"]
    assert called_params["base_path"] == [str(kernel_dir.resolve())]
    # The kernel is fetched straight from the URL the metakernel call returned.
    assert mock_send_request.call_count == 2
    file_request = mock_send_request.call_args_list[1].args[0]
    assert file_request.url == "https://s3.example.com/naif0012.tls"


@pytest.mark.parametrize(
    ("window", "tm_name", "expected_name"),
    [
        ({"start_time": 0, "end_time": 100000.5}, None, "ema_0_100000.tm"),
        (
            {"start_time": 0, "end_datetime": "20260201"},
            None,
            "ema_0_20260201.tm",
        ),
        ({"start_time": 0, "end_time": 100000}, "mission.tm", "mission.tm"),
    ],
    ids=["seconds", "mixed", "explicit-name"],
)
def test_metakernel_download_to_name(
    mock_send_request, tmp_path, window: dict, tm_name: str | None, expected_name: str
):
    """Test the saved metakernel's name for each way of giving the window.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    window : dict
        Window keyword arguments passed to `metakernel`.
    tm_name : str or None
        Explicit metakernel file name, if any.
    expected_name : str
        The file name the metakernel should be saved under.
    """
    mock_send_request.return_value = _metakernel_download_response([])

    tm_path = ema_data_access.metakernel(
        **window, download_to=tmp_path, tm_name=tm_name
    )

    assert tm_path.name == expected_name


def test_metakernel_download_to_missing_kernel(mock_send_request, tmp_path):
    """Test a kernel that can't be provided raises and no metakernel is saved.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for requests.Session
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    mock_send_request.side_effect = [
        _metakernel_download_response(
            [
                {
                    "filename": "naif0012.tls",
                    "status_code": 200,
                    "download_url": "https://s3.example.com/naif0012.tls",
                },
                {"filename": "de440.bsp", "status_code": 404, "detail": "Not found."},
            ]
        ),
        MagicMock(iter_content=MagicMock(return_value=[b"tls"])),
    ]

    with pytest.raises(EmaDataAccessError, match=r"de440\.bsp: Not found\."):
        ema_data_access.metakernel(start_time=0, end_time=100000, download_to=tmp_path)

    assert (tmp_path / "naif0012.tls").read_bytes() == b"tls"
    assert not list(tmp_path.glob("*.tm"))


@pytest.mark.parametrize("as_str", [False, True], ids=["path", "str"])
@pytest.mark.parametrize(
    ("api_key", "expected_header"),
    [
        (None, {}),
        ("test-api-key", {"x-api-key": "test-api-key"}),
    ],
)
def test_upload(  # noqa: PLR0913
    mock_send_request,
    tmp_path,
    monkeypatch,
    as_str: bool,
    api_key: str | None,
    expected_header: dict,
):
    """Test the two-step upload flow: POST for a URL, then PUT the file.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    monkeypatch : pytest.fixture
        Fixture for monkeypatching module/global state.
    as_str : bool
        Whether to pass the file path as a ``str`` instead of a ``Path``.
    api_key : str or None
        The API key to use for the upload.
    expected_header : dict
        The expected auth header on the presign request.
    """
    monkeypatch.setitem(ema_data_access.config, "API_KEY", api_key)

    file_path = tmp_path / "ema_l1_anc_sc_1234_20240101.csv"
    file_path.write_bytes(b"test data")

    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": file_path.name,
                "status_code": 200,
                "upload_url": "https://s3.example.com/presigned",
            }
        ]
    }
    mock_put_response = MagicMock()
    mock_send_request.side_effect = [mock_presign_response, mock_put_response]

    ema_data_access.upload(str(file_path) if as_str else file_path)

    assert mock_send_request.call_count == 2

    presign_request = mock_send_request.call_args_list[0][0][0]
    assert presign_request.method == "POST"
    assert presign_request.url == "https://api.test.com/upload"
    assert json.loads(presign_request.body) == {"filenames": [file_path.name]}
    assert presign_request.headers.get("x-api-key") == expected_header.get("x-api-key")

    put_request = mock_send_request.call_args_list[1][0][0]
    assert put_request.method == "PUT"
    assert put_request.url == "https://s3.example.com/presigned"
    assert put_request.body == b"test data"
    assert put_request.headers["Content-Type"] == ""
    assert "x-api-key" not in put_request.headers


def test_download(mock_send_request, tmp_path, monkeypatch):
    """Test downloading POSTs for URLs, then GETs each file to disk.

    The API key goes to the API, but not to the presigned S3 URLs.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    monkeypatch : pytest.fixture
        Fixture for monkeypatching module/global state.
    """
    monkeypatch.setitem(ema_data_access.config, "API_KEY", "test-api-key")
    file_names = ["naif0012.tls", "de440.bsp"]
    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": file_name,
                "status_code": 200,
                "download_url": f"https://s3.example.com/{file_name}",
            }
            for file_name in file_names
        ]
    }
    mock_send_request.side_effect = [
        mock_presign_response,
        MagicMock(iter_content=MagicMock(return_value=[b"tls"])),
        MagicMock(iter_content=MagicMock(return_value=[b"bsp"])),
    ]

    result = ema_data_access.download(file_names, destination=tmp_path)

    assert result == [tmp_path / "naif0012.tls", tmp_path / "de440.bsp"]
    assert [path.read_bytes() for path in result] == [b"tls", b"bsp"]

    presign_request = mock_send_request.call_args_list[0][0][0]
    assert presign_request.method == "POST"
    assert presign_request.url == "https://api.test.com/download"
    assert json.loads(presign_request.body) == {"filenames": file_names}
    assert presign_request.headers["x-api-key"] == "test-api-key"

    get_request = mock_send_request.call_args_list[1][0][0]
    assert get_request.method == "GET"
    assert get_request.url == "https://s3.example.com/naif0012.tls"
    for call in mock_send_request.call_args_list[1:]:
        assert "x-api-key" not in call[0][0].headers


def test_download_failure_removes_partial_file(mock_send_request, tmp_path):
    """Test a file dropped mid-download raises and leaves no partial file.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": "de440.bsp",
                "status_code": 200,
                "download_url": "https://s3.example.com/de440.bsp",
            }
        ]
    }

    def _dropped_connection():
        """Yield one chunk, then fail like a dropped connection.

        Yields
        ------
        bytes
            The first chunk of the file.
        """
        yield b"first chunk"
        raise requests.exceptions.ChunkedEncodingError("Connection broken")

    mock_send_request.side_effect = [
        mock_presign_response,
        MagicMock(iter_content=MagicMock(return_value=_dropped_connection())),
    ]

    with pytest.raises(EmaDataAccessError, match="Connection broken"):
        ema_data_access.download(["de440.bsp"], destination=tmp_path)

    assert mock_send_request.call_args_list[1].kwargs == {"stream": True}
    assert list(tmp_path.iterdir()) == []


def test_download_failure_keeps_existing_file(mock_send_request, tmp_path):
    """Test a failed re-download leaves the existing file untouched.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    existing = tmp_path / "de440.bsp"
    existing.write_bytes(b"complete kernel")

    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": "de440.bsp",
                "status_code": 200,
                "download_url": "https://s3.example.com/de440.bsp",
            }
        ]
    }

    def _dropped_connection():
        """Yield one chunk, then fail like a dropped connection.

        Yields
        ------
        bytes
            The first chunk of the file.
        """
        yield b"first chunk"
        raise requests.exceptions.ChunkedEncodingError("Connection broken")

    mock_send_request.side_effect = [
        mock_presign_response,
        MagicMock(iter_content=MagicMock(return_value=_dropped_connection())),
    ]

    with pytest.raises(EmaDataAccessError, match="Connection broken"):
        ema_data_access.download(["de440.bsp"], destination=tmp_path)

    assert existing.read_bytes() == b"complete kernel"
    assert list(tmp_path.iterdir()) == [existing]


def test_download_zip(mock_send_request, tmp_path, monkeypatch):
    """Test zip_name POSTs with archive=true and saves the zip file.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    monkeypatch : pytest.fixture
        Fixture for monkeypatching module/global state.
    """
    monkeypatch.setitem(ema_data_access.config, "API_KEY", "test-api-key")
    file_names = ["naif0012.tls", "de440.bsp"]
    mock_send_request.return_value = MagicMock(
        iter_content=MagicMock(return_value=[b"PK", b"zip"])
    )

    result = ema_data_access.download(
        file_names, destination=tmp_path, zip_name="kernels.zip"
    )

    assert result == [tmp_path / "kernels.zip"]
    assert result[0].read_bytes() == b"PKzip"
    assert list(tmp_path.iterdir()) == [tmp_path / "kernels.zip"]

    mock_send_request.assert_called_once()
    assert mock_send_request.call_args.kwargs == {"stream": True}
    request = mock_send_request.call_args.args[0]
    assert request.method == "POST"
    assert request.url == "https://api.test.com/download?archive=True"
    assert json.loads(request.body) == {"filenames": file_names}
    assert request.headers["x-api-key"] == "test-api-key"


def test_download_rejects_str(mock_send_request, tmp_path):
    """Test that a single file name passed as a str is rejected up front.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    with pytest.raises(TypeError, match="list of file names"):
        ema_data_access.download("naif0012.tls", destination=tmp_path)

    mock_send_request.assert_not_called()


def test_download_rejects_over_1000(mock_send_request, tmp_path):
    """Test that more than 1000 files is rejected before anything is sent.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    with pytest.raises(EmaDataAccessError, match="At most 1000 files"):
        ema_data_access.download(["naif0012.tls"] * 1001, destination=tmp_path)

    mock_send_request.assert_not_called()


def test_download_file_error(mock_send_request, tmp_path):
    """Test that a file the API can't provide raises EmaDataAccessError.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    mock_send_request.return_value.json.return_value = {
        "results": [
            {"filename": "missing.csv", "status_code": 404, "detail": "Not found."}
        ]
    }

    with pytest.raises(EmaDataAccessError, match="Not found"):
        ema_data_access.download(["missing.csv"], destination=tmp_path)

    mock_send_request.assert_called_once()


def test_download_partial_failure(mock_send_request, tmp_path):
    """Test that available files download, then missing ones raise together.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    names = ["missing.csv", "naif0012.tls", "restricted.csv"]
    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {"filename": names[0], "status_code": 404, "detail": "Not found."},
            {
                "filename": names[1],
                "status_code": 200,
                "download_url": "https://s3.example.com/naif0012.tls",
            },
            {"filename": names[2], "status_code": 403, "detail": "Unreleased."},
        ]
    }
    mock_send_request.side_effect = [
        mock_presign_response,
        MagicMock(iter_content=MagicMock(return_value=[b"tls"])),
    ]

    with pytest.raises(EmaDataAccessError) as excinfo:
        ema_data_access.download(names, destination=tmp_path)

    message = str(excinfo.value)
    assert f"{names[0]}: Not found." in message
    assert f"{names[2]}: Unreleased." in message
    assert names[1] not in message

    assert (tmp_path / names[1]).read_bytes() == b"tls"
    assert mock_send_request.call_count == 2


def test_upload_missing_file(tmp_path):
    """Test that uploading a nonexistent file raises FileNotFoundError.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    with pytest.raises(FileNotFoundError):
        ema_data_access.upload(tmp_path / "does_not_exist.csv")


def test_upload_request_error(mock_send_request, tmp_path):
    """Test that a rejected presign request raises EmaDataAccessError.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    file_path = tmp_path / "ema_l1_anc_sc_1234_20240101.csv"
    file_path.write_bytes(b"test data")

    mock_response = MagicMock()
    mock_response.status_code = 409
    mock_response.reason = "Conflict"
    mock_response.text = "The file already exists."
    mock_send_request.side_effect = requests.exceptions.HTTPError(
        response=mock_response
    )

    with pytest.raises(EmaDataAccessError, match="409 Conflict"):
        ema_data_access.upload(file_path)


def test_upload_directory_partial_rejection(mock_send_request, tmp_path):
    """Test that accepted files upload, then rejected ones raise together.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    names = [
        "ema_l1_anc_sc_1234_20240101.csv",
        "ema_l1_anc_sc_1234_20240102.csv",
        "not_an_ema_file.txt",
    ]
    for name in names:
        (tmp_path / name).write_bytes(b"test data")

    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": names[0],
                "status_code": 409,
                "detail": "The file already exists.",
            },
            {
                "filename": names[1],
                "status_code": 200,
                "upload_url": "https://s3.example.com/presigned",
            },
            {
                "filename": names[2],
                "status_code": 400,
                "detail": "Invalid EMA file name.",
            },
        ]
    }
    mock_send_request.side_effect = [mock_presign_response, MagicMock()]

    with pytest.raises(EmaDataAccessError) as excinfo:
        ema_data_access.upload(tmp_path)

    message = str(excinfo.value)
    assert f"{names[0]}: The file already exists." in message
    assert f"{names[2]}: Invalid EMA file name." in message
    assert names[1] not in message

    assert mock_send_request.call_count == 2
    put_request = mock_send_request.call_args_list[1][0][0]
    assert put_request.url == "https://s3.example.com/presigned"


def test_upload_directory(mock_send_request, tmp_path):
    """Test that a directory uploads its top-level, non-hidden files by name.

    Parameters
    ----------
    mock_send_request : unittest.mock.MagicMock
        Mock object for ``requests.Session``
    tmp_path : pathlib.Path
        Pytest fixture giving a per-test temporary directory.
    """
    names = ["ema_l1_anc_sc_1234_20240102.csv", "ema_l1_anc_sc_1234_20240101.csv"]
    for name in names:
        (tmp_path / name).write_bytes(b"test data")
    (tmp_path / ".DS_Store").write_bytes(b"hidden")
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "ema_l1_anc_sc_1234_20240103.csv").write_bytes(b"nested")

    mock_presign_response = MagicMock()
    mock_presign_response.json.return_value = {
        "results": [
            {
                "filename": name,
                "status_code": 200,
                "upload_url": f"https://s3.example.com/{name}",
            }
            for name in sorted(names)
        ]
    }
    mock_send_request.side_effect = [mock_presign_response, MagicMock(), MagicMock()]

    ema_data_access.upload(tmp_path)

    presign_request = mock_send_request.call_args_list[0][0][0]
    assert sorted(json.loads(presign_request.body)["filenames"]) == sorted(names)
    assert mock_send_request.call_count == 3
    for name, call in zip(
        sorted(names), mock_send_request.call_args_list[1:], strict=True
    ):
        put_request = call[0][0]
        assert put_request.method == "PUT"
        assert put_request.url == f"https://s3.example.com/{name}"
        assert put_request.body == b"test data"
