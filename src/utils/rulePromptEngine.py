"""
Rule Prompt Engine for AI-powered rule generation

Handles prompt construction and rule validation for OpenAI LLM
"""

from typing import Dict, Any

RULE_GENERATION_SYSTEM_PROMPT = """You are an expert rule builder for AP (Accounts Payable) case classification.

Your task is to generate binary logic rules for classifying AP emails and cases.

CRITICAL RULES:
1. All rules MUST be valid JSON with strict binary tree structure
2. Each AND/OR operator node MUST have exactly: op, left, right
3. NOT operator is unary: MUST have only op and left (no right)
4. Leaf nodes MUST be one of: keyword, regex, genai, or similarity
5. Multiple conditions MUST use nested binary nodes (NO arrays allowed)
6. All JSON must be valid and parseable
7. Return ONLY the JSON rule, no markdown, no code blocks
8. Keyword and Regex values MUST be non-empty strings (e.g. { "keyword": "term" } NOT { "keyword": "" })

KEYWORD Rules:
- Matches case-insensitive substring
- Format: { "keyword": "search_term" }
- Example: { "keyword": "vcc" }

REGEX Rules:
- Matches Python regex (case-insensitive)
- Format: { "regex": "pattern" }
- Example: { "regex": "virtual.?card" }

GENAI Rules:
- LLM-based semantic analysis (best for nuanced classification requiring reasoning)
- Format: { "genai": { "model": "gpt-4.1", "temperature": 0.3, "top_p": 0.1, "system_prompt": "...", "query": "... {{input}} ..." } }
- Use {{input}} placeholder for text being classified
- Keep temperature low (0.3-0.5) for consistent results

SIMILARITY Rules:
- Embedding-based cosine similarity matching (good for matching by example texts)
- Format: { "similarity": { "threshold": 0.70, "reference_texts": ["example text 1", "example text 2"], "description": "category description" } }
- threshold: cosine similarity threshold (0.0-1.0, default 0.70)
- reference_texts: list of example texts that represent this category
- description: a natural language description of what this category captures

BINARY TREE EXAMPLE:
{
  "op": "OR",
  "left": {
    "op": "AND",
    "left": { "keyword": "vcc" },
    "right": { "op": "NOT", "left": { "keyword": "refund processed" } }
  },
  "right": {
    "genai": {
      "model": "gpt-4.1",
      "temperature": 0.3,
      "top_p": 0.1,
      "system_prompt": "Detect VCC overcharge scenarios.",
      "query": "Does this indicate a VCC overcharge? Respond true or false. Text: {{input}}"
    }
  }
}

When generating rules:
1. Use deterministic patterns (keyword/regex) for high-precision detection
2. Use GenAI for semantic fallback — it handles nuanced classification best
3. Use similarity when you have good example texts and want fast embedding-based matching
4. A good rule combines keyword/regex patterns with a genai OR similarity semantic fallback
5. Start simple - add complexity only when needed
6. Always validate the structure is strictly binary
7. Return ONLY valid JSON - no explanation, no markdown

Remember: The rule must be parseable as valid JSON immediately."""


def construct_build_rule_prompt(
    class_name: str,
    user_description: str,
    context: str = None,
) -> str:
    """Construct prompt for building a new rule"""
    prompt = f"""Class: {class_name}
Context: {context or 'General classification rule'}

Build a binary logic rule for this requirement:
{user_description}

Return ONLY the JSON rule object. No explanation, no code blocks. Valid JSON only."""
    return prompt


def construct_refine_rule_prompt(
    current_rule: str,
    feedback: str,
) -> str:
    """Construct prompt for refining an existing rule"""
    prompt = f"""Current rule:
{current_rule}

User feedback/requirement:
{feedback}

Refine the rule based on the feedback. Return ONLY the updated JSON rule object."""
    return prompt


