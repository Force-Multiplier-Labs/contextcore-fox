# ContextCore Fox Integration Guide

This guide covers integrating ContextCore Fox with your existing infrastructure.

## Prerequisites

- Python 3.9+
- Grafana with alerting configured
- ContextCore (optional but recommended)
- OTLP-compatible backend (Tempo, Jaeger, etc.)

## Installation

```bash
pip install contextcore-fox

# With LLM support via startd8
pip install contextcore-fox[startd8]
```

## Basic Setup

### 1. Configure Fox

```python
from contextcore_fox import configure

configure(
    port=8080,
    contextcore_enabled=True,
    otel_endpoint="http://localhost:4317",
    claude_enabled=False,  # Enable for AI analysis
)
```

Or use environment variables:

```bash
export CONTEXTCORE_FOX_PORT=8080
export CONTEXTCORE_FOX_OTEL_ENDPOINT=localhost:4317
export CONTEXTCORE_FOX_CONTEXTCORE_ENABLED=true
```

### 2. Start the Webhook Server

```python
from contextcore_fox.hermes import WebhookServer

server = WebhookServer()
server.run()
```

Or run directly:

```bash
python -m contextcore_fox.webhook
```

### 3. Configure Grafana

In Grafana, create a contact point:

1. Go to **Alerting** → **Contact points**
2. Click **Add contact point**
3. Name: `ContextCore Fox`
4. Type: `Webhook`
5. URL: `http://your-fox-host:8080/webhook/grafana`
6. HTTP Method: `POST`
7. Click **Test** to verify connectivity
8. Click **Save**

### 4. Update Notification Policies

Add your new contact point to notification policies:

1. Go to **Alerting** → **Notification policies**
2. Edit policies to include `ContextCore Fox` as a receiver

## ContextCore Integration

Fox automatically enriches alerts with project context when `contextcore_enabled=True`.

### Project Labels

For context enrichment, your alerts should include a `project` or `project_id` label that matches a ContextCore project.

Example alert rule with project label:

```yaml
groups:
  - name: checkout-alerts
    rules:
      - alert: HighLatency
        expr: histogram_quantile(0.99, http_request_duration_seconds_bucket) > 0.5
        labels:
          project: checkout-service
          severity: warning
        annotations:
          summary: High latency detected
          description: P99 latency is {{ $value }}s
```

### Project Context File

Ensure your project has a `.contextcore.yaml` file:

```yaml
project:
  id: checkout-service
  name: Checkout Service

business:
  criticality: critical
  owner: commerce-team

requirements:
  availability: "99.9%"
  latencyP99: "200ms"
```

Fox will enrich alerts with this context for intelligent routing.

## Custom Actions

### Creating a Custom Action

```python
from contextcore_fox.hermes import Action, ActionContext, action_registry

class SlackNotifyAction(Action):
    """Send alert to Slack."""

    name = "slack"

    def __init__(self, webhook_url: str):
        super().__init__()
        self.webhook_url = webhook_url

    def matches(self, ctx: ActionContext) -> bool:
        # Only notify for high+ severity
        return ctx.alert.severity in ("critical", "high", "warning")

    def execute(self, ctx: ActionContext) -> None:
        import httpx

        alert = ctx.alert
        message = {
            "text": f"*{alert.alertname}*\n{alert.summary}",
            "attachments": [
                {
                    "color": self._severity_color(alert.severity),
                    "fields": [
                        {"title": "Project", "value": alert.project_id, "short": True},
                        {"title": "Severity", "value": alert.severity, "short": True},
                        {"title": "Owner", "value": alert.owner, "short": True},
                    ],
                }
            ],
        }

        httpx.post(self.webhook_url, json=message)
        self.emit_event(f"Sent Slack notification for {alert.alertname}")

    def _severity_color(self, severity: str) -> str:
        colors = {
            "critical": "#FF0000",
            "high": "#FFA500",
            "warning": "#FFFF00",
            "info": "#0000FF",
        }
        return colors.get(severity, "#808080")

# Register the action
action_registry.register(SlackNotifyAction(
    webhook_url="https://hooks.slack.com/services/XXX/YYY/ZZZ"
))
```

