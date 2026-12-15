#!/usr/bin/env python3

"""Command line interface to the EMA PDC Data Access API.

This module serves as a command line utility to invoke the EMA Data Access
API. It provides the ability to query files from the EMA Payload Data
Center.

Use
---
    ema-data-access <command> [<args>]
    ema-data-access --help
    ema-data-access query-ancillary --apid 123 --file-extension csv
    ema-data-access query-housekeeping --payload mista
    ema-data-access query-housekeeping --payload mista --testing
    ema-data-access query-science --payload embirs --data-level l1a
    ema-data-access query-calibration --payload mista --descriptor dark-frame
    ema-data-access query-mission-events --start-date 20240101 --end-date 20240110
    ema-data-access query-manifest --payload embirs
    ema-data-access query-spice --file-root naif
    ema-data-access metakernel --start-time 0 --end-time 100000 --list-files
    ema-data-access metakernel --start-datetime 20260101 --end-datetime 20260201
    ema-data-access metakernel --start-time 0 --end-time 100000 --download-to kernels
    ema-data-access upload path/to/ema_l1_anc_sc_1234_20240101.csv
    ema-data-access upload path/to/dir
    ema-data-access download ema_l1_anc_sc_1234_20240101.csv
    ema-data-access download naif0012.tls de440.bsp --destination kernels
    ema-data-access download naif0012.tls de440.bsp --zip-name kernels.zip
"""

import argparse
import json
from argparse import ArgumentParser
from pathlib import Path

import ema_data_access


def _query_ancillary_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC ancillary table for files matching the given filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_ancillary(
        file_name=args.file_name,
        apid=args.apid,
        timetag_start=args.timetag_start,
        timetag_end=args.timetag_end,
        file_extension=args.file_extension,
        version=args.version,
        md5checksum=args.md5checksum,
        limit=args.limit,
    )
    print(json.dumps(results, indent=2))


