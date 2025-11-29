import logging
import httpx
from typing import Optional

from config import settings

logger = logging.getLogger(__name__)


class TelemetrySender:
    """Handles sending telemetry data to the backend server."""

    def __init__(self, backend_url: Optional[str] = None, api_key: Optional[str] = None):
        self.backend_url = backend_url or settings.backend_url
        self.api_key = api_key or settings.api_key
        self._client: Optional[httpx.Client] = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["X-API-Key"] = self.api_key

            self._client = httpx.Client(
                base_url=self.backend_url,
                headers=headers,
                timeout=30.0,
            )
        return self._client

    def send_telemetry(self, telemetry_package: dict) -> bool:
        """
        Send telemetry package to the backend server.

        Returns True if successful, False otherwise.
        """
        try:
            response = self.client.post(
                "/api/v1/telemetry/",
                json=telemetry_package,
            )
            response.raise_for_status()
            logger.info(f"Successfully sent telemetry for device {telemetry_package['device_id']}")
            return True

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error sending telemetry: {e.response.status_code} - {e.response.text}")
            return False

        except httpx.RequestError as e:
            logger.error(f"Request error sending telemetry: {e}")
            return False

    def register_device(self, device_info: dict) -> bool:
        """
        Register this device with the backend server.

        Should be called on first run or when device info changes.
        """
        try:
            response = self.client.post(
                "/api/v1/devices/",
                json=device_info,
            )
            # 201 Created or 200 OK (already exists)
            if response.status_code in [200, 201]:
                logger.info(f"Device registered successfully: {device_info['device_id']}")
                return True

            response.raise_for_status()
            return True

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to register device: {e.response.status_code} - {e.response.text}")
            return False

        except httpx.RequestError as e:
            logger.error(f"Request error registering device: {e}")
            return False

    def check_connection(self) -> bool:
        """Check if the backend server is reachable."""
        try:
            response = self.client.get("/api/v1/health/")
            return response.status_code == 200
        except httpx.RequestError:
            return False

    def close(self):
        """Close the HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
