"""
Synthetic Data Generator

Generates synthetic AP email datasets using Azure OpenAI/GenAI.
Uses per-class generation: makes one LLM call per category class for reliable results.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
import json
import re
from typing import List, Dict, Any, Tuple
from uuid import uuid4
import time

from src.rule_engine.genai import GenAIClient

logger = logging.getLogger(__name__)


class SyntheticDataGenerator:
    """Generates synthetic datasets using GenAI with per-class LLM calls."""

    def __init__(self, genai_client: GenAIClient):
        self.genai_client = genai_client

    def generate_examples(
        self,
        example_count: int,
        categories: List[str] = None,
        category_rules: Dict[str, str] = None,
        context: str = ""
    ) -> Tuple[List[Dict[str, Any]], int, int, float]:
        """
        Generate synthetic AP email examples — N examples PER class.

        Makes one LLM call per class for reliability. Each call asks for
        exactly `example_count` examples of that single class.

        Returns:
            (records, created_count, failed_count, duration_seconds)
        """
        if not categories:
            raise ValueError("At least one category must be provided")

        start_time = time.time()
        all_records: List[Dict[str, Any]] = []
        total_failed = 0

        for class_name in categories:
            rule_desc = (category_rules or {}).get(class_name, class_name)
            try:
                records, failed = self._generate_for_class(
                    class_name, rule_desc, example_count, context
                )
                all_records.extend(records)
                total_failed += failed
            except Exception as e:
                logger.error(f"Generation failed for class {class_name}: {e}")
                total_failed += example_count

        duration = time.time() - start_time
        logger.info(
            f"Generated {len(all_records)} total records across {len(categories)} classes "
            f"({total_failed} failed) in {duration:.2f}s"
        )
        return all_records, len(all_records), total_failed, duration

    # ------------------------------------------------------------------
    # Per-class generation
    # ------------------------------------------------------------------

    def _generate_for_class(
        self,
        class_name: str,
        rule_description: str,
        count: int,
        context: str,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Generate `count` examples for a single class. Returns (records, failed_count)."""

        system_prompt = (
            "You are an expert in Accounts Payable (AP) operations and email communication.\n"
            "Generate realistic, diverse AP email examples for training and testing.\n"
            "Include realistic vendor names, invoice numbers, amounts, professional language.\n"
            "IMPORTANT: Return valid JSON only — no markdown, no explanations."
        )

        user_prompt = (
            f"Generate exactly {count} realistic AP email examples for the category below.\n\n"
            f"Category: {class_name}\n"
            f"Rule / description: {rule_description}\n\n"
            f"Context: {context or 'General AP operations'}\n\n"
            f"Return ONLY a JSON array. Each element must have \"text\" and \"category\" fields.\n"
            f"The \"category\" value MUST be exactly: {class_name}\n\n"
            f"Example format:\n"
            f"[\n"
            f"  {{\"text\": \"email body here...\", \"category\": \"{class_name}\"}},\n"
            f"  {{\"text\": \"another email...\", \"category\": \"{class_name}\"}}\n"
            f"]\n\n"
            f"Requirements:\n"
            f"- Exactly {count} objects in the array\n"
            f"- Each email text 50-200 words, varied styles\n"
            f"- Start with [ and end with ]\n"
            f"- No markdown, no extra text"
        )

        logger.info(f"Generating {count} examples for class: {class_name}")

        response = self.genai_client.evaluate(
            text=user_prompt,
            genai_config={
                "model": "gpt-4.1",
                "system_prompt": system_prompt,
                "query": "{input}",
                "temperature": 0.7,
                "top_p": 0.9,
            }
        )

        if not response or "error" in response:
            logger.error(f"GenAI error for {class_name}: {response}")
            return [], count

        raw = response.output if isinstance(response.output, str) else json.dumps(response.output)
        parsed = self._parse_response(raw, class_name)

        records = []
        failed = 0
        for ex in parsed[:count]:
            text_val = (
                ex.get("text", "").strip()
                or ex.get("body", "").strip()
                or f"{ex.get('subject', '')} {ex.get('body', '')}".strip()
            )
            if not text_val:
                failed += 1
                continue
            records.append({
                "id": f"rec-{str(uuid4())[:8]}",
                "text": text_val,
                "category": class_name,
                "metadata": {
                    "source": "synthetic_generation",
                    "generated": True,
                    "original_content": ex,
                },
            })

        failed += max(0, count - len(parsed))
        logger.info(f"  → {class_name}: {len(records)} records ({failed} failed)")
        return records, failed

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_response(text: str, class_name: str) -> List[Dict[str, Any]]:
        """Extract list of dicts from an LLM JSON response."""
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        text = text.strip()

        # Try array extraction first
        start = text.find('[')
        end = text.rfind(']')
        if start != -1 and end != -1 and start < end:
            try:
                parsed = json.loads(text[start:end + 1])
                if isinstance(parsed, list):
                    return [e for e in parsed if isinstance(e, dict)]
            except json.JSONDecodeError as e:
                logger.warning(f"JSON array parse failed for {class_name}: {e}")

        # Fallback: try single object
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1 and start < end:
            try:
                obj = json.loads(text[start:end + 1])
                if isinstance(obj, dict):
                    return [obj]
            except json.JSONDecodeError:
                pass

        logger.warning(f"No valid JSON found for {class_name}. Preview: {text[:200]}")
        return []