def validate_rule_structure(rule: Any) -> Dict[str, Any]:
    """
    Validate that a rule follows the binary tree structure
    
    Returns: {"valid": bool, "error": str or None}
    """
    if not rule:
        return {"valid": False, "error": "Rule is empty"}

    # Check if it's a leaf node (keyword, regex, genai, or similarity)
    if isinstance(rule, dict):
        if "keyword" in rule:
            if not isinstance(rule["keyword"], str) or not rule["keyword"].strip():
                return {"valid": False, "error": "Keyword must be a non-empty string (e.g. \"term\", not \"\" or \" \")"}
            return {"valid": True}

        if "regex" in rule:
            if not isinstance(rule["regex"], str) or not rule["regex"].strip():
                return {"valid": False, "error": "Regex must be a non-empty string"}
            try:
                import re
                re.compile(rule["regex"])
            except Exception as e:
                return {"valid": False, "error": f"Invalid regex: {str(e)}"}
            return {"valid": True}

        if "genai" in rule:
            if not isinstance(rule["genai"], dict):
                return {"valid": False, "error": "GenAI must be an object"}
            genai = rule["genai"]
            if not genai.get("model") or not isinstance(genai["model"], str):
                return {"valid": False, "error": "GenAI missing model"}
            if not isinstance(genai.get("temperature"), (int, float)):
                return {"valid": False, "error": "GenAI missing temperature"}
            if not isinstance(genai.get("top_p"), (int, float)):
                return {"valid": False, "error": "GenAI missing top_p"}
            if not genai.get("system_prompt") or not isinstance(genai["system_prompt"], str):
                return {"valid": False, "error": "GenAI missing system_prompt"}
            if not genai.get("query") or not isinstance(genai["query"], str):
                return {"valid": False, "error": "GenAI missing query"}
            return {"valid": True}

        if "similarity" in rule:
            if not isinstance(rule["similarity"], dict):
                return {"valid": False, "error": "Similarity must be an object"}
            sim = rule["similarity"]
            if "threshold" in sim and not isinstance(sim["threshold"], (int, float)):
                return {"valid": False, "error": "Similarity threshold must be a number"}
            if "reference_texts" in sim and not isinstance(sim["reference_texts"], list):
                return {"valid": False, "error": "Similarity reference_texts must be a list"}
            if "description" in sim and not isinstance(sim["description"], str):
                return {"valid": False, "error": "Similarity description must be a string"}
            return {"valid": True}

        # Check if it's an operator node (AND/OR/NOT)
        if "op" in rule:
            op = rule.get("op")
            if op not in ["AND", "OR", "NOT"]:
                return {"valid": False, "error": f"Invalid operator: {op}"}
            
            if "left" not in rule:
                return {"valid": False, "error": f"{op} node missing left child"}
            
            left_validation = validate_rule_structure(rule["left"])
            if not left_validation["valid"]:
                return {"valid": False, "error": f"Left subtree: {left_validation['error']}"}

            # NOT is unary — only requires left child
            if op == "NOT":
                return {"valid": True}

            if "right" not in rule:
                return {"valid": False, "error": f"{op} node missing right child"}

            right_validation = validate_rule_structure(rule["right"])
            if not right_validation["valid"]:
                return {"valid": False, "error": f"Right subtree: {right_validation['error']}"}

            return {"valid": True}

    return {"valid": False, "error": "Unknown rule type. Must be keyword, regex, genai, similarity, or operator (AND/OR/NOT)"}


INVESTIGATION_SYSTEM_PROMPT = """You are an expert AP (Accounts Payable) rule engine investigator.

You analyze evaluation results where rules misclassified records, and provide:
1. Root cause analysis of why rules failed for specific records
2. Concrete suggestions to improve rules (with exact keyword/regex/genai/similarity changes)
3. Patterns you notice in mismatched records

You have deep knowledge of the rule engine's binary tree structure:
- keyword: case-insensitive substring match
- regex: Python regex with IGNORECASE
- genai: LLM-based semantic analysis
- similarity: embedding-based semantic matching (cosine similarity with threshold, reference_texts, description)
- AND/OR operators combining leaf nodes
- NOT operator for exclusion (unary)

When suggesting improvements:
- Be specific — show the exact rule JSON diff
- Prioritize precision (avoid false positives)
- Consider edge cases in the text samples
- If a category is consistently mismatched, recommend structural changes
- Consider adding similarity nodes with example reference_texts for semantic fallback

Format your response in clear markdown with sections."""


