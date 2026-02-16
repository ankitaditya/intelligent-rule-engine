
# **Architecture**

This document provides an end-to-end overview of the AP Rule Engine system architecture. It explains how different components interact, what technologies are involved, and how data flows through the system from ingestion to classification and assignment.

### **Contents**

1. **High-Level Overview**

   * Purpose of the Rule Engine
   * Key responsibilities: classification, assignment, fallback handling, and integration with Databricks

2. **Component Breakdown**

   * **Rule Engine Core**
     Handles criteria processing, scoring, evaluation, and decision-making.
   * **Evaluator Module**
     Applies priority ordering, confidence scoring, and rule validation logic.
   * **Criteria Loader**
     Loads and validates the JSON-based criteria definitions.
   * **Semantic Kernel / GenAI Integration**
     Used when deterministic rules fail or confidence is low.
     Includes API layer and prompt handling.
   * **Databricks Integration Layer**
     Reads input cases, enriches them, and writes back outputs.
   * **Pipelines**

     * Case Assignment Pipeline
     * None-Case Handler Pipeline (fallback flow)
   * **Models**
     Schema definitions ensure consistency for all components.

3. **Data Flow**

   * Input from Databricks → Preprocessing → Rule Evaluation
     → GenAI Fallback (optional) → Case Assignment → Output written back.

4. **Technology Stack**

   * Python, Databricks, JSON rule definitions, GenAI (GPT-4.1), Semantic Kernel integration.

5. **Error Handling & Logging**

   * Validation errors
   * Rule mismatches
   * GenAI fallbacks
   * Databricks connectivity issues

---