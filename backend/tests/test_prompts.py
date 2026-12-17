import pytest

from app.utils.agent_utils import PROMPTS_DIR, Prompts, load_prompt_from_yaml


@pytest.mark.parametrize("prompt", list(Prompts))
def test_registered_prompts_validate_and_render(prompt: Prompts) -> None:
    template = load_prompt_from_yaml(prompt)

    sample_vars = {name: f"sample-{name}" for name in template.required_variables}
    rendered = template.render(**sample_vars)

    assert template.version.count(".") == 2
    assert template.system_instruction.strip()
    for value in sample_vars.values():
        assert value in rendered


def test_all_yaml_files_are_registered_in_prompts_enum() -> None:
    yaml_files = {path.name for path in PROMPTS_DIR.glob("*.yml")}
    registered = {prompt.value for prompt in Prompts}
    assert yaml_files == registered


def test_render_raises_on_missing_variable() -> None:
    template = load_prompt_from_yaml(Prompts.SUMMARIZE_DOCUMENT)
    with pytest.raises(ValueError, match="Missing prompt variables"):
        template.render(filename="only_one.csv")

