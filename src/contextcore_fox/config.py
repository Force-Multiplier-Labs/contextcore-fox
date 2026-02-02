"""
Configuration management for ContextCore Fox.

Follows the configuration pattern from ContextCore and startd8.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

_config: Optional["FoxConfig"] = None


@dataclass
class FoxConfig:
    """Configuration for ContextCore Fox."""

    # Server settings
    port: int = 8080
    host: str = "0.0.0.0"

    # ContextCore integration
    contextcore_enabled: bool = True
    otel_endpoint: str = "localhost:4317"

    # Action settings
    claude_enabled: bool = False
    default_action: str = "log"

    # Logging
    log_level: str = "INFO"

    # Routing thresholds
    critical_to_claude: bool = True
    high_notify_oncall: bool = True

    # Optional integrations
    startd8_enabled: bool = False

    @classmethod
    def from_env(cls) -> "FoxConfig":
        """Create configuration from environment variables."""
        return cls(
            port=int(os.getenv("CONTEXTCORE_FOX_PORT", "8080")),
            host=os.getenv("CONTEXTCORE_FOX_HOST", "0.0.0.0"),
            contextcore_enabled=os.getenv("CONTEXTCORE_FOX_CONTEXTCORE_ENABLED", "true").lower()
            == "true",
            otel_endpoint=os.getenv("CONTEXTCORE_FOX_OTEL_ENDPOINT", "localhost:4317"),
            claude_enabled=os.getenv("CONTEXTCORE_FOX_CLAUDE_ENABLED", "false").lower() == "true",
            default_action=os.getenv("CONTEXTCORE_FOX_DEFAULT_ACTION", "log"),
            log_level=os.getenv("CONTEXTCORE_FOX_LOG_LEVEL", "INFO"),
            critical_to_claude=os.getenv("CONTEXTCORE_FOX_CRITICAL_TO_CLAUDE", "true").lower()
            == "true",
            high_notify_oncall=os.getenv("CONTEXTCORE_FOX_HIGH_NOTIFY_ONCALL", "true").lower()
            == "true",
            startd8_enabled=os.getenv("CONTEXTCORE_FOX_STARTD8_ENABLED", "false").lower()
            == "true",
        )


def configure(
    port: Optional[int] = None,
    host: Optional[str] = None,
    contextcore_enabled: Optional[bool] = None,
    otel_endpoint: Optional[str] = None,
    claude_enabled: Optional[bool] = None,
    default_action: Optional[str] = None,
    log_level: Optional[str] = None,
    critical_to_claude: Optional[bool] = None,
    high_notify_oncall: Optional[bool] = None,
    startd8_enabled: Optional[bool] = None,
) -> FoxConfig:
    """
    Configure ContextCore Fox.

    Call this at application startup to set configuration.
    Any parameter not provided will use the environment variable or default.

    Args:
        port: Webhook server port
        host: Webhook server host
        contextcore_enabled: Enable ContextCore integration
        otel_endpoint: OTLP endpoint for telemetry
        claude_enabled: Enable Claude integration for critical alerts
        default_action: Default action when no specific handler matches
        log_level: Logging level
        critical_to_claude: Route critical alerts to Claude
        high_notify_oncall: Notify on-call for high severity alerts
        startd8_enabled: Enable startd8 LLM integration

    Returns:
        The configured FoxConfig instance

    Example:
        >>> from contextcore_fox import configure
        >>> configure(
        ...     port=8080,
        ...     contextcore_enabled=True,
        ...     claude_enabled=True,
        ... )
    """
    global _config

    # Start from environment defaults
    config = FoxConfig.from_env()

    # Override with explicit parameters
    if port is not None:
        config.port = port
    if host is not None:
        config.host = host
    if contextcore_enabled is not None:
        config.contextcore_enabled = contextcore_enabled
    if otel_endpoint is not None:
        config.otel_endpoint = otel_endpoint
    if claude_enabled is not None:
        config.claude_enabled = claude_enabled
    if default_action is not None:
        config.default_action = default_action
    if log_level is not None:
        config.log_level = log_level
    if critical_to_claude is not None:
        config.critical_to_claude = critical_to_claude
    if high_notify_oncall is not None:
        config.high_notify_oncall = high_notify_oncall
    if startd8_enabled is not None:
        config.startd8_enabled = startd8_enabled

    _config = config
    return config


def get_config() -> FoxConfig:
    """
    Get the current configuration.

    If configure() has not been called, returns configuration from environment.

    Returns:
        The current FoxConfig instance
    """
    global _config
    if _config is None:
        _config = FoxConfig.from_env()
    return _config
