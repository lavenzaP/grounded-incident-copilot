from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core import AnalyzeRequest, analyze_incident


def main() -> int:
    cases = json.loads((ROOT / "data" / "evals.json").read_text(encoding="utf-8"))
    retrieval_hits = 0
    severity_hits = 0
    citation_coverage = 0

    print("case                         retrieval  severity  citations")
    print("-----------------------------------------------------------")
    for case in cases:
        analysis = analyze_incident(
            AnalyzeRequest(title=case["title"], logs=case["logs"]), provider="demo"
        )
        retrieval_ok = any(
            citation.source.endswith(case["expected_source"])
            for citation in analysis.citations[:3]
        )
        severity_ok = analysis.severity == case["expected_severity"]
        citations_ok = bool(analysis.citations) and all(
            citation.source.startswith("data/runbooks/") for citation in analysis.citations
        )
        retrieval_hits += retrieval_ok
        severity_hits += severity_ok
        citation_coverage += citations_ok
        print(
            f"{case['id']:<28} {str(retrieval_ok):<10} {str(severity_ok):<9} {citations_ok}"
        )

    total = len(cases)
    print("-----------------------------------------------------------")
    print(f"retrieval hit@3:  {retrieval_hits}/{total} ({retrieval_hits / total:.0%})")
    print(f"severity accuracy: {severity_hits}/{total} ({severity_hits / total:.0%})")
    print(f"citation coverage: {citation_coverage}/{total} ({citation_coverage / total:.0%})")
    return 0 if retrieval_hits == severity_hits == citation_coverage == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
