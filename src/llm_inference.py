"""
LLM Inference Module for Well-Architected Review Automation

Supports Anthropic, AWS Bedrock, OpenAI, Groq, and an offline mock.

Configure via environment variables or direct initialization.
"""

import json
import os
import re
from abc import ABC, abstractmethod
from typing import Optional
from dataclasses import dataclass


SONNET_5_5 = "claude-sonnet-5-5"
GPT_6_LUNA = "gpt-6-luna"

DEFAULT_MODELS = {
    "anthropic": SONNET_5_5,
    "bedrock": "openai.gpt-oss-120b-1:0",
    "openai": GPT_6_LUNA,
    "groq": "openai/gpt-oss-120b",
    "mock": "mock",
}


@dataclass
class LLMConfig:
    """Configuration for LLM providers"""
    provider: str  # 'anthropic', 'bedrock', 'openai', 'groq'
    model: str
    api_key: Optional[str] = None
    region: Optional[str] = None  # For Bedrock
    max_tokens: int = 2000
    temperature: float = 0.3


def _claude_generation_options(config: LLMConfig) -> dict:
    model = config.model.lower()
    if SONNET_5_5 in model:
        # This single-turn review uses the output budget for the answer.
        return {"thinking": {"type": "between_tools"}}
    if re.search(r"claude-(?:\w+-5|opus-4-[78])", model):
        return {}  # These models reject sampling parameters.
    return {"temperature": config.temperature}


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    @abstractmethod
    def infer(self, prompt: str) -> dict:
        """
        Run inference on a prompt
        
        Returns dict with WAF answer structure
        """
        pass
    
    def parse_json_response(self, response_text: str) -> dict:
        """Parse JSON from LLM response, handling various formats"""
        original_text = response_text

        # Strip <reasoning>...</reasoning> tags (model thinking out loud)
        response_text = re.sub(r'<reasoning>[\s\S]*?</reasoning>', '', response_text)

        # Strip any other XML-like tags that might wrap the response
        response_text = re.sub(r'<[^>]+>[\s\S]*?</[^>]+>', '', response_text, count=1)

        # Try to extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response_text)
        if json_match:
            response_text = json_match.group(1)

        # Try to find a JSON object in the response
        json_obj_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_obj_match:
            response_text = json_obj_match.group(0)

        # Clean up common issues
        response_text = response_text.strip()

        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Warning: Failed to parse JSON response: {e}")
            print(f"Response text: {original_text[:300]}...")
            return self._default_response()
    
    def _default_response(self) -> dict:
        """Return default response when parsing fails"""
        return {
            "answer": "insufficient_info",
            "risk_level": "unknown", 
            "confidence": 0.0,
            "justification": "Failed to parse LLM response",
            "notes": "Error in analysis - manual review required",
            "best_practices_met": [],
            "best_practices_gaps": [],
            "evidence": []
        }


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude API client"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.api_key = config.api_key or os.environ.get('ANTHROPIC_API_KEY')
        
        if not self.api_key:
            raise ValueError("Anthropic API key required. Set ANTHROPIC_API_KEY env var or pass api_key in config.")
        
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError("anthropic package required. Install with: pip install anthropic")
    
    def infer(self, prompt: str) -> dict:
        message = self.client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            extra_body=_claude_generation_options(self.config),
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        response_text = "".join(block.text for block in message.content if block.type == "text")
        return self.parse_json_response(response_text)


