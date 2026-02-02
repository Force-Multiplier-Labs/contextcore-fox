# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2024-XX-XX

### Added

- Initial release of ContextCore Fox (Waagosh)
- Hermes alert automation framework adapted from O11yBubo
- Grafana webhook payload parsing
- Project context enrichment via ContextCore integration
- Action framework with built-in actions:
  - `LogAction` - Log alerts with full context
  - `ClaudeAction` - Route to Claude for AI analysis (optional)
  - `ScriptAction` - Execute remediation scripts
  - `NotifyAction` - Send team notifications
- Action spans emitted to ContextCore as OpenTelemetry spans
- Configurable routing based on project criticality
- Optional startd8 integration for LLM-powered analysis
- Grafana dashboards for alert monitoring
- Documentation and examples

### Changed

- Refactored O11yBubo Hermes module for ContextCore integration
- Updated configuration to use ContextCore patterns

### Migration from O11yBubo

If you're migrating from O11yBubo:

1. Replace `from o11ybubo.hermes import ...` with `from contextcore_fox.hermes import ...`
2. Update configuration to use `configure()` function
3. Add `contextcore_enabled=True` to enable project context enrichment
4. Action spans are now automatically emitted—remove manual telemetry code

See [docs/INTEGRATION.md](docs/INTEGRATION.md) for full migration guide.
