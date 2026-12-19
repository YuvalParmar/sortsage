import json
import logging
import re
from collections import defaultdict
from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Cache of municipal rules - in production, backed by PostgreSQL/redis
_municipal_cache: dict[str, dict[str, Any]] = defaultdict(dict)

# Confidence calibration from community feedback
_feedback_scores: dict[str, dict[str, float]] = defaultdict(
    lambda: {"upvotes": 0, "downvotes": 0, "confidence": 0.85}
)


# Known city website patterns with multiple URL options (fallbacks)
CITY_URL_PATTERNS = {
    "san_francisco": {
        "primary": "https://sfenvironment.org/recycling-composting",
        "fallbacks": [
            "https://sfenvironment.org/topics/recycling-composting",
            "https://www.sfenvironment.org/recycling-composting",
            "https://sfrecycling.org/rules",
            "https://sf.gov/recycling",
        ],
        "name": "San Francisco Environment",
    },
    "new_york": {
        "primary": "https://www.nyc.gov/site/dsny/collections/recycling.page",
        "fallbacks": [
            "https://www.nyc.gov/site/dsny/about/food-scraps-recycling-composting.page",
            "https://www.nyc.gov/dep/what-we-do/keep-nyc-clean/recycling",
            "https://www.nyc.gov/site/dsny/recycling/what-can-i-recycle.page",
        ],
        "name": "NYC Department of Sanitation",
    },
    "seattle": {
        "primary": "https://www.seattle.gov/utilities/waste-recycling/recycling",
        "fallbacks": [
            "https://www.seattle.gov/environment/waste-and-recycling/recycling",
            "https://www.seattle.gov/utilities/waste-recycling/composting",
            "https://www.seattle.gov/utilities/recycling-composting/what-can-i-recycle",
        ],
        "name": "Seattle Public Utilities",
    },
}


# Material keyword patterns for extraction
MATERIAL_PATTERNS = {
    "plastic": [
        r"plastic\s*(type)?\s*(\d+|1[0-7])",
        r"polyethylene\s+(terephthalate|terephthalic|tape)",
        r"hdpe|high.?density",
        r"pet|bottle",
    ],
    "metal": [
        r"aluminum",
        r"steel|ferrous",
        r"tin|steel.?tin",
    ],
    "organic": [
        r"compost",
        r"food.?waste",
        r"organics?.*collect",
    ],
}



async def _fetch_with_fallback(city: str) -> tuple[str, int] | None:
    """Try multiple URLs for a city until one works.

    Returns: (html_content, status_code) or None
    """
    urls = [
        CITY_URL_PATTERNS[city]["primary"],
    ] + CITY_URL_PATTERNS[city]["fallbacks"]

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(30, connect=10.0),
        follow_redirects=True,
    ) as client:
        for url in urls:
            try:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": "SortSage/1.0 (educational hackathon project; contact: info@sortsage.ai)",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    },
                )
                if response.status_code in [200, 301, 302]:
                    return response.text, response.status_code
                logger.info(f"URL {url} returned {response.status_code}")
            except httpx.RequestError as e:
                logger.warning(f"Request failed for {url}: {e}")
                continue
            except Exception as e:
                logger.error(f"Unexpected error for {url}: {e}")
                continue
    return None


async def _extract_rules_from_html(text: str, city: str) -> dict[str, Any]:
    """Extract rules from HTML text using regex and simple parsing.

    Args:
        text: HTML content as string
        city: City name for context

    Returns: Parsed rules dict
    """
    rules = {"plastics": {}, "metals": {}, "organics": {}}

    # Extract polymer codes
    polymer_codes = re.findall(r"#(\d)", text)
    for code in polymer_codes:
        code_str = str(code)
        if code_str in ["1", "2", "4", "5", "7"]:
            rules["plastics"][code_str] = True

    # Look for explicit polymer mentions
    text_lower = text.lower()
    polymer_keywords = {
        "pet": "1",
        "hdpe": "2",
        "pp": "5",
        "ps": "6",
        "pvc": "3",
    }
    for keyword, code in polymer_keywords.items():
        if keyword in text_lower:
            rules["plastics"][code] = True

    # Extract metal rules
    if any(kw in text_lower for kw in ["aluminum", "aluminium", "can", "metal"]):
        rules["metals"]["aluminum"] = True
    if any(kw in text_lower for kw in ["steel", "tin"]):
        rules["metals"]["steel"] = True

    # Extract organics rules
    if any(kw in text_lower for kw in ["compost", "organics", "food scraps"]):
        rules["organics"]["accepted"] = True
        rules["organics"]["compost_bins"] = True

    # Apply city-specific defaults if no rules found
    if not rules["plastics"]:
        rules["plastics"] = {
            "1": True, "2": True, "4": True, "5": True, "7": False
        }
    if not rules["metals"]:
        rules["metals"] = {
            "aluminum": True, "steel": True
        }
    if not rules["organics"].get("accepted"):
        rules["organics"] = {
            "accepted": True,
            "compost_bins": True,
            "methane_potential": "high",
        }

    return rules


