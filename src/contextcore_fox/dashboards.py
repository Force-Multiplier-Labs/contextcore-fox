"""
Dashboard provisioning for ContextCore Fox.

Provides Grafana dashboards for monitoring alert handling and actions.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

# Dashboard directory relative to package
DASHBOARDS_DIR = Path(__file__).parent.parent.parent / "dashboards"


def get_dashboard_files() -> List[Path]:
    """Get all dashboard JSON files."""
    if not DASHBOARDS_DIR.exists():
        return []
    return list(DASHBOARDS_DIR.glob("*.json"))


def load_dashboard(path: Path) -> Dict[str, Any]:
    """Load a dashboard JSON file."""
    with open(path) as f:
        return json.load(f)


class DashboardProvisioner:
    """
    Provisions ContextCore Fox dashboards to Grafana.

    Follows the same pattern as ContextCore's dashboard provisioning.
    """

    def __init__(
        self,
        grafana_url: str = "http://localhost:3000",
        grafana_user: str = "admin",
        grafana_password: str = "admin",
    ) -> None:
        """
        Initialize the provisioner.

        Args:
            grafana_url: Grafana base URL
            grafana_user: Grafana admin username
            grafana_password: Grafana admin password
        """
        self.grafana_url = grafana_url.rstrip("/")
        self.auth = (grafana_user, grafana_password)
        self.client = httpx.Client(auth=self.auth, timeout=30.0)

    def provision_all(self, dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        Provision all Fox dashboards.

        Args:
            dry_run: If True, only validate without creating

        Returns:
            List of provisioning results
        """
        results = []
        dashboard_files = get_dashboard_files()

        if not dashboard_files:
            logger.warning("No dashboard files found")
            return results

        for path in dashboard_files:
            try:
                result = self.provision_dashboard(path, dry_run=dry_run)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to provision {path.name}: {e}")
                results.append({
                    "file": path.name,
                    "status": "error",
                    "error": str(e),
                })

        return results

    def provision_dashboard(
        self,
        path: Path,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        """
        Provision a single dashboard.

        Args:
            path: Path to dashboard JSON file
            dry_run: If True, only validate

        Returns:
            Provisioning result dict
        """
        dashboard = load_dashboard(path)
        title = dashboard.get("title", path.stem)

        if dry_run:
            logger.info(f"[DRY RUN] Would provision: {title}")
            return {
                "file": path.name,
                "title": title,
                "status": "dry_run",
            }

        # Prepare payload for Grafana API
        payload = {
            "dashboard": dashboard,
            "overwrite": True,
            "message": "Provisioned by ContextCore Fox",
        }

        # Remove id and uid for new creation
        payload["dashboard"].pop("id", None)

        response = self.client.post(
            f"{self.grafana_url}/api/dashboards/db",
            json=payload,
        )

        if response.status_code == 200:
            data = response.json()
            logger.info(f"Provisioned dashboard: {title} (uid: {data.get('uid')})")
            return {
                "file": path.name,
                "title": title,
                "status": "success",
                "uid": data.get("uid"),
                "url": data.get("url"),
            }
        else:
            error = response.text
            logger.error(f"Failed to provision {title}: {error}")
            return {
                "file": path.name,
                "title": title,
                "status": "error",
                "error": error,
            }

    def list_dashboards(self) -> List[Dict[str, Any]]:
        """
        List Fox dashboards in Grafana.

        Returns:
            List of dashboard metadata
        """
        response = self.client.get(
            f"{self.grafana_url}/api/search",
            params={"tag": "contextcore-fox"},
        )

        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to list dashboards: {response.text}")
            return []

    def delete_dashboards(self, dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        Delete all Fox dashboards from Grafana.

        Args:
            dry_run: If True, only list what would be deleted

        Returns:
            List of deletion results
        """
        dashboards = self.list_dashboards()
        results = []

        for dashboard in dashboards:
            uid = dashboard.get("uid")
            title = dashboard.get("title")

            if dry_run:
                logger.info(f"[DRY RUN] Would delete: {title}")
                results.append({
                    "uid": uid,
                    "title": title,
                    "status": "dry_run",
                })
                continue

            response = self.client.delete(f"{self.grafana_url}/api/dashboards/uid/{uid}")

            if response.status_code == 200:
                logger.info(f"Deleted dashboard: {title}")
                results.append({
                    "uid": uid,
                    "title": title,
                    "status": "deleted",
                })
            else:
                logger.error(f"Failed to delete {title}: {response.text}")
                results.append({
                    "uid": uid,
                    "title": title,
                    "status": "error",
                    "error": response.text,
                })

        return results

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self) -> "DashboardProvisioner":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