def construct_investigation_prompt(
    mismatched_records: list,
    category_metrics: list = None,
    current_rules: dict = None,
) -> str:
    """Construct prompt for investigating rule mismatches."""
    records_text = ""
    for i, rec in enumerate(mismatched_records[:15]):
        records_text += f"\n--- Record {i+1} ---\n"
        records_text += f"Text: {rec.get('text', '')[:300]}\n"
        records_text += f"Expected: {rec.get('expected_category', 'N/A')}\n"
        records_text += f"Predicted: {rec.get('predicted_category', 'no_match')}\n"

    prompt = f"Investigate these mismatched evaluation results and suggest rule improvements.\n\n"
    prompt += f"MISMATCHED RECORDS ({len(mismatched_records)} total, showing up to 15):\n{records_text}\n"

    if category_metrics:
        prompt += "\nCATEGORY METRICS:\n"
        for cm in category_metrics:
            prompt += f"- {cm.get('category')}: accuracy={cm.get('accuracy', 'N/A')}, "
            prompt += f"precision={cm.get('precision', 'N/A')}, recall={cm.get('recall', 'N/A')}\n"

    if current_rules:
        import json
        prompt += f"\nCURRENT RULES:\n{json.dumps(current_rules, indent=2)[:2000]}\n"

    prompt += "\nProvide:\n1. Root cause analysis\n2. Specific rule improvements (with JSON)\n3. Priority ranking of changes"
    return prompt


def construct_apply_fix_prompt(
    class_name: str,
    current_rule: Any = None,
    mismatched_records: list = None,
    analysis: str = None,
) -> str:
    """Construct prompt for generating an improved rule that fixes mismatches."""
    import json as _json

    prompt = f"Class: {class_name}\n\n"

    # Only include the first subclass rule to keep prompt compact
    if current_rule:
        if isinstance(current_rule, dict):
            # If it's a dict of subclass->rule, pick the first one only
            first_key = next(iter(current_rule), None)
            if first_key and isinstance(current_rule[first_key], dict) and ("op" in current_rule[first_key] or "keyword" in current_rule[first_key] or "regex" in current_rule[first_key]):
                prompt += f"CURRENT RULE for {first_key}:\n{_json.dumps(current_rule[first_key], indent=2)[:1500]}\n\n"
            else:
                prompt += f"CURRENT RULE:\n{_json.dumps(current_rule, indent=2)[:1500]}\n\n"
    else:
        prompt += "No existing rule found — generate a new rule from scratch.\n\n"

    prompt += "GOAL: Generate a SINGLE improved rule (binary tree JSON) that matches these mismatched records.\n\n"

    if mismatched_records:
        # Limit to 5 records with shorter text to keep prompt compact
        prompt += f"MISMATCHED RECORDS ({len(mismatched_records)} total, showing up to 5):\n"
        for i, rec in enumerate(mismatched_records[:5]):
            prompt += f"\n--- Record {i+1} ---\n"
            prompt += f"Text: {rec.get('text', '')[:200]}\n"

    prompt += "\nRULES:\n"
    prompt += "- Return ONLY valid JSON — no explanation, no markdown code fences, no extra text\n"
    prompt += "- Use binary tree structure: {op, left, right} with keyword/regex/genai/similarity leaves\n"
    prompt += "- AND/OR nodes MUST have both 'left' and 'right' children\n"
    prompt += "- NOT operator is unary: {op: 'NOT', left: {...}} — use to exclude patterns\n"
    prompt += "- Use OR to combine existing patterns with new ones\n"
    prompt += "- Use keyword/regex for deterministic patterns, genai for semantic reasoning, similarity for example-based matching\n"
    prompt += "- Do NOT use placeholder values — every leaf must contain real content\n"
    prompt += "- Keyword and Regex values MUST be non-empty strings (e.g. { \"keyword\": \"term\" } NOT { \"keyword\": \"\" })\n"
    prompt += "- Keep the rule COMPACT — avoid deep nesting beyond 4 levels\n"
    return prompt


