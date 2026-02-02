"""
ContextCore Fox (Waagosh) - Alert-driven automation for ContextCore.

Fox provides alert-driven automation that intercepts Grafana alerts,
enriches them with project context, and routes to appropriate handlers.
"""

from contextcore_fox.config import configure, get_config, FoxConfig

__version__ = "0.1.0"
__all__ = ["configure", "get_config", "FoxConfig", "__version__"]
