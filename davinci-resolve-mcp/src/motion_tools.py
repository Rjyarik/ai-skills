"""
motion_tools.py - helpers for speed ramps, transitions and keyframes in DaVinci Resolve Free.

Resolve's scripting API has no calls for clip speed, keyframes or transitions, so:
  * speed / speed ramps / cross dissolves / (optional) transform keyframes  -> FCPXML timeline file,
    imported with MediaPool.ImportTimelineFromFile()
  * keyframed Transform (zoom / pan / rotate)                               -> Fusion comp on the clip
    (live via the bridge, or a .comp file as fallback)

Pure Python, no third-party imports, so it can be unit-tested without Resolve.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote
from xml.sax.saxutils import escape, quoteattr

# Final Cut Pro's built-in Cross Dissolve. Resolve maps imported dissolves to its own Cross Dissolve.
CROSS_DISSOLVE_UID = "FxPlug:4731E73A-8DAC-4113-9A30-AE85B1761265"

FRAME_DURATIONS = {
    23.976: Fraction(1001, 24000), 24: Fraction(1, 24), 25: Fraction(1, 25),
    29.97: Fraction(1001, 30000), 30: Fraction(1, 30), 50: Fraction(1, 50),
    59.94: Fraction(1001, 60000), 60: Fraction(1, 60),
}


# ---------------------------------------------------------------------------
# time helpers
# ---------------------------------------------------------------------------

def frame_duration(fps: float) -> Fraction:
    for k, v in FRAME_DURATIONS.items():
        if abs(k - fps) < 0.01:
            return v
    return Fraction(1, int(round(fps)))


def t_str(frames: int, fd: Fraction) -> str:
    """Rational FCPXML time for a whole number of frames."""
    v = fd * frames
    if v == 0:
        return "0s"
    if v.denominator == 1:
        return "%ds" % v.numerator
    return "%d/%ds" % (v.numerator, v.denominator)


def sec_to_frames(sec: float, fd: Fraction) -> int:
    return int(round(Fraction(sec).limit_denominator(1000000) / fd))


# ---------------------------------------------------------------------------
# speed profiles
# ---------------------------------------------------------------------------

def normalize_ramp(ramp: Sequence[Sequence[float]]) -> List[Tuple[float, float]]:
    """ramp = [[t_out_sec, speed], ...] with speed as a factor (0.6 = 60 %). Sorted, starts at 0."""
    pts = sorted((float(t), float(s)) for t, s in ramp)
    if not pts:
        raise ValueError("speed_ramp is empty")
    if pts[0][0] > 0:
        pts.insert(0, (0.0, pts[0][1]))
    for t, s in pts:
        if s <= 0:
            raise ValueError("speeds must be > 0 (got %s at %ss)" % (s, t))
    if len(pts) < 2:
        raise ValueError("speed_ramp needs at least two points: [[0, s0], [T, s1]] (T = clip length on timeline)")
    return pts


def source_time_at(pts: List[Tuple[float, float]], t: float) -> float:
    """Source seconds consumed after t seconds of timeline, speed linear between points."""
    acc = 0.0
    for (t0, s0), (t1, s1) in zip(pts, pts[1:]):
        if t <= t0:
            break
        seg_end = min(t, t1)
        # speed at seg_end (linear interpolation)
        s_end = s0 + (s1 - s0) * (seg_end - t0) / (t1 - t0) if t1 > t0 else s1
        acc += (seg_end - t0) * (s0 + s_end) / 2.0
        if t <= t1:
            break
    return acc


def ramp_time_points(pts: List[Tuple[float, float]], samples_per_sec: int = 4) -> List[Tuple[float, float]]:
    """(timeline_sec, source_sec) pairs: every control point plus extra samples so curves stay smooth."""
    total = pts[-1][0]
    ts = {round(t, 6) for t, _ in pts}
    n = max(2, int(total * samples_per_sec))
    for i in range(n + 1):
        ts.add(round(total * i / n, 6))
    return [(t, source_time_at(pts, t)) for t in sorted(ts)]


# ---------------------------------------------------------------------------
# media probing
# ---------------------------------------------------------------------------

def probe_duration(path: str) -> Optional[float]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
            capture_output=True, text=True, timeout=30,
        )
        return float(json.loads(out.stdout)["format"]["duration"])
    except Exception:
        return None


def file_url(path: str) -> str:
    p = os.path.abspath(path).replace("\\", "/")
    if not p.startswith("/"):
        p = "/" + p  # Windows drive letter: file:///C:/...
    return "file://" + quote(p, safe="/:")


# ---------------------------------------------------------------------------
# FCPXML builder
# ---------------------------------------------------------------------------

def _kf_param(name: str, keys: List[Tuple[int, str]], fd: Fraction) -> str:
    kfs = "".join('<keyframe time="%s" value="%s"/>' % (t_str(f, fd), v) for f, v in keys)
    return '<param name="%s"><keyframeAnimation>%s</keyframeAnimation></param>' % (name, kfs)


def build_fcpxml(
    clips: List[Dict[str, Any]],
    timeline_name: str = "Timeline AI",
    fps: float = 24,
    width: int = 1920,
    height: int = 1080,
    frame_sampling: str = "optical-flow",
) -> Tuple[str, Dict[str, Any]]:
    """
    clips: list of dicts, in timeline order:
      path            absolute path to the media file (required)
      name            clip name (default: file name)
      source_in       seconds into the media where the clip starts (default 0)
      --- one of ---
      speed           constant speed factor, e.g. 0.6 = 60 %, 3.0 = 300 % (default 1.0)
                      + source_duration (seconds of media used) or duration (seconds on timeline)
      speed_ramp      [[t_sec_on_timeline, speed], ...]; last t = clip length on timeline.
                      Speed changes linearly between points; e.g. [[0,0.6],[1,0.6],[2,3],[3,3],[4,0.5]]
      ---
      transition_in   seconds of Cross Dissolve from the previous clip (needs media handles)
      transform       optional FCPXML-native keyframes (seconds on the clip's timeline span):
                      {"scale": [[t, s], ...], "rotation": [[t, deg], ...]}
    Returns (xml_text, report).
    """
    if not clips:
        raise ValueError("clips is empty")
    fd = frame_duration(fps)
    fmt_name = "FFVideoFormat%dp%s" % (height, str(fps).rstrip("0").rstrip(".").replace(".", ""))
    resources = ['<format id="r0" name=%s frameDuration="%s" width="%d" height="%d"/>'
                 % (quoteattr(fmt_name), t_str(1, fd), width, height)]
    uses_transition = any(float(c.get("transition_in", 0) or 0) > 0 for c in clips[1:])
    if uses_transition:
        resources.append('<effect id="rX" name="Cross Dissolve" uid="%s"/>' % CROSS_DISSOLVE_UID)

    spine: List[str] = []
    report: Dict[str, Any] = {"clips": [], "warnings": []}
    offset = 0  # frames on the timeline
    asset_ids: Dict[str, str] = {}

    for i, c in enumerate(clips):
        path = c.get("path")
        if not path:
            raise ValueError("clip %d: path is required" % i)
        name = c.get("name") or os.path.splitext(os.path.basename(path))[0]
        src_in = float(c.get("source_in", 0) or 0)
        media_dur = c.get("media_duration") or probe_duration(path)

        # ---- timing ----
        ramp = c.get("speed_ramp")
        if ramp:
            pts = normalize_ramp(ramp)
            out_sec = pts[-1][0]
            tpairs = ramp_time_points(pts)
            used_src = tpairs[-1][1]
            speed_desc = "ramp " + " -> ".join("%g%%" % (s * 100) for _, s in pts)
        else:
            speed = float(c.get("speed", 1.0) or 1.0)
            if speed <= 0:
                raise ValueError("clip %d: speed must be > 0" % i)
            if c.get("duration"):
                out_sec = float(c["duration"])
                used_src = out_sec * speed
            elif c.get("source_duration"):
                used_src = float(c["source_duration"])
                out_sec = used_src / speed
            elif media_dur:
                used_src = media_dur - src_in
                out_sec = used_src / speed
            else:
                raise ValueError("clip %d: give duration or source_duration (ffprobe not found)" % i)
            tpairs = [(0.0, 0.0), (out_sec, used_src)] if abs(speed - 1.0) > 1e-6 else None
            speed_desc = "%g%%" % (speed * 100)

        out_frames = max(1, sec_to_frames(out_sec, fd))
        if media_dur is not None and src_in + used_src > media_dur + 1e-3:
            report["warnings"].append(
                "%s: needs %.2fs of media from %.2fs but file has %.2fs - lower the speed or shorten the clip"
                % (name, used_src, src_in, media_dur))
        asset_len = media_dur if media_dur else src_in + used_src + 2.0

        # ---- asset ----
        if path not in asset_ids:
            aid = "a%d" % (len(asset_ids) + 1)
            asset_ids[path] = aid
            resources.append(
                '<asset id="%s" name=%s start="0s" duration="%s" hasVideo="1" format="r0" videoSources="1">'
                '<media-rep kind="original-media" src=%s/></asset>'
                % (aid, quoteattr(name), t_str(sec_to_frames(asset_len, fd), fd), quoteattr(file_url(path))))
        aid = asset_ids[path]

        # ---- transition from previous clip (centred on the cut) ----
        tr_sec = float(c.get("transition_in", 0) or 0)
        if i > 0 and tr_sec > 0:
            tr_f = max(2, sec_to_frames(tr_sec, fd))
            spine.append(
                '<transition name="Cross Dissolve" offset="%s" duration="%s">'
                '<filter-video ref="rX" name="Cross Dissolve"/></transition>'
                % (t_str(offset - tr_f // 2, fd), t_str(tr_f, fd)))
            if src_in < tr_sec / 2:
                report["warnings"].append(
                    "%s: transition needs %.2fs of handle before source_in=%.2fs" % (name, tr_sec / 2, src_in))

        # ---- clip ----
        inner = []
        if tpairs:
            # FCPXML semantics (verified in Resolve 21.0.4): the timeMap maps the clip's LOCAL time to source
            # time starting from local 0, and `start` is a LOCAL time. To begin at source_in we prepend a lead-in
            # segment at the ramp's first speed that reaches source_in exactly at local time `lead`, then start there.
            first_speed = tpairs[1][1] / tpairs[1][0] if tpairs[1][0] > 0 else 1.0
            if ramp:
                first_speed = pts[0][1]
            lead = sec_to_frames(src_in / first_speed, fd) if src_in > 0 else 0
            src_in_f = sec_to_frames(src_in, fd)
            fpairs: Dict[int, int] = {}
            if lead:
                fpairs[0] = 0
            for t, s_ in tpairs:  # one timept per timeline frame, strictly increasing
                fpairs[lead + sec_to_frames(t, fd)] = src_in_f + sec_to_frames(s_, fd)
            pts_xml = "".join(
                '<timept time="%s" value="%s" interp="smooth2"/>' % (t_str(tf_, fd), t_str(vf_, fd))
                for tf_, vf_ in sorted(fpairs.items()))
            inner.append('<timeMap frameSampling=%s>%s</timeMap>' % (quoteattr(frame_sampling), pts_xml))
            local_start = lead
        else:
            local_start = sec_to_frames(src_in, fd)

        tf = c.get("transform") or {}
        if tf:
            params = []
            if tf.get("scale"):
                params.append(_kf_param("scale", [
                    (local_start + sec_to_frames(t, fd), "%g %g" % (v, v)) for t, v in tf["scale"]], fd))
            if tf.get("rotation"):
                params.append(_kf_param("rotation", [
                    (local_start + sec_to_frames(t, fd), "%g" % v) for t, v in tf["rotation"]], fd))
            if params:
                inner.append('<adjust-transform>%s</adjust-transform>' % "".join(params))

        spine.append(
            '<asset-clip ref="%s" offset="%s" name=%s start="%s" duration="%s" format="r0" tcFormat="NDF">%s</asset-clip>'
            % (aid, t_str(offset, fd), quoteattr(name), t_str(local_start, fd), t_str(out_frames, fd), "".join(inner)))

        report["clips"].append({
            "name": name, "timeline_start_sec": round(float(offset * fd), 3),
            "timeline_duration_sec": round(float(out_frames * fd), 3),
            "source_in_sec": round(src_in, 3), "source_used_sec": round(used_src, 3), "speed": speed_desc,
        })
        offset += out_frames

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
        '<fcpxml version="1.10">\n<resources>\n%s\n</resources>\n'
        '<library><event name=%s><project name=%s>'
        '<sequence format="r0" duration="%s" tcStart="0s" tcFormat="NDF"><spine>\n%s\n</spine></sequence>'
        '</project></event></library>\n</fcpxml>\n'
        % ("\n".join(resources), quoteattr(timeline_name), quoteattr(timeline_name),
           t_str(offset, fd), "\n".join(spine)))
    report["timeline_duration_sec"] = round(float(offset * fd), 3)
    report["fps"] = fps
    return xml, report


# ---------------------------------------------------------------------------
# Fusion .comp fallback (MediaIn -> Transform -> MediaOut with keyframes)
# ---------------------------------------------------------------------------

def _spline(name: str, keys: List[Tuple[int, float]], linear: bool = False) -> str:
    keys = sorted(keys)
    parts = []
    for idx, (f, v) in enumerate(keys):
        h = []
        if idx > 0 and not linear:
            pf = keys[idx - 1][0]
            h.append("LH = { %g, %g }" % (f - (f - pf) / 3.0, v))
        if idx < len(keys) - 1 and not linear:
            nf = keys[idx + 1][0]
            h.append("RH = { %g, %g }" % (f + (nf - f) / 3.0, v))
        flags = ", Flags = { Linear = true }" if linear else ""
        parts.append("[%d] = { %g%s%s }" % (f, v, (", " + ", ".join(h)) if h else "", flags))
    return "\t\t%s = BezierSpline {\n\t\t\tSplineColor = { Red = 225, Green = 255, Blue = 0 },\n" \
           "\t\t\tKeyFrames = {\n\t\t\t\t%s\n\t\t\t}\n\t\t},\n" % (name, ",\n\t\t\t\t".join(parts))


def build_fusion_transform_comp(
    duration_frames: int,
    size: Optional[List[Tuple[int, float]]] = None,
    center: Optional[List[Tuple[int, float, float]]] = None,
    angle: Optional[List[Tuple[int, float]]] = None,
    linear: bool = False,
) -> str:
    """Fusion comp text: MediaIn1 -> Transform1 (keyframed) -> MediaOut1. Frames are comp frames."""
    inputs, extra = [], []
    if size:
        inputs.append('Size = Input { SourceOp = "Transform1Size", Source = "Value", },')
        extra.append(_spline("Transform1Size", [(int(f), float(v)) for f, v in size], linear))
    if angle:
        inputs.append('Angle = Input { SourceOp = "Transform1Angle", Source = "Value", },')
        extra.append(_spline("Transform1Angle", [(int(f), float(v)) for f, v in angle], linear))
    if center:
        inputs.append('Center = Input { SourceOp = "XYPath1", Source = "Value", },')
        extra.append(
            '\t\tXYPath1 = XYPath {\n\t\t\tShowKeyPoints = false,\n\t\t\tDrawMode = "ModifyOnly",\n'
            '\t\t\tInputs = {\n\t\t\t\tX = Input { SourceOp = "XYPath1X", Source = "Value", },\n'
            '\t\t\t\tY = Input { SourceOp = "XYPath1Y", Source = "Value", },\n\t\t\t},\n\t\t},\n')
        extra.append(_spline("XYPath1X", [(int(f), float(x)) for f, x, _ in center], linear))
        extra.append(_spline("XYPath1Y", [(int(f), float(y)) for f, _, y in center], linear))
    last = max(0, int(duration_frames) - 1)
    return (
        "Composition {\n\tCurrentTime = 0,\n\tRenderRange = { 0, %d },\n\tGlobalRange = { 0, %d },\n"
        "\tTools = ordered() {\n"
        "\t\tMediaIn1 = MediaIn {\n\t\t\tViewInfo = OperatorInfo { Pos = { 0, 0 } },\n\t\t},\n"
        "\t\tTransform1 = Transform {\n\t\t\tInputs = {\n\t\t\t\t%s\n"
        "\t\t\t\tInput = Input { SourceOp = \"MediaIn1\", Source = \"Output\", },\n\t\t\t},\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { 110, 0 } },\n\t\t},\n"
        "%s"
        "\t\tMediaOut1 = MediaOut {\n\t\t\tInputs = {\n"
        "\t\t\t\tIndex = Input { Value = \"0\", },\n"
        "\t\t\t\tInput = Input { SourceOp = \"Transform1\", Source = \"Output\", },\n\t\t\t},\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { 220, 0 } },\n\t\t},\n"
        "\t},\n}\n"
        % (last, last, "\n\t\t\t\t".join(inputs), "".join(extra)))


# Resolve TimelineItem.SetProperty enums (Resolve scripting README)
RETIME_PROCESS = {"project": 0, "nearest": 1, "frame_blend": 2, "optical_flow": 3}
MOTION_ESTIMATION = {
    "project": 0, "standard_faster": 1, "standard_better": 2, "enhanced_faster": 3,
    "enhanced_better": 4, "speed_warp_better": 5, "speed_warp_faster": 6,  # speed warp = Studio only
}


# ---------------------------------------------------------------------------
# Keyframes by editing an exported Resolve comp (verified in Resolve 21.0.4: live Fusion-API edits are kept but
# not rendered; an imported comp renders). Comp frames are SOURCE frames of the clip (RenderRange), not timeline frames.
# ---------------------------------------------------------------------------
import re as _re


def _spline_block(name: str, keys: List[Tuple[float, float]], linear: bool, color: str) -> str:
    keys = sorted(keys)
    parts = []
    for i, (f, v) in enumerate(keys):
        h = []
        if not linear and i > 0:
            pf = keys[i - 1][0]
            h.append("LH = { %.4f, %.6g }" % (f - (f - pf) / 3.0, v))
        if not linear and i < len(keys) - 1:
            nf = keys[i + 1][0]
            h.append("RH = { %.4f, %.6g }" % (f + (nf - f) / 3.0, v))
        flags = ", Flags = { Linear = true }" if linear else ""
        parts.append("[%.4f] = { %.6g%s%s }" % (f, v, (", " + ", ".join(h)) if h else "", flags))
    return ("\t\t%s = BezierSpline {\n\t\t\tSplineColor = { %s },\n\t\t\tNameSet = true,\n"
            "\t\t\tKeyFrames = {\n\t\t\t\t%s\n\t\t\t}\n\t\t},\n" % (name, color, ",\n\t\t\t\t".join(parts)))


def inject_transform(
    comp_text: str,
    clip_timeline_frames: int,
    size: Optional[List[List[float]]] = None,
    center: Optional[List[List[float]]] = None,
    angle: Optional[List[List[float]]] = None,
    fps: float = 24,
    linear: bool = False,
    head_frames: int = 0,
    tail_frames: int = 0,
) -> Tuple[str, Dict[str, Any]]:
    """Insert a keyframed Transform in front of MediaOut1 of an exported Resolve comp.
    head_frames / tail_frames: timeline frames of transition handles that Resolve includes in the comp range
    before / after the visible clip (e.g. the half of a Cross Dissolve that overlaps the clip's start).
    Key times are seconds on the clip's timeline span; they are mapped proportionally onto the comp's
    RenderRange (exact for constant speed, close for speed ramps). Ease in/out unless linear=True."""
    m = _re.search(r"RenderRange\s*=\s*\{\s*(-?\d+)\s*,\s*(-?\d+)\s*\}", comp_text)
    if not m:
        raise ValueError("RenderRange not found in comp")
    a, b = int(m.group(1)), int(m.group(2))
    span = max(1, clip_timeline_frames)
    comp_len = b - a + 1
    scale = comp_len / float(span + max(0, head_frames) + max(0, tail_frames))

    def cf(t_sec: float) -> float:
        return a + (max(0, head_frames) + float(t_sec) * fps) * scale

    mo = _re.search(r"\n(\t*)MediaOut1\s*=\s*\w+\s*\{", comp_text)
    if not mo:
        raise ValueError("MediaOut1 not found in comp")
    feed = _re.compile(r'(Input\s*=\s*Input\s*\{\s*SourceOp\s*=\s*")([^"]+)(",\s*Source\s*=\s*")([^"]+)(")', _re.S)
    fm = feed.search(comp_text, mo.end())
    if not fm:
        raise ValueError("MediaOut1 input connection not found")
    src_op, src_out = fm.group(2), fm.group(4)

    n = 1
    while "AIMotion%d = " % n in comp_text:
        n += 1
    name = "AIMotion%d" % n
    inputs, extra = [], []
    if size:
        inputs.append('Size = Input { SourceOp = "%sSize", Source = "Value", },' % name)
        extra.append(_spline_block(name + "Size", [(cf(k[0]), float(k[1])) for k in size], linear, "Red = 225, Green = 0, Blue = 225"))
    if angle:
        inputs.append('Angle = Input { SourceOp = "%sAngle", Source = "Value", },' % name)
        extra.append(_spline_block(name + "Angle", [(cf(k[0]), float(k[1])) for k in angle], linear, "Red = 255, Green = 255, Blue = 0"))
    if center:
        inputs.append('Center = Input { SourceOp = "%sPath", Source = "Value", },' % name)
        extra.append(
            "\t\t%sPath = XYPath {\n\t\t\tShowKeyPoints = false,\n\t\t\tDrawMode = \"ModifyOnly\",\n\t\t\tInputs = {\n"
            "\t\t\t\tX = Input { SourceOp = \"%sPathX\", Source = \"Value\", },\n"
            "\t\t\t\tY = Input { SourceOp = \"%sPathY\", Source = \"Value\", },\n\t\t\t},\n\t\t},\n" % (name, name, name))
        extra.append(_spline_block(name + "PathX", [(cf(k[0]), float(k[1])) for k in center], linear, "Red = 255, Green = 0, Blue = 0"))
        extra.append(_spline_block(name + "PathY", [(cf(k[0]), float(k[2])) for k in center], linear, "Red = 0, Green = 255, Blue = 0"))
    if not inputs:
        raise ValueError("give at least one of size / center / angle")
    tool = ("\t\t%s = Transform {\n\t\t\tInputs = {\n\t\t\t\t%s\n"
            "\t\t\t\tInput = Input { SourceOp = \"%s\", Source = \"%s\", },\n\t\t\t},\n\t\t},\n"
            % (name, "\n\t\t\t\t".join(inputs), src_op, src_out))
    # rewire MediaOut1 -> new tool, then insert the new tools just before MediaOut1
    out = comp_text[:fm.start()] + fm.group(1) + name + fm.group(3) + "Output" + fm.group(5) + comp_text[fm.end():]
    out = out[:mo.start() + 1] + tool + "".join(extra) + out[mo.start() + 1:]
    info = {"tool": name, "compRenderRange": [a, b], "clipTimelineFrames": span,
            "handles": [head_frames, tail_frames], "compFramesPerTimelineFrame": round(scale, 4),
            "compKeyFrames": sorted({round(cf(k[0]), 2) for k in (size or []) + (angle or []) + (center or [])})}
    return out, info
