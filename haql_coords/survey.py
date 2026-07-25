import math
from dataclasses import dataclass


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