### Action Execution Order

Actions are executed in registration order. The default actions are:

1. `LogAction` - Always executes, logs all alerts
2. `ClaudeAction` - Executes for critical alerts when enabled
3. `NotifyAction` - Executes for high+ severity alerts

Custom actions are executed after defaults unless you clear the registry:

```python
from contextcore_fox.hermes import action_registry, LogAction

# Clear defaults and add your own
action_registry._actions.clear()
action_registry.register(LogAction())
action_registry.register(YourCustomAction())
```

## Claude Integration

Fox can route critical alerts to Claude for AI-powered analysis.

### Enable Claude

```python
configure(
    claude_enabled=True,
    critical_to_claude=True,
    startd8_enabled=True,  # Use startd8 SDK
)
```

### Without startd8

If you don't have startd8, the ClaudeAction logs what would be sent:

```python
configure(
    claude_enabled=True,
    startd8_enabled=False,
)
```

### Custom Claude Prompt

Extend ClaudeAction to customize the prompt:

```python
from contextcore_fox.hermes import ClaudeAction

class CustomClaudeAction(ClaudeAction):
    def _build_prompt(self, alert):
        return f"""You are an SRE expert. Analyze this alert:

Alert: {alert.alertname}
Project: {alert.project_id} (Criticality: {alert.criticality})

{alert.description}

Provide:
1. Likely root cause
2. Immediate actions
3. Runbook steps if this is a known issue
"""
```

## Telemetry

Fox emits OpenTelemetry spans for all alert processing:

### Span Attributes

| Attribute | Description |
|-----------|-------------|
| `alert.name` | Alert name |
| `alert.status` | firing or resolved |
| `alert.severity` | Severity level |
| `project.id` | Project identifier |
| `project.criticality` | Business criticality |

### Span Events

Each action adds events:

- `action.{name}` - Action execution
- `action.{name}.event` - Action-specific events

### View in Grafana

Query Fox spans in Tempo:

```
{ service.name = "contextcore-fox" && name = "fox.process_alert" }
```

## Production Deployment

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8080
CMD ["python", "-m", "contextcore_fox.webhook"]
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: contextcore-fox
spec:
  replicas: 2
  selector:
    matchLabels:
      app: contextcore-fox
  template:
    metadata:
      labels:
        app: contextcore-fox
    spec:
      containers:
        - name: fox
          image: your-registry/contextcore-fox:latest
          ports:
            - containerPort: 8080
          env:
            - name: CONTEXTCORE_FOX_OTEL_ENDPOINT
              value: "tempo.observability:4317"
            - name: CONTEXTCORE_FOX_CONTEXTCORE_ENABLED
              value: "true"
---
apiVersion: v1
kind: Service
metadata:
  name: contextcore-fox
spec:
  selector:
    app: contextcore-fox
  ports:
    - port: 8080
      targetPort: 8080
```

## Migration from O11yBubo

If you're migrating from the standalone O11yBubo:

1. **Update imports**:
   ```python
   # Before
   from o11ybubo.hermes import WebhookServer

   # After
   from contextcore_fox.hermes import WebhookServer
   ```

2. **Update configuration**:
   ```python
   # Before
   server = WebhookServer(port=8080)

   # After
   from contextcore_fox import configure
   configure(port=8080, contextcore_enabled=True)
   server = WebhookServer()
   ```

3. **Remove manual telemetry** - Fox automatically emits spans

4. **Add project labels** to your alert rules for context enrichment

## Troubleshooting

### No alerts received

1. Check Grafana contact point configuration
2. Verify Fox is running: `curl http://localhost:8080/health`
3. Check Grafana → Alerting → Contact points → Test

### No context enrichment

1. Verify `contextcore_enabled=True`
2. Check alert has `project` or `project_id` label
3. Verify `.contextcore.yaml` exists for the project

### No telemetry

1. Check OTEL endpoint is reachable
2. Verify OpenTelemetry packages are installed
3. Check for errors in Fox logs

### Actions not executing

1. Check action `matches()` logic
2. Verify action is registered
3. Enable debug logging: `configure(log_level="DEBUG")`