def add_query_ancillary_args(subparser: ArgumentParser) -> None:
    """Add query-ancillary arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-ancillary arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument("--apid", type=int, help="APID to match.")
    subparser.add_argument(
        "--timetag-start",
        type=str,
        help="Only include files with timetag on or after this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--timetag-end",
        type=str,
        help="Only include files with timetag on or before this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--file-extension",
        type=str,
        choices=["csv", "fits", "cdf", "pkts"],
        help="File extension to match.",
    )
    subparser.add_argument("--version", type=int, help="File version to match.")
    subparser.add_argument("--md5checksum", type=str, help="MD5 checksum to match.")
    subparser.add_argument(
        "--limit",
        type=int,
        help="Max number of rows to return. Defaults to 100 server-side.",
    )
    subparser.set_defaults(func=_query_ancillary_parser)


def _query_housekeeping_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC housekeeping table for files matching the filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_housekeeping(
        file_name=args.file_name,
        payload=args.payload,
        timetag_start=args.timetag_start,
        timetag_end=args.timetag_end,
        version=args.version,
        md5checksum=args.md5checksum,
        testing=args.testing,
    )
    print(json.dumps(results, indent=2))


def add_query_housekeeping_args(subparser: ArgumentParser) -> None:
    """Add query-housekeeping arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-housekeeping arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--payload",
        type=str,
        choices=["mista", "embirs", "emacs", "rept", "gnc", "prb", "mac"],
        help="Payload to match.",
    )
    subparser.add_argument(
        "--timetag-start",
        type=str,
        help="Only include files with timetag on or after this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--timetag-end",
        type=str,
        help="Only include files with timetag on or before this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument("--version", type=int, help="File version to match.")
    subparser.add_argument("--md5checksum", type=str, help="MD5 checksum to match.")
    subparser.add_argument(
        "--testing",
        action=argparse.BooleanOptionalAction,
        help="Only match ground-testing files (softsim/flatsat), or flight "
        "files with --no-testing. Defaults to both.",
    )
    subparser.set_defaults(func=_query_housekeeping_parser)


def _query_science_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC science table for files matching the given filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_science(
        file_name=args.file_name,
        payload=args.payload,
        data_level=args.data_level,
        timetag_start=args.timetag_start,
        timetag_end=args.timetag_end,
        target=args.target,
        mode=args.mode,
        descriptor=args.descriptor,
        orbit_number=args.orbit_number,
        pred_rec=args.pred_rec,
        file_extension=args.file_extension,
        major_version=args.major_version,
        minor_version=args.minor_version,
        md5checksum=args.md5checksum,
        testing=args.testing,
    )
    print(json.dumps(results, indent=2))


def add_query_science_args(subparser: ArgumentParser) -> None:
    """Add query-science arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-science arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--payload",
        type=str,
        choices=[
            "mista",
            "embirs",
            "emacs",
            "rept",
            "gnc",
            "prb",
            "pnac",
            "cnac",
            "irc",
            "reptile-3",
            "mac",
        ],
        help="Payload to match.",
    )
    subparser.add_argument(
        "--data-level",
        type=str,
        choices=["l0", "l1", "l1a", "l1b", "l2", "l2a", "l2b", "l3", "ql"],
        help="Data level to match.",
    )
    subparser.add_argument(
        "--timetag-start",
        type=str,
        help="Only include files with timetag on or after this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--timetag-end",
        type=str,
        help="Only include files with timetag on or before this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--target",
        type=str,
        help="Target to match (L1a+ only), e.g. 'a1', 'a7iso', 'c2'.",
    )
    subparser.add_argument(
        "--mode",
        type=str,
        choices=["sci", "icu", "sky", "flt", "drk", "cal"],
        help="Data product mode to match (L1a+ only).",
    )
    subparser.add_argument("--descriptor", type=str, help="Descriptor to match.")
    subparser.add_argument("--orbit-number", type=int, help="Orbit number to match.")
    subparser.add_argument(
        "--pred-rec",
        type=str,
        choices=["p", "r", "na"],
        help="Predicted/reconstructed flag to match ('na': no ephemeris used).",
    )
    subparser.add_argument(
        "--file-extension",
        type=str,
        choices=["csv", "fits", "cdf", "pkts", "png", "ascii"],
        help="File extension to match.",
    )
    subparser.add_argument("--major-version", type=int, help="Major version to match.")
    subparser.add_argument("--minor-version", type=int, help="Minor version to match.")
    subparser.add_argument("--md5checksum", type=str, help="MD5 checksum to match.")
    subparser.add_argument(
        "--testing",
        action=argparse.BooleanOptionalAction,
        help="Only match ground-testing files (softsim/flatsat), or flight "
        "files with --no-testing. Defaults to both.",
    )
    subparser.set_defaults(func=_query_science_parser)


def _query_calibration_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC calibration table for files matching the filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_calibration(
        file_name=args.file_name,
        payload=args.payload,
        descriptor=args.descriptor,
        timetag_start=args.timetag_start,
        timetag_end=args.timetag_end,
        file_extension=args.file_extension,
        major_version=args.major_version,
        minor_version=args.minor_version,
        md5checksum=args.md5checksum,
        limit=args.limit,
    )
    print(json.dumps(results, indent=2))


def add_query_calibration_args(subparser: ArgumentParser) -> None:
    """Add query-calibration arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-calibration arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--payload",
        type=str,
        choices=[
            "mista",
            "embirs",
            "emacs",
            "pnac",
            "cnac",
            "irc",
            "reptile-3",
            "mac",
            "prb",
        ],
        help="Payload to match.",
    )
    subparser.add_argument(
        "--descriptor", type=str, help="Descriptor to match, e.g. 'dark-frame'."
    )
    subparser.add_argument(
        "--timetag-start",
        type=str,
        help="Only include files with timetag on or after this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--timetag-end",
        type=str,
        help="Only include files with timetag on or before this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--file-extension",
        type=str,
        choices=["csv", "fits", "cdf", "txt", "ascii", "json"],
        help="File extension to match.",
    )
    subparser.add_argument("--major-version", type=int, help="Major version to match.")
    subparser.add_argument("--minor-version", type=int, help="Minor version to match.")
    subparser.add_argument("--md5checksum", type=str, help="MD5 checksum to match.")
    subparser.add_argument(
        "--limit",
        type=int,
        help="Max number of rows to return. Defaults to 100 server-side.",
    )
    subparser.set_defaults(func=_query_calibration_parser)


def _query_mission_events_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC mission_events table for events matching the filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_mission_events(
        file_name=args.file_name,
        start_date=args.start_date,
        end_date=args.end_date,
        version=args.version,
        md5checksum=args.md5checksum,
        event_type=args.event_type,
        event_source=args.event_source,
        label=args.label,
        details=args.details,
    )
    print(json.dumps(results, indent=2))