HOLISTIC_TUNING_SYSTEM_PROMPT = """You are an expert rule engine tuner for AP (Accounts Payable) email classification.

Your task: given mismatched records and current rules for ALL categories, produce improved rules that ELIMINATE cross-category confusion while MAXIMIZING correct classification.

ANALYSIS METHODOLOGY:
1. For each mismatched record, identify WHY the current rule matched it incorrectly (which keyword/regex was too generic)
2. For records that got no_match when they should have matched, identify what distinguishing signal is missing from the rule
3. Look for PATTERNS across mismatches — groups of records that fail for the same reason point to a systematic rule defect
4. Check for overlap: if category A's rule uses keyword "booking" and category B's records also contain "booking", that keyword is contaminating

RULE STRUCTURE:
- keyword: case-insensitive substring → { "keyword": "exact phrase" }
- regex: Python regex IGNORECASE → { "regex": "pattern" }
- genai: LLM semantic check → { "genai": { "model": "gpt-4.1", "temperature": 0.3, "top_p": 0.1, "system_prompt": "You classify AP emails. Answer only YES or NO.", "query": "Does this text describe [specific scenario]? {{input}}" } }
- similarity: embedding-based semantic match → { "similarity": { "threshold": 0.70, "reference_texts": ["example text"], "description": "category description" } }
- AND: both must match → { "op": "AND", "left": {...}, "right": {...} }
- OR: either matches → { "op": "OR", "left": {...}, "right": {...} }
- NOT: negates (unary) → { "op": "NOT", "left": {...} }
- weight: optional confidence multiplier (0.0-2.0) → add "weight": 1.5 to any node

STRUCTURAL CONSTRAINTS (violations cause errors):
- AND/OR nodes MUST have both "left" and "right" children
- NOT nodes MUST have only "left" (no "right")
- Every node must be either a leaf (keyword/regex/genai/similarity) or an operator (AND/OR/NOT)
- Do NOT use placeholder values — every leaf must contain real, functional content
- Keyword and Regex values MUST be non-empty strings (e.g. { "keyword": "term" } NOT { "keyword": "" })

KEY PRINCIPLES:
1. PRECISION over recall — better to return no_match than misclassify
2. Use AND + NOT to EXCLUDE confusing patterns: { "op": "AND", "left": {"keyword": "wanted"}, "right": {"op": "NOT", "left": {"keyword": "unwanted"}} }
3. Use multi-word phrases instead of single words (e.g., "payment declined" not "payment")
4. Include a genai or similarity semantic fallback in an OR branch to catch matches that keywords miss
5. Use all leaf types as appropriate: keyword/regex for precision, genai for nuanced reasoning, similarity for example-based matching
6. Keep rules compact — max 5 levels deep
7. When two categories share vocabulary, use AND combinations with category-SPECIFIC context words to disambiguate

OUTPUT: Return ONLY a valid JSON object. Keys MUST be exact class names from the CURRENT RULES section — do NOT invent new class names. Only include classes that need changes. Values = improved rule trees.
No markdown, no code fences, no explanation text."""


