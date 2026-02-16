"""
semantic_kernal_api Module
Handles interactions with the Semantic Kernel API for GenAI evaluations.

    Author: Ankit Aditya
    Date:   2024-11-17
"""

from dataclasses import dataclass
from typing import List, Dict, Any
import abc

from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion


# Simple container so strategies expose .template (and .description)
@dataclass
class PromptTemplate:
    template: str
    description: str = ""


# -------------------------
# Strategy base interface
# -------------------------
class EvaluationStrategy(abc.ABC):
    """Interface for Semantic Kernel evaluation strategies."""

    @abc.abstractmethod
    def get_template(self) -> PromptTemplate:
        """Return a PromptTemplate (has .template str)."""
        pass


# -------------------------
# Classification strategy
# -------------------------
class ClassificationStrategy(EvaluationStrategy):
    """Classification with dynamic classes."""

    def __init__(self, classes: List[str], few_shot_examples: List[Dict[str, str]] = None):
        """
        classes: list of label names e.g. ["Finance", "Risk", "HR"]
        few_shot_examples: optional list of {"input": "...", "label": "..."} examples
        """
        self.classes = classes
        self.examples = few_shot_examples or []

    def _build_examples_section(self) -> str:
        if not self.examples:
            return ""
        ex_lines = []
        for ex in self.examples:
            ex_lines.append(f"Input: {ex['input']}\nLabel: {ex['label']}\n---")
        return "Few-shot examples:\n" + "\n".join(ex_lines) + "\n\n"

    def get_template(self) -> PromptTemplate:
        classes_str = ", ".join(self.classes)
        examples_section = self._build_examples_section()

        prompt = f"""{examples_section}You are an expert classifier.
Available categories: {classes_str}

Classify the following text strictly into one of the above categories.

Text:
{{{{input}}}}

Return only the category name (no extra text).
"""
        return PromptTemplate(template=prompt, description="JSON Classification prompt with dynamic classes")


# -------------------------
# Extraction strategy
# -------------------------
class ExtractionStrategy(EvaluationStrategy):
    """Dynamic extraction strategy using SK prompt."""

    def __init__(self, fields: List[str]):
        """
        fields: list of strings representing fields to extract.
        Example: ["invoice_id", "amount", "due_date"]
        """
        if not fields:
            raise ValueError("ExtractionStrategy requires a non-empty 'fields' list.")
        self.fields = fields

    def get_template(self) -> PromptTemplate:
        # Build dynamic bullet list
        field_list = "\n".join([f"- {f}" for f in self.fields])
        output_format = """
   {
        field_list: <value or null>,
        ...
   }
"""
        prompt_template = f"""
Generate a JSON object representing an item with the following structure:
{output_format}

Extract the following fields as JSON (use keys exactly as listed):

{field_list}

Text:
{{{{input}}}}

Return valid JSON only, with no explanations and no additional keys.
If a field is not present, set its value to null
"""
        return PromptTemplate(template=prompt_template, description="JSON Dynamic field extraction prompt")


# -------------------------
# Scoring strategy
# -------------------------
class ScoringStrategy(EvaluationStrategy):
    """Evaluation scoring template"""

    def __init__(self, metrics: List[str] = None):
        self.metrics = metrics or ["accuracy", "completeness", "consistency"]

    def get_template(self) -> PromptTemplate:
        metrics_list = ", ".join(self.metrics)
        prompt = f"""
You will score the provided model output using the following metrics: {metrics_list}.

Content:
{{{{input}}}}

Return a JSON object with each metric as a numeric score between 0 and 1, for example:
{{"accuracy": 0.9, "completeness": 0.8, "consistency": 0.95}}
"""
        return PromptTemplate(template=prompt, description="JSON Scoring prompt")


# -------------------------
# Factory
# -------------------------
class EvaluationStrategyFactory:
    @staticmethod
    def get_strategy(strategy_type: str, **kwargs) -> EvaluationStrategy:
        st = strategy_type.lower()
        if st == "classification":
            classes = kwargs.get("classes", [])
            examples = kwargs.get("examples", [])
            if not classes:
                raise ValueError("ClassificationStrategy requires 'classes' parameter.")
            return ClassificationStrategy(classes=classes, few_shot_examples=examples)

        if st == "extraction":
            fields = kwargs.get("fields", [])
            if not fields:
                raise ValueError("ExtractionStrategy requires 'fields' parameter.")
            return ExtractionStrategy(fields=fields)

        if st == "scoring":
            metrics = kwargs.get("metrics", None)
            return ScoringStrategy(metrics=metrics)

        raise ValueError(f"Unknown strategy: {strategy_type}")


# -------------------------
# Semantic Kernel API (SK >= 1.0)
# -------------------------
class SemanticKernelAPI:
    def __init__(self, api_key: str, service_id: str, strategy: EvaluationStrategy, deployment_name: str = "gpt-4.1", endpoint: str = "https://openaimodelcodetest.openai.azure.com/"):
        """
        Initialize the Semantic Kernel and AI Service.
        strategy: an EvaluationStrategy instance that supplies a PromptTemplate.
        service_id: service identifier used when the kernel has multiple services registered.
        """
        self.kernel = Kernel()
        self.service_id = service_id

        # Register Azure Chat Completion (SK 1.0 style)
        self.kernel.add_service(
            AzureChatCompletion(
                service_id=service_id,
                deployment_name=deployment_name,
                api_key=api_key,
                endpoint=endpoint
            )
        )

        self.strategy = strategy

    async def evaluate(self, text: str) -> str:
        """
        Execute the prompt using kernel.invoke_prompt(prompt=text, prompt_template=template.template, ...).
        """
        # 1. Get SK template from strategy (PromptTemplate object)
        template = self.strategy.get_template()

        # 2. Render & execute the prompt directly (matches your working snippet)
        result = await self.kernel.invoke_prompt(
            prompt=template.template.replace("{{input}}", text),
            service_id=self.service_id
        )

        return str(result)