"""Utility helpers for versioned YAML prompt templates."""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from string import Formatter
from typing import Any

import yaml
from pydantic import BaseModel, Field, model_validator

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"


class Prompts(StrEnum):
    """Typed registry of available prompt YAML files (no hardcoded filenames)."""

    SUMMARIZE_DOCUMENT = "summarize_prompt.yml"
    GMAIL_TRIAGE = "gmail_triage_prompt.yml"
    ADK_INTRANET_AGENT = "adk_intranet_agent_prompt.yml"
    ADK_ANALYST = "adk_analyst_prompt.yml"
    ADK_ACTION_EXECUTOR = "adk_action_executor_prompt.yml"

class PromptTemplate(BaseModel):
    name: str = Field(min_length=1)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    description: str = ""
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    required_variables: list[str] = Field(default_factory=list)
    system_instruction: str = Field(min_length=1)
    user_template: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_template_placeholders(self) -> PromptTemplate:
        """Ensure placeholders in user_template match required_variables."""
        placeholders = {
            field_name
            for _, field_name, _, _ in Formatter().parse(self.user_template)
            if field_name is not None
        }
        declared = set(self.required_variables)
        if placeholders != declared:
            raise ValueError(
                f"Template placeholders {sorted(placeholders)} do not match "
                f"required_variables {sorted(declared)}."
            )
        return self

    def render(self, **variables: Any) -> str:
        """Render the user prompt template with provided variables."""
        missing = set(self.required_variables) - set(variables)
        if missing:
            raise ValueError(f"Missing prompt variables: {sorted(missing)}")
        return self.user_template.format(**variables)


@lru_cache(maxsize=32)
def load_prompt_from_yaml(prompt: Prompts | str) -> PromptTemplate:
    """Load and validate a versioned YAML prompt template from backend/prompts/."""
    filename = prompt.value if isinstance(prompt, Prompts) else prompt
    prompt_path = PROMPTS_DIR / filename
    if not prompt_path.is_file():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

    with prompt_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)

    if not isinstance(data, dict):
        raise TypeError(f"Prompt file {filename} must contain a YAML mapping.")

    return PromptTemplate.model_validate(data)