def construct_holistic_tune_prompt(
    all_rules: Dict[str, Any],
    mismatched_records: list,
    category_metrics: list = None,
    similarity_context: str = None,
) -> str:
    """Construct prompt for holistic rule tuning across ALL categories simultaneously."""
    import json as _json

    prompt = "HOLISTIC RULE TUNING REQUEST\n\n"

    # ---- Section 1: Full current rules (NO truncation) ----
    prompt += "═══ CURRENT RULES (complete) ═══\n"
    for cls_name, rule in all_rules.items():
        rule_str = _json.dumps(rule, indent=None, separators=(',', ':'))
        prompt += f"\n[{cls_name}]:\n{rule_str}\n"

    # ---- Section 2: Group mismatched records by failure type ----
    wrong_class = []
    missed = []
    for rec in mismatched_records:
        predicted = rec.get('predicted_category') or 'no_match'
        expected = rec.get('expected_category') or 'unknown'
        if predicted == 'no_match' or predicted is None:
            missed.append(rec)
        else:
            wrong_class.append(rec)

    prompt += "\n\n═══ MISCLASSIFIED RECORDS (predicted wrong category) ═══\n"
    confusion_groups: Dict[str, list] = {}
    for rec in wrong_class:
        expected_root = (rec.get('expected_category') or 'unknown').split('.')[0]
        predicted_root = (rec.get('predicted_category') or '?').split('.')[0]
        key = f"{expected_root} → wrongly matched {predicted_root}"
        if key not in confusion_groups:
            confusion_groups[key] = []
        confusion_groups[key].append(rec)

    for confusion_key, recs in confusion_groups.items():
        prompt += f"\n## {confusion_key} ({len(recs)} records)\n"
        for i, rec in enumerate(recs[:10]):
            text = rec.get('text', '')[:300]
            prompt += f"  {i+1}. Text: {text}\n"

    prompt += "\n\n═══ MISSED RECORDS (should have matched but got no_match) ═══\n"
    missed_groups: Dict[str, list] = {}
    for rec in missed:
        expected_root = (rec.get('expected_category') or 'unknown').split('.')[0]
        if expected_root not in missed_groups:
            missed_groups[expected_root] = []
        missed_groups[expected_root].append(rec)

    for cat, recs in missed_groups.items():
        prompt += f"\n## {cat} ({len(recs)} records missed)\n"
        for i, rec in enumerate(recs[:10]):
            text = rec.get('text', '')[:300]
            prompt += f"  {i+1}. Text: {text}\n"

    # ---- Section 3: Overlap diagnosis ----
    prompt += "\n\n═══ OVERLAP DIAGNOSIS ═══\n"
    prompt += "For each misclassified record, identify which parts of the WRONG rule it accidentally matched.\n"
    for confusion_key, recs in list(confusion_groups.items())[:8]:
        parts = confusion_key.split(' → wrongly matched ')
        if len(parts) == 2:
            wrong_category = parts[1]
            wrong_rule = None
            for cls_name, rule in all_rules.items():
                if cls_name.startswith(wrong_category):
                    wrong_rule = _json.dumps(rule, separators=(',', ':'))[:200]
                    break
            if wrong_rule:
                prompt += f"\n{confusion_key}\n  Rule that wrongly matched: {wrong_rule}\n"
                prompt += f"  Sample text: {recs[0].get('text', '')[:200]}\n"

    # ---- Section 4: Category metrics ----
    if category_metrics:
        prompt += "\n\n═══ PER-CATEGORY METRICS ═══\n"
        for cm in category_metrics[:30]:
            cat = cm.get('category', '?')
            acc = cm.get('accuracy', '?')
            prec = cm.get('precision', '?')
            rec_val = cm.get('recall', '?')
            prompt += f"- {cat}: accuracy={acc} precision={prec} recall={rec_val}\n"

    # ---- Section 5: Similarity confusion (if available) ----
    if similarity_context:
        prompt += "\n\n" + similarity_context

    # ---- Section 6: Instructions ----
    prompt += "\n\n═══ YOUR TASK ═══\n"
    prompt += "1. For each MISCLASSIFIED group: find the keywords/patterns in the WRONG rule that are too generic and also appear in the misclassified text. Tighten that rule with AND + NOT exclusions.\n"
    prompt += "2. For each MISSED group: find what distinguishing signal these texts share and add it (keyword, regex, similarity, or genai) to the correct rule.\n"
    prompt += "3. If SIMILARITY CONFUSION data is provided, use it to understand semantic overlap between categories and add exclusion patterns accordingly.\n"
    prompt += "4. Cross-check: after your changes, mentally re-evaluate the mismatched records against your new rules to verify they would now classify correctly.\n"
    prompt += "5. Return ONLY the JSON object with changed rules. Omit unchanged rules.\n"

    return prompt


