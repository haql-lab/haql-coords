import math

A = 6378137.0
F = 1 / 298.257223563
B = A * (1 - F)
E2 = 2 * F - F ** 2
E4 = E2 * E2
E6 = E4 * E2
E_P2 = E2 / (1 - E2)

K0 = 0.9996

A0 = 1 - E2 / 4 - 3 * E4 / 64 - 5 * E6 / 256
A2 = (3 / 8) * (E2 + E4 / 4 + 15 * E6 / 128)
A4 = (15 / 256) * (E4 + 3 * E6 / 4)
A6 = (35 / 3072) * E6


def _meridian_dist(lat):
    return A * (A0 * lat - A2 * math.sin(2 * lat)
                + A4 * math.sin(4 * lat) - A6 * math.sin(6 * lat))


def latlon_to_utm(lat, lon):
    zone = math.floor((lon + 180) / 6) + 1
    zone = max(1, min(60, zone))

    # UTM standard zone exceptions (NGA/Snyder): zone 32V in southwestern
    # Norway, and zones 31X/33X/35X/37X across Svalbard.
    if 56.0 <= lat < 64.0 and 3.0 <= lon < 12.0:
        zone = 32
    elif 72.0 <= lat <= 84.0 and 0.0 <= lon < 42.0:
        if lon < 9.0:
            zone = 31
        elif lon < 21.0:
            zone = 33
        elif lon < 33.0:
            zone = 35
        else:
            zone = 37

    lon0 = math.radians(-177 + (zone - 1) * 6)
    lat_r = math.radians(lat)
    lon_r = math.radians(lon)

    sin_lat = math.sin(lat_r)
    cos_lat = math.cos(lat_r)
    tan_lat = math.tan(lat_r)

    N = A / math.sqrt(1 - E2 * sin_lat ** 2)
    T = tan_lat ** 2
    C = E_P2 * cos_lat ** 2
    dl = lon_r - lon0
    A_val = dl * cos_lat

    M = _meridian_dist(lat_r)

    x = K0 * N * (A_val + (1 - T + C) * A_val ** 3 / 6
                  + (5 - 18 * T + T ** 2 + 72 * C - 58 * E_P2) * A_val ** 5 / 120)
    easting = x + 500000.0

    y = K0 * (M + N * tan_lat * (A_val ** 2 / 2
                                  + (5 - T + 9 * C + 4 * C ** 2) * A_val ** 4 / 24
                                  + (61 - 58 * T + T ** 2 + 600 * C - 330 * E_P2)
                                    * A_val ** 6 / 720))

    if lat < 0:
        northing = y + 10000000.0
        hemisphere = 'S'
    else:
        northing = y
        hemisphere = 'N'

    return easting, northing, int(zone), hemisphere


def utm_to_latlon(easting, northing, zone, northern):
    lon0 = math.radians(-177 + (zone - 1) * 6)
    x = easting - 500000.0
    y = northing if northern else northing - 10000000.0

    M = y / K0

    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))
    mu = M / (A * A0)
    lat1 = (mu
            + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
            + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))

    sin_lat1 = math.sin(lat1)
    cos_lat1 = math.cos(lat1)
    tan_lat1 = math.tan(lat1)

    N1 = A / math.sqrt(1 - E2 * sin_lat1 ** 2)
    R1 = A * (1 - E2) / (1 - E2 * sin_lat1 ** 2) ** 1.5
    C1 = E_P2 * cos_lat1 ** 2
    T1 = tan_lat1 ** 2
    D = x / (N1 * K0)

    lat = (lat1
           - (N1 * tan_lat1 / R1) * (D ** 2 / 2
                                       - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2
                                          - 9 * E_P2) * D ** 4 / 24
                                       + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2
                                          - 252 * E_P2 - 3 * C1 ** 2) * D ** 6 / 720))
    lon = lon0 + ((D - (1 + 2 * T1 + C1) * D ** 3 / 6
                   + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2
                      + 8 * E_P2 + 24 * T1 ** 2) * D ** 5 / 120) / cos_lat1)

    return math.degrees(lat), math.degrees(lon)