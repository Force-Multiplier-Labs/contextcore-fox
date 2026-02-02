"""
Project context enrichment for alerts.

Integrates with ContextCore to add project metadata to alerts.
This is the Fox-specific layer on top of Rabbit's core alert framework.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from contextcore_rabbit import Alert, AlertStatus

logger = logging.getLogger(__name__)


@dataclass
class EnrichedAlert:
    """
    Alert enriched with project context from ContextCore.

    Extends Rabbit's Alert with business metadata for intelligent routing.
    """

    # Original alert (from Rabbit)
    alert: Alert

    # Project context from ContextCore
    project_id: Optional[str] = None
    criticality: Optional[str] = None
    owner: Optional[str] = None
    cost_center: Optional[str] = None

    # SLO context
    slo_availability: Optional[str] = None
    slo_latency_p99: Optional[str] = None
    slo_latency_p50: Optional[str] = None
    slo_throughput: Optional[str] = None
    slo_error_budget: Optional[str] = None

    # Alert routing
    alert_channels: List[str] = field(default_factory=list)

    # Raw context for custom use
    raw_context: Dict[str, Any] = field(default_factory=dict)

    # Delegate to underlying alert
    @property
    def alertname(self) -> str:
        return self.alert.alertname

    @property
    def status(self) -> AlertStatus:
        return self.alert.status

    @property
    def severity(self) -> str:
        return self.alert.severity

    @property
    def labels(self) -> Dict[str, str]:
        return self.alert.labels

    @property
    def annotations(self) -> Dict[str, str]:
        return self.alert.annotations

    @property
    def summary(self) -> str:
        return self.alert.summary

    @property
    def description(self) -> str:
        return self.alert.description

    @classmethod
    def from_alert(
        cls,
        alert: Alert,
        project_context: Optional[Dict[str, Any]] = None,
    ) -> "EnrichedAlert":
        """
        Create an enriched alert from a Rabbit Alert and project context.

        Args:
            alert: Original Alert from Rabbit
            project_context: Project metadata from ContextCore

        Returns:
            EnrichedAlert with all available context
        """
        ctx = project_context or {}
        business = ctx.get("business", {})
        requirements = ctx.get("requirements", {})

        # Get project ID from context or alert labels
        project_id = ctx.get("project", {}).get("id")
        if not project_id:
            project_id = alert.get_label("project") or alert.get_label("project_id")

        return cls(
            alert=alert,
            project_id=project_id,
            criticality=business.get("criticality"),
            owner=business.get("owner"),
            cost_center=business.get("costCenter"),
            slo_availability=requirements.get("availability"),
            slo_latency_p99=requirements.get("latencyP99"),
            slo_latency_p50=requirements.get("latencyP50"),
            slo_throughput=requirements.get("throughput"),
            slo_error_budget=requirements.get("errorBudget"),
            alert_channels=ctx.get("observability", {}).get("alertChannels", []),
            raw_context=ctx,
        )


class ProjectContextEnricher:
    """
    Enriches alerts with project context from ContextCore.

    This is the bridge between Rabbit (core alert handling) and
    ContextCore (project metadata).
    """

    def __init__(self, contextcore_enabled: bool = True) -> None:
        """
        Initialize the enricher.

        Args:
            contextcore_enabled: Whether to query ContextCore for context
        """
        self.contextcore_enabled = contextcore_enabled
        self._context_cache: Dict[str, Dict[str, Any]] = {}

    def enrich(self, alert: Alert) -> EnrichedAlert:
        """
        Enrich a Rabbit Alert with ContextCore project context.

        Args:
            alert: Alert from Rabbit

        Returns:
            EnrichedAlert with project context
        """
        project_id = alert.get_label("project") or alert.get_label("project_id")

        if not project_id or not self.contextcore_enabled:
            return EnrichedAlert.from_alert(alert)

        context = self._get_project_context(project_id)
        return EnrichedAlert.from_alert(alert, context)

    def _get_project_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Get project context from ContextCore."""
        if project_id in self._context_cache:
            return self._context_cache[project_id]

        try:
            context = self._query_contextcore(project_id)
            if context:
                self._context_cache[project_id] = context
            return context
        except Exception as e:
            logger.warning(f"Failed to get context for {project_id}: {e}")
            return None

    def _query_contextcore(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Query ContextCore for project context."""
        try:
            from contextcore import ProjectContextDetector

            detector = ProjectContextDetector()
            return detector.get_context(project_id)
        except ImportError:
            logger.debug("ContextCore not installed")
            return None
        except Exception as e:
            logger.warning(f"ContextCore query failed: {e}")
            return None

    def clear_cache(self) -> None:
        """Clear the context cache."""
        self._context_cache.clear()

    def preload_context(self, project_ids: List[str]) -> None:
        """Preload context for multiple projects."""
        for project_id in project_ids:
            self._get_project_context(project_id)
