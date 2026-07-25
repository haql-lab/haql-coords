import math
import pytest

from haql_coords.survey import SurveyStation, SurveyPoint, minimum_curvature, vertical_section, dls
from haql_coords.utm import latlon_to_utm, utm_to_latlon


class TestMinimumCurvature:
    def test_vertical_well(self):
        stations = [
            SurveyStation(md=0, inc=0, azi=0),
            SurveyStation(md=1000, inc=0, azi=0),
            SurveyStation(md=2000, inc=0, azi=0),
        ]
        points = minimum_curvature(stations)

        assert len(points) == 3
        assert points[0].md == 0
        assert points[0].tvd == 0.0
        assert points[0].ns == 0.0
        assert points[0].ew == 0.0
        assert points[0].dls == 0.0

        assert points[1].md == 1000
        assert points[1].tvd == pytest.approx(1000.0, abs=0.01)
        assert points[1].ns == pytest.approx(0.0, abs=0.01)
        assert points[1].ew == pytest.approx(0.0, abs=0.01)
        assert points[1].dls == pytest.approx(0.0, abs=0.01)

        assert points[2].md == 2000
        assert points[2].tvd == pytest.approx(2000.0, abs=0.01)
        assert points[2].ns == pytest.approx(0.0, abs=0.01)
        assert points[2].ew == pytest.approx(0.0, abs=0.01)
        assert points[2].dls == pytest.approx(0.0, abs=0.01)

    def test_deviated_well(self):
        stations = [
            SurveyStation(md=0, inc=0, azi=0),
            SurveyStation(md=100, inc=30, azi=45),
        ]
        points = minimum_curvature(stations)

        assert len(points) == 2
        assert points[0].md == 0
        assert points[0].tvd == 0.0

        p1 = points[1]
        assert p1.md == 100
        assert p1.tvd == pytest.approx(95.4915, abs=0.01)
        assert p1.ns == pytest.approx(18.0899, abs=0.01)
        assert p1.ew == pytest.approx(18.0899, abs=0.01)
        assert p1.dls == pytest.approx(30.0, abs=0.01)

        vs = vertical_section(points, target_azi=45)
        assert vs[0] == pytest.approx(0.0, abs=0.01)
        assert vs[1] == pytest.approx(25.582, abs=0.01)

    def test_multiple_deviated_stations(self):
        stations = [
            SurveyStation(md=0, inc=0, azi=0),
            SurveyStation(md=500, inc=20, azi=30),
            SurveyStation(md=1000, inc=35, azi=50),
        ]
        points = minimum_curvature(stations)
        assert len(points) == 3

        assert points[2].md == 1000
        assert points[2].tvd == pytest.approx(933.04, abs=0.5)
        assert points[2].ns == pytest.approx(242.33, abs=0.5)
        assert points[2].ew == pytest.approx(196.98, abs=0.5)

    def test_inc_greater_than_90(self):
        stations = [
            SurveyStation(md=0, inc=0, azi=0),
            SurveyStation(md=100, inc=90, azi=0),
            SurveyStation(md=200, inc=100, azi=0),
        ]
        points = minimum_curvature(stations)
        assert len(points) == 3
        assert points[1].tvd == pytest.approx(63.66, abs=0.01)
        assert points[2].tvd < points[1].tvd

    def test_empty_stations(self):
        assert minimum_curvature([]) == []

    def test_single_station(self):
        stations = [SurveyStation(md=500, inc=30, azi=45)]
        points = minimum_curvature(stations)
        assert len(points) == 1
        assert points[0].md == 500
        assert points[0].tvd == 0.0
        assert points[0].ns == 0.0
        assert points[0].ew == 0.0


class TestDLS:
    def test_zero_dls(self):
        assert dls(0, 0, 0, 0) == pytest.approx(0.0)
        assert dls(30, 45, 30, 45) == pytest.approx(0.0)

    def test_known_dls(self):
        assert dls(0, 0, 30, 45) == pytest.approx(30.0, abs=0.001)

    def test_build_rate(self):
        result = dls(10, 0, 10, 90)
        expected = math.degrees(math.acos(
            math.cos(math.radians(10)) ** 2
        ))
        assert result == pytest.approx(expected, abs=0.001)


class TestVerticalSection:
    def test_vertical_section_values(self):
        points = [
            SurveyPoint(md=0, tvd=0, ns=0, ew=0, dls=0, vs=0),
            SurveyPoint(md=100, tvd=95.49, ns=18.09, ew=18.09, dls=30, vs=0),
        ]
        vs = vertical_section(points, target_azi=45)
        assert vs[0] == pytest.approx(0.0, abs=0.01)
        assert vs[1] == pytest.approx(25.58, abs=0.01)

    def test_empty_points(self):
        assert vertical_section([], 45) == []


class TestUTM:
    def test_houston_roundtrip(self):
        lat, lon = 29.76, -95.37
        easting, northing, zone, hemi = latlon_to_utm(lat, lon)
        lat2, lon2 = utm_to_latlon(easting, northing, zone, hemi == 'N')
        assert lat2 == pytest.approx(lat, abs=1e-4)
        assert lon2 == pytest.approx(lon, abs=1e-4)

    def test_london_roundtrip(self):
        lat, lon = 51.51, -0.13
        easting, northing, zone, hemi = latlon_to_utm(lat, lon)
        lat2, lon2 = utm_to_latlon(easting, northing, zone, hemi == 'N')
        assert lat2 == pytest.approx(lat, abs=1e-4)
        assert lon2 == pytest.approx(lon, abs=1e-4)

    def test_southern_hemisphere_roundtrip(self):
        lat, lon = -33.87, 151.21
        easting, northing, zone, hemi = latlon_to_utm(lat, lon)
        assert hemi == 'S'
        lat2, lon2 = utm_to_latlon(easting, northing, zone, hemi == 'N')
        assert lat2 == pytest.approx(lat, abs=1e-4)
        assert lon2 == pytest.approx(lon, abs=1e-4)

    def test_zone_calculation(self):
        _, _, zone, _ = latlon_to_utm(29.76, -95.37)
        assert zone == 15

        _, _, zone, _ = latlon_to_utm(51.51, -0.13)
        assert zone == 30

    def test_utm_edge_cases(self):
        easting, northing, zone, hemi = latlon_to_utm(0, 0)
        assert zone == 31
        lat2, lon2 = utm_to_latlon(easting, northing, zone, hemi == 'N')
        assert lat2 == pytest.approx(0, abs=1e-4)
        assert lon2 == pytest.approx(0, abs=1e-4)