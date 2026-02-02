"""
Hermes - Alert automation with ContextCore integration.

This module re-exports from contextcore-rabbit (the core alert framework)
and adds ContextCore-specific enrichment and routing.

Fox depends on Rabbit for the core alert handling and adds:
- Project context enrichment from ContextCore
- Criticality-based routing
- ContextCore telemetry integration
"""

# Re-export core types from Rabbit
from contextcore_rabbit import (
    Alert,
    AlertStatus,
    Action,
    ActionContext,
    ActionResult,
    ActionRegistry,
    action_registry,
    LogAction,
    NotifyAction,
    ScriptAction,
    PayloadParser,
    GrafanaParser,
    parser_registry,
    WebhookServer as BaseWebhookServer,
)

# Fox-specific extensions
from contextcore_fox.hermes.project_context import (
    ProjectContextEnricher,
    EnrichedAlert,
)
from contextcore_fox.hermes.actions import (
    ClaudeAction,
    ContextAwareActionRegistry,
)

__all__ = [
    # From Rabbit (core alert framework)
    "Alert",
    "AlertStatus",
    "Action",
    "ActionContext",
    "ActionResult",
    "ActionRegistry",
    "action_registry",
    "LogAction",
    "NotifyAction",
    "ScriptAction",
    "PayloadParser",
    "GrafanaParser",
    "parser_registry",
    "BaseWebhookServer",
    # Fox extensions
    "ProjectContextEnricher",
    "EnrichedAlert",
    "ClaudeAction",
    "ContextAwareActionRegistry",
]
