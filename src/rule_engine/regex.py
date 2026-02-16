"""
Regex Evaluation Module
Handles regex-based rule evaluations within the rule engine.
    Author: Ankit Aditya
    Date:   2024-11-14
"""

import re

class RegexEvaluator:
    """
    Evaluates text against regex-based rules.
    """

    def evaluate(self, text: str, pattern: str) -> bool:
        """
        Evaluate the given text against the regex pattern.

        :param text: Input text to evaluate.
        :param pattern: Regex pattern to match.
        :return: True if pattern matches, False otherwise.
        """
        lowcase_pattern = pattern.lower()
        lowcase_text = text.lower()

        return bool(re.search(lowcase_pattern, lowcase_text))
