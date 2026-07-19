"""Unit tests for the reusable prompt builder."""

from app.ai.llm.prompt_builder import PromptBuilder
from app.ai.llm.schemas import LLMRequest


def test_prompt_builder_constructs_modular_messages() -> None:
    """The prompt builder should include structured context and user message."""
    request = LLMRequest(
        system_instructions="You are a calm support agent.",
        customer_context="Customer: Ada",
        ticket_context="Ticket: Billing issue",
        conversation_memory="Previous turn: refund request.",
        knowledge_base_context="Policy: refunds available within 30 days.",
        current_user_message="I need help with my refund.",
    )

    builder = PromptBuilder()
    prompts = builder.build_prompt(request)

    assert prompts[0]["role"] == "system"
    assert "calm support agent" in prompts[0]["content"]
    assert prompts[1]["role"] == "assistant"
    assert "Customer Context" in prompts[1]["content"]
    assert "Knowledge Base Context" in prompts[1]["content"]
    assert prompts[2]["role"] == "user"
    assert prompts[2]["content"] == "I need help with my refund."
