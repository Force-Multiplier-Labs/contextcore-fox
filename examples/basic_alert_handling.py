#!/usr/bin/env python3
"""
Basic Alert Handling Example

This example demonstrates how to set up ContextCore Fox to handle
Grafana alerts with project context enrichment.
"""

from contextcore_fox import configure
from contextcore_fox.hermes import (
    WebhookServer,
    Action,
    ActionContext,
    action_registry,
)


# Custom action example
class PrintAlertAction(Action):
    """Print alert details to console."""

    name = "print"

    def matches(self, ctx: ActionContext) -> bool:
        # Match all alerts
        return True

    def execute(self, ctx: ActionContext) -> None:
        alert = ctx.alert
        print("\n" + "=" * 60)
        print(f"ALERT: {alert.alertname}")
        print(f"Status: {alert.status.value}")
        print(f"Severity: {alert.severity}")
        print("-" * 60)
        print(f"Project: {alert.project_id or 'unknown'}")
        print(f"Criticality: {alert.criticality or 'unknown'}")
        print(f"Owner: {alert.owner or 'unknown'}")
        print("-" * 60)
        print(f"Summary: {alert.summary}")
        print(f"Description: {alert.description}")
        if alert.slo_latency_p99:
            print(f"SLO Latency P99: {alert.slo_latency_p99}")
        if alert.slo_availability:
            print(f"SLO Availability: {alert.slo_availability}")
        print("=" * 60 + "\n")

        self.emit_event(f"Printed alert: {alert.alertname}")


def main():
    """Run the example webhook server."""

    # Configure Fox
    configure(
        port=8080,
        contextcore_enabled=True,  # Enable ContextCore integration
        otel_endpoint="http://localhost:4317",
        claude_enabled=False,  # Disable Claude for this example
        log_level="INFO",
    )

    # Register custom action
    action_registry.register(PrintAlertAction())

    print("""
    =====================================================
    ContextCore Fox (Waagosh) - Alert Handling Example
    =====================================================

    Webhook server starting on http://localhost:8080

    Endpoints:
      - POST /webhook/grafana  - Receive Grafana alerts
      - POST /webhook/test     - Test endpoint
      - GET  /health           - Health check

    To test, send a POST request:

    curl -X POST http://localhost:8080/webhook/grafana \\
      -H "Content-Type: application/json" \\
      -d '{
        "version": "4",
        "groupKey": "test",
        "status": "firing",
        "receiver": "contextcore-fox",
        "alerts": [{
          "status": "firing",
          "labels": {
            "alertname": "HighLatency",
            "project": "checkout-service",
            "severity": "warning"
          },
          "annotations": {
            "summary": "High latency detected",
            "description": "P99 latency is 0.8s, exceeding 0.5s threshold"
          },
          "startsAt": "2024-01-15T10:00:00Z"
        }]
      }'

    Press Ctrl+C to stop.
    """)

    # Start the server
    server = WebhookServer()
    server.run(debug=True)


if __name__ == "__main__":
    main()