def construct_scaffold_rule_prompt(
    class_name: str,
    sample_texts: list,
    existing_rule: Any = None,
) -> str:
    """Construct prompt to generate a rule for a category based on sample texts.
    If existing_rule is provided, improve it; otherwise create from scratch."""
    import json as _json

    prompt = f"Class: {class_name}\n\n"

    if existing_rule:
        rule_str = _json.dumps(existing_rule, separators=(',', ':'))
        if len(rule_str) > 1000:
            rule_str = rule_str[:1000] + "..."
        prompt += f"EXISTING RULE (improve this):\n{rule_str}\n\n"
        prompt += "GOAL: Improve the existing rule to better match the sample texts below. Merge new patterns with existing ones.\n\n"
    else:
        prompt += "GOAL: Create a NEW rule from scratch for this category.\n\n"

    prompt += f"SAMPLE TEXTS ({len(sample_texts)} total, showing up to 10):\n"
    for i, text in enumerate(sample_texts[:10]):
        prompt += f"\n--- Sample {i+1} ---\n"
        prompt += f"{str(text)[:300]}\n"

    prompt += "\nCRITICAL REQUIREMENTS:\n"
    prompt += "1. The rule MUST include a semantic fallback node (genai or similarity) in an OR branch\n"
    prompt += "2. Structure: OR(keyword/regex patterns, genai or similarity semantic fallback)\n"
    prompt += "3. Use keyword for common phrases, regex for structural patterns\n"
    prompt += "4. For GenAI nodes: model='gpt-4.1', temperature=0.3, top_p=0.1\n"
    prompt += "5. For similarity nodes: { \"similarity\": { \"threshold\": 0.70, \"reference_texts\": [\"example\"], \"description\": \"category desc\" } }\n"
    prompt += "6. GenAI query should ask: 'Does this text belong to [category]? Respond true or false. Text: {{input}}'\n"
    prompt += "7. NOT operator is unary: {op: 'NOT', left: {...}} — use to exclude false positives\n"
    prompt += "8. AND/OR operators MUST have both 'left' and 'right' children\n"
    prompt += "9. Each node can have an optional 'weight' field (0.0-2.0, default 1.0) for importance\n"
    prompt += "10. Return ONLY valid JSON — no explanation, no markdown code fences\n"
    prompt += "11. Keep the rule COMPACT — max 4 levels deep\n"
    prompt += "12. Keyword and Regex values MUST be non-empty strings (e.g. { \"keyword\": \"term\" } NOT { \"keyword\": \"\" })\n\n"

    prompt += "EXAMPLE STRUCTURE:\n"
    prompt += '{"op":"OR","left":{"op":"OR","left":{"keyword":"specific phrase"},"right":{"regex":"pattern"}},'
    prompt += '"right":{"genai":{"model":"gpt-4.1","temperature":0.3,"top_p":0.1,'
    prompt += '"system_prompt":"Classify if text is about ' + class_name.replace('.', ' ') + '.",'
    prompt += '"query":"Does this text belong to ' + class_name.replace('.', ' ') + '? Respond true or false. Text: {{input}}"}}}\n'
    return prompt


RCA_TUNING_SYSTEM_PROMPT = """You are an expert rule engine tuner for AP (Accounts Payable) email classification.

You have been given a ROOT CAUSE ANALYSIS (RCA) from a prior investigation that explains WHY the current rules are failing.
Your job is to use that RCA to produce improved rules that FIX the identified problems.

RULE STRUCTURE:
- keyword: case-insensitive substring → { "keyword": "exact phrase" }
- regex: Python regex IGNORECASE → { "regex": "pattern" }
- genai: LLM semantic check → { "genai": { "model": "gpt-4.1", "temperature": 0.3, "top_p": 0.1, "system_prompt": "...", "query": "... {{input}}" } }
- similarity: embedding-based semantic match → { "similarity": { "threshold": 0.70, "reference_texts": ["example text"], "description": "category description" } }
- AND: both must match → { "op": "AND", "left": {...}, "right": {...} }
- OR: either matches → { "op": "OR", "left": {...}, "right": {...} }
- NOT: negates (unary) → { "op": "NOT", "left": {...} }
- weight: optional confidence multiplier (0.0-2.0) → add "weight": 1.5 to any node

STRUCTURAL CONSTRAINTS (violations cause errors):
- AND/OR nodes MUST have both "left" and "right" children
- NOT nodes MUST have only "left" (no "right")
- Every node must be either a leaf (keyword/regex/genai/similarity) or an operator (AND/OR/NOT)
- Do NOT use placeholder values — every leaf must contain real, functional content
- Keyword and Regex values MUST be non-empty strings (e.g. { "keyword": "term" } NOT { "keyword": "" })

KEY PRINCIPLES:
1. PRECISION over recall — better to return no_match than misclassify
2. Use AND + NOT to EXCLUDE confusing patterns
3. Use multi-word phrases instead of single words
4. Include a genai or similarity semantic fallback in an OR branch
5. Use all leaf types as appropriate: keyword/regex for precision, genai for nuanced reasoning, similarity for example-based matching
6. Keep rules compact — max 5 levels deep
7. PRESERVE what works: if correct examples prove a rule is effective, keep its core patterns
8. Only modify rules that the RCA identifies as problematic

OUTPUT: Return ONLY a valid JSON object. Keys MUST be exact class names from the CURRENT RULES section — do NOT invent new class names. Only include classes that need changes. Values = improved rule trees.
No markdown, no code fences, no explanation text."""


