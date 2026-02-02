"""
Webhook server for receiving Grafana alerts.

Provides a Flask-based HTTP server that receives Grafana alerting
webhooks and processes them through the action framework.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from flask import Flask, request, jsonify

from contextcore_fox.config import get_config, FoxConfig
from contextcore_fox.hermes.project_context import ProjectContextEnricher
from contextcore_fox.hermes.actions import ActionContext, action_registry
from contextcore_rabbit import GrafanaParser, parser_registry

logger = logging.getLogger(__name__)


class WebhookServer:
    """
    HTTP server for receiving Grafana alert webhooks.

    Integrates with ContextCore for project context enrichment
    and emits telemetry for all alert handling.
    """

    def __init__(
        self,
        port: Optional[int] = None,
        host: Optional[str] = None,
        config: Optional[FoxConfig] = None,
    ) -> None:
        """
        Initialize the webhook server.

        Args:
            port: Server port (default from config)
            host: Server host (default from config)
            config: FoxConfig instance (default from get_config())
        """
        self.config = config or get_config()
        self.port = port or self.config.port
        self.host = host or self.config.host

        self.app = Flask(__name__)
        self.parser = GrafanaParser()
        self.enricher = ProjectContextEnricher(
            contextcore_enabled=self.config.contextcore_enabled
        )

        self._setup_routes()
        self._setup_telemetry()

    def _setup_routes(self) -> None:
        """Set up Flask routes."""

        @self.app.route("/health", methods=["GET"])
        def health() -> tuple[Dict[str, Any], int]:
            """Health check endpoint."""
            return {"status": "healthy", "service": "contextcore-fox"}, 200

        @self.app.route("/webhook/grafana", methods=["POST"])
        def grafana_webhook() -> tuple[Dict[str, Any], int]:
            """Receive Grafana alert webhook."""
            try:
                data = request.get_json()
                if not data:
                    return {"error": "No JSON payload"}, 400

                return self._handle_grafana_webhook(data)
            except Exception as e:
                logger.exception(f"Webhook error: {e}")
                return {"error": str(e)}, 500

        @self.app.route("/webhook/test", methods=["POST"])
        def test_webhook() -> tuple[Dict[str, Any], int]:
            """Test webhook for debugging."""
            data = request.get_json()
            logger.info(f"Test webhook received: {data}")
            return {"status": "received", "data": data}, 200

    def _setup_telemetry(self) -> None:
        """Set up OpenTelemetry integration."""
        if not self.config.contextcore_enabled:
            return

        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            # Set up tracer provider if not already configured
            if not trace.get_tracer_provider():
                provider = TracerProvider()
                exporter = OTLPSpanExporter(endpoint=self.config.otel_endpoint)
                provider.add_span_processor(BatchSpanProcessor(exporter))
                trace.set_tracer_provider(provider)

            self.tracer = trace.get_tracer("contextcore-fox")
        except ImportError:
            logger.warning("OpenTelemetry not available, telemetry disabled")
            self.tracer = None

    def _handle_grafana_webhook(self, data: Dict[str, Any]) -> tuple[Dict[str, Any], int]:
        """
        Handle a Grafana webhook payload.

        Args:
            data: Raw JSON payload

        Returns:
            Response tuple (body, status_code)
        """
        # Parse the payload - returns a list of Alert objects
        alerts = self.parser.parse(data)
        firing = [a for a in alerts if a.is_firing]
        resolved = [a for a in alerts if a.is_resolved]
        logger.info(
            f"Received {len(alerts)} alerts "
            f"({len(firing)} firing, {len(resolved)} resolved)"
        )

        results = []

        # Process each alert
        for alert in alerts:
            alert_results = self._process_alert(alert)
            results.extend(alert_results)

        return {
            "status": "processed",
            "alerts_processed": len(alerts),
            "actions_executed": len(results),
            "results": [
                {
                    "action": r.action_name,
                    "status": r.status.value,
                    "duration_ms": r.duration_ms,
                }
                for r in results
            ],
        }, 200

    def _process_alert(self, alert: Any) -> list:
        """
        Process a single alert through the action framework.

        Args:
            alert: GrafanaAlert to process

        Returns:
            List of ActionResults
        """
        # Enrich with project context
        enriched = self.enricher.enrich(alert)

        # Create action context
        ctx = ActionContext(alert=enriched, config=self.config)

        # Execute with telemetry if available
        if self.tracer:
            with self.tracer.start_as_current_span(
                "fox.process_alert",
                attributes={
                    "alert.name": enriched.alertname,
                    "alert.status": enriched.status.value,
                    "alert.severity": enriched.severity,
                    "project.id": enriched.project_id or "",
                    "project.criticality": enriched.criticality or "",
                },
            ) as span:
                results = action_registry.execute_all(ctx)

                # Add action results as span events
                for result in results:
                    span.add_event(
                        f"action.{result.action_name}",
                        attributes={
                            "status": result.status.value,
                            "duration_ms": result.duration_ms,
                        },
                    )
                    for event in result.events:
                        span.add_event(f"action.{result.action_name}.event", {"message": event})

                return results
        else:
            return action_registry.execute_all(ctx)

    def run(self, debug: bool = False) -> None:
        """
        Start the webhook server.

        Args:
            debug: Enable Flask debug mode
        """
        logger.info(f"Starting ContextCore Fox webhook server on {self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=debug)


def create_app(config: Optional[FoxConfig] = None) -> Flask:
    """
    Create a Flask app for WSGI deployment.

    Args:
        config: FoxConfig instance

    Returns:
        Flask application
    """
    server = WebhookServer(config=config)
    return server.app
