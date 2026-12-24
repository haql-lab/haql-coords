# haql-coords

Zero-dependency coordinate and well survey calculation library for oil & gas.

Part of the [haql](https://github.com/anomalyco/haql) reservoir simulation ecosystem.

## Installation

```bash
pip install haql-coords
```

No external dependencies — pure Python, standard library only.

## Usage

### Well Survey — Minimum Curvature

```python
from haql_coords import SurveyStation, minimum_curvature, vertical_section, dls

stations = [
    SurveyStation(md=0, inc=0, azi=0),
    SurveyStation(md=500, inc=20, azi=30),
    SurveyStation(md=1000, inc=35, azi=50),
]

points = minimum_curvature(stations)
for p in points:
    print(f"MD={p.md:.1f}  TVD={p.tvd:.2f}  "
          f"NS={p.ns:.2f}  EW={p.ew:.2f}  DLS={p.dls:.2f}")

# Vertical section along a target azimuth
vs = vertical_section(points, target_azi=45)
```

### Dog-Leg Severity

```python
angle = dls(inc1=10, azi1=0, inc2=20, azi2=45)
print(f"Dog-leg: {angle:.2f}°")
```

### UTM / LatLon Conversion

```python
from haql_coords import latlon_to_utm, utm_to_latlon

# Lat/Lon → UTM
easting, northing, zone, hemi = latlon_to_utm(lat=29.76, lon=-95.37)
# → (270837.58, 3294545.31, 15, 'N')

# UTM → Lat/Lon
lat, lon = utm_to_latlon(easting=270837.58, northing=3294545.31,
                         zone=15, northern=True)
# → (29.76, -95.37)
```

### Survey QC — catch hot doglegs before the directional plan shows a dog

Anyone can compute one segment's DLS. `check_survey()` audits the *whole*
station list with stable, machine-consumable rule ids: depth ordering,
inclination/azimuth ranges, and dog-leg severity against a configurable
drilling limit (default 2.0°/100 ft).

```python
from haql_coords import check_survey, SurveyStation

stations = [
    SurveyStation(md=0, inc=0, azi=0),
    SurveyStation(md=100, inc=0, azi=0),
    SurveyStation(md=200, inc=45, azi=180),   # hot dogleg
]
for f in check_survey(stations):
    # f.md, f.check_id="DLS_LIMIT", f.value=..., f.limit=2.0
    print(f.check_id, f.md, f.message)
```

### As-drilled survey certificate — provable, byte-for-byte

`survey_certificate()` closes the loop on a real well: it recomputes the
minimum-curvature path and emits a deterministic certificate containing
final TVD, horizontal closure (ft), max DLS, over-limit segment count, and
a sha256 checksum over the canonicalised station list. Same stations in →
byte-identical certificate out; change any station → the checksum changes.
Certify to a regulator what you actually drilled vs. what you planned.

```python
from haql_coords import survey_certificate

cert = survey_certificate(stations, well="W-1", source="as-drilled")
# {
#   "kind": "haql.survey_certificate.v1",
#   "well": "W-1", "method": "minimum curvature",
#   "md_last": 200.0, "tvd_final": ..., "closure_ft": ...,
#   "dls_max_deg_per_100ft": ..., "dls_segments_over_check": 1,
#   "qc_findings": 1, "checksum": "<64 hex>",
# }
```

## API Reference

### `SurveyStation`
| Field | Type | Description |
|-------|------|-------------|
| `md` | float | Measured depth (ft or m) |
| `inc` | float | Inclination (degrees) |
| `azi` | float | Azimuth (degrees, 0–360) |

### `SurveyPoint`
| Field | Type | Description |
|-------|------|-------------|
| `md` | float | Measured depth |
| `tvd` | float | True vertical depth |
| `ns` | float | North–South displacement |
| `ew` | float | East–West displacement |
| `dls` | float | Dog-leg severity (deg/100ft) |
| `vs` | float | Vertical section |

### `minimum_curvature(stations)`
Compute well path from survey stations using the industry-standard minimum curvature method (SPE 8423).

### `dls(inc1, azi1, inc2, azi2)`
Dog-leg angle in degrees between two survey stations.

### `vertical_section(points, target_azi)`
Project horizontal displacement onto a target azimuth line.

### `latlon_to_utm(lat, lon) → (easting, northing, zone, hemisphere)`
Convert WGS84 latitude/longitude to UTM coordinates. Includes the standard
UTM zone exceptions for Norway (zone 32V) and Svalbard (31X/33X/35X/37X).

### `utm_to_latlon(easting, northing, zone, northern) → (lat, lon)`
Convert UTM back to WGS84 latitude/longitude.

### `check_survey(stations, dls_limit=2.0) → list[SurveyFinding]`
QC the station list: `DEPTH_ORDER`, `INCLINATION_RANGE`, `AZIMUTH_RANGE`,
`DLS_LIMIT`. Each finding has `md`, `check_id`, `message`, `value`, `limit`.

### `survey_certificate(stations, *, well="", source="") → dict`
Deterministic as-drilled certificate (final TVD, closure, max DLS,
over-limit count, canonical sha256 checksum). Same input ⇒ identical output.

## Testing

```bash
pytest tests/        # 27 tests
```

## License

MIT