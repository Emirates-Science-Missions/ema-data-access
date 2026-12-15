# ema-data-access

Lightweight Python tools to query and access EMA data.

Using IDL instead of Python? See the [IDL guide](https://github.com/Emirates-Science-Missions/ema-data-access/blob/main/IDL.md).

## Setup

### Python environment (Poetry)

1. [Install Poetry](https://python-poetry.org/docs/#installation) if you don't have it:
   ```
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. Create a virtual environment in the project directory:
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```
   poetry install --extras "dev test"
   ```

4. Install pre-commit hooks:
   ```
   poetry run pre-commit install
   ```

### Python environment (pip)

1. Create a virtual environment in the project directory:
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install the package, with the `dev`/`test` extras, from this checkout:
   ```
   pip install -e ".[dev,test]"
   ```

3. Install pre-commit hooks:
   ```
   pre-commit install
   ```

## File naming conventions

Every file in the EMA archive must match one of the naming conventions
below.

`<payload>` depends on the convention: L0 science and housekeeping names use
`mista`, `embirs`, `emacs`, `rept`, `gnc`, `prb`, `mac`; upper-level (L1a+) science,
calibration, and manifest names use `mista`, `embirs`, `emacs`, `pnac`, `cnac`, `irc`,
`reptile-3`, `mac`, `prb` (manifests also allow `moc`). `<source>` is one of `flight`, `softsim`, `flatsat`. `<data_level>` is
one of `l0`, `l1`, `l1a`, `l1b`, `l2`, `l2a`, `l2b`, `l3`, `ql`.

| Table | Convention |
| --- | --- |
| `ancillary` | `ema_l1_anc_sc_<apid>_<YYYYMMDD>.csv` |
| `manifest` | `<payload>_manifest_<YYYYMMDDHHMM>.txt`, or `moc_manifest_<YYYYMMDDHHMM>.txt` for a payload-less MOC manifest |
| `housekeeping` | `ema_l0_hsk_<payload>_<source>_<YYYYMMDD>.pkts` |
| `science` (L0) | `ema_l0_sci_<payload>_<source>_<YYYYMMDD>.pkts` |
| `science` (L1a+) | `ema_<payload>_<data_level>_<start>_[<target>-<mode>-]<descriptor>_orbit<NNN>_<pred_rec>_v<NN>-<NN>.<ext>`, where `<start>` is `YYYYMMDD` or `YYYYMMDDtHHMMSS`, the descriptor is required, `<target>-<mode>-` is optional (but both or neither): `<target>` is `a1`–`a6`, `a7iso`, `a7pso`, or `c<N>` (cruise) and `<mode>` is one of `sci`, `icu`, `sky`, `flt`, `drk`, `cal`, `orbit<NNN>` is the three-digit orbit number (`orbit000` until Justitia), `<pred_rec>` is `p` (predicted), `r` (reconstructed), or `na` (no ephemeris used), `v<NN>-<NN>` is the two-digit major and minor version, both required, and `<ext>` is one of `fits`, `png`, `cdf`, `ascii`, `csv` (e.g. `ema_embirs_l1a_20321207t122030_mode-descriptor_orbit000_p_v02-01.fits`, `ema_mista_l1a_20321207t122030_a1-sci-spectra_orbit003_r_v01-00.fits`) |
| `calibration` | `ema_cal_<payload>_<descriptor>_<start>_v<NN>-<NN>.<ext>`, for scientist-supplied calibration and reference files, where the descriptor is required, `<start>` is `YYYYMMDD` or `YYYYMMDDtHHMMSS` (the date the file applies from), `v<NN>-<NN>` is the two-digit major and minor version, both required, and `<ext>` is one of `csv`, `fits`, `cdf`, `txt`, `ascii`, `json` (e.g. `ema_cal_mista_dark-frame_20240101_v01-00.fits`) |
| `mission_events` | `ema_mission_events_<start_date:YYYYMMDD>_<end_date:YYYYMMDD>.xml` |

### SPICE kernel naming conventions

SPICE kernels follow NAIF conventions rather than the `ema_l*_*` pattern above.
`<start_date>`/`<end_date>` are `YYYYMMDD`. `<version>` is free-form
alphanumeric (e.g. `v001`) for the first three conventions below, and
digits-only for the rest.

| Convention | Pattern | Example |
| --- | --- | --- |
| Spacecraft ephemeris | `ema_<type>_<start_date>_<end_date>_<version>.bsp`, `<type>` one of `pred`, `recon`, `ref` | `ema_recon_20240101_20240201_v001.bsp` |
| Attitude | `ema_<type>_<start_date>_<end_date>_<version>.bc`, `<type>` one of `rck`, `pck` | `ema_rck_20240101_20240201_v001.bc` |
| Body ephemeris | `ema_<body>_<version>.bsp`, `<body>` one of `sun`, `venus`, `earth`, `mars`, `wes`, `chi`, `roc`, `va28`, `rc76`, `sg6`, `jus` | `ema_sun_v001.bsp` |
| Planetary ephemeris | `<type><version>.bsp`, `<type>` one of `de`, `mar` | `de440.bsp` |
| Leapseconds | `naif<version>.tls` | `naif0012.tls` |
| Planetary constants | `pck<version>.tpc` or `.bpc` | `pck00011.tpc` |
| Spacecraft clock / frames | `ema_<type>_<version>.tsc` or `.tf`, `<type>` one of `sclk`, `fk` | `ema_sclk_0012.tsc` |

## Command Line Utility

Date filters such as `--timetag-end` are exact points in time, and a date
without a time means midnight at the start of that day. For example,
`--timetag-end 20240131` leaves out files stamped later on January 31st (such
as `...20240131t120000...`). To include the whole day, pass the next day
(`--timetag-end 20240201`) or an explicit time (`--timetag-end 2024-01-31T23:59:59`).

### Query the ancillary table

Query the ancillary table for files matching a set of filters. An API key is
optional — without one, only `released` files are returned.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> query-ancillary --apid 1234 --file-extension csv
```

or with CLI flags

```bash
$ ema-data-access --url <url> --api-key <your-api-key> query-ancillary --apid 1234 --file-extension csv
```

Other available filters: `--file-name`, `--timetag-start`, `--timetag-end`,
`--version`, `--md5checksum`. Results are returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl -H "x-api-key: $EMA_API_KEY" "<url>/query_ancillary?apid=1234&file_extension=csv"
```

### Query the housekeeping table

Query the housekeeping table for files matching a set of filters. An API key
is optional. Without one, only `released` files are returned.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> query-housekeeping --payload mista
```

Pass `--testing` to return only files from ground testing (the `softsim` and
`flatsat` sources), or `--no-testing` to return only flight files. Without
either flag, both are returned. `query-science` takes the same flags. L1a+
science files have no source and always count as flight files.

Other available filters: `--file-name`, `--timetag-start`, `--timetag-end`,
`--version`, `--md5checksum`. Results are returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl -H "x-api-key: $EMA_API_KEY" "<url>/query_housekeeping?payload=mista"
```

### Query the science table

Query the science table for files matching a set of filters. An API key is
optional. Without one, only `released` files are returned.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> query-science --payload embirs --data-level l1a
```

Other available filters: `--file-name`, `--timetag-start`, `--timetag-end`,
`--descriptor`, `--pred-rec`, `--file-extension`, `--major-version`,
`--minor-version`, `--md5checksum`. Results are returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl -H "x-api-key: $EMA_API_KEY" "<url>/query_science?payload=embirs&data_level=l1a"
```

### Query the calibration table

Query the calibration table for scientist-supplied calibration/reference
files matching a set of filters. An API key is optional. Without one, only
`released` files are returned.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> query-calibration --payload mista --descriptor dark-frame
```

Other available filters: `--file-name`, `--timetag-start`, `--timetag-end`,
`--file-extension`, `--major-version`, `--minor-version`, `--md5checksum`,
`--limit`. The timetag is the date the calibration applies from. Results are
returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl -H "x-api-key: $EMA_API_KEY" "<url>/query_calibration?payload=mista&descriptor=dark-frame"
```

### Query the mission events table

Query the mission_events table for event files matching a set of filters. An
API key is optional. Without one, only `released` files are returned.

Events span a date range, so `--start-date` and `--end-date` define a query
window and any event whose own range overlaps that window is returned.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> query-mission-events --start-date 20240101 --end-date 20240110
```

Other available filters: `--file-name`, `--version`, `--md5checksum`,
`--event-type`, `--event-source`, `--label`, `--details`.
Results are returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl -H "x-api-key: $EMA_API_KEY" "<url>/query_mission_events?start_date=20240101&end_date=20240110"
```

### Query the manifest table

Query the manifest table for files matching a set of filters. Manifest rows
are public, so no API key is required.

```bash
$ ema-data-access --url <url> query-manifest --payload embirs
```

Other available filters: `--file-name`, `--timetag-start`, `--timetag-end`.
Results are returned as JSON.

`--payload moc` matches MOC manifests, which have no payload of their own
(`moc_manifest_<YYYYMMDDHHMM>.txt`).

Under the hood, this is equivalent to:

```bash
$ curl "<url>/query_manifest?payload=embirs"
```

### Query the spice table

Query the spice table for kernel files matching a set of filters. An API key
is optional, but not needed in practice — SPICE kernels are always
`released`.

```bash
$ ema-data-access --url <url> query-spice --file-root naif
```

Other available filters: `--file-name`, `--min-date-j2000`,
`--max-date-j2000`, `--min-date-datetime`, `--max-date-datetime`,
`--delivery-date-start`, `--delivery-date-end`, `--od-number`, `--version`,
`--limit`. Results are returned as JSON.

Under the hood, this is equivalent to:

```bash
$ curl "<url>/query_spice?file_root=naif"
```

### Build a SPICE metakernel

Build a metakernel covering a time window. Give each end of the window
either in seconds past J2000 (`--start-time`/`--end-time`) or as a UTC
date/time (`--start-datetime`/`--end-datetime`, in YYYYMMDD, YYYY-MM-DD,
YYYYMMDDHHMM, or YYYY-MM-DDTHH:MM:SS format). Datetimes are converted to
seconds past J2000 server-side, using the same leapseconds kernel the PDC
indexes SPICE files with.

```bash
$ ema-data-access --url <url> metakernel --start-time 0 --end-time 100000 > mission.tm
$ ema-data-access --url <url> metakernel --start-datetime 2026-01-01 --end-datetime 2026-02-01 > mission.tm
```

Other available options: `--kernel-types` (comma-separated `kernel_type`
names, e.g. `ephem_reconstructed,ephem_predicted`) to restrict which kernels
are included, `--list-files` to get the file names instead of metakernel
text, and `--require-coverage` to error instead of returning a partial
metakernel if the window isn't fully covered.

Under the hood, this is equivalent to:

```bash
$ curl "<url>/metakernel?start_time=0&end_time=100000" -o mission.tm
$ curl "<url>/metakernel?start_datetime=2026-01-01&end_datetime=2026-02-01" -o mission.tm
```

### Download the kernels and furnish the metakernel

Use `--download-to` to download every kernel the metakernel lists into a
directory and save the metakernel next to them. The metakernel lists each
kernel by its full path, so it can be furnished from any working directory.
It's named `ema_<start>_<end>.tm` after the window (e.g.
`ema_20260101_20260201.tm`) unless you pass `--tm-name`. SPICE kernels are
always released, so no API key is required.

```bash
$ ema-data-access --url <url> metakernel --start-datetime 2026-01-01 --end-datetime 2026-02-01 --download-to kernels
```

Or from Python, then furnish it with
[SpiceyPy](https://github.com/AndrewAnnex/SpiceyPy):

```python
import ema_data_access
import spiceypy

tm_path = ema_data_access.metakernel(
    start_datetime="2026-01-01", end_datetime="2026-02-01", download_to="kernels"
)
spiceypy.furnsh(str(tm_path))
```

If any kernel can't be downloaded, the rest are still saved but the
metakernel isn't, and an error lists what's missing.

Without `--download-to`, the metakernel lists bare file names, which SPICE
looks for in the current working directory — not the metakernel's
directory. Either furnish it from the directory holding the kernels, or
pass `base_path` to the API with that directory so each entry is a full
path:

```bash
$ curl "<url>/metakernel?start_datetime=2026-01-01&end_datetime=2026-02-01&base_path=/home/me/kernels" -o mission.tm
```

Entries longer than SPICE's 80-character limit are split across lines with
SPICE's `+` continuation, so long paths are fine.

### Upload files

Upload a single local file, or every file in a directory, to the EMA data
archive. File names must match a known EMA naming convention, and uploading
requires an API key with developer-level access — request one from the EMA
PDC team.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> upload path/to/ema_l1_anc_sc_1234_20240101.csv
```

or with CLI flags

```bash
$ ema-data-access --url <url> --api-key <your-api-key> upload path/to/dir
```

A directory's files can be any mix of types. Subdirectories and hidden files
are skipped, and rejected files are listed in an error after the rest upload.

Under the hood, this requests presigned upload URLs and then PUTs each file,
equivalent to:

```bash
$ RESPONSE=$(curl -s -X POST -H "x-api-key: $EMA_API_KEY" -H "Content-Type: application/json" \
    -d '{"filenames": ["ema_l1_anc_sc_1234_20240101.csv"]}' <url>/upload)
$ UPLOAD_URL=$(echo "$RESPONSE" | python3 -c "import json,sys; print(json.load(sys.stdin)['results'][0]['upload_url'])")
$ curl -X PUT -H "Content-Type:" -T path/to/ema_l1_anc_sc_1234_20240101.csv "$UPLOAD_URL"
```

The `-H "Content-Type:"` (empty) is required — the presigned URL isn't signed with a
content-type, and curl's guessed one will cause a signature mismatch against S3.

### Download files

Download one or more files from the EMA data archive by name. Unreleased files require
an API key with at least team-level access.

```bash
$ EMA_API_KEY=<your-api-key> ema-data-access --url <url> download ema_l1_anc_sc_1234_20240101.csv
```

or with CLI flags

```bash
$ ema-data-access --url <url> --api-key <your-api-key> download ema_l1_anc_sc_1234_20240101.csv
```

By default, files are saved in the current directory. Pass `--destination`
to save them in another directory:

```bash
$ ema-data-access --url <url> download naif0012.tls de440.bsp --destination path/to/dir
```

Under the hood, this requests presigned
download URLs for all the files in one call, then downloads each one:

```bash
$ curl -X POST -H "x-api-key: $EMA_API_KEY" -H "Content-Type: application/json" \
    -d '{"filenames": ["naif0012.tls", "de440.bsp"]}' "<url>/download"
```

Each entry in the returned `results` has a `download_url`. Fetch each one
without the API key; the presigned URL carries its own authorization:

```bash
$ curl -o naif0012.tls "<download_url>"
```

To get the files as one zip file instead, add `--zip-name`:

```bash
$ ema-data-access --url <url> download naif0012.tls de440.bsp --zip-name kernels.zip
```

## Importing as a package

```python
import ema_data_access

ema_data_access.config["DATA_ACCESS_URL"] = "<url>"
ema_data_access.config["API_KEY"] = "<your-api-key>"

results = ema_data_access.query_ancillary(apid=1234, file_extension="csv")

results = ema_data_access.query_housekeeping(payload="mista")

# Only ground-testing (softsim/flatsat) files; testing=False for flight only.
results = ema_data_access.query_housekeeping(payload="mista", testing=True)

results = ema_data_access.query_science(payload="embirs", data_level="l1a")

results = ema_data_access.query_calibration(payload="mista", descriptor="dark-frame")

results = ema_data_access.query_mission_events(
    start_date="20240101", end_date="20240110"
)

results = ema_data_access.query_manifest(payload="embirs")

results = ema_data_access.query_spice(file_root="naif")

ema_data_access.upload("path/to/ema_l1_anc_sc_1234_20240101.csv")

ema_data_access.download(["naif0012.tls", "de440.bsp"], destination="path/to/dir")
```

## Running tests

```
pytest
```