class BedrockClient(BaseLLMClient):
    """AWS Bedrock client"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.region = config.region or os.environ.get('AWS_REGION', 'us-east-1')
        
        try:
            import boto3
            self.client = boto3.client(
                'bedrock-runtime',
                region_name=self.region
            )
        except ImportError:
            raise ImportError("boto3 package required. Install with: pip install boto3")
    
    def infer(self, prompt: str) -> dict:
        model_lower = self.config.model.lower()

        # Format request based on model type
        if 'claude' in model_lower:
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": self.config.max_tokens,
                **_claude_generation_options(self.config),
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
        elif 'openai' in model_lower or 'gpt' in model_lower:
            # OpenAI models on Bedrock use chat completions format
            body = {
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an AWS Well-Architected Framework expert. You MUST respond with ONLY a valid JSON object - no reasoning, no explanation, no markdown, no XML tags. Start your response with { and end with }."
                    },
                    {"role": "user", "content": prompt}
                ],
                "max_completion_tokens": self.config.max_tokens,
                "temperature": self.config.temperature
            }
        else:
            # Amazon Titan format
            body = {
                "inputText": prompt,
                "textGenerationConfig": {
                    "maxTokenCount": self.config.max_tokens,
                    "temperature": self.config.temperature
                }
            }

        response = self.client.invoke_model(
            modelId=self.config.model,
            body=json.dumps(body)
        )

        response_body = json.loads(response['body'].read())

        # Extract text based on model type
        if 'claude' in model_lower:
            response_text = "".join(block["text"] for block in response_body["content"] if block["type"] == "text")
        elif 'openai' in model_lower or 'gpt' in model_lower:
            # OpenAI chat completions response format
            response_text = response_body['choices'][0]['message']['content']
        else:
            response_text = response_body.get('results', [{}])[0].get('outputText', '')

        return self.parse_json_response(response_text)


class OpenAIClient(BaseLLMClient):
    """OpenAI API client"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.api_key = config.api_key or os.environ.get('OPENAI_API_KEY')
        
        if not self.api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY env var or pass api_key in config.")
        
        try:
            import openai
            self.client = openai.OpenAI(api_key=self.api_key)
        except ImportError:
            raise ImportError("openai package required. Install with: pip install openai")
    
    def infer(self, prompt: str) -> dict:
        model = self.config.model
        if model.startswith(("gpt-5", "gpt-6", "o1", "o3", "o4")):
            options = {"max_completion_tokens": self.config.max_tokens}
            if model.startswith(GPT_6_LUNA):
                options["reasoning_effort"] = "none"
        else:
            options = {"max_tokens": self.config.max_tokens, "temperature": self.config.temperature}

        response = self.client.chat.completions.create(
            model=model,
            **options,
            messages=[
                {
                    "role": "system",
                    "content": "You are an AWS Well-Architected Framework expert. Respond only with valid JSON."
                },
                {"role": "user", "content": prompt}
            ]
        )
        
        response_text = response.choices[0].message.content or ""
        return self.parse_json_response(response_text)


class GroqClient(BaseLLMClient):
    """Groq API client"""

    # Groq-specific defaults
    DEFAULT_MAX_TOKENS = 8192

    def __init__(self, config: LLMConfig):
        self.config = config
        # Override max_tokens for Groq to use larger context
        if self.config.max_tokens == 2000:  # Default wasn't changed
            self.config.max_tokens = self.DEFAULT_MAX_TOKENS
        self.api_key = config.api_key or os.environ.get('GROQ_API_KEY')

        if not self.api_key:
            raise ValueError("Groq API key required. Set GROQ_API_KEY env var or pass api_key in config.")

        try:
            import groq
            self.client = groq.Groq(api_key=self.api_key)
        except ImportError:
            raise ImportError("groq package required. Install with: pip install groq")

    def infer(self, prompt: str) -> dict:
        # Prepare arguments
        kwargs = {
            "model": self.config.model,
            "max_completion_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an AWS Well-Architected Framework expert. Respond only with valid JSON."
                },
                {"role": "user", "content": prompt}
            ]
        }
        
        # Specific handling for gpt-oss-120b or other reasoning models on Groq
        if "gpt-oss-120b" in self.config.model:
            kwargs["reasoning_effort"] = "high"
        
        response = self.client.chat.completions.create(**kwargs)

        response_text = response.choices[0].message.content
        return self.parse_json_response(response_text)


