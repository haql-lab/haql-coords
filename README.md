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
# → (274326.50, 3294317.83, 15, 'N')

# UTM → Lat/Lon
lat, lon = utm_to_latlon(easting=274326.50, northing=3294317.83,
                         zone=15, northern=True)
# → (29.76, -95.37)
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
Convert WGS84 latitude/longitude to UTM coordinates.

### `utm_to_latlon(easting, northing, zone, northern) → (lat, lon)`
Convert UTM back to WGS84 latitude/longitude.

## Testing

```bash
pytest tests/
```

## License

MIT