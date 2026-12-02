"""Performance analytics derived only from saved evaluations (no invented data)."""
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from config.constants import MASTERY_SCORE, MASTERY_MIN_EVALUATIONS, TARGET_SCORE

# Radar axes -> evaluation dimensions that feed them. Axes with no data are omitted, never faked.
SKILL_AXES = {
    "Technical skills": ["technical_accuracy", "accuracy"],
    "Problem solving": ["problem_solving", "approach"],
    "Communication": ["communication", "clarity", "language"],
    "Subject knowledge": ["conceptual_understanding", "content_quality", "completeness", "depth"],
    "Analytical thinking": ["reasoning", "complexity_awareness", "edge_cases"],
}

def summarize_scores(rows):
    scores = [float(r["overall_score"]) for r in rows if r.get("overall_score") is not None]
    if not scores:
        return {"count": 0, "average": None, "best": None, "improvement": None}
    # rows arrive newest-first from the repository; improvement = newest minus oldest.
    ordered = [float(r["overall_score"]) for r in sorted(rows, key=lambda r: (str(r.get("created_at")), r.get("id", 0))) if r.get("overall_score") is not None]
    return {"count": len(scores), "average": round(sum(scores) / len(scores), 1), "best": max(scores),
            "improvement": round(ordered[-1] - ordered[0], 1) if len(ordered) > 1 else None}

def parse_ts(value):
    """Parse SQLite CURRENT_TIMESTAMP or ISO strings to aware UTC datetimes (None if unparseable)."""
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def _now(now):
    return now or datetime.now(timezone.utc)

def window(rows, days, now=None, offset_days=0):
    """Rows with timestamp in [now-offset-days, now-offset). offset 0 also includes 'now' itself."""
    end = _now(now) - timedelta(days=offset_days); start = end - timedelta(days=days)
    out = []
    for r in rows:
        t = parse_ts(r.get("created_at"))
        if t and start <= t and (t < end or (offset_days == 0 and t <= end)):
            out.append(r)
    return out

def _avg(rows):
    v = [float(r["overall_score"]) for r in rows]
    return sum(v) / len(v) if v else None

def period_comparison(rows, days=30, now=None):
    cur, prev = window(rows, days, now), window(rows, days, now, offset_days=days)
    ca, pa = _avg(cur), _avg(prev)
    pct = lambda a, b: None if not b else round((a - b) / b * 100)
    return {"count_cur": len(cur), "count_prev": len(prev), "count_delta_pct": pct(len(cur), len(prev)),
            "avg_cur": None if ca is None else round(ca, 1), "avg_prev": None if pa is None else round(pa, 1),
            "avg_delta": None if ca is None or pa is None else round(ca - pa, 1),
            "improvement_pct": None if ca is None or pa is None else pct(ca, pa)}

def _dimension_scores(row):
    try:
        res = json.loads(row.get("result_json") or "{}")
    except (TypeError, ValueError):
        return {}
    return {k: float(v) for k, v in (res.get("dimensions") or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}

def dimension_averages(rows):
    """{dimension: (average, n)} across the given evaluations; N/A (null) dimensions are ignored."""
    acc = {}
    for r in rows:
        for k, v in _dimension_scores(r).items():
            acc.setdefault(k, []).append(v)
    return {k: (round(sum(v) / len(v), 1), len(v)) for k, v in acc.items()}

def skill_axes(rows):
    dims = dimension_averages(rows); out = {}
    for axis, keys in SKILL_AXES.items():
        vals = [dims[k][0] for k in keys if k in dims]
        if vals:
            out[axis] = round(sum(vals) / len(vals), 1)
    return out

def skills_mastered(rows, threshold=MASTERY_SCORE, min_n=MASTERY_MIN_EVALUATIONS):
    return sorted(k for k, (avg, n) in dimension_averages(rows).items() if avg >= threshold and n >= min_n)

def mastered_delta(rows, days=30, now=None):
    """(mastered_now, newly_mastered_vs_before_window)"""
    cutoff = _now(now) - timedelta(days=days)
    before = [r for r in rows if (t := parse_ts(r.get("created_at"))) and t < cutoff]
    now_set, before_set = set(skills_mastered(rows)), set(skills_mastered(before))
    return len(now_set), len(now_set - before_set)

def trend_points(rows, days, now=None):
    pts = [(parse_ts(r["created_at"]), float(r["overall_score"])) for r in rows if parse_ts(r.get("created_at"))]
    start = _now(now) - timedelta(days=days)
    return sorted((t, s) for t, s in pts if t >= start)

def build_insights(rows, now=None):
    """Rule-based insights computed from the user's evaluations. Returns up to 3 dicts: kind,title,text."""
    if not rows:
        return [{"kind": "next", "title": "Next step", "text": "Run your first evaluation in the Universal Evaluator to unlock insights."}]
    out, axes = [], skill_axes(rows)
    cmp_ = period_comparison(rows, 30, now)
    if cmp_["avg_delta"] is not None and cmp_["avg_delta"] > 0:
        out.append({"kind": "strength", "title": "Strong performance", "text": f"Your average score rose {cmp_['avg_delta']} points compared with the previous 30 days."})
    elif axes:
        best = max(axes, key=axes.get)
        out.append({"kind": "strength", "title": "Strong performance", "text": f"{best} is your strongest area at {axes[best]:.0f}/100."})
    if axes:
        weak = min(axes, key=axes.get)
        out.append({"kind": "focus", "title": "Focus area", "text": f"Consider strengthening {weak.lower()} (currently {axes[weak]:.0f}/100)."})
    missing = Counter()
    for r in rows[:10]:
        try:
            for m in json.loads(r.get("result_json") or "{}").get("missing_concepts", []):
                missing[m.strip()] += 1
        except (TypeError, ValueError):
            pass
    if missing:
        out.append({"kind": "next", "title": "Next step", "text": f"Review: {missing.most_common(1)[0][0]}"})
    else:
        out.append({"kind": "next", "title": "Next step", "text": f"Aim for {TARGET_SCORE}/100 on your next evaluation, then try a different rubric."})
    return out[:3]

def time_ago(ts, now=None):
    t = parse_ts(ts) if not isinstance(ts, datetime) else ts
    if not t:
        return ""
    s = int((_now(now) - t).total_seconds())
    if s < 60: return "just now"
    if s < 3600: return f"{s // 60} min ago"
    if s < 86400: return f"{s // 3600} hr ago"
    return f"{s // 86400} d ago"

def recent_activity(rows, events, limit=4, now=None):
    """Merge evaluations and audit events (exports, assessments) into one newest-first feed."""
    items = []
    for r in rows:
        items.append({"ts": parse_ts(r.get("created_at")), "kind": "evaluation", "title": f"{str(r.get('evaluation_type', '')).replace('_', ' ').title()} evaluated",
                      "detail": f"Score: {float(r['overall_score']):.0f}/100"})
    nice = {"export": "Report exported", "assessment_saved": "Assessment saved", "organization_created": "Organization created", "organization_joined": "Joined an organization"}
    for e in events:
        if e["action"] in nice:
            items.append({"ts": parse_ts(e["created_at"]), "kind": "event", "title": nice[e["action"]], "detail": e.get("detail", "")[:60]})
    items = [i for i in items if i["ts"]]
    items.sort(key=lambda i: i["ts"], reverse=True)
    for i in items:
        i["ago"] = time_ago(i["ts"], now)
    return items[:limit]
