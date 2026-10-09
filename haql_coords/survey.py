import hashlib
import json
import math
from dataclasses import dataclass
from typing import Optional


@dataclass
class SurveyStation:
    md: float
    inc: float
    azi: float


@dataclass
class SurveyPoint:
    md: float
    tvd: float
    ns: float
    ew: float
    dls: float
    vs: float


@dataclass
class SurveyFinding:
    md: float
    check_id: str
    message: str
    value: Optional[float] = None
    limit: Optional[float] = None


DEFAULT_DLS_LIMIT = 2.0  # deg/100 ft, typical steering limit


def check_survey(stations, dls_limit=DEFAULT_DLS_LIMIT):
    """Run QC rules over a station list and return SurveyFinding items.

    Rules (each with a stable check_id so output is machine-consumable):

    - DEPTH_ORDER: measured depth must strictly increase between stations.
    - INCLINATION_RANGE: inclination in [0, 180) degrees.
    - AZIMUTH_RANGE: azimuth in [0, 360) degrees.
    - DLS_LIMIT: dogleg severity per segment below ``dls_limit`` deg/100 ft.

    No finding is emitted for a rule that passes.
    """
    findings = []
    previous_md = None
    for i, s in enumerate(stations):
        if not (0.0 <= s.inc < 180.0):
            findings.append(SurveyFinding(
                md=s.md, check_id="INCLINATION_RANGE",
                message=f"inclination {s.inc} deg outside [0,180)",
                value=s.inc))
        if not (0.0 <= s.azi < 360.0):
            findings.append(SurveyFinding(
                md=s.md, check_id="AZIMUTH_RANGE",
                message=f"azimuth {s.azi} deg outside [0,360)",
                value=s.azi))
        if i > 0 and s.md <= previous_md:
            findings.append(SurveyFinding(
                md=s.md, check_id="DEPTH_ORDER",
                message="measured depth must increase (md {} <= {})".format(
                    s.md, previous_md), value=s.md))
        if i > 0 and s.md > previous_md:
            seg_dls = dls(stations[i - 1].inc, stations[i - 1].azi,
                          s.inc, s.azi) * 100.0 / (s.md - stations[i - 1].md)
            if seg_dls > dls_limit:
                findings.append(SurveyFinding(
                    md=s.md, check_id="DLS_LIMIT",
                    message="segment DLS {:.2f} deg/100 ft exceeds {:.2f}".format(
                        seg_dls, dls_limit),
                    value=seg_dls, limit=dls_limit))
        previous_md = s.md
    return findings


def _canonical(points, stations):
    rows = []
    for p, s in zip(points, stations):
        rows.append([
            round(s.md, 6), round(s.inc, 6), round(s.azi, 6),
            round(p.tvd, 6), round(p.ns, 6), round(p.ew, 6),
        ])
    canon = json.dumps(rows, separators=(",", ":"), sort_keys=True)
    return canon.encode("utf-8")


def survey_certificate(stations, *, well="", source=""):
    """Deterministic as-drilled survey certificate.

    The certificate is a plain dict that a verifier (or a second run of
    this module) can recompute: same stations in, byte-identical
    certificate out. ``checksum`` is a sha256 over the canonicalised
    station list plus the computed well path, so tampering with any
    station invalidates it.

    Fields
    ------
    kind, well, source
    md_last, tvd_final, closure (horizontal displacement, ft)
    dls_max, dls_segments_over_check  (count above DEFAULT_DLS_LIMIT)
    first/last station snapshots (md, inc, azi)
    checksum (hex sha256)
    method ("minimum curvature", deterministic)
    """
    points = minimum_curvature(stations)
    checks = check_survey(stations)
    last_point = points[-1] if points else None
    last_station = stations[-1] if stations else None
    first_station = stations[0] if stations else None

    closure = 0.0
    dls_max = 0.0
    over = 0
    if last_point is not None:
        closure = math.hypot(last_point.ns, last_point.ew)
        dls_max = max((p.dls for p in points), default=0.0)
    for c in checks:
        if c.check_id == "DLS_LIMIT":
            over += 1

    cert = {
        "kind": "haql.survey_certificate.v1",
        "well": well,
        "source": source,
        "method": "minimum curvature",
        "md_last": last_station.md if last_station else None,
        "tvd_final": last_point.tvd if last_point else None,
        "closure_ft": closure,
        "dls_max_deg_per_100ft": dls_max,
        "dls_segments_over_check": over,
        "qc_findings": len(checks),
        "first_station": {
            "md": first_station.md, "inc": first_station.inc,
            "azi": first_station.azi,
        } if first_station else None,
        "last_station": {
            "md": last_station.md, "inc": last_station.inc,
            "azi": last_station.azi,
        } if last_station else None,
    }
    cert["checksum"] = hashlib.sha256(_canonical(points, stations)).hexdigest()
    return cert


def dls(inc1, azi1, inc2, azi2):
    inc1_r = math.radians(inc1)
    azi1_r = math.radians(azi1)
    inc2_r = math.radians(inc2)
    azi2_r = math.radians(azi2)

    cos_beta = (math.cos(inc1_r) * math.cos(inc2_r)
                + math.sin(inc1_r) * math.sin(inc2_r)
                * math.cos(azi2_r - azi1_r))
    cos_beta = max(-1.0, min(1.0, cos_beta))
    return math.degrees(math.acos(cos_beta))


def minimum_curvature(stations):
    if not stations:
        return []

    points = []
    first = stations[0]
    points.append(SurveyPoint(
        md=first.md,
        tvd=0.0,
        ns=0.0,
        ew=0.0,
        dls=0.0,
        vs=0.0,
    ))

    for i in range(1, len(stations)):
        s1 = stations[i - 1]
        s2 = stations[i]

        dmd = s2.md - s1.md
        if dmd <= 0:
            prev = points[-1]
            points.append(SurveyPoint(
                md=s2.md,
                tvd=prev.tvd,
                ns=prev.ns,
                ew=prev.ew,
                dls=0.0,
                vs=prev.vs,
            ))
            continue

        inc1_r = math.radians(s1.inc)
        azi1_r = math.radians(s1.azi)
        inc2_r = math.radians(s2.inc)
        azi2_r = math.radians(s2.azi)

        cos_beta = (math.cos(inc1_r) * math.cos(inc2_r)
                    + math.sin(inc1_r) * math.sin(inc2_r)
                    * math.cos(azi2_r - azi1_r))
        cos_beta = max(-1.0, min(1.0, cos_beta))
        beta = math.acos(cos_beta)

        if beta < 1e-8:
            rf = 1.0
        else:
            rf = 2.0 / beta * math.tan(beta / 2.0)

        half_dmd = dmd / 2.0
        dtvd = half_dmd * (math.cos(inc1_r) + math.cos(inc2_r)) * rf
        dns = half_dmd * (math.sin(inc1_r) * math.cos(azi1_r)
                          + math.sin(inc2_r) * math.cos(azi2_r)) * rf
        dew = half_dmd * (math.sin(inc1_r) * math.sin(azi1_r)
                          + math.sin(inc2_r) * math.sin(azi2_r)) * rf

        segment_dls = math.degrees(beta) * 100.0 / dmd

        prev = points[-1]
        points.append(SurveyPoint(
            md=s2.md,
            tvd=prev.tvd + dtvd,
            ns=prev.ns + dns,
            ew=prev.ew + dew,
            dls=segment_dls,
            vs=0.0,
        ))

    return points


def vertical_section(points, target_azi):
    if not points:
        return []
    target_r = math.radians(target_azi)
    return [p.ns * math.cos(target_r) + p.ew * math.sin(target_r) for p in points]