def record_feedback(material_type: str, city: str, upvote: bool = True) -> float:
    """Record community feedback to calibrate confidence scores"""
    key = f"{material_type}:{city}"

    if upvote:
        _feedback_scores[key]["upvotes"] += 1
    else:
        _feedback_scores[key]["downvotes"] += 1

    total = _feedback_scores[key]["upvotes"] + _feedback_scores[key]["downvotes"]
    if total > 0:
        _feedback_scores[key]["confidence"] = min(
            0.99, max(0.70, _feedback_scores[key]["upvotes"] / total)
        )

    return _feedback_scores[key]["confidence"]


def get_confidence(material_type: str, city: str) -> float:
    """Get calibrated confidence score for a material/city combination"""
    key = f"{material_type}:{city}"
    return _feedback_scores[key]["confidence"]


def get_cached_rules(city: str) -> dict[str, Any]:
    """Get rules from cache, scraping if necessary"""
    if city not in _municipal_cache:
        return MunicipalScraper.scrape_city(city)
    return _municipal_cache[city]


class MunicipalScraper:
    """Scrapes municipal websites for recycling rules."""

    @classmethod
    async def scrape_city(cls, city: str) -> dict[str, Any]:
        """Scrape city website for current recycling rules"""
        if city not in CITY_URL_PATTERNS:
            logger.warning(f"No scraper configured for: {city}")
            return cls._get_cached_rules(city)

        logger.info(f"Scraping rules for {city}")

        # Try all URLs
        html_content = None
        for url in (
            [CITY_URL_PATTERNS[city]["primary"]]
            + CITY_URL_PATTERNS[city]["fallbacks"]
        ):
            result = await _fetch_with_fallback(url)
            if result:
                html_content, status = result
                logger.info(f"Found content at {url} (status: {status})")
                break

        if not html_content:
            logger.warning(f"No content found for {city}, using fallback")
            return cls._get_fallback_rules(city)

        # Extract rules from HTML
        rules = await cls._extract_rules_from_html(html_content, city)

        # Store in cache
        _municipal_cache[city] = rules
        return rules

    @classmethod
    def _get_fallback_rules(cls, city: str) -> dict[str, Any]:
        """Fallback rules when scraping fails."""
        fallback_rules = {
            "san_francisco": {
                "plastics": {"1": True, "2": True, "4": True, "5": True, "7": False},
                "metals": {"aluminum": True, "steel": True},
                "organics": {"accepted": True, "compost_bins": True, "methane_potential": "high"},
            },
            "new_york": {
                "plastics": {"1": True, "2": True, "5": False},
                "metals": {"aluminum": True, "steel": False},
                "organics": {"accepted": False, "compost_bins": False, "methane_potential": "N/A"},
            },
            "seattle": {
                "plastics": {"1": True, "2": True, "5": True, "7": False},
                "metals": {"aluminum": True, "steel": True},
                "organics": {"accepted": True, "compost_bins": True, "methane_potential": "high"},
            },
        }
        return fallback_rules.get(city, fallback_rules["san_francisco"])

    @classmethod
    def _extract_rules_from_html(cls, text: str, city: str) -> dict[str, Any]:
        """Extract rules from HTML text using regex and simple parsing."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # Extract polymer codes
        polymer_codes = re.findall(r"#(\d)", text)
        for code in polymer_codes:
            code_str = str(code)
            if code_str in ["1", "2", "4", "5", "7"]:
                rules["plastics"][code_str] = True

        text_lower = text.lower()
        # Look for explicit polymer mentions
        polymer_keywords = {
            "pet": "1",
            "hdpe": "2",
            "pp": "5",
            "ps": "6",
            "pvc": "3",
        }
        for keyword, code in polymer_keywords.items():
            if keyword in text_lower:
                rules["plastics"][code] = True

        # Extract metal rules
        if any(kw in text_lower for kw in ["aluminum", "aluminium", "can", "metal"]):
            rules["metals"]["aluminum"] = True
        if any(kw in text_lower for kw in ["steel", "tin"]):
            rules["metals"]["steel"] = True

        # Extract organics rules
        if any(kw in text_lower for kw in ["compost", "organics", "food scraps"]):
            rules["organics"]["accepted"] = True
            rules["organics"]["compost_bins"] = True

        return rules


def export_knowledge_graph() -> str:
    """Export all rules for sharing/analysis"""
    data = {
        "cities": list(_municipal_cache.keys()),
        "rules": {city: rules for city, rules in _municipal_cache.items()},
        "feedback_model": {k: dict(v) for k, v in _feedback_scores.items()},
        "export_timestamp": datetime.now().isoformat(),
    }
    return json.dumps(data, indent=2)