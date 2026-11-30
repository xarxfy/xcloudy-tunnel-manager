"""Constants for the xCloudy Tunnel Manager integration."""

from __future__ import annotations

import os
from datetime import timedelta

DOMAIN = "xcloudy"
VERSION = "1.0.0"

CONF_ACCOUNT_ID = "account_id"
CONF_ACCOUNT_NAME = "account_name"

# Overridable for development/testing only.
API_BASE = os.environ.get("XCLOUDY_API_BASE", "https://api.cloudflare.com/client/v4")

SCAN_INTERVAL = timedelta(seconds=60)

CARD_URL = "/xcloudy_static/xcloudy-card.js"

STATUS_OPTIONS = ["healthy", "degraded", "down", "inactive"]
CONNECTED_STATES = {"healthy", "degraded"}

SERVICE_ADD_ROUTE = "add_route"
SERVICE_UPDATE_ROUTE = "update_route"
SERVICE_DELETE_ROUTE = "delete_route"
SERVICE_MOVE_ROUTE = "move_route"