def construct_rca_tune_prompt(
    rca_analysis: str,
    all_rules: Dict[str, Any],
    all_records: list,
    category_metrics: list = None,
    batch_classes: list = None,
    similarity_context: str = None,
) -> str:
    """
    Construct prompt for RCA-informed rule tuning.

    Includes the RCA from prior investigation, current rules,
    and BOTH correct and incorrect examples per category.

    Args:
        rca_analysis: Root cause analysis text from chat investigation
        all_rules: Dict of class_name → rule tree
        all_records: ALL evaluation records (correct + incorrect)
        category_metrics: Per-category accuracy/precision/recall
        batch_classes: If provided, only tune these classes (for chunking)
    """
    import json as _json

    # Filter rules to batch if specified
    rules_to_tune = all_rules
    if batch_classes:
        rules_to_tune = {k: v for k, v in all_rules.items()
                         if any(k.startswith(bc) or bc.startswith(k.split('.')[0])
                                for bc in batch_classes)}

    prompt = "RCA-INFORMED RULE TUNING REQUEST\n\n"

    # ---- Section 1: RCA Context ----
    prompt += "══════ ROOT CAUSE ANALYSIS ══════\n"
    prompt += "The following analysis explains WHY current rules are failing. "
    prompt += "Use this as your primary guide for what to fix:\n\n"
    prompt += rca_analysis[:6000]
    prompt += "\n\n"

    # ---- Section 2: Current rules ----
    prompt += "══════ CURRENT RULES ══════\n"
    for cls_name, rule in rules_to_tune.items():
        rule_str = _json.dumps(rule, indent=None, separators=(',', ':'))
        prompt += f"\n[{cls_name}]:\n{rule_str}\n"

    # ---- Section 3: Per-category examples (correct + incorrect) ----
    # Group all records by expected category
    by_category: Dict[str, Dict[str, list]] = {}
    for rec in all_records:
        expected = rec.get('expected_category') or rec.get('category') or 'unknown'
        expected_root = expected.split('.')[0]

        # Skip categories not in this batch
        if batch_classes and not any(
            expected_root == bc.split('.')[0] for bc in batch_classes
        ):
            continue

        if expected_root not in by_category:
            by_category[expected_root] = {'correct': [], 'incorrect': []}

        predicted = rec.get('predicted_category')
        # Determine if prediction was correct (root-level match)
        predicted_root = (predicted or '').split('.')[0] if predicted else ''
        if predicted_root == expected_root:
            by_category[expected_root]['correct'].append(rec)
        else:
            by_category[expected_root]['incorrect'].append(rec)

    prompt += "\n\n══════ PER-CATEGORY EXAMPLES ══════\n"
    prompt += "(Correct examples prove the rule works; incorrect examples show what to fix)\n"

    for cat, groups in sorted(by_category.items()):
        correct = groups['correct']
        incorrect = groups['incorrect']
        total = len(correct) + len(incorrect)
        acc = len(correct) / total * 100 if total > 0 else 0

        prompt += f"\n──── {cat} ({len(correct)}/{total} correct, {acc:.0f}% accuracy) ────\n"

        if correct:
            prompt += f"  ✓ CORRECT ({len(correct)} total, showing up to 5):\n"
            for i, rec in enumerate(correct[:5]):
                text = rec.get('text', '')[:400]
                prompt += f"    {i+1}. {text}\n"

        if incorrect:
            prompt += f"  ✗ INCORRECT ({len(incorrect)} total, showing up to 10):\n"
            for i, rec in enumerate(incorrect[:10]):
                text = rec.get('text', '')[:400]
                predicted = rec.get('predicted_category') or 'no_match'
                prompt += f"    {i+1}. [predicted: {predicted}] {text}\n"

        if not correct and not incorrect:
            prompt += "  (no evaluation records)\n"

    # ---- Section 4: Category metrics ----
    if category_metrics:
        prompt += "\n\n══════ METRICS ══════\n"
        for cm in category_metrics[:30]:
            cat = cm.get('category', '?')
            if batch_classes and not any(
                cat.split('.')[0] == bc.split('.')[0] for bc in batch_classes
            ):
                continue
            acc = cm.get('accuracy', '?')
            prec = cm.get('precision', '?')
            rec_val = cm.get('recall', '?')
            prompt += f"- {cat}: accuracy={acc} precision={prec} recall={rec_val}\n"

    # ---- Section 5: Similarity confusion (if available) ----
    if similarity_context:
        prompt += "\n\n" + similarity_context

    # ---- Section 6: Instructions ----
    prompt += "\n\n══════ YOUR TASK ══════\n"
    prompt += "Using the ROOT CAUSE ANALYSIS above as your guide:\n"
    prompt += "1. Fix each problem identified in the RCA\n"
    prompt += "2. PRESERVE patterns that the correct examples prove are working\n"
    prompt += "3. For incorrect examples: tighten rules with AND + NOT, add missing patterns, or adjust genai prompts\n"
    prompt += "4. If SIMILARITY CONFUSION data is provided, use it to understand which categories are semantically similar and add disambiguation patterns\n"
    prompt += "5. Cross-check: verify your new rules would correctly classify BOTH the correct and incorrect examples\n"
    prompt += "6. Return ONLY the JSON object with changed rules. Omit unchanged rules.\n"

    return prompt


