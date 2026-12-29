"""
inference_engine.py — Forward-chaining inference engine for BookWise.

Evaluates the formal IF-THEN production rules in `rules.py` against every
book fact retrieved from SQLite and the user's normalized preference profile.
Maintains working memory so Phase 3 synergy rules can chain off Phase 1 and
Phase 2 fired rules.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set

from rules import PRODUCTION_RULES, ProductionRule, RuleEvaluation


class InferenceEngine:
    """
    Deterministic forward-chaining production-rule engine.

    Evaluation order for each candidate book:
      - Phase 1 (Gates / Exclusions): R01, R05b, R06
      - Phase 2 (Primary Preferences & Inference): R02, R04, R05, R08, R03, R07, R13
      - Phase 3 (Chained Synergy & Discovery): R09, R10, R11, R12
    """

    def __init__(self, rules: List[ProductionRule] | None = None) -> None:
        raw_rules = list(rules if rules is not None else PRODUCTION_RULES)
        self.rules = sorted(raw_rules, key=lambda r: (r.phase, -r.priority))

    @staticmethod
    def _build_working_memory(
        prefs: Dict[str, Any], books: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare immutable session-level facts derived from user input and DB."""
        read_ids: Set[int] = set()
        for raw_id in prefs.get("read_books", []) or []:
            try:
                read_ids.add(int(raw_id))
            except (TypeError, ValueError):
                continue

        read_books_data = [b for b in books if b["id"] in read_ids]
        read_authors = {b["author"] for b in read_books_data}
        read_genres = {b["genre"] for b in read_books_data}

        return {
            "read_ids": read_ids,
            "read_books_data": read_books_data,
            "read_authors": read_authors,
            "read_genres": read_genres,
            "selected_genres": set(prefs.get("genres", []) or []),
            "selected_authors": set(prefs.get("authors", []) or []),
            "selected_interests": list(prefs.get("interests", []) or []),
            "fired_rule_ids": set(),
        }

    def run(
        self, books: List[Dict[str, Any]], prefs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute forward chaining across all books.

        Returns a dict containing:
          - `evaluated_books`: list of accepted books with raw score + rule traces
          - `excluded_books`: list of excluded books with exclusion reasons
          - `stats`: aggregate rule-engine telemetry (scanned, accepted, excluded,
            total rule firings, per-rule trigger counts)
        """
        base_wm = self._build_working_memory(prefs, books)
        evaluated: List[Dict[str, Any]] = []
        excluded: List[Dict[str, Any]] = []
        rule_fire_counts: Dict[str, int] = {r.rule_id: 0 for r in self.rules}
        exclusion_breakdown: Dict[str, int] = {}
        total_firings = 0

        for book in books:
            # Fresh per-book working memory inheriting user session facts
            wm = dict(base_wm)
            wm["fired_rule_ids"] = set()
            triggered: List[RuleEvaluation] = []
            raw_score = 0
            is_excluded = False
            exclusion_reason = None

            for rule in self.rules:
                result = rule.evaluate(book, prefs, wm)
                if result is None:
                    continue

                rule_fire_counts[rule.rule_id] = rule_fire_counts.get(rule.rule_id, 0) + 1
                total_firings += 1
                wm["fired_rule_ids"].add(rule.rule_id)
                triggered.append(result)

                if result.excluded:
                    is_excluded = True
                    exclusion_reason = result.exclusion_reason or result.rule_name
                    exclusion_breakdown[exclusion_reason] = (
                        exclusion_breakdown.get(exclusion_reason, 0) + 1
                    )
                    break  # Short-circuit: excluded facts do not enter scoring phases

                raw_score += result.score_delta

            if is_excluded:
                excluded.append(
                    {
                        "book": book,
                        "reason": exclusion_reason,
                        "triggered_rules": triggered,
                    }
                )
            else:
                evaluated.append(
                    {
                        "book": book,
                        "raw_score": raw_score,
                        "triggered_rules": triggered,
                        "fired_rule_ids": sorted(wm["fired_rule_ids"]),
                    }
                )

        # Build concise summary of active rules that actually fired during this run
        rule_lookup = {r.rule_id: r for r in self.rules}
        active_rule_stats = [
            {
                "rule_id": r_id,
                "name": rule_lookup[r_id].name,
                "category": rule_lookup[r_id].category,
                "count": count,
            }
            for r_id, count in rule_fire_counts.items()
            if count > 0
        ]
        active_rule_stats.sort(key=lambda x: (-x["count"], x["rule_id"]))

        return {
            "evaluated_books": evaluated,
            "excluded_books": excluded,
            "stats": {
                "total_scanned": len(books),
                "total_accepted": len(evaluated),
                "total_excluded": len(excluded),
                "total_rule_firings": total_firings,
                "distinct_rules_fired": len(active_rule_stats),
                "total_rules_in_kb": len(self.rules),
                "exclusion_breakdown": exclusion_breakdown,
                "active_rule_stats": active_rule_stats,
                "read_books_excluded": len(
                    [e for e in excluded if e["reason"] == "Already read"]
                ),
            },
        }
