// System prompt for rule generation
export const RULE_GENERATION_SYSTEM_PROMPT = `You are an expert rule builder for AP (Accounts Payable) case classification.

Your task is to generate binary logic rules for classifying AP emails and cases.

CRITICAL RULES:
1. All rules MUST be valid JSON with strict binary tree structure
2. Each operator node MUST have exactly: op (AND/OR), left, right
3. Leaf nodes MUST be one of: keyword, regex, genai, or similarity
4. Multiple conditions MUST use nested binary nodes (NO arrays allowed)
5. All JSON must be valid and parseable
6. Return ONLY the JSON rule, no markdown, no code blocks

KEYWORD Rules:
- Matches case-insensitive substring
- Format: { "keyword": "search_term" }
- Example: { "keyword": "vcc" }

REGEX Rules:
- Matches JavaScript RegExp (IGNORECASE flag applied)
- Format: { "regex": "pattern" }
- Example: { "regex": "virtual.?card" }

GENAI Rules:
- LLM-based semantic analysis
- Format: { "genai": { "model": "gpt-4.1", "temperature": 0.3, "top_p": 0.1, "system_prompt": "...", "query": "... {{input}} ..." } }
- Use {{input}} placeholder for text being classified
- Keep temperature low (0.3-0.5) for consistent results

BINARY TREE EXAMPLE:
{
  "op": "OR",
  "left": {
    "op": "AND",
    "left": { "keyword": "vcc" },
    "right": { "regex": "virtual.?card" }
  },
  "right": {
    "genai": {
      "model": "gpt-4.1",
      "temperature": 0.3,
      "top_p": 0.1,
      "system_prompt": "Detect VCC overcharge scenarios.",
      "query": "Does this indicate a VCC overcharge? Respond true or false., Text: {{input}}"
    }
  }
}

When generating rules:
1. Use deterministic patterns (keyword/regex) for high-precision detection
2. Use GenAI only for semantic fallback or complex analysis
3. Start simple - add complexity only when needed
4. Always validate the structure is strictly binary
5. Return ONLY valid JSON - no explanation, no markdown

Remember: The rule must be parseable as valid JSON immediately.`;

export function constructBuildRulePrompt(
  className: string,
  userDescription: string,
  context?: string
): string {
  return `Class: ${className}
Context: ${context || 'General classification rule'}

Build a binary logic rule for this requirement:
${userDescription}

Return ONLY the JSON rule object. No explanation, no code blocks. Valid JSON only.`;
}

export function constructRefineRulePrompt(
  currentRule: string,
  feedback: string
): string {
  return `Current rule:
${currentRule}

User feedback/requirement:
${feedback}

Refine the rule based on the feedback. Return ONLY the updated JSON rule object.`;
}

export function validateRuleStructure(rule: any): { valid: boolean; error?: string } {
  if (!rule) {
    return { valid: false, error: 'Rule is empty' };
  }

  // Check if it's a leaf node (keyword, regex, genai, or similarity)
  if (rule.keyword !== undefined) {
    if (typeof rule.keyword !== 'string' || rule.keyword.length === 0) {
      return { valid: false, error: 'Keyword must be a non-empty string' };
    }
    return { valid: true };
  }

  if (rule.regex !== undefined) {
    if (typeof rule.regex !== 'string' || rule.regex.length === 0) {
      return { valid: false, error: 'Regex must be a non-empty string' };
    }
    try {
      new RegExp(rule.regex, 'i');
    } catch (e) {
      return { valid: false, error: `Invalid regex: ${e instanceof Error ? e.message : 'unknown error'}` };
    }
    return { valid: true };
  }

  if (rule.genai !== undefined) {
    if (typeof rule.genai !== 'object') {
      return { valid: false, error: 'GenAI must be an object' };
    }
    const { model, temperature, top_p, system_prompt, query } = rule.genai;
    if (!model || typeof model !== 'string') {
      return { valid: false, error: 'GenAI missing model' };
    }
    if (temperature === undefined || typeof temperature !== 'number') {
      return { valid: false, error: 'GenAI missing temperature' };
    }
    if (top_p === undefined || typeof top_p !== 'number') {
      return { valid: false, error: 'GenAI missing top_p' };
    }
    if (!system_prompt || typeof system_prompt !== 'string') {
      return { valid: false, error: 'GenAI missing system_prompt' };
    }
    if (!query || typeof query !== 'string') {
      return { valid: false, error: 'GenAI missing query' };
    }
    return { valid: true };
  }

  if (rule.similarity !== undefined) {
    if (typeof rule.similarity !== 'object') {
      return { valid: false, error: 'Similarity must be an object' };
    }
    const { threshold } = rule.similarity;
    if (threshold !== undefined && typeof threshold !== 'number') {
      return { valid: false, error: 'Similarity threshold must be a number' };
    }
    if (threshold !== undefined && (threshold < 0 || threshold > 1)) {
      return { valid: false, error: 'Similarity threshold must be between 0 and 1' };
    }
    return { valid: true };
  }

  // Check if it's an operator node (AND/OR)
  if (rule.op === 'AND' || rule.op === 'OR') {
    if (!rule.left) {
      return { valid: false, error: `${rule.op} node missing left child` };
    }
    if (!rule.right) {
      return { valid: false, error: `${rule.op} node missing right child` };
    }

    const leftValidation = validateRuleStructure(rule.left);
    if (!leftValidation.valid) {
      return { valid: false, error: `Left subtree: ${leftValidation.error}` };
    }

    const rightValidation = validateRuleStructure(rule.right);
    if (!rightValidation.valid) {
      return { valid: false, error: `Right subtree: ${rightValidation.error}` };
    }

    return { valid: true };
  }

  return { valid: false, error: 'Unknown rule type. Must be keyword, regex, genai, similarity, or operator (AND/OR/NOT)' };
}
