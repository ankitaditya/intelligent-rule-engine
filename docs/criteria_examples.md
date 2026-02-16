
# **Criteria Examples**

This document provides examples of how criteria are defined, structured, and applied in the Rule Engine. It helps developers, business users, and auditors understand how rules are authored and how they influence classification.

### **Contents**

1. **Purpose of Criteria Rules**

   * Define deterministic logic for AP case classification
   * Ensure consistent business semantics
   * Reduce reliance on AI for straightforward cases

2. **Example Criteria Structures**

   * **Basic Condition Rule**

     ```json
     {
       "rule_id": "invoice_missing",
       "priority": 1,
       "conditions": {
         "subject_contains": ["missing invoice", "invoice not received"]
       },
       "assignment": "AP Missing Invoice Team"
     }
     ```
   * **Advanced Multi-Condition Rule**

     ```json
     {
       "rule_id": "payment_blocked",
       "priority": 2,
       "conditions": {
         "keywords": ["blocked", "payment hold"],
         "vendor_type": ["international"],
         "amount_greater_than": 5000
       },
       "assignment": "AP Escalations"
     }
     ```

3. **Scoring and Priority Examples**

   * How rules are ranked
   * Matching multiple conditions
   * Choosing highest priority when multiple matches occur

4. **Edge Case Rules**

   * Fuzzy keyword matching
   * Numeric threshold examples
   * Vendor metadata conditions

5. **Best Practices for Rule Authors**

   * Keep rules independent
   * Avoid overlapping logic
   * Use specific keywords
   * Test rules with sample cases
   * Maintain version control for rule changes

6. **Sample Case With Rule Application**

   * Input case
   * Rules evaluated
   * Conditions matched
   * Final assignment decision