def add_query_mission_events_args(subparser: ArgumentParser) -> None:
    """Add query-mission-events arguments to a subparser.

    Events span a date range, so --start-date and --end-date define a query
    window and any event whose own range overlaps that window is returned.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-mission-events arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--start-date",
        type=str,
        help="Start of the query window, in YYYYMMDD or YYYY-MM-DD format. "
        "Only include events that end on or after this.",
    )
    subparser.add_argument(
        "--end-date",
        type=str,
        help="End of the query window, in YYYYMMDD or YYYY-MM-DD format. "
        "Only include events that start on or before this.",
    )
    subparser.add_argument("--version", type=int, help="File version to match.")
    subparser.add_argument("--md5checksum", type=str, help="MD5 checksum to match.")
    subparser.add_argument("--event-type", type=str, help="Event type to match.")
    subparser.add_argument("--event-source", type=str, help="Event source to match.")
    subparser.add_argument("--label", type=str, help="Event label to match.")
    subparser.add_argument("--details", type=str, help="Event details to match.")
    subparser.set_defaults(func=_query_mission_events_parser)


def _query_manifest_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC manifest table for files matching the given filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_manifest(
        file_name=args.file_name,
        payload=args.payload,
        timetag_start=args.timetag_start,
        timetag_end=args.timetag_end,
    )
    print(json.dumps(results, indent=2))


def add_query_manifest_args(subparser: ArgumentParser) -> None:
    """Add query-manifest arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-manifest arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--payload",
        type=str,
        choices=[
            "mista",
            "embirs",
            "emacs",
            "pnac",
            "cnac",
            "irc",
            "reptile-3",
            "mac",
            "prb",
            "moc",
        ],
        help="Payload to match. 'moc' matches payload-less MOC manifests.",
    )
    subparser.add_argument(
        "--timetag-start",
        type=str,
        help="Only include files with timetag on or after this, in "
        "YYYYMMDDHHMM or YYYY-MM-DDTHH:MM:SS format.",
    )
    subparser.add_argument(
        "--timetag-end",
        type=str,
        help="Only include files with timetag on or before this, in "
        "YYYYMMDDHHMM or YYYY-MM-DDTHH:MM:SS format.",
    )
    subparser.set_defaults(func=_query_manifest_parser)


def _query_spice_parser(args: argparse.Namespace) -> None:
    """Query the EMA PDC spice table for files matching the given filters.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    results = ema_data_access.query_spice(
        file_name=args.file_name,
        file_root=args.file_root,
        min_date_j2000=args.min_date_j2000,
        max_date_j2000=args.max_date_j2000,
        min_date_datetime=args.min_date_datetime,
        max_date_datetime=args.max_date_datetime,
        delivery_date_start=args.delivery_date_start,
        delivery_date_end=args.delivery_date_end,
        od_number=args.od_number,
        version=args.version,
        limit=args.limit,
    )
    print(json.dumps(results, indent=2))


def add_query_spice_args(subparser: ArgumentParser) -> None:
    """Add query-spice arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the query-spice arguments to.
    """
    subparser.add_argument("--file-name", type=str, help="Exact file name to match.")
    subparser.add_argument(
        "--file-root", type=str, help="Root of the file tree to match."
    )
    subparser.add_argument(
        "--min-date-j2000",
        type=float,
        help="Minimum date to match, in J2000 format.",
    )
    subparser.add_argument(
        "--max-date-j2000",
        type=float,
        help="Maximum date to match, in J2000 format.",
    )
    subparser.add_argument(
        "--min-date-datetime",
        type=str,
        help="Minimum date to match, in YYYYMMDD or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--max-date-datetime",
        type=str,
        help="Maximum date to match, in YYYYMMDD or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--delivery-date-start",
        type=str,
        help="Only include files delivered on or after this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument(
        "--delivery-date-end",
        type=str,
        help="Only include files delivered on or before this, in YYYYMMDD "
        "or YYYY-MM-DD format.",
    )
    subparser.add_argument("--od-number", type=int, help="OD number to match.")
    subparser.add_argument("--version", type=int, help="File version to match.")
    subparser.add_argument(
        "--limit",
        type=int,
        help="Max number of rows to return. Defaults to 100 server-side.",
    )
    subparser.set_defaults(func=_query_spice_parser)


def _metakernel_parser(args: argparse.Namespace) -> None:
    """Build a SPICE metakernel for the given window.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    result = ema_data_access.metakernel(
        start_time=args.start_time,
        end_time=args.end_time,
        start_datetime=args.start_datetime,
        end_datetime=args.end_datetime,
        kernel_types=args.kernel_types,
        list_files=args.list_files,
        require_coverage=args.require_coverage,
        download_to=args.download_to,
        tm_name=args.tm_name,
    )
    if args.list_files:
        print(json.dumps(result, indent=2))
    elif args.download_to is not None:
        print(f"Saved metakernel and kernels to {result}")
    else:
        print(result)


