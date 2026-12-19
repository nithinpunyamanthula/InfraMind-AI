"""Official Hindsight Cloud SDK client wrapper with explicit status & error handling."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from hindsight_client import Hindsight

from backend.config import Settings, get_settings, redact_secrets

logger = logging.getLogger("inframind.hindsight")


class HindsightServiceError(RuntimeError):
    """Raised when Hindsight operation fails or credentials are missing."""


class HindsightClientWrapper:
    """Thin, resilient wrapper around `hindsight_client.Hindsight`."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._client: Optional[Hindsight] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.hindsight_api_key.strip() and self.settings.hindsight_base_url.strip())

    def get_client(self) -> Hindsight:
        if not self.is_configured:
            raise HindsightServiceError(
                "HINDSIGHT_API_KEY is not configured. Add it to .env to enable Hindsight Cloud."
            )
        if self._client is None:
            self._client = Hindsight(
                base_url=self.settings.hindsight_base_url.strip(),
                api_key=self.settings.hindsight_api_key.strip(),
                timeout=self.settings.external_api_timeout_seconds,
                max_attempts=self.settings.external_api_max_retries,
            )
        return self._client

    def ensure_bank(self, bank_id: str | None = None) -> Dict[str, Any]:
        """Ensure the target memory bank exists in Hindsight (idempotent)."""
        target_bank = bank_id or self.settings.hindsight_bank_id
        if not self.is_configured:
            return {"ok": False, "configured": False, "bank_id": target_bank, "error": "HINDSIGHT_API_KEY missing"}
        try:
            client = self.get_client()
            client.create_bank(bank_id=target_bank, name=f"InfraMind AI ({target_bank})")
            return {"ok": True, "configured": True, "bank_id": target_bank}
        except Exception as exc:
            msg = redact_secrets(str(exc))
            # If bank already exists, treat 409/already exists as ready
            if "already exists" in msg.lower() or "409" in msg:
                return {"ok": True, "configured": True, "bank_id": target_bank}
            logger.warning("Hindsight ensure_bank warning: %s", msg)
            return {"ok": False, "configured": True, "bank_id": target_bank, "error": msg}

    def health_check(self, bank_id: str | None = None) -> Dict[str, Any]:
        """Verify actual connectivity to Hindsight Cloud without fabricating success."""
        target_bank = bank_id or self.settings.hindsight_bank_id
        if not self.is_configured:
            return {
                "configured": False,
                "connected": False,
                "bank_id": target_bank,
                "base_url": self.settings.hindsight_base_url,
                "error": "HINDSIGHT_API_KEY is not set in .env",
            }
        try:
            client = self.get_client()
            version_info = client.get_version()
            return {
                "configured": True,
                "connected": True,
                "bank_id": target_bank,
                "base_url": self.settings.hindsight_base_url,
                "version": str(version_info),
                "error": None,
            }
        except Exception as exc:
            return {
                "configured": True,
                "connected": False,
                "bank_id": target_bank,
                "base_url": self.settings.hindsight_base_url,
                "error": redact_secrets(str(exc)),
            }

    def list_memories(self, bank_id: str | None = None, limit: int = 50) -> Dict[str, Any]:
        """List stored memories directly from Hindsight Cloud."""
        target_bank = bank_id or self.settings.hindsight_bank_id
        if not self.is_configured:
            return {"ok": False, "configured": False, "bank_id": target_bank, "items": [], "error": "HINDSIGHT_API_KEY missing"}
        try:
            client = self.get_client()
            resp = client.list_memories(bank_id=target_bank, limit=limit)
            raw_items = getattr(resp, "items", None) or getattr(resp, "results", None) or []
            items: List[Dict[str, Any]] = []
            for item in raw_items:
                if hasattr(item, "model_dump"):
                    items.append(item.model_dump())
                elif isinstance(item, dict):
                    items.append(item)
                else:
                    items.append({"text": str(item)})
            return {"ok": True, "configured": True, "bank_id": target_bank, "items": items, "error": None}
        except Exception as exc:
            return {
                "ok": False,
                "configured": True,
                "bank_id": target_bank,
                "items": [],
                "error": redact_secrets(str(exc)),
            }

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None
