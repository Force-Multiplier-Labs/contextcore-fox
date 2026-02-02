# ContextCore Fox (Waagosh)

### ContextCore Integration for Alert Automation

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: Equitable Use](https://img.shields.io/badge/License-Equitable%20Use-green.svg)](LICENSE.md)
[![ContextCore](https://img.shields.io/badge/ContextCore-expansion%20pack-purple)](https://github.com/contextcore/contextcore)

## About the Name

**Waagosh** (WAH-gosh) is the Anishinaabe (Ojibwe) word for fox. We use Anishinaabe names to honor the indigenous peoples of Michigan and the Great Lakes region, where this project originates.

The fox is known for its alertness, quick responses, and adaptability—qualities essential for responding to production incidents and system alerts. Like the fox, this expansion pack watches vigilantly and responds intelligently to changes in your system.

Learn more about our [naming convention](https://github.com/contextcore/contextcore/blob/main/docs/NAMING_CONVENTION.md).

## What is ContextCore Fox?

Fox is the **ContextCore integration layer** for alert automation. It builds on [Rabbit](https://github.com/contextcore/contextcore-rabbit) (the core alert framework) and adds project context enrichment from ContextCore.

### Package Relationship

| Package | Purpose |
|---------|---------|
| **[Rabbit](https://github.com/contextcore/contextcore-rabbit)** | Core alert framework (parsing, actions, webhook server) |
| **Fox** (this package) | ContextCore integration (project context, criticality routing) |

Fox depends on Rabbit. Use Rabbit standalone for basic alert automation, or add Fox for full ContextCore observability integration.

### Key Features

- **Project Context Enrichment**: Alerts enriched with criticality, owner, SLO targets from ContextCore
- **Intelligent Routing**: Critical projects route to Claude; standard alerts logged for review
- **ContextCore Telemetry**: All actions emitted as OpenTelemetry spans
- **Optional LLM Integration**: Use startd8 for AI-powered alert analysis
- **Re-exports Rabbit**: Full access to Rabbit's alert framework through Fox

## Quick Start

### Installation

```bash
pip install contextcore-fox

# With LLM support
pip install contextcore-fox[startd8]
```

### Basic Usage

```python
from contextcore_fox import configure
from contextcore_fox.hermes import WebhookServer

# Configure with ContextCore integration
configure(
    contextcore_enabled=True,
    otel_endpoint="http://localhost:4317"
)

# Start webhook server for Grafana alerts
server = WebhookServer(port=8080)
server.run()
```

### Grafana Webhook Configuration

In your Grafana alerting contact point, add a webhook pointing to:

```
http://your-host:8080/webhook/grafana
```

## Architecture

```
Grafana Alert
      │
      ▼
┌─────────────────────────────────────────┐
│           WebhookServer                  │
│  ┌─────────────────────────────────┐    │
│  │     GrafanaPayloadParser        │    │
│  │  - Parse alert payload          │    │
│  │  - Extract labels & annotations │    │
│  └──────────────┬──────────────────┘    │
│                 │                        │
│  ┌──────────────▼──────────────────┐    │
│  │    ProjectContextEnricher       │    │
│  │  - Lookup project metadata      │    │
│  │  - Add criticality, owner, SLO  │    │
│  └──────────────┬──────────────────┘    │
│                 │                        │
│  ┌──────────────▼──────────────────┐    │
│  │       ActionRouter              │    │
│  │  - Route by criticality         │    │
│  │  - Execute appropriate action   │    │
│  └──────────────┬──────────────────┘    │
└─────────────────┼───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│              Actions                     │
│  - LogAction (all alerts)               │
│  - ClaudeAction (critical alerts)       │
│  - ScriptAction (automated remediation) │
│  - NotifyAction (team notifications)    │
└─────────────────────────────────────────┘
                  │
                  ▼ OTLP
┌─────────────────────────────────────────┐
│           ContextCore                    │
│  (Tempo / Loki / Mimir)                 │
└─────────────────────────────────────────┘
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `CONTEXTCORE_FOX_PORT` | `8080` | Webhook server port |
| `CONTEXTCORE_FOX_OTEL_ENDPOINT` | `localhost:4317` | OTLP endpoint |
| `CONTEXTCORE_FOX_CLAUDE_ENABLED` | `false` | Enable Claude integration |
| `CONTEXTCORE_FOX_LOG_LEVEL` | `INFO` | Logging level |

### Programmatic Configuration

```python
from contextcore_fox import configure

configure(
    port=8080,
    contextcore_enabled=True,
    otel_endpoint="http://localhost:4317",
    claude_enabled=True,
    log_level="DEBUG",
)
```

## Custom Actions

Define custom actions for specific alert patterns:

```python
from contextcore_fox.hermes import Action, ActionContext, action_registry

class RestartServiceAction(Action):
    """Restart a service when it becomes unhealthy."""

    name = "restart_service"

    def matches(self, ctx: ActionContext) -> bool:
        return (
            ctx.alert.labels.get("alertname") == "ServiceUnhealthy"
            and ctx.project_context.criticality != "critical"
        )

    def execute(self, ctx: ActionContext) -> None:
        service = ctx.alert.labels.get("service")
        # Your restart logic here
        self.emit_event(f"Restarted service: {service}")

# Register the action
action_registry.register(RestartServiceAction())
```

## Integration with ContextCore

Fox automatically enriches alerts with project context when `contextcore_enabled=True`:

```python
# Alert comes in with labels:
# { "project": "checkout-service", "alertname": "HighLatency" }

# Fox enriches it with:
# {
#   "project_id": "checkout-service",
#   "criticality": "critical",
#   "owner": "commerce-team",
#   "slo_latency_p99": "200ms",
#   "alert_channels": ["commerce-oncall"]
# }
```

This context drives routing decisions:

| Criticality | Default Action |
|-------------|----------------|
| `critical` | Route to Claude for analysis |
| `high` | Log + notify on-call |
| `medium` | Log with full context |
| `low` | Log only |

## Dashboards

Fox includes Grafana dashboards for monitoring alert handling:

```bash
# Provision dashboards to Grafana
contextcore-fox dashboards provision
```

Included dashboards:
- **Alert Overview**: Volume, response times, action distribution
- **Action Details**: Per-action success rates and timing

## Restorative Justice Statement

This project is developed on the ancestral lands of the Anishinaabe peoples. We acknowledge this through our naming convention and commit to supporting indigenous communities through:

1. Cultural visibility in technical spaces
2. Proper attribution and pronunciation guides
3. Encouraging tech workers to learn about the peoples whose lands they occupy

This is not a claim to indigenous identity or endorsement, but a small act of acknowledgment and respect.

## License

[Equitable Use License v1.0](LICENSE.md)

This license allows free use for individuals, nonprofits, and small organizations while requiring commercial licensing for larger entities.

## Related Projects

- [ContextCore](https://github.com/contextcore/contextcore) — Core observability framework (Spider/Asabikeshiinh)
- [O11yBubo](https://github.com/your-org/o11ybubo) — Original standalone implementation (Fox is the ContextCore-integrated version)

---

**ContextCore Fox (Waagosh)** — Alert-driven automation that watches vigilantly and responds intelligently.
