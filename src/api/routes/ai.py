"""
AI Rule Builder Routes

Endpoints for generating rules using OpenAI LLM
"""

import logging
import json
import asyncio
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.rule_engine.genai import GenAIClient
from src.rule_engine.config import ConfigLoader
from src.utils.rulePromptEngine import (
    RULE_GENERATION_SYSTEM_PROMPT,
    INVESTIGATION_SYSTEM_PROMPT,
    HOLISTIC_TUNING_SYSTEM_PROMPT,
    construct_build_rule_prompt,
    construct_refine_rule_prompt,
    construct_investigation_prompt,
    construct_apply_fix_prompt,
    construct_holistic_tune_prompt,
    construct_scaffold_rule_prompt,
    construct_rca_tune_prompt,
    RCA_TUNING_SYSTEM_PROMPT,
    validate_rule_structure,
    compute_similarity_context,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ai", tags=["AI"])


class BuildRuleRequest(BaseModel):
    class_name: str
    user_prompt: str
    context: Optional[str] = None


class BuildRuleResponse(BaseModel):
    success: bool
    rule: Optional[dict] = None
    explanation: Optional[str] = None
    error: Optional[str] = None


class RefineRuleRequest(BaseModel):
    class_name: str
    current_rule: dict
    feedback: str

config_loader = ConfigLoader()
settings = config_loader.load_settings()

@router.post("/build-rule", response_model=BuildRuleResponse)
async def build_rule(request: BuildRuleRequest) -> BuildRuleResponse:
    """
    Generate a rule using OpenAI LLM based on user description.
    
    The rule is generated using the binary tree structure required by the rule engine.
    """
    try:
        # Construct prompt
        user_prompt = construct_build_rule_prompt(
            request.class_name,
            request.user_prompt,
            request.context,
        )
    
        # Call OpenAI
        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
        response = await genai.generate_completion(
            system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.5,
            max_tokens=2000,
        )

        if not response or not response.get("content"):
            return BuildRuleResponse(
                success=False,
                error="Failed to generate rule from AI service",
            )

        # Extract and parse JSON from response
        content = response["content"].strip()
        
        # Try to find JSON in the response
        try:
            # Remove markdown code blocks if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            rule = json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {content[:200]}..., Error: {e}")
            return BuildRuleResponse(
                success=False,
                error=f"Invalid JSON in generated rule: {str(e)}",
            )

        # Validate rule structure
        validation = validate_rule_structure(rule)
        if not validation["valid"]:
            return BuildRuleResponse(
                success=False,
                error=f"Invalid rule structure: {validation.get('error', 'Unknown error')}",
            )

        return BuildRuleResponse(
            success=True,
            rule=rule,
            explanation=f"Rule generated for {request.class_name}. {len(json.dumps(rule))} characters.",
        )

    except Exception as e:
        logger.exception(f"Error building rule: {e}")
        return BuildRuleResponse(
            success=False,
            error=f"Internal server error: {str(e)}",
        )


@router.post("/refine-rule", response_model=BuildRuleResponse)
async def refine_rule(request: RefineRuleRequest) -> BuildRuleResponse:
    """
    Refine an existing rule based on user feedback.
    """
    try:
        current_rule_str = json.dumps(request.current_rule, indent=2)
        
        # Construct refinement prompt
        user_prompt = construct_refine_rule_prompt(
            current_rule_str,
            request.feedback,
        )

        # Call OpenAI
        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
        response = await genai.generate_completion(
            system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.5,
            max_tokens=2000,
        )

        if not response or not response.get("content"):
            return BuildRuleResponse(
                success=False,
                error="Failed to refine rule from AI service",
            )

        # Extract and parse JSON from response
        content = response["content"].strip()
        
        # Try to find JSON in the response
        try:
            # Remove markdown code blocks if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            rule = json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {content[:200]}..., Error: {e}")
            return BuildRuleResponse(
                success=False,
                error=f"Invalid JSON in refined rule: {str(e)}",
            )

        # Validate rule structure
        validation = validate_rule_structure(rule)
        if not validation["valid"]:
            return BuildRuleResponse(
                success=False,
                error=f"Invalid rule structure: {validation.get('error', 'Unknown error')}",
            )

        return BuildRuleResponse(
            success=True,
            rule=rule,
            explanation=f"Rule refined based on feedback.",
        )

    except Exception as e:
        logger.exception(f"Error refining rule: {e}")
        return BuildRuleResponse(
            success=False,
            error=f"Internal server error: {str(e)}",
        )


class InvestigateRequest(BaseModel):
    mismatched_records: list
    category_metrics: Optional[list] = None
    current_rules: Optional[dict] = None
    user_question: Optional[str] = None


class InvestigateResponse(BaseModel):
    success: bool
    analysis: Optional[str] = None
    error: Optional[str] = None


@router.post("/investigate-rules", response_model=InvestigateResponse)
async def investigate_rules(request: InvestigateRequest) -> InvestigateResponse:
    """
    Investigate mismatched evaluation results and suggest rule improvements.
    """
    try:
        if request.user_question:
            user_prompt = f"Follow-up question about the evaluation results:\n{request.user_question}\n\n"
            if request.mismatched_records:
                samples = ""
                for i, rec in enumerate(request.mismatched_records[:5]):
                    samples += f"\nRecord {i+1}: expected={rec.get('expected_category')}, "
                    samples += f"predicted={rec.get('predicted_category')}, "
                    samples += f"text={rec.get('text', '')[:200]}\n"
                user_prompt += f"Context — sample mismatched records:{samples}"
        else:
            user_prompt = construct_investigation_prompt(
                request.mismatched_records,
                request.category_metrics,
                request.current_rules,
            )

        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
        response = await genai.generate_completion(
            system_prompt=INVESTIGATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.5,
            max_tokens=3000,
        )

        if not response or not response.get("content"):
            return InvestigateResponse(
                success=False,
                error="Failed to get analysis from AI service",
            )

        return InvestigateResponse(
            success=True,
            analysis=response["content"],
        )

    except Exception as e:
        logger.exception(f"Error investigating rules: {e}")
        return InvestigateResponse(
            success=False,
            error=f"Internal server error: {str(e)}",
        )


class ApplyFixRequest(BaseModel):
    class_name: str
    mismatched_records: list
    analysis: Optional[str] = None


class ApplyFixResponse(BaseModel):
    success: bool
    class_name: Optional[str] = None
    version_id: Optional[str] = None
    rule: Optional[dict] = None
    explanation: Optional[str] = None
    error: Optional[str] = None


def _extract_json_rule(content: str) -> Optional[dict]:
    """Robustly extract a JSON rule object from AI response text."""
    import re

    # Strip markdown code fences
    if "```" in content:
        # Extract content between first ``` and last ```
        parts = content.split("```")
        for part in parts[1:]:
            candidate = part.strip()
            if candidate.startswith("json"):
                candidate = candidate[4:].strip()
            if candidate.startswith("{"):
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    pass

    # Try direct parse
    content = content.strip()
    if content.startswith("{"):
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

    # Try to find the outermost JSON object using brace matching
    start = content.find("{")
    if start != -1:
        depth = 0
        in_string = False
        escape = False
        end = start
        for i in range(start, len(content)):
            c = content[i]
            if escape:
                escape = False
                continue
            if c == "\\":
                escape = True
                continue
            if c == '"' and not escape:
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break

        if depth == 0 and end > start:
            try:
                return json.loads(content[start:end])
            except json.JSONDecodeError:
                pass

    return None


@router.post("/apply-fix", response_model=ApplyFixResponse)
async def apply_fix(request: ApplyFixRequest) -> ApplyFixResponse:
    """
    Generate an improved rule based on mismatched records and apply it
    as a new version of the criteria.
    """
    try:
        from src.api.dependencies import get_criteria_store
        criteria_store = get_criteria_store()

        # Fetch current rules for this class (may have subclasses like class_name.criteria_1)
        current_rules = {}
        target_classes = []
        try:
            all_classes = criteria_store.list_all_classes()
            for cls in all_classes:
                if cls == request.class_name or cls.startswith(request.class_name + "."):
                    rule = criteria_store.get_criteria(cls)
                    if rule:
                        current_rules[cls] = rule
                        target_classes.append(cls)
        except Exception as e:
            logger.warning(f"Could not fetch current rules for {request.class_name}: {e}")

        # Build prompt — pass all subclass rules so AI can improve them
        user_prompt = construct_apply_fix_prompt(
            class_name=request.class_name,
            current_rule=current_rules if current_rules else None,
            mismatched_records=request.mismatched_records,
            analysis=request.analysis,
        )

        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
        response = await genai.generate_completion(
            system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
            max_tokens=4000,
        )

        if not response or not response.get("content"):
            return ApplyFixResponse(
                success=False,
                error="Failed to generate improved rule from AI service",
            )

        # Parse the rule JSON — robust extraction
        content = response["content"].strip()
        rule = _extract_json_rule(content)
        if rule is None:
            # Retry once with a shorter prompt
            retry_prompt = (
                f"Generate a simple binary tree rule (JSON only, no markdown) for class '{request.class_name}' "
                f"that matches emails about: {', '.join(set(r.get('text', '')[:80] for r in request.mismatched_records[:3]))}. "
                f"Use keyword/regex leaves with OR/AND operators. Keep it under 20 nodes."
            )
            retry_resp = await genai.generate_completion(
                system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
                user_prompt=retry_prompt,
                temperature=0.1,
                max_tokens=2000,
            )
            if retry_resp and retry_resp.get("content"):
                rule = _extract_json_rule(retry_resp["content"].strip())

        if rule is None:
            return ApplyFixResponse(
                success=False,
                error="AI could not generate valid JSON rule after retry. Try again or simplify the request.",
            )

        # Validate
        validation = validate_rule_structure(rule)
        if not validation["valid"]:
            return ApplyFixResponse(
                success=False,
                error=f"Invalid rule structure: {validation.get('error')}",
            )

        # Save as new version — use first matching subclass or create new one
        save_class_name = target_classes[0] if target_classes else f"{request.class_name}.criteria_1"
        try:
            success, message = criteria_store.save_criteria(
                class_name=save_class_name,
                rule=rule,
                description=f"AI-improved rule based on {len(request.mismatched_records)} mismatched records",
                created_by="ai-investigation",
            )
            if not success:
                return ApplyFixResponse(
                    success=False,
                    rule=rule,
                    error=f"Rule generated but failed to save: {message}",
                )
        except Exception as e:
            return ApplyFixResponse(
                success=False,
                rule=rule,
                error=f"Rule generated but failed to save: {str(e)}",
            )

        return ApplyFixResponse(
            success=True,
            class_name=save_class_name,
            version_id=message,
            rule=rule,
            explanation=f"Improved rule saved for {save_class_name}: {message}",
        )

    except Exception as e:
        logger.exception(f"Error applying fix: {e}")
        return ApplyFixResponse(
            success=False,
            error=f"Internal server error: {str(e)}",
        )


class TuneRulesRequest(BaseModel):
    mismatched_records: list
    category_metrics: Optional[list] = None


class UpdatedRule(BaseModel):
    class_name: str
    version_id: Optional[str] = None
    rule: dict


class TuneRulesResponse(BaseModel):
    success: bool
    updated_rules: list = []
    errors: list = []
    summary: Optional[str] = None


def _extract_json_map(content: str) -> Optional[dict]:
    """Extract a JSON object mapping class names to rules from AI response."""
    result = _extract_json_rule(content)
    if result is None:
        return None
    # Validate it's a map of string->dict (not a single rule tree)
    if isinstance(result, dict) and not any(k in result for k in ("op", "keyword", "regex", "genai", "similarity")):
        return result
    return None


@router.post("/tune-rules", response_model=TuneRulesResponse)
async def tune_rules(request: TuneRulesRequest) -> TuneRulesResponse:
    """
    Holistic rule tuner — tunes ALL rules together considering cross-category
    overlap. Fetches all active rules, sends them with all mismatched records
    to AI, and saves the coordinated updates.
    """
    try:
        from src.api.dependencies import get_criteria_store
        criteria_store = get_criteria_store()

        # Fetch ALL active rules
        all_rules = {}
        try:
            all_classes = criteria_store.list_all_classes()
            for cls in all_classes:
                rule = criteria_store.get_criteria(cls)
                if rule:
                    all_rules[cls] = rule
        except Exception as e:
            logger.warning(f"Could not fetch all rules: {e}")

        if not all_rules:
            return TuneRulesResponse(
                success=False,
                errors=["No active rules found to tune"],
            )

        # Compute similarity context if embeddings are available
        sim_context = ""
        try:
            from src.rule_engine.embedding import EmbeddingService
            from src.infra.embedding_store import EmbeddingStore
            from src.api.dependencies import get_cosmos_client
            genai_cfg = settings['rule_engine'].get("genai", {})
            emb_svc = EmbeddingService(
                api_key=genai_cfg.get("api_key", ""),
                api_base=genai_cfg.get("api_base"),
                model=genai_cfg.get("embedding_model", "text-embedding-3-large"),
            )
            emb_store = EmbeddingStore(get_cosmos_client())
            sim_context = compute_similarity_context(
                mismatched_records=request.mismatched_records,
                embedding_service=emb_svc,
                embedding_store=emb_store,
                max_records=15,
            )
        except Exception as e:
            logger.warning(f"Similarity context not available: {e}")

        # Build holistic prompt
        user_prompt = construct_holistic_tune_prompt(
            all_rules=all_rules,
            mismatched_records=request.mismatched_records,
            category_metrics=request.category_metrics,
            similarity_context=sim_context,
        )

        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
        response = await genai.generate_completion(
            system_prompt=HOLISTIC_TUNING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
            max_tokens=16000,
            response_format={"type": "json_object"},
        )

        if not response or not response.get("content"):
            return TuneRulesResponse(
                success=False,
                errors=["Failed to get response from AI service"],
            )

        # Parse multi-rule JSON map
        content = response["content"].strip()
        rule_map = _extract_json_map(content)

        if rule_map is None:
            # Retry with same full context but explicit JSON instruction
            retry_prompt = user_prompt + (
                "\n\nIMPORTANT: Your previous response was not valid JSON. "
                "Return ONLY a JSON object mapping class names to rule trees. "
                "Example: {\"class.criteria_1\": {\"op\": \"AND\", \"left\": {\"keyword\": \"a\"}, \"right\": {\"keyword\": \"b\"}}}"
            )
            retry_resp = await genai.generate_completion(
                system_prompt=HOLISTIC_TUNING_SYSTEM_PROMPT,
                user_prompt=retry_prompt,
                temperature=0.05,
                max_tokens=16000,
                response_format={"type": "json_object"},
            )
            if retry_resp and retry_resp.get("content"):
                rule_map = _extract_json_map(retry_resp["content"].strip())

        if rule_map is None:
            return TuneRulesResponse(
                success=False,
                errors=["AI could not generate valid JSON rule map after retry"],
            )

        # Validate and save each rule
        updated_rules = []
        errors = []
        for cls_name, rule in rule_map.items():
            # Validate structure
            validation = validate_rule_structure(rule)
            if not validation["valid"]:
                errors.append(f"{cls_name}: invalid rule — {validation.get('error')}")
                continue

            # Determine target class — only update existing classes
            save_target = cls_name
            if cls_name not in all_rules:
                # Try to find matching subclass
                root = cls_name.split('.')[0]
                matches = [c for c in all_rules if c == root or c.startswith(root + ".")]
                if matches:
                    save_target = matches[0]
                else:
                    errors.append(f"{cls_name}: skipped — class does not exist (tuner cannot create new classes)")
                    continue

            try:
                success, message = criteria_store.save_criteria(
                    class_name=save_target,
                    rule=rule,
                    description=f"AI holistic tuning — coordinated update based on {len(request.mismatched_records)} mismatches",
                    created_by="ai-holistic-tuner",
                )
                if success:
                    updated_rules.append(UpdatedRule(
                        class_name=save_target,
                        version_id=message,
                        rule=rule,
                    ))
                else:
                    errors.append(f"{save_target}: save failed — {message}")
            except Exception as e:
                errors.append(f"{save_target}: save error — {str(e)}")

        return TuneRulesResponse(
            success=len(updated_rules) > 0,
            updated_rules=[r.model_dump() for r in updated_rules],
            errors=errors,
            summary=f"Updated {len(updated_rules)} rules, {len(errors)} errors" if updated_rules else None,
        )

    except Exception as e:
        logger.exception(f"Error in holistic rule tuning: {e}")
        return TuneRulesResponse(
            success=False,
            errors=[f"Internal server error: {str(e)}"],
        )


class TuneWithRCARequest(BaseModel):
    rca_analysis: str
    all_records: list
    category_metrics: Optional[list] = None


@router.post("/tune-rules-with-rca")
async def tune_rules_with_rca(request: TuneWithRCARequest):
    """
    RCA-informed rule tuner with verification — streams SSE events:
      phase:tuning → phase:verifying → result (final JSON with before/after)
    """
    async def event_stream():
        def sse(event: str, data):
            return f"event: {event}\ndata: {json.dumps(data)}\n\n"

        try:
            yield sse("phase", {"status": "tuning", "message": "Loading rules and preparing RCA analysis..."})

            from src.api.dependencies import get_criteria_store
            criteria_store = get_criteria_store()

            # Fetch ALL active rules
            all_rules = {}
            try:
                all_classes = criteria_store.list_all_classes()
                for cls in all_classes:
                    rule = criteria_store.get_criteria(cls)
                    if rule:
                        all_rules[cls] = rule
            except Exception as e:
                logger.warning(f"Could not fetch all rules: {e}")

            if not all_rules:
                yield sse("result", {
                    "success": False, "updated_rules": [], "errors": ["No active rules found to tune"],
                    "summary": None, "verification": None,
                })
                return

            settings = ConfigLoader().load_settings()
            genai = GenAIClient(
                api_key=settings["rule_engine"].get("genai", {}).get("api_key", None),
                api_base=settings["rule_engine"].get("genai", {}).get("api_base", None)
            )

            # Compute similarity context
            sim_context = ""
            try:
                from src.rule_engine.embedding import EmbeddingService
                from src.infra.embedding_store import EmbeddingStore
                from src.api.dependencies import get_cosmos_client
                genai_cfg = settings["rule_engine"].get("genai", {})
                emb_svc = EmbeddingService(
                    api_key=genai_cfg.get("api_key", ""),
                    api_base=genai_cfg.get("api_base"),
                    model=genai_cfg.get("embedding_model", "text-embedding-3-large"),
                )
                emb_store = EmbeddingStore(get_cosmos_client())
                incorrect_records = []
                for rec in request.all_records:
                    expected = rec.get("expected_category") or rec.get("category") or ""
                    predicted = rec.get("predicted_category") or ""
                    if expected.split(".")[0] != (predicted.split(".")[0] if predicted else ""):
                        incorrect_records.append(rec)
                sim_context = compute_similarity_context(
                    mismatched_records=incorrect_records,
                    embedding_service=emb_svc,
                    embedding_store=emb_store,
                    max_records=15,
                )
            except Exception as e:
                logger.warning(f"Similarity context not available for RCA tune: {e}")

            # Identify categories that need tuning
            categories_with_errors = set()
            for rec in request.all_records:
                expected = rec.get("expected_category") or rec.get("category") or ""
                predicted = rec.get("predicted_category") or ""
                expected_root = expected.split(".")[0]
                predicted_root = predicted.split(".")[0] if predicted else ""
                if expected_root and expected_root != predicted_root:
                    categories_with_errors.add(expected_root)

            classes_to_tune = []
            for cls in all_rules:
                cls_root = cls.split(".")[0]
                if cls_root in categories_with_errors:
                    classes_to_tune.append(cls)

            if not classes_to_tune:
                yield sse("result", {
                    "success": True, "updated_rules": [], "errors": [],
                    "summary": "No categories need tuning — all records classified correctly",
                    "verification": None,
                })
                return

            yield sse("phase", {"status": "tuning", "message": f"Tuning {len(classes_to_tune)} classes with AI..."})

            # Chunk into batches
            BATCH_SIZE = 6
            batches = [classes_to_tune[i:i + BATCH_SIZE]
                       for i in range(0, len(classes_to_tune), BATCH_SIZE)]

            all_updated_rules = []
            all_errors = []

            for batch_idx, batch_classes in enumerate(batches):
                yield sse("phase", {
                    "status": "tuning",
                    "message": f"Tuning batch {batch_idx + 1}/{len(batches)}: {', '.join(batch_classes)}",
                })

                user_prompt = construct_rca_tune_prompt(
                    rca_analysis=request.rca_analysis,
                    all_rules=all_rules,
                    all_records=request.all_records,
                    category_metrics=request.category_metrics,
                    batch_classes=batch_classes,
                    similarity_context=sim_context if sim_context else None,
                )

                resp = await genai.generate_completion(
                    system_prompt=RCA_TUNING_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.2,
                    max_tokens=16000,
                    response_format={"type": "json_object"},
                )

                rule_map = None
                if resp and resp.get("content"):
                    rule_map = _extract_json_map(resp["content"].strip())

                if rule_map is None and resp and resp.get("content"):
                    retry_prompt = (
                        "Your previous response was not valid JSON. "
                        "Return ONLY a JSON object: {\"class_name\": rule_tree, ...}\n\n"
                        + user_prompt
                    )
                    retry_resp = await genai.generate_completion(
                        system_prompt=RCA_TUNING_SYSTEM_PROMPT,
                        user_prompt=retry_prompt,
                        temperature=0.1,
                        max_tokens=16000,
                        response_format={"type": "json_object"},
                    )
                    if retry_resp and retry_resp.get("content"):
                        rule_map = _extract_json_map(retry_resp["content"].strip())

                if rule_map is None:
                    all_errors.append(
                        f"Batch {batch_idx + 1}: Could not parse AI response as JSON"
                    )
                    continue

                for cls_name, rule in rule_map.items():
                    validation = validate_rule_structure(rule)
                    if not validation["valid"]:
                        all_errors.append(
                            f"{cls_name}: invalid rule \u2014 {validation.get('error')}"
                        )
                        continue

                    save_target = cls_name
                    if cls_name not in all_rules:
                        root = cls_name.split(".")[0]
                        matches = [c for c in all_rules
                                   if c == root or c.startswith(root + ".")]
                        if matches:
                            save_target = matches[0]
                        else:
                            all_errors.append(
                                f"{cls_name}: skipped \u2014 class does not exist (tuner cannot create new classes)"
                            )
                            continue

                    try:
                        success, message = criteria_store.save_criteria(
                            class_name=save_target,
                            rule=rule,
                            description=(
                                f"RCA-informed tuning \u2014 "
                                f"{len(request.all_records)} records analyzed"
                            ),
                            created_by="ai-rca-tuner",
                        )
                        if success:
                            all_updated_rules.append(UpdatedRule(
                                class_name=save_target,
                                version_id=message,
                                rule=rule,
                            ))
                        else:
                            all_errors.append(f"{save_target}: save failed \u2014 {message}")
                    except Exception as e:
                        all_errors.append(f"{save_target}: save error \u2014 {str(e)}")

            # ---- VERIFICATION PHASE ----
            verification = None
            if all_updated_rules and request.all_records:
                yield sse("phase", {
                    "status": "verifying",
                    "message": f"Verifying tuned rules against {len(request.all_records)} records...",
                })

                try:
                    from src.rule_engine.engine import Engine
                    from src.api.dependencies import get_criteria_store
                    
                    # Use store-backed engine to see latest updates
                    # Note: We use a fresh engine instance to ensure no stale state, 
                    # and the criteria_store will fetch fresh data from DB (cache invalidated by save)
                    verify_store = get_criteria_store()
                    engine = Engine(criteria_store=verify_store)

                    tuned_classes = list(all_rules.keys())
                    before_correct = 0
                    after_correct = 0
                    total = 0
                    per_class_before = {}
                    per_class_after = {}
                    sample_improvements = []

                    for i, rec in enumerate(request.all_records):
                        text = rec.get("text", "")
                        expected = rec.get("expected_category") or rec.get("category") or ""
                        expected_root = expected.split(".")[0]
                        if not text or not expected_root:
                            continue
                        total += 1

                        # Before: from original evaluation
                        predicted_before = rec.get("predicted_category") or ""
                        predicted_before_root = predicted_before.split(".")[0] if predicted_before else ""
                        was_correct = predicted_before_root == expected_root
                        if was_correct:
                            before_correct += 1

                        if expected_root not in per_class_before:
                            per_class_before[expected_root] = {"correct": 0, "total": 0}
                        per_class_before[expected_root]["total"] += 1
                        if was_correct:
                            per_class_before[expected_root]["correct"] += 1

                        # After: re-evaluate with new rules
                        best_match = None
                        for class_name in tuned_classes:
                            try:
                                result = engine.evaluate_rules(text=text, class_name=class_name)
                                if result.get("final_decision") == "match":
                                    best_match = result.get("matched_category") or class_name
                                    break
                            except Exception:
                                continue

                        predicted_after = best_match or ""
                        predicted_after_root = predicted_after.split(".")[0] if predicted_after else ""
                        is_correct_now = predicted_after_root == expected_root
                        if is_correct_now:
                            after_correct += 1

                        if expected_root not in per_class_after:
                            per_class_after[expected_root] = {"correct": 0, "total": 0}
                        per_class_after[expected_root]["total"] += 1
                        if is_correct_now:
                            per_class_after[expected_root]["correct"] += 1

                        if not was_correct and is_correct_now and len(sample_improvements) < 10:
                            sample_improvements.append({
                                "text": text[:150],
                                "expected": expected_root,
                                "before": predicted_before_root or "no_match",
                                "after": predicted_after_root,
                            })

                        if (i + 1) % 10 == 0 or (i + 1) == len(request.all_records):
                            yield sse("phase", {
                                "status": "verifying",
                                "message": f"Verified {i + 1}/{len(request.all_records)} records...",
                                "progress": {"current": i + 1, "total": len(request.all_records)},
                            })

                    before_acc = round(before_correct / total * 100, 1) if total > 0 else 0
                    after_acc = round(after_correct / total * 100, 1) if total > 0 else 0

                    per_class_detail = []
                    all_cats = set(list(per_class_before.keys()) + list(per_class_after.keys()))
                    for cat in sorted(all_cats):
                        b = per_class_before.get(cat, {"correct": 0, "total": 0})
                        a = per_class_after.get(cat, {"correct": 0, "total": 0})
                        b_acc = round(b["correct"] / b["total"] * 100, 1) if b["total"] > 0 else 0
                        a_acc = round(a["correct"] / a["total"] * 100, 1) if a["total"] > 0 else 0
                        per_class_detail.append({
                            "category": cat,
                            "before_accuracy": b_acc,
                            "after_accuracy": a_acc,
                            "delta": round(a_acc - b_acc, 1),
                        })

                    verification = {
                        "total_records": total,
                        "before_correct": before_correct,
                        "after_correct": after_correct,
                        "before_accuracy": before_acc,
                        "after_accuracy": after_acc,
                        "improvement": round(after_acc - before_acc, 1),
                        "per_class": per_class_detail,
                        "sample_improvements": sample_improvements,
                    }
                except Exception as e:
                    logger.warning(f"Verification failed (tune results still saved): {e}")
                    verification = {"error": str(e)}

            yield sse("result", {
                "success": len(all_updated_rules) > 0,
                "updated_rules": [r.model_dump() for r in all_updated_rules],
                "errors": all_errors,
                "summary": (
                    f"RCA-tuned {len(all_updated_rules)} rules across "
                    f"{len(batches)} batch(es), {len(all_errors)} errors"
                ) if all_updated_rules else None,
                "verification": verification,
            })

        except Exception as e:
            logger.exception(f"Error in RCA rule tuning: {e}")
            yield sse("result", {
                "success": False, "updated_rules": [], "errors": [f"Internal server error: {str(e)}"],
                "summary": None, "verification": None,
            })

    return StreamingResponse(event_stream(), media_type="text/event-stream")



class ScaffoldCategory(BaseModel):
    class_name: str
    sample_texts: list


class ScaffoldRulesRequest(BaseModel):
    categories: list  # list of {class_name, sample_texts}


class ScaffoldedRule(BaseModel):
    class_name: str
    version_id: Optional[str] = None
    rule: Optional[dict] = None
    success: bool
    error: Optional[str] = None


class ScaffoldRulesResponse(BaseModel):
    success: bool
    results: list = []
    created_count: int = 0
    failed_count: int = 0


@router.post("/scaffold-rules", response_model=ScaffoldRulesResponse)
async def scaffold_rules(request: ScaffoldRulesRequest) -> ScaffoldRulesResponse:
    """
    Generate and save rules for multiple categories based on sample texts.
    Creates new rules or improves existing ones. Always includes GenAI fallback.
    """
    try:
        from src.api.dependencies import get_criteria_store
        criteria_store = get_criteria_store()

        genai = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )

        # Fetch all existing rules for context
        existing_rules = {}
        try:
            all_classes = criteria_store.list_all_classes()
            for cls in all_classes:
                rule = criteria_store.get_criteria(cls)
                if rule:
                    existing_rules[cls] = rule
        except Exception as e:
            logger.warning(f"Could not fetch existing rules: {e}")

        results = []
        created = 0
        failed = 0

        for cat in request.categories:
            class_name = cat.get("class_name") if isinstance(cat, dict) else cat.class_name
            sample_texts = cat.get("sample_texts", []) if isinstance(cat, dict) else cat.sample_texts

            if not class_name or not sample_texts:
                results.append({"class_name": class_name or "unknown", "success": False, "error": "Missing class_name or sample_texts"})
                failed += 1
                continue

            try:
                # Find existing rule for this class (exact or root match)
                current_rule = existing_rules.get(class_name)
                if not current_rule:
                    root = class_name.split('.')[0]
                    for cls, rule in existing_rules.items():
                        if cls.split('.')[0] == root:
                            current_rule = rule
                            break

                user_prompt = construct_scaffold_rule_prompt(
                    class_name, sample_texts, existing_rule=current_rule
                )
                response = await genai.generate_completion(
                    system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.3,
                    max_tokens=3000,
                )

                if not response or not response.get("content"):
                    results.append({"class_name": class_name, "success": False, "error": "AI returned empty response"})
                    failed += 1
                    continue

                rule = _extract_json_rule(response["content"].strip())
                if rule is None:
                    retry_prompt = (
                        f"Generate a binary tree rule (JSON only) for class '{class_name}'. "
                        f"Texts about: {', '.join(str(t)[:60] for t in sample_texts[:3])}. "
                        f"MUST include a genai fallback node with model='gpt-4.1'. Keep under 15 nodes."
                    )
                    retry_resp = await genai.generate_completion(
                        system_prompt=RULE_GENERATION_SYSTEM_PROMPT,
                        user_prompt=retry_prompt,
                        temperature=0.1,
                        max_tokens=2000,
                    )
                    if retry_resp and retry_resp.get("content"):
                        rule = _extract_json_rule(retry_resp["content"].strip())

                if rule is None:
                    results.append({"class_name": class_name, "success": False, "error": "AI could not generate valid JSON rule"})
                    failed += 1
                    continue

                validation = validate_rule_structure(rule)
                if not validation["valid"]:
                    results.append({"class_name": class_name, "success": False, "error": f"Invalid rule: {validation.get('error')}"})
                    failed += 1
                    continue

                action = "updated" if current_rule else "created"
                success, message = criteria_store.save_criteria(
                    class_name=class_name,
                    rule=rule,
                    description=f"AI-{action} from {len(sample_texts)} sample texts (with GenAI fallback)",
                    created_by="ai-scaffold",
                )
                if success:
                    results.append({"class_name": class_name, "success": True, "version_id": message, "rule": rule, "action": action})
                    created += 1
                else:
                    results.append({"class_name": class_name, "success": False, "error": f"Save failed: {message}"})
                    failed += 1

            except Exception as e:
                logger.warning(f"Scaffold failed for {class_name}: {e}")
                results.append({"class_name": class_name, "success": False, "error": str(e)})
                failed += 1

        return ScaffoldRulesResponse(
            success=created > 0,
            results=results,
            created_count=created,
            failed_count=failed,
        )

    except Exception as e:
        logger.exception(f"Error in scaffold-rules: {e}")
        return ScaffoldRulesResponse(
            success=False,
            results=[],
            created_count=0,
            failed_count=len(request.categories),
        )


