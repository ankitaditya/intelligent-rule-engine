"""
File: src/rule_engine/evaluator.py
Batch Evaluator Module
Handles robust batch evaluations with error handling and parallelization.

Author: Ankit Aditya
Date:   2024-11-19
"""

import concurrent.futures
from typing import List, Dict, Any
import traceback

from src.rule_engine.engine import Engine
from src.rule_engine.batch_formatter import BatchResultsFormatter


# -------------------------------------------------------------
# Safe Evaluation Helper (Top-level for multiprocessing)
# -------------------------------------------------------------
def safe_evaluate_text(text: Any) -> Dict[str, Any]:
    """
    Stateless evaluation function for a single text.
    Instantiates a new Engine per-process (no shared objects).

    Returns:
        {
            "input_text": original_input,
            "result": formatted_output (with all classes evaluated),
            "success": bool,
            "error": str_or_None,
            "traceback": str_or_None
        }
    """

    result = {
        "input_text": text,
        "result": None,
        "success": False,
        "error": None,
        "traceback": None,
    }

    # Input validation
    if not isinstance(text, str) or not text.strip():
        result["error"] = "Input must be a non-empty string"
        return result

    try:
        engine = Engine()  # Fresh engine per process
        output = engine.evaluate_rules(text)
        
        # Format result to include all classes evaluated
        formatted_output = BatchResultsFormatter.format_evaluation_result(text, output)

        result["result"] = formatted_output
        result["success"] = True

    except Exception as e:
        result["error"] = str(e)
        result["traceback"] = traceback.format_exc()

    return result


# -------------------------------------------------------------
# Batch Evaluator
# -------------------------------------------------------------
class BatchEvaluator:
    """
    Robust batch evaluation for multiple texts using the Engine.
    Supports multiprocessing for speed, with sequential fallback.

    Example:
        batch = BatchEvaluator(max_workers=4)
        results = batch.evaluate_texts(["email text 1", "email text 2"])
    """

    def __init__(self, max_workers: int = 4, sequential_fallback: bool = True):
        self.max_workers = max_workers
        self.sequential_fallback = sequential_fallback

    # -------------------------------------------------------------
    def evaluate_texts(self, texts: List[Any], timeout: float = None) -> List[Dict[str, Any]]:
        """
        Evaluate multiple input texts in parallel.

        Args:
            texts: list of input strings
            timeout: optional timeout for futures

        Returns:
            List of result dictionaries (see safe_evaluate_text)
        """

        results = []

        try:
            # Run using ProcessPoolExecutor for safe parallelism
            with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                future_map = {
                    executor.submit(safe_evaluate_text, text): text
                    for text in texts
                }

                for fut in concurrent.futures.as_completed(future_map, timeout=timeout):
                    try:
                        results.append(fut.result())
                    except Exception as exc:
                        original_text = future_map[fut]
                        results.append({
                            "input_text": original_text,
                            "result": None,
                            "success": False,
                            "error": f"Process-level failure: {exc}",
                            "traceback": traceback.format_exc()
                        })

        except Exception as batch_error:
            # If multiprocessing fails, fallback to sequential
            if self.sequential_fallback:
                for text in texts:
                    results.append(safe_evaluate_text(text))
            else:
                raise batch_error

        return results
