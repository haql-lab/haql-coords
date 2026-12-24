import json
import math

import pytest

from haql_coords.survey import (
    DEFAULT_DLS_LIMIT,
    SurveyFinding,
    SurveyPoint,
    SurveyStation,
    check_survey,
    dls,
    minimum_curvature,
    survey_certificate,
    vertical_section,
)
from haql_coords.utm import latlon_to_utm, utm_to_latlon


def _smooth():
    return [
        SurveyStation(md=0, inc=0, azi=0),
        SurveyStation(md=1000, inc=0, azi=0),
        SurveyStation(md=2000, inc=0, azi=0),
    ]


def _kink():
    return [
        SurveyStation(md=0, inc=0, azi=0),
        SurveyStation(md=100, inc=0, azi=0),
        SurveyStation(md=200, inc=45, azi=180),
    ]


def _dirty():
    return [
        SurveyStation(md=0, inc=-5, azi=0),
        SurveyStation(md=0, inc=30, azi=60),
        SurveyStation(md=500, inc=95, azi=400),
    ]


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


class TestUTMReference:
    """Checks against published NGS datasheet UTM coordinates and EPSG CRS.

    Datasheets (downloaded from https://geodesy.noaa.gov/cgi-bin/ds_mark.prl):
      GN0466 (PEDERNAL, NAD 83(1992)): 36 09 47.71930 N, 106 30 13.81906 W,
             UTM zone 13N = E 364,737.746 m, N 4,003,103.717 m.
      LX4113 (BUTTERMILK, NAD 83(1996)): 41 06 36.37123 N, 73 48 37.47542 W,
             UTM zone 18N = E 599,880.669 m, N 4,551,661.476 m.
    EPSG:32631/32632/32633/32635/32637 values were computed with PROJ 9.8.1
    using the EPSG registry definitions for the UTM zones.
    """

    def test_ngs_gn0466(self):
        lat = 36 + 9 / 60 + 47.71930 / 3600
        lon = -(106 + 30 / 60 + 13.81906 / 3600)
        e, n, zone, hemi = latlon_to_utm(lat, lon)
        assert zone == 13 and hemi == "N"
        assert e == pytest.approx(364737.746, abs=0.01)
        assert n == pytest.approx(4003103.717, abs=0.01)
        lat2, lon2 = utm_to_latlon(364737.746, 4003103.717, 13, True)
        assert lat2 == pytest.approx(lat, abs=1e-7)
        assert lon2 == pytest.approx(lon, abs=1e-7)

    def test_ngs_lx4113(self):
        lat = 41 + 6 / 60 + 36.37123 / 3600
        lon = -(73 + 48 / 60 + 37.47542 / 3600)
        e, n, zone, hemi = latlon_to_utm(lat, lon)
        assert zone == 18 and hemi == "N"
        assert e == pytest.approx(599880.669, abs=0.01)
        assert n == pytest.approx(4551661.476, abs=0.01)
        lat2, lon2 = utm_to_latlon(599880.669, 4551661.476, 18, True)
        assert lat2 == pytest.approx(lat, abs=1e-7)
        assert lon2 == pytest.approx(lon, abs=1e-7)

    def test_norway_zone_32_exception(self):
        e, n, zone, hemi = latlon_to_utm(60.0, 5.0)
        assert zone == 32 and hemi == "N"
        assert e == pytest.approx(276979.926, abs=0.01)  # EPSG:32632
        assert n == pytest.approx(6658157.202, abs=0.01)
        lat2, lon2 = utm_to_latlon(e, n, zone, True)
        assert lat2 == pytest.approx(60.0, abs=1e-6)
        assert lon2 == pytest.approx(5.0, abs=1e-6)

    def test_svalbard_zone_exceptions(self):
        # EPSG:32631/32633/32635/32637 at 78 N
        cases = [
            (8.9, 31, 636716.846, 8665261.550),
            (9.0, 33, 360973.604, 8665496.996),
            (21.0, 35, 360973.604, 8665496.996),
            (33.0, 37, 360973.604, 8665496.996),
            (41.9, 37, 567282.209, 8660035.493),
        ]
        for lon, expected_zone, expected_e, expected_n in cases:
            e, n, zone, hemi = latlon_to_utm(78.0, lon)
            assert zone == expected_zone and hemi == "N"
            assert e == pytest.approx(expected_e, abs=0.01)
            assert n == pytest.approx(expected_n, abs=0.01)

class TestCheckSurvey:
    def test_clean_survey_has_no_findings(self):
        assert check_survey(_smooth()) == []

    def test_dls_limit_flags_hot_segment(self):
        ids = [f.check_id for f in check_survey(_kink(), dls_limit=2.0)]
        assert "DLS_LIMIT" in ids

    def test_every_rule_has_stable_id_and_message(self):
        findings = check_survey(_dirty())
        ids = sorted({f.check_id for f in findings})
        assert "DEPTH_ORDER" in ids
        assert "INCLINATION_RANGE" in ids
        assert "AZIMUTH_RANGE" in ids
        for f in findings:
            assert isinstance(f, SurveyFinding)
            assert f.message

    def test_dls_finding_carries_value_and_limit(self):
        hot = [f for f in check_survey(_kink(), dls_limit=2.0)
               if f.check_id == "DLS_LIMIT"]
        assert hot
        assert hot[0].limit == 2.0
        assert hot[0].value > 2.0

    def test_high_limit_passes_again(self):
        assert check_survey(_kink(), dls_limit=99.0) == []

    def test_default_limit_is_defined(self):
        assert DEFAULT_DLS_LIMIT == 2.0


class TestSurveyCertificate:
    def test_certificate_shape(self):
        cert = survey_certificate(_smooth(), well="W-1", source="demo")
        assert cert["kind"] == "haql.survey_certificate.v1"
        assert cert["well"] == "W-1"
        assert cert["source"] == "demo"
        assert cert["method"] == "minimum curvature"
        assert cert["md_last"] == 2000.0
        assert cert["tvd_final"] == pytest.approx(2000.0, abs=0.01)
        assert cert["closure_ft"] == pytest.approx(0.0, abs=0.01)
        assert cert["qc_findings"] == 0
        assert len(cert["checksum"]) == 64

    def test_certificate_deterministic_and_checksum_tamper_sensitive(self):
        c1 = survey_certificate(_smooth(), well="W-1")
        c2 = survey_certificate(_smooth(), well="W-1")
        assert c1 == c2
        assert json.dumps(c1, sort_keys=True) == json.dumps(c2, sort_keys=True)

        tampered = _smooth()
        tampered[1] = SurveyStation(md=999, inc=0, azi=0)
        c3 = survey_certificate(tampered, well="W-1")
        assert c3["checksum"] != c1["checksum"]

    def test_certificate_records_qc_findings(self):
        cert = survey_certificate(_dirty())
        assert cert["qc_findings"] > 0
        assert cert["md_last"] == 500.0
        assert cert["closure_ft"] > 0.0

    def test_kinked_well_reports_dls_max_and_over_count(self):
        cert = survey_certificate(_kink())
        assert cert["dls_segments_over_check"] == 1
        assert cert["dls_max_deg_per_100ft"] > DEFAULT_DLS_LIMIT

    def test_empty_input_returns_null_cert(self):
        cert = survey_certificate([])
        assert cert["md_last"] is None
        assert cert["tvd_final"] is None
        assert cert["qc_findings"] == 0