from typing import Optional, Dict, Any, Union, List
from pydantic import BaseModel, Field, RootModel


# ------------------------------------------------------------
# GenAI configuration block
# ------------------------------------------------------------
class GenAIConfig(BaseModel):
    """
    Schema for GenAI-based rule evaluation.
    Represents the model configuration and prompts directly in the rule.
    """
    model: str = Field(..., description="Name of the GenAI model to use.")
    temperature: float = Field(0.3, description="Sampling temperature.")
    top_p: float = Field(0.1, description="Top-p nucleus sampling value.")
    system_prompt: str = Field(
        ..., description="System prompt text used to guide the model."
    )
    query: str = Field(
        ..., description="Query prompt passed along with the input text."
    )


# ------------------------------------------------------------
# Similarity configuration block
# ------------------------------------------------------------
class SimilarityConfig(BaseModel):
    """
    Schema for similarity-based rule evaluation using text embeddings.
    Compares input text against reference texts and/or a category description
    via Cosmos DB vector search.
    """
    threshold: float = Field(
        0.70, description="Cosine similarity threshold for match (0.0-1.0)."
    )
    reference_texts: Optional[List[str]] = Field(
        None, description="List of example texts to compare against."
    )
    description: Optional[str] = Field(
        None, description="Category description to compare against."
    )


# ------------------------------------------------------------
# Rule Node (recursive)
# ------------------------------------------------------------
class RuleNode(BaseModel):
    """
    Rule node representing:
    - Logical operator block (AND / OR / NOT)
    - Keyword rule
    - Regex rule
    - GenAI semantic rule
    """
    op: Optional[str] = Field(
        None,
        description="Logical operator (AND, OR, NOT)."
    )

    # Children for logical rules
    left: Optional["RuleNode"] = Field(
        None,
        description="Left rule branch (nested RuleNode)."
    )
    right: Optional["RuleNode"] = Field(
        None,
        description="Right rule branch (nested RuleNode)."
    )

    # Primitive rules
    keyword: Optional[str] = Field(
        None,
        description="Exact keyword to match in input text."
    )
    regex: Optional[str] = Field(
        None,
        description="Regex pattern to match in input text."
    )

    # GenAI rule
    genai: Optional[GenAIConfig] = Field(
        None,
        description="GenAI configuration for semantic evaluation."
    )

    # Similarity rule
    similarity: Optional["SimilarityConfig"] = Field(
        None,
        description="Similarity-based evaluation using vector embeddings."
    )

    # Weight for importance scoring (used in confidence aggregation)
    weight: Optional[float] = Field(
        1.0,
        description="Weight multiplier for this node's confidence score (0.0-2.0, default 1.0)."
    )


# Required for recursive model linking
RuleNode.model_rebuild()


# ------------------------------------------------------------
# Individual criteria definition
# ------------------------------------------------------------
class CriteriaDefinition(BaseModel):
    """
    Represents one criteria rule entry, such as:
        disputes_chargebacks.vcc_overcharge
    """
    rule: RuleNode = Field(
        ..., description="Root rule node defining the complete logic."
    )


# ------------------------------------------------------------
# Root model for criteria JSON file
# ------------------------------------------------------------
class CriteriaSchema(RootModel):
    """
    Represents the full JSON containing dynamically keyed criteria entries.
    Example:
    {
        "category.issue_type": { "rule": {...} }
    }
    """
    root: Dict[str, CriteriaDefinition]
