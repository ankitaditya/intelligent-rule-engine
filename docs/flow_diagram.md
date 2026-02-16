# **Flow Diagram**

This document contains the logical and operational flow diagrams of the Rule Engine processing pipeline. The intent is to visually explain how the system behaves and how decisions are made.

### **Contents**

1. **End-to-End Case Processing Flow**
   Visual diagram showing:

   * Input case read
   * Preprocessing
   * Rule evaluation
   * Confidence scoring
   * GenAI fallback (if deterministic rules fail)
   * Assignment decision
   * Write-back to Databricks

2. **Rule Evaluation Flow**

   * Criteria matching
   * Multi-level rule priority
   * Scoring based on matched conditions
   * Final selected rule

3. **GenAI Fallback Flow**

   * When fallback is triggered
   * Prompt structure (system + query)
   * Confidence extraction
   * Assignment justification

4. **Error & None-Case Flow**

   * If no rule matches and GenAI confidence is low
   * Case sent to "None Case Handler"
   * Optional escalation or manual intervention logic

5. **Sequence Diagrams**

   * Rule Engine ↔ Databricks
   * Rule Engine ↔ GenAI Model
   * Pipelines command sequence

---