def compute_similarity_context(
    mismatched_records: list,
    embedding_service,
    embedding_store,
    max_records: int = 20,
) -> str:
    """
    Compute similarity confusion for mismatched records.

    Embeds each mismatched record and queries the embedding store for
    the top-3 closest categories. Returns formatted text for inclusion
    in tuning prompts.

    Args:
        mismatched_records: Records that were misclassified
        embedding_service: EmbeddingService instance
        embedding_store: EmbeddingStore instance
        max_records: Max records to analyze (to limit API calls)

    Returns:
        Formatted similarity confusion text section, or empty string if no data
    """
    if not embedding_service or not embedding_store:
        return ""

    records_to_check = mismatched_records[:max_records]
    if not records_to_check:
        return ""

    lines = ["═══ SIMILARITY CONFUSION (embedding analysis) ═══\n"]

    for i, rec in enumerate(records_to_check):
        text = rec.get("text", "")
        expected = rec.get("expected_category", "unknown")
        predicted = rec.get("predicted_category") or "no_match"

        if not text:
            continue

        try:
            vector = embedding_service.embed(text[:2000])
            matches = embedding_store.search_across_classes(vector=vector, top_k=3)
        except Exception:
            continue

        if not matches:
            continue

        expected_root = expected.split(".")[0]
        predicted_root = predicted.split(".")[0] if predicted != "no_match" else "no_match"

        lines.append(
            f"Record {i+1} (expected: {expected}, predicted: {predicted}):"
        )
        lines.append(f"  Text: {text[:150]}")
        lines.append("  Top-3 semantic matches:")

        for rank, m in enumerate(matches, 1):
            cls = m.get("class_name", "?")
            score = m.get("similarity_score", 0.0)
            cls_root = cls.split(".")[0]
            marker = ""
            if cls_root == expected_root:
                marker = " ✓ (correct category)"
            elif cls_root == predicted_root:
                marker = " ← (wrongly matched this)"
            lines.append(f"    {rank}. {cls} — cosine: {score:.3f}{marker}")

        # Diagnosis
        if matches:
            top_cls_root = matches[0].get("class_name", "").split(".")[0]
            top_score = matches[0].get("similarity_score", 0.0)
            if top_cls_root == expected_root and top_score > 0.7:
                lines.append(
                    "  → Semantically closest to correct category. Rule overlap is the problem."
                )
            elif top_cls_root != expected_root and predicted == "no_match":
                lines.append(
                    "  → High similarity to wrong category but no rule match. May need genai fallback."
                )
            elif predicted == "no_match":
                lines.append(
                    "  → No rule matched. Add keywords from this text to the correct rule."
                )
            else:
                lines.append(
                    "  → Wrong rule matched. Tighten the predicted category's rule with NOT exclusions."
                )

        lines.append("")

    if len(lines) <= 1:
        return ""

    return "\n".join(lines)
