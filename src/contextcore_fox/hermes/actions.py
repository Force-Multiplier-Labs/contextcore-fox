"""
Fox-specific actions for ContextCore integration.

Extends Rabbit's action framework with ContextCore-aware actions.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional, TYPE_CHECKING

from contextcore_rabbit import Action, ActionContext, ActionRegistry, action_registry

if TYPE_CHECKING:
    from contextcore_fox.hermes.project_context import EnrichedAlert

logger = logging.getLogger(__name__)


class ClaudeAction(Action):
    """
    Route alert to Claude for AI analysis.

    This is a Fox-specific action that uses ContextCore project context
    to build intelligent prompts for Claude.
    """

    name = "claude"

    def __init__(self, enabled: bool = True, startd8_enabled: bool = False) -> None:
        super().__init__()
        self.enabled = enabled
        self.startd8_enabled = startd8_enabled

    def matches(self, ctx: ActionContext) -> bool:
        """Match critical alerts when Claude is enabled."""
        if not self.enabled:
            return False

        # Check for EnrichedAlert with criticality
        alert = ctx.alert
        if hasattr(alert, "criticality"):
            return alert.criticality == "critical"

        # Fallback to severity
        return getattr(alert, "severity", "") == "critical"

    def execute(self, ctx: ActionContext) -> None:
        """Send alert to Claude for analysis."""
        alert = ctx.alert
        prompt = self._build_prompt(alert)

        self.emit_event(f"Analyzing with Claude: {alert.alertname}")

        if self.startd8_enabled:
            self._call_via_startd8(prompt)
        else:
            logger.info(f"[Claude] Would analyze: {prompt[:200]}...")
            self.emit_event("Claude analysis placeholder")

    def _build_prompt(self, alert: Any) -> str:
        """Build analysis prompt using ContextCore context."""
        # Get ContextCore fields if available
        project_id = getattr(alert, "project_id", "unknown")
        criticality = getattr(alert, "criticality", "unknown")
        owner = getattr(alert, "owner", "unknown")
        slo_availability = getattr(alert, "slo_availability", "N/A")
        slo_latency = getattr(alert, "slo_latency_p99", "N/A")

        return f"""Analyze this production alert and suggest remediation:

Alert: {alert.alertname}
Status: {alert.status.value if hasattr(alert.status, 'value') else alert.status}
Severity: {alert.severity}

Project Context (from ContextCore):
- Project: {project_id}
- Criticality: {criticality}
- Owner: {owner}

SLO Context:
- Availability target: {slo_availability}
- Latency P99 target: {slo_latency}

Alert Details:
- Summary: {alert.summary}
- Description: {alert.description}

Please provide:
1. Root cause analysis
2. Immediate remediation steps
3. Long-term prevention recommendations
"""

    def _call_via_startd8(self, prompt: str) -> None:
        """Call Claude via startd8 SDK."""
        try:
            from startd8 import Claude

            claude = Claude()
            response = claude.complete(prompt)
            logger.info(f"[Claude] Analysis: {response[:500]}...")
            self.emit_event("Claude analysis completed")
        except ImportError:
            logger.warning("startd8 not installed")
            self.emit_event("startd8 not available")


class ContextAwareActionRegistry(ActionRegistry):
    """
    Action registry that supports ContextCore-enriched alerts.

    Extends Rabbit's ActionRegistry with Fox-specific behavior.
    """

    def __init__(self) -> None:
        super().__init__()
        self._fox_actions: List[Action] = []

    def register_fox_action(self, action: Action) -> None:
        """Register a Fox-specific action."""
        self._fox_actions.append(action)

    def get_matching_actions(self, ctx: ActionContext) -> List[Action]:
        """Get matching actions including Fox-specific ones."""
        # Get base actions from Rabbit
        base_actions = super().get_matching_actions(ctx)

        # Add Fox-specific actions
        fox_matches = [a for a in self._fox_actions if a.matches(ctx)]

        return base_actions + fox_matches


# Create a Fox-aware registry with Claude action pre-registered
fox_action_registry = ContextAwareActionRegistry()
fox_action_registry.register_fox_action(ClaudeAction(enabled=False))  # Disabled by default
