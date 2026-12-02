import json
from datetime import datetime, timedelta, timezone
from modules.analytics import (summarize_scores, period_comparison, skill_axes, mastered_delta,
                               build_insights, recent_activity, trend_points, time_ago)

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)

def row(i, days, score, dims=None):
    return {"id": i, "created_at": (NOW - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S"), "overall_score": score,
            "evaluation_type": "general", "result_json": json.dumps({"dimensions": dims or {}, "missing_concepts": ["Big-O"]})}

def test_summary_and_improvement_ignore_input_order():
    rows = [row(2, 1, 90), row(1, 40, 60)]
    s = summarize_scores(rows)
    assert s["count"] == 2 and s["average"] == 75 and s["improvement"] == 30

def test_period_comparison():
    c = period_comparison([row(3, 2, 90), row(2, 10, 80), row(1, 45, 60)], 30, NOW)
    assert c["count_cur"] == 2 and c["count_prev"] == 1 and c["avg_delta"] == 25 and c["improvement_pct"] == 42

def test_null_dimensions_are_ignored_and_axes_not_faked():
    axes = skill_axes([row(1, 1, 80, {"accuracy": 80, "clarity": None})])
    assert axes == {"Technical skills": 80.0}

def test_mastery_needs_two_evaluations():
    one = [row(1, 1, 90, {"accuracy": 95})]
    assert mastered_delta(one, 30, NOW) == (0, 0)
    two = one + [row(2, 2, 90, {"accuracy": 90})]
    assert mastered_delta(two, 30, NOW) == (1, 1)

def test_insights_empty_and_populated():
    assert build_insights([])[0]["kind"] == "next"
    assert any(i["kind"] == "next" and "Big-O" in i["text"] for i in build_insights([row(1, 1, 70, {"accuracy": 70})], NOW))

def test_activity_feed_and_time_ago():
    feed = recent_activity([row(1, 2, 88)], [{"action": "export", "created_at": (NOW - timedelta(hours=1)).isoformat(), "detail": "CSV"}], 4, NOW)
    assert feed[0]["title"] == "Report exported" and feed[0]["ago"] == "1 hr ago"
    assert time_ago(NOW - timedelta(minutes=5), NOW) == "5 min ago"

def test_trend_window():
    assert len(trend_points([row(1, 5, 70), row(2, 400, 60)], 90, NOW)) == 1
