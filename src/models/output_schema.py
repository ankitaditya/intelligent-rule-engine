"""
This is the Output Schema Module
Defines the structured output schema for the AP Case Classification
Rule Engine using Pydantic models.

Example Output:
{
  "email_id": "case_12345",
  "sender": "vendor@example.com",
  "subject": "Invoice INV-908 Payment Status",
  "body_text": "Please confirm payment status for invoice INV-908...",
  "supplier_name": "ABC Supplies Ltd.",
  "vendor_code": "SF1234",
  "invoice_number": "INV-908",
  "currency": "USD",
  "amount": "14500",
  "issue_type": "payment_status_query",
  "category": "invoice_payment_processing",
  "confidence_score": 0.92,
  "attachments": ["invoice_INV908.pdf"],
  "destination": "Offshore",
  "next_team": "Invoice Processing"
}

Author: Ankit Aditya
Date:   2024-11-18
"""



from typing import List, Optional
from pydantic import BaseModel, Field, validator


class OutputSchema(BaseModel):
    """
    Represents the final structured output of the AP Case
    Classification Rule Engine. This schema models:
    - Extracted metadata
    - Rule-engine classification results
    - Routing details
    - Confidence scoring
    """

    # -------------------------------------------------------------
    # Extracted Email Metadata
    # -------------------------------------------------------------
    email_id: Optional[str] = Field(
        None, description="Unique identifier for the email or case."
    )
    sender: Optional[str] = Field(
        None, description="Sender email address extracted from the message."
    )
    subject: Optional[str] = Field(
        None, description="Subject line extracted from the email."
    )
    body_text: Optional[str] = Field(
        None, description="Plain text body extracted from the email."
    )

    # -------------------------------------------------------------
    # Extracted Supplier / Invoice Fields
    # -------------------------------------------------------------
    supplier_name: Optional[str] = Field(
        None, description="Extracted vendor or supplier name."
    )
    vendor_code: Optional[str] = Field(
        None, description="Supplier/vendor code (if detected)."
    )
    invoice_number: Optional[str] = Field(
        None, description="Extracted invoice number from the email."
    )
    currency: Optional[str] = Field(
        None, description="Invoice currency (e.g., USD, AUD, INR)."
    )
    amount: Optional[str] = Field(
        None, description="Invoice or transaction amount extracted from message."
    )

    # -------------------------------------------------------------
    # Classification Results
    # -------------------------------------------------------------
    issue_type: Optional[str] = Field(
        None, description="Final issue type assigned by the rule engine."
    )
    category: Optional[str] = Field(
        None, description="Parent-level category assigned by the rule engine."
    )
    confidence_score: Optional[float] = Field(
        None,
        ge=0,
        le=1,
        description="Confidence score (from rule engine or LLM-based scoring)."
    )

    # -------------------------------------------------------------
    # Attachments and Routing
    # -------------------------------------------------------------
    attachments: Optional[List[str]] = Field(
        default=None,
        description="List of attachments extracted from the email."
    )
    destination: Optional[str] = Field(
        None,
        description="Processing destination (e.g., Offshore, Onshore)."
    )
    next_team: Optional[str] = Field(
        None,
        description="Team to which the case should be routed next."
    )

    # -------------------------------------------------------------
    # Validators
    # -------------------------------------------------------------
    @validator("attachments", pre=True, always=True)
    def ensure_list(cls, v):
        """
        Ensures attachments is always a list or None.
        """
        if v is None:
            return None
        if isinstance(v, list):
            return v
        # Convert single attachment string → list
        return [v]

    @validator("amount")
    def validate_amount_format(cls, v):
        """
        Allows numeric or numeric string; rejects invalid formats.
        """
        if v is None:
            return v
        try:
            float(v)
            return str(v)
        except ValueError:
            raise ValueError("Amount must be numeric or numeric string.")


# -------------------------------------------------------------
# Convenience Builder Method
# -------------------------------------------------------------
def build_output_schema(output_dict: dict) -> OutputSchema:
    """
    Safely convert raw dict output from pipelines/evaluator
    into a validated OutputSchema object.
    """
    return OutputSchema(**output_dict)
