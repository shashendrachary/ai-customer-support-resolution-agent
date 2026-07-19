"""Prompt construction utilities for the reusable LLM layer."""

from app.ai.llm.schemas import LLMRequest


class PromptBuilder:
    """Build modular prompts for LLM completion requests."""

    def build_prompt(self, request: LLMRequest) -> list[dict[str, str]]:
        """Construct a multi-part prompt payload for a chat completion call."""
        sections = [
            self._build_system_message(request.system_instructions),
            self._build_context_message(request),
            self._build_user_message(request.current_user_message),
        ]
        return sections

    def _build_system_message(self, instructions: str) -> dict[str, str]:
        """Create the system instruction message."""
        return {"role": "system", "content": instructions.strip() or "You are a helpful support assistant."}

    def _build_context_message(self, request: LLMRequest) -> dict[str, str]:
        """Build a context-rich assistant message from available inputs."""
        context_blocks: list[str] = []
        for label, value in [
            ("Customer Context", request.customer_context),
            ("Ticket Context", request.ticket_context),
            ("Conversation Memory", request.conversation_memory),
            ("Knowledge Base Context", request.knowledge_base_context),
        ]:
            if value:
                context_blocks.append(f"{label}:\n{value.strip()}")

        content = "\n\n".join(context_blocks) if context_blocks else "No additional context provided."
        return {"role": "assistant", "content": content}

    def _build_user_message(self, current_user_message: str) -> dict[str, str]:
        """Create the user message."""
        return {"role": "user", "content": current_user_message.strip()}