class MockClient(BaseLLMClient):
    """Mock client for testing without API calls"""
    
    def __init__(self, config: LLMConfig = None):
        self.config = config
    
    def infer(self, prompt: str) -> dict:
        # Analyze prompt to give somewhat relevant mock responses
        prompt_lower = prompt.lower()
        
        # Check for certain keywords to vary responses
        if 'monitoring' in prompt_lower or 'observability' in prompt_lower:
            return {
                "answer": "some",
                "risk_level": "medium",
                "confidence": 0.6,
                "justification": "Some monitoring practices mentioned but gaps in comprehensive observability.",
                "notes": "Recommend implementing centralized logging and distributed tracing.",
                "best_practices_met": ["Basic CloudWatch monitoring"],
                "best_practices_gaps": ["Centralized logging", "Distributed tracing"],
                "evidence": [{"quote": "We use CloudWatch for basic metrics", "relevance": "Indicates partial monitoring"}]
            }
        elif 'security' in prompt_lower or 'iam' in prompt_lower:
            return {
                "answer": "most",
                "risk_level": "low",
                "confidence": 0.7,
                "justification": "Good security practices in place with minor areas for improvement.",
                "notes": "Strong IAM practices. Consider implementing additional detective controls.",
                "best_practices_met": ["Least privilege access", "MFA enabled"],
                "best_practices_gaps": ["Automated security testing in pipeline"],
                "evidence": [{"quote": "All users have MFA", "relevance": "Confirms strong authentication"}]
            }
        elif 'backup' in prompt_lower or 'disaster' in prompt_lower or 'recovery' in prompt_lower:
            return {
                "answer": "none",
                "risk_level": "high",
                "confidence": 0.8,
                "justification": "No evidence of backup or disaster recovery strategy discussed.",
                "notes": "CRITICAL: Implement backup strategy and DR plan immediately.",
                "best_practices_met": [],
                "best_practices_gaps": ["Automated backups", "DR testing", "RTO/RPO definitions"],
                "evidence": []
            }
        else:
            return {
                "answer": "insufficient_info",
                "risk_level": "unknown",
                "confidence": 0.3,
                "justification": "Insufficient information in transcript to assess this area.",
                "notes": "Requires follow-up discussion to evaluate.",
                "best_practices_met": [],
                "best_practices_gaps": [],
                "evidence": []
            }


def create_llm_client(config: LLMConfig) -> BaseLLMClient:
    """Factory function to create appropriate LLM client"""
    
    providers = {
        'anthropic': AnthropicClient,
        'bedrock': BedrockClient,
        'openai': OpenAIClient,
        'groq': GroqClient,
        'mock': MockClient
    }
    
    provider = config.provider.lower()
    
    if provider not in providers:
        raise ValueError(f"Unknown provider: {provider}. Supported: {list(providers.keys())}")
    
    return providers[provider](config)


# Convenience functions for quick setup
def get_anthropic_client(model: str = DEFAULT_MODELS["anthropic"]) -> BaseLLMClient:
    """Quick setup for Anthropic Claude"""
    config = LLMConfig(provider='anthropic', model=model)
    return create_llm_client(config)


def get_bedrock_client(model: str = DEFAULT_MODELS["bedrock"], region: str = None) -> BaseLLMClient:
    """Quick setup for AWS Bedrock"""
    config = LLMConfig(provider='bedrock', model=model, region=region)
    return create_llm_client(config)


def get_openai_client(model: str = DEFAULT_MODELS["openai"]) -> BaseLLMClient:
    """Quick setup for OpenAI"""
    config = LLMConfig(provider='openai', model=model)
    return create_llm_client(config)

def get_groq_client(model: str = DEFAULT_MODELS["groq"]) -> BaseLLMClient:
    """Quick setup for Groq"""
    config = LLMConfig(provider='groq', model=model)
    return create_llm_client(config)


def get_mock_client() -> BaseLLMClient:
    """Get mock client for testing"""
    return MockClient()


# Example usage
if __name__ == '__main__':
    # Test with mock client
    client = get_mock_client()
    
    test_prompt = """
    Analyze the following transcript for monitoring practices...
    The team mentioned they use CloudWatch for basic metrics.
    """
    
    result = client.infer(test_prompt)
    print("Mock inference result:")
    print(json.dumps(result, indent=2))