# -----------------------------------------------------------------
# Weight Tuning Endpoint
# -----------------------------------------------------------------

class TuneWeightsRequest(BaseModel):
    evaluation_results: list  # [{class_name, expected_class, predicted_class, confidence_scores}]

class TuneWeightsResponse(BaseModel):
    success: bool
    updated_classes: list = []
    message: str = ""


def _adjust_weights_in_rule(rule: dict, adjustment: float, depth: int = 0) -> dict:
    """Recursively adjust weights in a rule tree using gradient-like update."""
    if not isinstance(rule, dict):
        return rule

    import copy
    result = copy.deepcopy(rule)

    current_weight = result.get("weight", 1.0) or 1.0
    # Apply gradient update: w_new = w_old + lr * adjustment
    # lr = 0.1 (small learning rate), clamped to [0.1, 2.0]
    lr = 0.1
    new_weight = current_weight + lr * adjustment
    new_weight = max(0.1, min(2.0, new_weight))
    result["weight"] = round(new_weight, 3)

    if "left" in result and result["left"]:
        result["left"] = _adjust_weights_in_rule(result["left"], adjustment * 0.8, depth + 1)
    if "right" in result and result["right"]:
        result["right"] = _adjust_weights_in_rule(result["right"], adjustment * 0.8, depth + 1)

    return result


