"""Configuration constants for the AI orchestrator foundation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AIOrchestratorConfig:
    """Runtime configuration for deterministic placeholder orchestration."""

    default_intent: str = "general_support"
    default_confidence: float = 0.92
    human_required_confidence: float = 0.72
    failure_confidence: float = 0.0
    placeholder_response: str = (
        "Your request has been received and routed through the AI orchestration workflow. "
        "A production response generator will be connected in a future module."
    )
    failure_response: str = (
        "Your request could not be processed by the AI orchestration workflow."
    )


DEFAULT_AI_ORCHESTRATOR_CONFIG = AIOrchestratorConfig()
