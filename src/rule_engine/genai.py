"""
GenAI Rule Evaluation Module

This module allows the Rule Engine to evaluate semantic rules using
LLM/GenAI models (OpenAI-compatible). It reads the GenAIConfig from
criteria_schema and performs the LLM call accordingly.

Usage in evaluator:
    from rule_engine.genai import GenAIClient

    client = GenAIClient()
    result = client.evaluate(
        text="<email body>",
        genai_config=rule.genai
    )

Author: Ankit Aditya
Date:   2024-11-18
"""

import asyncio
from typing import Optional, Dict
import logging
from pydantic import BaseModel

from openai import OpenAI  # Works with OpenAI-compatible endpoints


# ---------------------------------------------------------
# Internal Response Schema
# ---------------------------------------------------------
class GenAIResponse(BaseModel):
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None


# ---------------------------------------------------------
# GenAI Client
# ---------------------------------------------------------
class GenAIClient:
    """
    Wrapper class for calling GenAI (OpenAI compatible) models.

    Expects:
        - genai_config.model (e.g., gpt-4.1)
        - genai_config.system_prompt (raw text)
        - genai_config.query (raw text)
    """

    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.api_key = api_key
        self.api_base = api_base

        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is missing.")

        self.openai = OpenAI(
            base_url=self.api_base,
            api_key=self.api_key
        )

        self.logger = logging.getLogger("GenAIClient")

    # -----------------------------------------------------
    # Core evaluation method
    # -----------------------------------------------------
    def evaluate(self, text: str, genai_config) -> GenAIResponse:
        """
        Perform a GenAI LLM call based on a rule definition.

        Parameters:
            text (str): The email body or classification input text.
            genai_config (GenAIConfig): Pydantic model from criteria schema.

        Returns:
            GenAIResponse
        """
        try:
            # Support both class and dict configs
            def get_field(config, name, default=None):
                # Try attribute first, then dict
                if isinstance(config, dict) or hasattr(config, name):
                    return getattr(config, name) if hasattr(config, name) else config.get(name, default)
                return default

            user_prompt = get_field(genai_config, "query", "").replace("{{input}}", text)

            messages = [
                {"role": "system", "content": get_field(genai_config, "system_prompt", "")},
                {"role": "user", "content": user_prompt},
            ]

            self.logger.info(f"LLM Request → Model={get_field(genai_config, 'model', 'gpt-4.0')}")
            response = self.openai.chat.completions.create(
                model=get_field(genai_config, "model", "gpt-4.0"),
                messages=messages,
                temperature=get_field(genai_config, "temperature", 0.3),
                top_p=get_field(genai_config, "top_p", 1.0),
            )

            ai_text = response.choices[0].message.content.strip()
            self.logger.info(f"LLM Response → Model={get_field(genai_config, 'model', 'gpt-4.0')}, Output={ai_text[:200]}")
            return GenAIResponse(success=True, output=ai_text)

        except Exception as e:
            self.logger.error(f"GenAI Evaluation Error: {e}")
            return GenAIResponse(success=False, error=str(e))

    # -----------------------------------------------------
    # Boolean checker helper
    # -----------------------------------------------------
    def evaluate_boolean(self, text: str, genai_config) -> bool:
        """
        For rules where the LLM must return yes/no or true/false.
        """
        resp = self.evaluate(text, genai_config)

        if not resp.success:
            return False

        normalized = resp.output.lower()
        # self.logger.info(f"LLM Boolean Evaluation → Output={resp.output[:200]}, Normalized={normalized[:200]}")
        return any(x in normalized for x in ["yes", "true", "match", "relevant"])

    # -----------------------------------------------------
    # Generate completion for rule building/refinement
    # -----------------------------------------------------
    async def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.5,
        max_tokens: int = 2000,
        response_format: Optional[Dict] = None,
    ) -> Dict:
        """
        Generate completions for rule building and refinement.

        Used by AI route endpoints (/build-rule, /refine-rule) to generate
        or refine rules based on user descriptions or feedback.

        Parameters:
            system_prompt (str): System prompt defining the LLM behavior.
            user_prompt (str): User prompt with rule requirements or feedback.
            temperature (float): Sampling temperature (0.0 - 2.0). Default: 0.5
            max_tokens (int): Maximum tokens in response. Default: 2000
            response_format (dict): Optional response format (e.g., {"type": "json_object"})

        Returns:
            dict: Response with keys:
                - content: The generated text (rule JSON)
                - model: Model name used
                - usage: Token usage stats {prompt_tokens, completion_tokens, total_tokens}

        Raises:
            Exception: If API call fails
        """
        try:
            self.logger.info(
                f"LLM Completion Request → Max Tokens={max_tokens}, Temp={temperature}"
            )

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            kwargs = dict(
                model="gpt-4.1",
                messages=messages,
                temperature=temperature,
                top_p=1.0,
                max_tokens=max_tokens,
            )
            if response_format:
                kwargs["response_format"] = response_format

            # Use asyncio.to_thread to avoid blocking the event loop
            # OpenAI Python client is synchronous, so we run it in thread pool
            response = await asyncio.to_thread(
                self.openai.chat.completions.create,
                **kwargs,
            )

            self.logger.info(
                f"LLM Response → Tokens Used: {response.usage.total_tokens}"
            )

            return {
                "content": response.choices[0].message.content,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            }

        except Exception as e:
            self.logger.error(f"LLM Completion Error: {e}")
            raise
