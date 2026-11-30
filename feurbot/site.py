"""Liaison avec le site FeurBox (SITE_URL + SITE_API_KEY) : bienvenue et emoji premium réglés dans son admin."""

import logging
import os
import ssl

import aiohttp
import certifi

log = logging.getLogger(__name__)

SITE_URL = os.getenv("SITE_URL", "").strip().rstrip("/")
SITE_API_KEY = os.getenv("SITE_API_KEY", "").strip()


def configured() -> bool:
    return bool(SITE_URL and SITE_API_KEY)


async def get_json(path: str) -> dict | None:
    """GET authentifié sur le site. None si le bot n'est pas relié, si le site ne répond pas ou répond mal."""
    if not configured():
        return None
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=5),
            connector=aiohttp.TCPConnector(ssl=ssl.create_default_context(cafile=certifi.where())),
        ) as session:
            async with session.get(f"{SITE_URL}{path}", headers={"Authorization": f"Bearer {SITE_API_KEY}"}) as response:
                if response.status != 200:
                    log.warning("Site %s : HTTP %s", path, response.status)
                    return None
                data = await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
        log.warning("Site %s indisponible : %s", path, exc)
        return None
    return data if isinstance(data, dict) else None