def add_metakernel_args(subparser: ArgumentParser) -> None:
    """Add metakernel arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the metakernel arguments to.
    """
    start = subparser.add_mutually_exclusive_group(required=True)
    start.add_argument(
        "--start-time",
        type=float,
        help="Start of the coverage window, in seconds past J2000.",
    )
    start.add_argument(
        "--start-datetime",
        type=str,
        help="Start of the coverage window in UTC, in YYYYMMDD, YYYY-MM-DD, "
        "YYYYMMDDHHMM, or YYYY-MM-DDTHH:MM:SS format.",
    )
    end = subparser.add_mutually_exclusive_group(required=True)
    end.add_argument(
        "--end-time",
        type=float,
        help="End of the coverage window, in seconds past J2000.",
    )
    end.add_argument(
        "--end-datetime",
        type=str,
        help="End of the coverage window in UTC, in the same formats as "
        "--start-datetime.",
    )
    subparser.add_argument(
        "--kernel-types",
        type=str,
        help="Comma-separated kernel_type names to restrict the metakernel to.",
    )
    subparser.add_argument(
        "--list-files",
        action="store_true",
        help="Return the list of file names instead of metakernel text.",
    )
    subparser.add_argument(
        "--download-to",
        type=Path,
        help="Download the kernels into this directory and save the "
        "metakernel next to them, listing each kernel by its full path.",
    )
    subparser.add_argument(
        "--tm-name",
        type=str,
        help="File name for the saved metakernel (with --download-to). "
        "Defaults to ema_<start>_<end>.tm.",
    )
    subparser.add_argument(
        "--require-coverage",
        action="store_true",
        help="Error instead of returning a partial metakernel if the window "
        "isn't fully covered.",
    )
    subparser.set_defaults(func=_metakernel_parser)


def _upload_parser(args: argparse.Namespace) -> None:
    """Upload a file, or a directory of files, to the EMA PDC data archive.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    ema_data_access.upload(args.path)
    print(f"Uploaded {args.path}")


def add_upload_args(subparser: ArgumentParser) -> None:
    """Add upload arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the upload arguments to.
    """
    subparser.add_argument(
        "path",
        type=Path,
        help="A local file, or a directory whose files are all uploaded.",
    )
    subparser.set_defaults(func=_upload_parser)


def _download_parser(args: argparse.Namespace) -> None:
    """Download one or more files from the EMA PDC data archive.

    Parameters
    ----------
    args : argparse.Namespace
        An object containing the parsed arguments and their values.
    """
    for output_path in ema_data_access.download(
        args.file_names, destination=args.destination, zip_name=args.zip_name
    ):
        print(f"Downloaded {output_path}")


def add_download_args(subparser: ArgumentParser) -> None:
    """Add download arguments to a subparser.

    Parameters
    ----------
    subparser : argparse.ArgumentParser
        A subparser to add the download arguments to.
    """
    subparser.add_argument(
        "file_names",
        type=str,
        nargs="+",
        help="Exact name(s) of the file(s) to download.",
    )
    subparser.add_argument(
        "--destination",
        type=Path,
        default=Path("."),
        help="Directory to save the downloaded files to. "
        "Defaults to the current directory.",
    )
    subparser.add_argument(
        "--zip-name",
        type=str,
        help="Download the files as one zip archive with this name.",
    )
    subparser.set_defaults(func=_download_parser)


def main():
    """Parse the command line arguments.

    Run the command line interface to the EMA Data Access API.
    """
    parser = argparse.ArgumentParser(prog="ema-data-access")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {ema_data_access.__version__}",
        help="Show program's version number and exit.",
    )
    parser.add_argument("--url", type=str, required=False)
    parser.add_argument("--api-key", type=str, required=False)

    subparsers = parser.add_subparsers(required=True)

    query_ancillary_parser = subparsers.add_parser("query-ancillary")
    add_query_ancillary_args(query_ancillary_parser)

    query_housekeeping_parser = subparsers.add_parser("query-housekeeping")
    add_query_housekeeping_args(query_housekeeping_parser)

    query_science_parser = subparsers.add_parser("query-science")
    add_query_science_args(query_science_parser)

    query_calibration_parser = subparsers.add_parser("query-calibration")
    add_query_calibration_args(query_calibration_parser)

    query_mission_events_parser = subparsers.add_parser("query-mission-events")
    add_query_mission_events_args(query_mission_events_parser)

    query_manifest_parser = subparsers.add_parser("query-manifest")
    add_query_manifest_args(query_manifest_parser)

    query_spice_parser = subparsers.add_parser("query-spice")
    add_query_spice_args(query_spice_parser)

    metakernel_parser = subparsers.add_parser("metakernel")
    add_metakernel_args(metakernel_parser)

    upload_parser = subparsers.add_parser(
        "upload", description="Upload a file, or a directory of files."
    )
    add_upload_args(upload_parser)

    download_parser = subparsers.add_parser("download")
    add_download_args(download_parser)

    args = parser.parse_args()

    if args.url:
        ema_data_access.config["DATA_ACCESS_URL"] = args.url

    if args.api_key:
        ema_data_access.config["API_KEY"] = args.api_key

    try:
        args.func(args)
    except Exception as e:
        parser.exit(status=1, message=f"{e!r}\n")


if __name__ == "__main__":
    main()
