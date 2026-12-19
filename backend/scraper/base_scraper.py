"""Base class for municipal rules scrapers"""

import asyncio
import logging
import re
from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class BaseScraper:
    """Abstract base class for all municipal rule scrapers using async httpx."""

    def __init__(self, city_name: str, base_url: str):
        self.city_name = city_name
        self.base_url = base_url
        self.rules_cache: dict[str, Any] | None = None
        self.last_scraped: datetime | None = None
        self.ttl = 86400  # 24 hours cache TTL
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30, connect=10.0),
                follow_redirects=True,
            )
        return self._client

    async def _fetch(self, url: str | None = None) -> str:
        """Fetch HTML content from URL."""
        url = url or self.base_url
        client = await self._get_client()

        response = await client.get(
            url,
            headers={
                "User-Agent": "SortSage/1.0 (educational hackathon project; contact: info@sortsage.ai)",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            },
        )
        response.raise_for_status()
        return response.text

    @staticmethod
    def _get_text_content(soup: BeautifulSoup) -> str:
        """Extract clean text from BeautifulSoup object."""
        # Remove script and style elements
        for script in soup(["script", "style", "noscript"]):
            script.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        return text

    async def scrape(self) -> dict[str, Any]:
        """Execute the full scrape cycle: fetch, parse, extract, normalize."""
        try:
            html = await self._fetch()
            soup = BeautifulSoup(html, "html.parser")
            raw_rules = await self._extract_rules(soup)

            self.last_scraped = datetime.utcnow()
            self.rules_cache = raw_rules

            return raw_rules
        except Exception as e:
            logger.error(f"Scrape error for {self.city_name}: {e}")
            # Return city defaults as graceful fallback
            from .normalizer import get_city_defaults

            return get_city_defaults(self.city_name)

    async def _extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract rules from parsed HTML. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement _extract_rules")

    def is_cache_valid(self) -> bool:
        """Check if cached rules are still valid (within TTL)."""
        if self.rules_cache is None:
            return False
        if self.last_scraped is None:
            return False
        age = (datetime.utcnow() - self.last_scraped).total_seconds()
        return age < self.ttl

    def get_cached_rules(self) -> dict[str, Any] | None:
        """Return cached rules if valid, None otherwise."""
        if self.is_cache_valid():
            return self.rules_cache
        return None


class RulesNormalizer:
    """Standardizes municipal rule formats across different cities."""

    @staticmethod
    def normalize_plastics(rules: dict[str, Any], city: str) -> dict[str, bool]:
        """Normalize plastic acceptance rules to {code: accepted} format.

        Args:
            rules: Raw rules dict from scraper
            city: City name for city-specific logic

        Returns:
            Dict mapping polymer codes to acceptance booleans
        """
        accepted = {}
        plastic_rules = rules.get("plastics", {})

        if isinstance(plastic_rules, dict):
            for code, accepted_val in plastic_rules.items():
                if isinstance(accepted_val, bool):
                    accepted[code] = accepted_val
                elif isinstance(accepted_val, (int, float)):
                    accepted[code] = bool(accepted_val)
                elif isinstance(accepted_val, str):
                    accepted[code] = accepted_val.lower() in [
                        "true",
                        "1",
                        "yes",
                        "accepted",
                    ]
                else:
                    accepted[code] = False  # Default to not accepted
        return accepted

    @staticmethod
    def normalize_metals(rules: dict[str, Any], city: str) -> dict[str, bool]:
        """Normalize metal acceptance rules to {metal_type: accepted} format."""
        accepted = {}
        metal_rules = rules.get("metals", {})

        if isinstance(metal_rules, dict):
            for metal_type, accepted_val in metal_rules.items():
                if isinstance(accepted_val, bool):
                    accepted[metal_type] = accepted_val
                elif isinstance(accepted_val, (int, float)):
                    accepted[metal_type] = bool(accepted_val)
                else:
                    accepted[metal_type] = False
        return accepted

    @staticmethod
    def normalize_organics(rules: dict[str, Any], city: str) -> dict[str, Any]:
        """Normalize organic waste rules to standardized format."""
        organics = {
            "accepted": False,
            "compost_bins": False,
            "methane_potential": "N/A",
        }

        org_rules = rules.get("organics", {})

        if isinstance(org_rules, dict):
            organics["accepted"] = org_rules.get("accepted", False) or False
            organics["compost_bins"] = org_rules.get("compost_bins", False) or False

            # Determine methane potential
            methane = org_rules.get("methane_potential", "N/A")
            if isinstance(methane, str):
                organics["methane_potential"] = methane
            elif isinstance(methane, (int, float)):
                organics["methane_potential"] = "medium" if methane > 50 else "low"
            else:
                organics["methane_potential"] = "N/A"

        return organics


# City-specific scraper URLs and CSS selectors
SCRAPER_CONFIGS = {
    "san_francisco": {
        "url": "https://www.sfrecycling.org/rules",
        "name": "San Francisco Recycling Rules",
    },
    "new_york": {
        "url": "https://www.nyc.gov/site/dsny/recycling/what-can-i-recycle.page",
        "name": "New York City Recycling Rules",
    },
    "seattle": {
        "url": "https://www.seattle.gov/utilities/recycling composting/what-can-i-recycle",
        "name": "Seattle Recycling Rules",
    },
}
