"""
Rule Processing Helpers
Handles end-to-end rule processing using regex and GenAI
parallel execution. Coordinates between rule criteria,
settings, and the RuleEngine implementation.
    Author: Ankit Aditya
    Date:   2024-11-14
"""

import concurrent.futures
from typing import Dict, Any, List

from rule_engine.config import config
from rule_engine.engine import RuleEngine


class RuleProcessor:
    """
    Handles end-to-end rule processing using regex and GenAI
    parallel execution. Coordinates between rule criteria,
    settings, and the RuleEngine implementation.
    """

    def __init__(self):
        # Load criteria + settings once
        self.criteria = config.load_criteria()
        self.settings = config.load_settings()

        # Engine for regex + GenAI evaluations
        self.engine = RuleEngine()

        # GenAI configuration (model, temperature, top_p, etc)
        self.genai_config = config.get_genai_config()

    # ------------------------------------------------------------------
    # Core Processing Method
    # ------------------------------------------------------------------
    def process_text(self, text: str) -> Dict[str, Any]:
        """
        Main method executed by pipelines.
        Processes the input text using ALL rule groups defined in criteria.

        Returns:
            {
                "matched_category": "...",
                "rule_results": {...},
                "final_decision": "match|no_match"
            }
        """
        results = {}

        for category_name, rule_set in self.criteria.items():
            rule_results = self._process_rule_set_parallel(text, rule_set)

            results[category_name] = rule_results

        matched = self._determine_category(results)

        return {
            "matched_category": matched,
            "rule_results": results,
            "final_decision": "match" if matched else "no_match"
        }

    # ------------------------------------------------------------------
    # Parallel Rule Execution
    # ------------------------------------------------------------------
    def _process_rule_set_parallel(self, text: str, rule_set: List[Dict]) -> Dict:
        """
        Processes an entire rule_set in parallel.
        Each rule has 2 tasks:
            - regex evaluation
            - genAI semantic evaluation
        """

        results = {}

        with concurrent.futures.ThreadPoolExecutor() as executor:

            # Submit regex + genai tasks for each rule
            future_map = {}

            for idx, rule in enumerate(rule_set):

                future_regex = executor.submit(
                    self.engine.evaluate_regex,
                    text,
                    rule
                )

                future_genai = executor.submit(
                    self.engine.evaluate_genai,
                    text,
                    rule
                )

                future_map[(idx, "regex")] = future_regex
                future_map[(idx, "genai")] = future_genai

            # Collect results
            for (idx, method), future in future_map.items():
                if idx not in results:
                    results[idx] = {}

                results[idx][method] = future.result()

        return results

    # ------------------------------------------------------------------
    # Determine Category (Simple Example)
    # ------------------------------------------------------------------
    def _determine_category(self, results: Dict[str, Any]) -> str:
        """
        Basic matching logic:
        Category is considered matched if ANY rule inside evaluates
        regex=True AND genai=True.
        This logic can be replaced with your evaluator logic.
        """

        for category, rule_set_results in results.items():
            for rule_result in rule_set_results.values():
                if rule_result.get("regex") and rule_result.get("genai"):
                    return category

        return None