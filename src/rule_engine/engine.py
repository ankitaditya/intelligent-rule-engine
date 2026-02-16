"""
Rule Engine

Handles end-to-end rule processing using regex, GenAI, and semantic strategies—
supports parallel and extensible evaluation. Coordinates rule criteria, configuration,
and result reporting.

Author: Ankit Aditya
Date:   2024-11-14
"""

import logging
import json
from typing import Dict, Any, Optional, Union
from datetime import datetime

from src.rule_engine.genai import GenAIClient, GenAIResponse
from src.rule_engine.semantic_kernal_api import SemanticKernelAPI, EvaluationStrategyFactory
from src.rule_engine.regex import RegexEvaluator
from src.rule_engine.config import ConfigLoader
from src.rule_engine.confidence import ConfidenceScorer
from src.rule_engine.investigation import ExecutionTrace, InvestigationMode

logger = logging.getLogger(__name__)

# Optional imports for production features
try:
    from src.infra.criteria_store import CriteriaStore
except ImportError:
    CriteriaStore = None

try:
    from src.rule_engine.embedding import EmbeddingService
    from src.infra.embedding_store import EmbeddingStore
except ImportError:
    EmbeddingService = None
    EmbeddingStore = None


class Engine:
    """
    Main orchestration class for case evaluation using registered criteria and multi-strategy matching.
    
    Supports:
    - File-based criteria (ConfigLoader) - original behavior
    - CosmosDB criteria (CriteriaStore) - Phase 2 enhancement
    - Confidence scoring for all rule types
    - Investigation mode for detailed analysis
    """

    def __init__(self, criteria_store: Optional[Any] = None):
        """
        Initialize Engine with optional CriteriaStore for production deployments.
        
        Args:
            criteria_store: Optional CriteriaStore instance for dynamic criteria loading.
                           If None, falls back to ConfigLoader for backward compatibility.
        """
        self.regex_evaluator = RegexEvaluator()
        self.criteria_store = criteria_store
        self.execution_trace: Optional[ExecutionTrace] = None
        
        # Load config for settings and fallback criteria
        config_loader = ConfigLoader()
        self.settings = config_loader.load_settings()
        
        # Load criteria from store if available, otherwise from config
        if self.criteria_store:
            logger.info("Engine initialized with CriteriaStore (dynamic criteria)")
            self.criteria = {}  # Will be loaded on-demand
        else:
            logger.info("Engine initialized with ConfigLoader (file-based criteria)")
            self.criteria = config_loader.load_criteria()
        
        self.genai_client = GenAIClient(
            api_key=self.settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=self.settings['rule_engine'].get("genai", {}).get("api_base", None)
        )

        # Initialize embedding service for similarity nodes
        self.embedding_service = None
        self.embedding_store = None
        try:
            if EmbeddingService is not None:
                genai_cfg = self.settings['rule_engine'].get("genai", {})
                self.embedding_service = EmbeddingService(
                    api_key=genai_cfg.get("api_key", ""),
                    api_base=genai_cfg.get("api_base"),
                    model=genai_cfg.get("embedding_model", "text-embedding-3-large"),
                )
                if EmbeddingStore is not None and self.criteria_store:
                    from src.api.dependencies import get_cosmos_client
                    self.embedding_store = EmbeddingStore(get_cosmos_client())
                    logger.info("Similarity evaluation enabled (embedding service + store)")
                else:
                    logger.info("Embedding service initialized (no store — similarity uses live embeddings only)")
        except Exception as e:
            logger.warning("Embedding service not available: %s", e)

    def load_criteria_from_store(self, class_name: str, version_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Load criteria from CriteriaStore for a specific class and version.
        
        Args:
            class_name: Classification class name (e.g., "phishing", "spam")
            version_id: Optional version ID. If None, uses active version.
        
        Returns:
            Criteria dictionary in expected format
        
        Raises:
            ValueError: If criteria_store not initialized or class_name not found
        """
        if not self.criteria_store:
            raise ValueError("CriteriaStore not initialized")
        
        logger.info(f"Loading criteria: class={class_name}, version={version_id}")
        
        # Retrieve criteria from store (uses caching)
        criteria_doc = self.criteria_store.get_criteria(class_name)

        if not criteria_doc:
            raise ValueError(f"Criteria not found for class: {class_name}")
        
        # Convert to engine format if needed
        return {class_name: {"rule": criteria_doc}}

    def evaluate_genai(self, text: str, genai_config: Dict[str, Any]) -> GenAIResponse:
        try:
            return self.genai_client.evaluate(text, genai_config)
        except Exception as e:
            return GenAIResponse(success=False, output=None, error=str(e))

    def evaluate_semantic(self, text: str, semantic_config: Dict[str, Any]) -> Dict[str, Any]:
        try:
            strategy_type = semantic_config.get("type", "default")
            strategy_params = semantic_config.get("params", {})
            strategy = EvaluationStrategyFactory.get_strategy(strategy_type, **strategy_params)
            sk_api = SemanticKernelAPI(
                api_key=self.settings['rule_engine'].get("genai", {}).get("api_key", ""),
                service_id=self.settings['rule_engine'].get("genai", {}).get("service_id", "default-service"),
                strategy=strategy
            )
            return sk_api.evaluate(text)
        except Exception as e:
            return {"success": False, "final_decision": "error", "error": str(e)}

    def evaluate_regex(self, text: str, pattern: str) -> bool:
        try:
            return self.regex_evaluator.evaluate(text, pattern)
        except Exception:
            return False

    def evaluate_similarity(
        self, text: str, sim_config: Dict[str, Any], class_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate text similarity against reference embeddings.

        Uses EmbeddingService to embed the input text, then either:
        1. Queries EmbeddingStore (Cosmos vector search) if available
        2. Falls back to live embedding comparison of reference_texts/description

        Args:
            text: Input text to evaluate
            sim_config: Similarity config dict with threshold, reference_texts, description
            class_name: Optional class name to filter vector search (highly recommended)

        Returns:
            Dict with best_score, best_match, matches list
        """
        if not self.embedding_service:
            return {"best_score": 0.0, "best_match": None, "error": "Embedding service not available"}

        try:
            input_vector = self.embedding_service.embed(text)
            threshold = sim_config.get("threshold", 0.70)
            matches = []

            # Strategy 1: Query stored embeddings via Cosmos vector search
            if self.embedding_store and class_name:
                results = self.embedding_store.search_similar(
                    vector=input_vector, class_name=class_name, top_k=5
                )
                for r in results:
                    score = r.get("similarity_score", 0.0)
                    matches.append({
                        "class_name": r.get("class_name"),
                        "text_preview": r.get("text_preview"),
                        "embedding_type": r.get("embedding_type"),
                        "score": score,
                    })
            elif self.embedding_store:
                # Fallback to cross-class search if class_name not provided (less accurate for specific rule)
                results = self.embedding_store.search_across_classes(
                    vector=input_vector, top_k=5
                )
                for r in results:
                    score = r.get("similarity_score", 0.0)
                    matches.append({
                        "class_name": r.get("class_name"),
                        "text_preview": r.get("text_preview"),
                        "embedding_type": r.get("embedding_type"),
                        "score": score,
                    })

            # Strategy 2: Live comparison with inline reference_texts / description
            # (Only if no matches from store or as supplement)
            if not matches:
                ref_texts = sim_config.get("reference_texts") or []
                description = sim_config.get("description")
                compare_texts = list(ref_texts)
                if description:
                    compare_texts.append(description)

                if compare_texts:
                    ref_vectors = self.embedding_service.embed_batch(compare_texts)
                    for i, ref_vec in enumerate(ref_vectors):
                        score = self._cosine_similarity(input_vector, ref_vec)
                        label = "description" if (description and i == len(compare_texts) - 1) else f"reference_{i}"
                        matches.append({
                            "text_preview": compare_texts[i][:200],
                            "embedding_type": label,
                            "score": score,
                        })

            # Find best match
            if matches:
                matches.sort(key=lambda m: m["score"], reverse=True)
                best = matches[0]
                return {
                    "best_score": best["score"],
                    "best_match": best.get("text_preview", ""),
                    "threshold": threshold,
                    "matches": matches[:5],
                }

            return {"best_score": 0.0, "best_match": None, "threshold": threshold, "matches": []}

        except Exception as e:
            logger.error("Similarity evaluation failed: %s", e)
            return {"best_score": 0.0, "best_match": None, "error": str(e)}

    @staticmethod
    def _cosine_similarity(a: list, b: list) -> float:
        """Compute cosine similarity between two vectors."""
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _evaluate_rule(self, text: str, rule: Union[Dict[str, Any], str], class_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Recursively evaluates rule trees including logical ops and leaf predicates.
        Returns confidence scores and detailed results for investigation mode.
        
        Args:
            text: Input text to evaluate
            rule: Rule tree
            class_name: Optional class context for similarity lookups
            rule: Rule definition (dict or string)
        
        Returns:
            Result dict with confidence score and investigation details
        """
        def evaluate_rule_tree(node, depth: int = 0) -> Dict[str, Any]:
            if not isinstance(node, dict):
                result = {
                    "type": "unknown",
                    "output": None,
                    "success": False,
                    "final_decision": "no_match",
                    "confidence_score": 0.0,
                    "depth": depth
                }
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id="unknown",
                        rule_type="unknown",
                        decision="no_match",
                        confidence=0.0
                    )
                return result

            # Logical operators
            if "op" in node:
                op_type = node["op"].upper()
                left_result = evaluate_rule_tree(node.get("left"), depth + 1)
                
                left_score = left_result.get("confidence_score", 0.0)
                
                # NOT is unary — only uses left child
                if op_type == "NOT":
                    match = left_result["final_decision"] != "match"
                    confidence = 1.0 - left_score
                    # Apply node weight
                    node_weight = node.get("weight", 1.0) or 1.0
                    confidence = min(1.0, confidence * node_weight)
                    result = {
                        "type": op_type,
                        "output": (left_result,),
                        "success": match,
                        "final_decision": "match" if match else "no_match",
                        "confidence_score": confidence,
                        "weight": node_weight,
                        "children": [left_result],
                        "details": {"operand": left_result},
                        "depth": depth
                    }
                    if self.execution_trace:
                        self.execution_trace.record_step(
                            rule_id=node.get("id", "NOT_operator"),
                            rule_type=op_type,
                            decision=result["final_decision"],
                            confidence=confidence,
                            details={"operand_confidence": left_score, "weight": node_weight}
                        )
                    return result
                
                right_result = evaluate_rule_tree(node.get("right"), depth + 1)
                right_score = right_result.get("confidence_score", 0.0)
                
                # Get child weights for aggregation
                left_node = node.get("left", {}) or {}
                right_node = node.get("right", {}) or {}
                left_weight = left_node.get("weight", 1.0) if isinstance(left_node, dict) else 1.0
                right_weight = right_node.get("weight", 1.0) if isinstance(right_node, dict) else 1.0
                left_weight = left_weight or 1.0
                right_weight = right_weight or 1.0

                if op_type == "AND":
                    confidence = ConfidenceScorer.aggregate_and(left_score, right_score, left_weight, right_weight)
                    match = left_result["final_decision"] == "match" and right_result["final_decision"] == "match"
                elif op_type == "OR":
                    confidence = ConfidenceScorer.aggregate_or(left_score, right_score, left_weight, right_weight)
                    match = left_result["final_decision"] == "match" or right_result["final_decision"] == "match"
                else:
                    match = False
                    confidence = 0.0
                
                # Apply this node's own weight
                node_weight = node.get("weight", 1.0) or 1.0
                confidence = min(1.0, confidence * node_weight)
                
                result = {
                    "type": op_type,
                    "output": (left_result, right_result),
                    "success": match,
                    "final_decision": "match" if match else "no_match",
                    "confidence_score": confidence,
                    "weight": node_weight,
                    "children": [left_result, right_result],
                    "details": {"left": left_result, "right": right_result},
                    "depth": depth
                }
                
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", f"{op_type}_operator"),
                        rule_type=op_type,
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"left_confidence": left_score, "right_confidence": right_score}
                    )
                
                return result
            
            # Keyword leaf
            elif "keyword" in node:
                keyword = node["keyword"]
                success = keyword.lower() in text.lower()
                node_weight = node.get("weight", 1.0) or 1.0
                confidence = ConfidenceScorer.normalize_score(success) * node_weight
                confidence = min(1.0, confidence)
                
                result = {
                    "type": "keyword",
                    "output": success,
                    "success": success,
                    "final_decision": "match" if success else "no_match",
                    "confidence_score": confidence,
                    "weight": node_weight,
                    "keyword": keyword,
                    "depth": depth
                }
                
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", f"keyword_{keyword}"),
                        rule_type="keyword",
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"keyword": keyword}
                    )
                
                return result
            
            # Regex leaf
            elif "regex" in node:
                pattern = node["regex"]
                node_weight = node.get("weight", 1.0) or 1.0
                try:
                    import re
                    success = bool(re.search(pattern, text, re.IGNORECASE))
                    confidence = ConfidenceScorer.normalize_score(success) * node_weight
                    confidence = min(1.0, confidence)
                except Exception as e:
                    logger.warning(f"Regex evaluation failed for pattern '{pattern}': {e}")
                    success = False
                    confidence = 0.0
                
                result = {
                    "type": "regex",
                    "output": success,
                    "success": success,
                    "final_decision": "match" if success else "no_match",
                    "confidence_score": confidence,
                    "weight": node_weight,
                    "pattern": pattern,
                    "depth": depth
                }
                
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", f"regex_{pattern[:20]}"),
                        rule_type="regex",
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"pattern": pattern}
                    )
                
                return result
            
            # GenAI leaf
            elif "genai" in node:
                genai_result = self.evaluate_genai(text, node["genai"])
                node_weight = node.get("weight", 1.0) or 1.0
                confidence = ConfidenceScorer.score_genai_response(
                    str(genai_result.output) if genai_result.output else ""
                )
                confidence = min(1.0, confidence * node_weight)
                
                result = {
                    "type": "genai",
                    "output": genai_result.output,
                    "success": genai_result.success,
                    "final_decision": "match" if genai_result.success and genai_result.output == "match" else "no_match",
                    "confidence_score": confidence,
                    "details": genai_result,
                    "depth": depth
                }
                
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", "genai_rule"),
                        rule_type="genai",
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"response": str(genai_result.output)}
                    )
                
                return result
            
            # Semantic leaf
            elif "semantic" in node:
                semantic_result = self.evaluate_semantic(text, node["semantic"])
                success = semantic_result.get("final_decision") == "match"
                node_weight = node.get("weight", 1.0) or 1.0
                confidence = ConfidenceScorer.score_semantic_response(semantic_result)
                confidence = min(1.0, confidence * node_weight)
                
                result = {
                    "type": "semantic",
                    "output": semantic_result.get("output"),
                    "success": success,
                    "final_decision": "match" if success else "no_match",
                    "confidence_score": confidence,
                    "details": semantic_result,
                    "depth": depth
                }
                
                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", "semantic_rule"),
                        rule_type="semantic",
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"response": str(semantic_result)}
                    )
                
                return result
            
            # Similarity leaf
            elif "similarity" in node:
                sim_config = node["similarity"]
                sim_result = self.evaluate_similarity(text, sim_config, class_name)
                node_weight = node.get("weight", 1.0) or 1.0
                best_score = sim_result.get("best_score", 0.0)
                threshold = sim_config.get("threshold", 0.70) if isinstance(sim_config, dict) else 0.70
                success = best_score >= threshold
                confidence = min(1.0, best_score * node_weight)

                result = {
                    "type": "similarity",
                    "output": sim_result.get("best_match"),
                    "success": success,
                    "final_decision": "match" if success else "no_match",
                    "confidence_score": confidence,
                    "details": sim_result,
                    "depth": depth,
                }

                if self.execution_trace:
                    self.execution_trace.record_step(
                        rule_id=node.get("id", "similarity_rule"),
                        rule_type="similarity",
                        decision=result["final_decision"],
                        confidence=confidence,
                        details={"best_score": best_score, "threshold": threshold},
                    )

                return result
            
            else:
                result = {
                    "type": "unknown",
                    "output": None,
                    "success": False,
                    "final_decision": "no_match",
                    "confidence_score": 0.0,
                    "depth": depth
                }
                return result

        # Top-level result
        rule_result = evaluate_rule_tree(rule)
        rule_result["id"] = rule.get("id", "unknown_rule") if isinstance(rule, dict) else "unknown_rule"
        return rule_result

    def evaluate_rules(
        self, 
        text: str,
        investigation: bool = False,
        class_name: Optional[str] = None,
        version_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate all rule categories and accumulate diagnostics for each rule.
        
        Args:
            text: Input text to evaluate
            investigation: If True, return detailed investigation output with execution trace
            class_name: Optional class name for loading criteria from store
            version_id: Optional version ID for loading criteria from store
        
        Returns:
            Result dict with matched category, rule results, and optional investigation details
        """
        # Initialize execution trace if investigation mode enabled
        if investigation:
            self.execution_trace = ExecutionTrace()
        else:
            self.execution_trace = None
        
        # Load criteria from store if class_name provided
        if class_name and self.criteria_store:
            try:
                criteria = self.load_criteria_from_store(class_name, version_id)
            except ValueError as e:
                logger.error(f"Failed to load criteria from store: {e}")
                return {
                    "error": str(e),
                    "matched_category": None,
                    "rule_results": {},
                    "final_decision": "error"
                }
        else:
            criteria = self.criteria
        
        # Evaluate all rules
        results: Dict[str, Dict[str, Any]] = {}
        for category_name, rule_set in criteria.items():
            rule_results = {}
            # Support criteria dicts with a single 'rule' key
            if isinstance(rule_set, dict) and "rule" in rule_set:
                rule = rule_set["rule"]
                rule_result = self._evaluate_rule(text, rule, class_name=category_name)
                rule_results["rule"] = rule_result
            else:
                # fallback to previous logic for list/other format
                if isinstance(rule_set, list):
                    for rule in rule_set:
                        rule_result = self._evaluate_rule(text, rule, class_name=category_name)
                        rule_results[rule_result["id"]] = rule_result
            results[category_name] = rule_results

        matched_category = self._determine_category(results)
        
        # Collect all confidence scores for transparency
        all_scores = {}
        for category, rule_results in results.items():
            for rule_id, result in rule_results.items():
                score = result.get("confidence_score", 0.0)
                all_scores[category] = max(all_scores.get(category, 0.0), score)

        response = {
            "matched_category": matched_category,
            "rule_results": results,
            "confidence_scores": all_scores,
            "final_decision": "match" if matched_category else "no_match"
        }
        
        # Add investigation details if requested
        if investigation and self.execution_trace:
            investigation_output = InvestigationMode.create_investigation_output(
                evaluation_result={"matched_category": matched_category, "rule_results": results, "final_decision": "match" if matched_category else "no_match"},
                trace=self.execution_trace
            )
            response["investigation"] = investigation_output
        
        # Clean up execution trace
        self.execution_trace = None
        
        return response

    def _determine_category(self, results: Dict[str, Dict[str, Any]]) -> Optional[str]:
        """
        Determine matched category using GeLU-activated confidence disambiguation.
        When multiple categories match, GeLU activation selects the highest-confidence one.
        """
        matched_scores = {}
        for category, rule_results in results.items():
            for rule_id, result in rule_results.items():
                if result.get("final_decision") == "match":
                    score = result.get("confidence_score", 1.0)
                    matched_scores[category] = max(matched_scores.get(category, 0.0), score)

        if not matched_scores:
            return None

        # Single match — return directly
        if len(matched_scores) == 1:
            return next(iter(matched_scores))

        # Multiple matches — use GeLU disambiguation
        return ConfidenceScorer.disambiguate_classes(matched_scores)
