import json
from collections import Counter
from .analytics import dimension_averages

def recommendations(result):
    items = []
    for x in result.get("improvements", []): items.append({"area": "Improve", "action": x})
    for x in result.get("missing_concepts", []): items.append({"area": "Review concept", "action": x})
    return items[:12]

def _collect(rows, key, limit_rows):
    c = Counter()
    for r in rows[:limit_rows]:
        try:
            for x in json.loads(r.get("result_json") or "{}").get(key, []):
                c[str(x).strip()] += 1
        except (TypeError, ValueError):
            pass
    return c.most_common(8)

def learning_plan(rows, limit_rows=10, weak_below=70):
    """Aggregate the latest evaluations into a plan: weak dimensions, recurring concept gaps, next steps."""
    dims = dimension_averages(rows[:limit_rows])
    weak = sorted(((k, avg) for k, (avg, _n) in dims.items() if avg < weak_below), key=lambda x: x[1])
    return {"weak_dimensions": weak, "missing_concepts": _collect(rows, "missing_concepts", limit_rows),
            "next_steps": _collect(rows, "suggested_next_steps", 5), "evaluated": min(len(rows), limit_rows)}
