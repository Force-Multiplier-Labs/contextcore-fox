# CLAUDE.md

This file provides guidance to Claude Code for this repository.

## Project Overview

ContextCore Fox (Waagosh) is the alert-driven automation layer for ContextCore. It receives Grafana alerts via webhooks, enriches them with project context (criticality, owner, SLO targets), and routes them to appropriate handlers. Fox builds on top of `contextcore-rabbit` (core alert framework) and integrates with the ContextCore observability stack.

## Tech Stack

- Language: Python 3.9+
- Framework: Flask (webhook server), Click (CLI)
- Key dependencies:
  - `contextcore` - Core observability framework
  - `contextcore-rabbit` - Alert parsing and action framework
  - `opentelemetry-api/sdk` - Telemetry integration
  - `httpx` - HTTP client
- Build: Hatchling
- Deployment: Docker + Kubernetes (kind cluster)

## Commands

```bash
# Install for development
pip install -e ".[dev]"

# Run webhook server
contextcore-fox serve --port 8080 --debug

# Run tests
pytest

# Lint
ruff check src/
mypy src/

# Format
black src/

# Build and deploy to kind cluster
./build-and-deploy.sh

# Provision dashboards to Grafana
contextcore-fox dashboards provision --grafana-url http://localhost:3000

# Show current config
contextcore-fox config
```

## Project Structure

```
src/contextcore_fox/
├── __init__.py          # Package exports (configure, get_config, FoxConfig)
├── config.py            # Configuration management
├── cli.py               # Click CLI (serve, dashboards, config commands)
├── webhook.py           # Flask webhook server
├── dashboards.py        # Grafana dashboard provisioning
└── hermes/              # Core alert handling
    ├── __init__.py
    ├── actions.py       # Action base class and registry
    └── project_context.py  # ContextCore project enrichment

k8s/                     # Kubernetes deployment manifests
dashboards/              # Grafana dashboard JSON definitions
examples/                # Usage examples
docs/                    # Integration documentation
```

## Architecture

Fox follows a pipeline architecture for alert processing:

1. **WebhookServer** - Receives Grafana alerts at `/webhook/grafana`
2. **GrafanaPayloadParser** (from Rabbit) - Extracts labels and annotations
3. **ProjectContextEnricher** - Adds criticality, owner, SLO from ContextCore
4. **ActionRouter** - Routes alerts based on criticality to appropriate actions

Actions are registered via `action_registry` and matched based on alert context:
- `LogAction` - All alerts
- `ClaudeAction` - Critical alerts (when enabled)
- `ScriptAction` - Automated remediation
- `NotifyAction` - Team notifications

All actions emit OpenTelemetry spans to ContextCore (Tempo/Loki/Mimir).

## Conventions

### Naming
- Files: `snake_case.py`
- Classes: `PascalCase` (e.g., `WebhookServer`, `ActionContext`)
- Functions: `snake_case`
- Constants: `UPPER_SNAKE_CASE`

### Code Style
- Line length: 100 characters (ruff)
- Type hints required (mypy enforced)
- Imports sorted with isort (via ruff)

### Package Dependencies
Fox re-exports Rabbit's alert framework. Import from `contextcore_fox.hermes` rather than directly from `contextcore_rabbit`.

## Important Context

### Must Do
- All actions must inherit from `Action` base class and implement `matches()` and `execute()`
- Use `emit_event()` for action telemetry
- Environment variables use `CONTEXTCORE_FOX_` prefix
- Register custom actions with `action_registry.register()`

### Must Avoid
- Do not import directly from `contextcore_rabbit` - use `contextcore_fox.hermes` re-exports
- Do not hardcode criticality routing - use project context from ContextCore
- Do not skip OpenTelemetry instrumentation - all actions should emit spans

### Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `CONTEXTCORE_FOX_PORT` | `8080` | Webhook server port |
| `CONTEXTCORE_FOX_HOST` | `0.0.0.0` | Server host |
| `CONTEXTCORE_FOX_OTEL_ENDPOINT` | `localhost:4317` | OTLP endpoint |
| `CONTEXTCORE_FOX_CONTEXTCORE_ENABLED` | `false` | Enable ContextCore integration |
| `CONTEXTCORE_FOX_CLAUDE_ENABLED` | `false` | Enable Claude for critical alerts |
| `CONTEXTCORE_FOX_LOG_LEVEL` | `INFO` | Logging level |

### Related Packages
- `contextcore` - Core observability framework (Spider/Asabikeshiinh)
- `contextcore-rabbit` - Alert framework that Fox extends
- Both are in sibling directories and installed via `build-and-deploy.sh`
