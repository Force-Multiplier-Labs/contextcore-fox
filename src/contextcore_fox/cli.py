"""
Command-line interface for ContextCore Fox.
"""

from __future__ import annotations

import sys
import logging
from typing import Optional

import click

from contextcore_fox import configure, __version__
from contextcore_fox.config import get_config


@click.group()
@click.version_option(version=__version__)
def main():
    """ContextCore Fox (Waagosh) - Alert-driven automation."""
    pass


@main.command()
@click.option("--port", "-p", default=8080, help="Server port")
@click.option("--host", "-h", default="0.0.0.0", help="Server host")
@click.option("--debug", is_flag=True, help="Enable debug mode")
@click.option("--no-contextcore", is_flag=True, help="Disable ContextCore integration")
def serve(port: int, host: str, debug: bool, no_contextcore: bool):
    """Start the webhook server."""
    from contextcore_fox.webhook import WebhookServer

    configure(
        port=port,
        host=host,
        contextcore_enabled=not no_contextcore,
        log_level="DEBUG" if debug else "INFO",
    )

    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    server = WebhookServer()
    server.run(debug=debug)


@main.group()
def dashboards():
    """Dashboard management commands."""
    pass


@dashboards.command("provision")
@click.option("--grafana-url", default="http://localhost:3000", help="Grafana URL")
@click.option("--grafana-user", default="admin", help="Grafana username")
@click.option("--grafana-password", default="admin", help="Grafana password")
@click.option("--dry-run", is_flag=True, help="Preview without applying")
def provision_dashboards(
    grafana_url: str,
    grafana_user: str,
    grafana_password: str,
    dry_run: bool,
):
    """Provision Fox dashboards to Grafana."""
    from contextcore_fox.dashboards import DashboardProvisioner

    with DashboardProvisioner(
        grafana_url=grafana_url,
        grafana_user=grafana_user,
        grafana_password=grafana_password,
    ) as provisioner:
        results = provisioner.provision_all(dry_run=dry_run)

        if not results:
            click.echo("No dashboards to provision")
            return

        for result in results:
            status = result.get("status")
            title = result.get("title", result.get("file"))
            if status == "success":
                click.echo(f"✓ {title}")
            elif status == "dry_run":
                click.echo(f"○ {title} (dry run)")
            else:
                error = result.get("error", "Unknown error")
                click.echo(f"✗ {title}: {error}")


@dashboards.command("list")
@click.option("--grafana-url", default="http://localhost:3000", help="Grafana URL")
@click.option("--grafana-user", default="admin", help="Grafana username")
@click.option("--grafana-password", default="admin", help="Grafana password")
def list_dashboards(grafana_url: str, grafana_user: str, grafana_password: str):
    """List provisioned Fox dashboards."""
    from contextcore_fox.dashboards import DashboardProvisioner

    with DashboardProvisioner(
        grafana_url=grafana_url,
        grafana_user=grafana_user,
        grafana_password=grafana_password,
    ) as provisioner:
        dashboards = provisioner.list_dashboards()

        if not dashboards:
            click.echo("No Fox dashboards found")
            return

        for dashboard in dashboards:
            title = dashboard.get("title")
            uid = dashboard.get("uid")
            click.echo(f"• {title} (uid: {uid})")


@dashboards.command("delete")
@click.option("--grafana-url", default="http://localhost:3000", help="Grafana URL")
@click.option("--grafana-user", default="admin", help="Grafana username")
@click.option("--grafana-password", default="admin", help="Grafana password")
@click.option("--dry-run", is_flag=True, help="Preview without deleting")
@click.confirmation_option(prompt="Delete all Fox dashboards?")
def delete_dashboards(
    grafana_url: str,
    grafana_user: str,
    grafana_password: str,
    dry_run: bool,
):
    """Delete Fox dashboards from Grafana."""
    from contextcore_fox.dashboards import DashboardProvisioner

    with DashboardProvisioner(
        grafana_url=grafana_url,
        grafana_user=grafana_user,
        grafana_password=grafana_password,
    ) as provisioner:
        results = provisioner.delete_dashboards(dry_run=dry_run)

        if not results:
            click.echo("No dashboards to delete")
            return

        for result in results:
            status = result.get("status")
            title = result.get("title")
            if status == "deleted":
                click.echo(f"✓ Deleted: {title}")
            elif status == "dry_run":
                click.echo(f"○ Would delete: {title}")
            else:
                error = result.get("error", "Unknown error")
                click.echo(f"✗ {title}: {error}")


@main.command()
def config():
    """Show current configuration."""
    cfg = get_config()

    click.echo("ContextCore Fox Configuration")
    click.echo("=" * 40)
    click.echo(f"Port: {cfg.port}")
    click.echo(f"Host: {cfg.host}")
    click.echo(f"ContextCore enabled: {cfg.contextcore_enabled}")
    click.echo(f"OTEL endpoint: {cfg.otel_endpoint}")
    click.echo(f"Claude enabled: {cfg.claude_enabled}")
    click.echo(f"startd8 enabled: {cfg.startd8_enabled}")
    click.echo(f"Log level: {cfg.log_level}")


if __name__ == "__main__":
    main()
