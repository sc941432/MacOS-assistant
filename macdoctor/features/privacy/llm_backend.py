"""LLM backend abstraction for privacy feature"""

import json
import subprocess
from abc import ABC, abstractmethod
from typing import Dict, Optional, Any
from openai import OpenAI
from macdoctor.core.config import Config


class LLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    @abstractmethod
    def complete(self, *, role: str, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Complete a prompt and return structured JSON.
        
        Args:
            role: Logical use case (e.g., "privacy_audit", "privacy_app")
            prompt: Final prompt string
            schema: Optional JSON schema for validation
        
        Returns:
            Parsed JSON response as dict
        """
        pass


class OpenAIBackend(LLMClient):
    """OpenAI SDK backend"""
    
    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        self.model = model or Config.OPENAI_MODEL
        self.api_key = api_key or Config.OPENAI_API_KEY
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        self.client = OpenAI(api_key=self.api_key)
    
    def complete(self, *, role: str, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Complete using OpenAI API"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a macOS privacy and security assistant. Always respond with valid JSON only, no markdown formatting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
        except Exception:
            # Fallback for models that don't support response_format
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a macOS privacy and security assistant. Always respond with valid JSON only, no markdown formatting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3
            )
        
        content = response.choices[0].message.content
        
        # Try to extract JSON if wrapped in markdown
        import re
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            content = json_match.group(0)
        
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}\nContent: {content}")


class CliBackend(LLMClient):
    """CLI-based backend (e.g., for local models like Ollama)"""
    
    def __init__(self, command: list[str]):
        """
        Initialize CLI backend.
        
        Args:
            command: Command to run, e.g., ["ollama", "run", "llama2"]
                     The prompt will be passed via stdin
        """
        self.command = command
    
    def complete(self, *, role: str, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Complete using CLI command"""
        try:
            # Build full prompt with JSON instruction
            full_prompt = f"{prompt}\n\nIMPORTANT: Respond with valid JSON only, no markdown formatting."
            
            result = subprocess.run(
                self.command,
                input=full_prompt,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode != 0:
                raise ValueError(f"CLI command failed: {result.stderr}")
            
            content = result.stdout.strip()
            
            # Try to extract JSON if wrapped in markdown
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
            
            try:
                return json.loads(content)
            except json.JSONDecodeError as e:
                raise ValueError(f"Failed to parse CLI response as JSON: {e}\nContent: {content}")
        
        except subprocess.TimeoutExpired:
            raise ValueError("CLI command timed out after 120 seconds")
        except Exception as e:
            raise ValueError(f"Error running CLI command: {e}")