@router.post("/tune-weights", response_model=TuneWeightsResponse)
async def tune_weights(request: TuneWeightsRequest) -> TuneWeightsResponse:
    """
    Adjust rule weights based on evaluation results using gradient-like updates.
    Increases weights for under-performing rules and decreases for over-matching ones.
    """
    try:
        from src.api.dependencies import get_criteria_store
        criteria_store = get_criteria_store()

        # Compute adjustment per class: positive = needs more weight, negative = needs less
        class_adjustments: Dict[str, float] = {}
        for result in request.evaluation_results:
            expected = result.get("expected_class", "")
            predicted = result.get("predicted_class", "")

            if expected and expected != predicted:
                # Expected class needs higher weight (under-matching)
                class_adjustments[expected] = class_adjustments.get(expected, 0.0) + 1.0
                # Predicted class needs lower weight (over-matching)
                if predicted:
                    class_adjustments[predicted] = class_adjustments.get(predicted, 0.0) - 1.0
            elif expected == predicted and expected:
                # Correct match — slight reinforcement
                class_adjustments[expected] = class_adjustments.get(expected, 0.0) + 0.1

        # Normalize adjustments to [-1, 1] range
        if class_adjustments:
            max_abs = max(abs(v) for v in class_adjustments.values()) or 1.0
            class_adjustments = {k: v / max_abs for k, v in class_adjustments.items()}

        updated = []
        for class_name, adjustment in class_adjustments.items():
            if abs(adjustment) < 0.05:
                continue  # Skip negligible adjustments

            try:
                rule = criteria_store.get_criteria(class_name)
                if not rule:
                    # Try with .criteria_1 suffix
                    rule = criteria_store.get_criteria(f"{class_name}.criteria_1")
                    if rule:
                        class_name = f"{class_name}.criteria_1"

                if not rule:
                    continue

                adjusted_rule = _adjust_weights_in_rule(rule, adjustment)

                success, message = criteria_store.save_criteria(
                    class_name=class_name,
                    rule=adjusted_rule,
                    description=f"Weight tuned (adjustment: {adjustment:+.3f})",
                    created_by="weight-tuner",
                )
                if success:
                    updated.append(class_name)
            except Exception as e:
                logger.warning(f"Weight tuning failed for {class_name}: {e}")

        return TuneWeightsResponse(
            success=len(updated) > 0,
            updated_classes=updated,
            message=f"Adjusted weights for {len(updated)} classes",
        )

    except Exception as e:
        logger.exception(f"Error in tune-weights: {e}")
        return TuneWeightsResponse(
            success=False,
            message=str(e),
        )
