"""Rules normalizer for standardizing municipal rule formats across cities."""

from typing import Any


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
                organics["methane_potential"] = (
                    "high" if methane > 70 else "medium" if methane > 30 else "low"
                )
            else:
                organics["methane_potential"] = "N/A"

        return organics


# City-specific default rules (fallback when scraping fails)
CITY_DEFAULTS = {
    "san_francisco": {
        "plastics": {"1": True, "2": True, "5": True, "7": False},
        "metals": {"aluminum": True, "steel": True},
        "organics": {
            "accepted": True,
            "compost_bins": True,
            "methane_potential": "high",
        },
    },
    "new_york": {
        "plastics": {"1": True, "2": True, "5": False},
        "metals": {"aluminum": True, "steel": False},
        "organics": {
            "accepted": False,
            "compost_bins": False,
            "methane_potential": "N/A",
        },
    },
    "seattle": {
        "plastics": {"1": True, "2": True, "5": True, "7": False},
        "metals": {"aluminum": True, "steel": True},
        "organics": {
            "accepted": True,
            "compost_bins": True,
            "methane_potential": "high",
        },
    },
}


def get_city_defaults(city: str) -> dict[str, Any]:
    """Get default rules for a city (fallback when scraping fails)."""
    return CITY_DEFAULTS.get(city, CITY_DEFAULTS["san_francisco"])


def merge_rules(scraped: dict[str, Any], city: str) -> dict[str, Any]:
    """Merge scraped rules with city defaults, preferring scraped data.

    Args:
        scraped: Rules from scraper (may be empty if scraping failed)
        city: City name for default rules

    Returns:
        Merged rules dict with scraped taking precedence over defaults
    """
    defaults = get_city_defaults(city)

    merged = {"plastics": {}, "metals": {}, "organics": {}}

    # Prefer scraped data, fall back to defaults
    merged["plastics"] = scraped.get("plastics", defaults.get("plastics", {}))
    merged["metals"] = scraped.get("metals", defaults.get("metals", {}))
    merged["organics"] = scraped.get("organics", defaults.get("organics", {}))

    return merged


def standardize_for_database(rules: dict[str, Any]) -> dict[str, Any]:
    """Convert rules dict to format suitable for Supabase storage.

    Args:
        rules: Normalized rules dict

    Returns:
        Format-ready dict for municipal_rules table insertion
    """
    result = {
        "city": rules.get("city", "unknown"),
        "material_type": "plastics",
        "polymer_code": None,
        "accepted": None,
        "recycling_process": None,
        "source_url": rules.get("source_url", ""),
        "scraped_at": rules.get("scraped_at", None),
    }

    # If we have polymer-specific rules, extract them
    plastics = rules.get("plastics", {})
    if isinstance(plastics, dict) and plastics:
        for code, accepted in plastics.items():
            result_copy = result.copy()
            result_copy["material_type"] = "plastics"
            result_copy["polymer_code"] = code
            result_copy["accepted"] = accepted
            # In real usage, would insert each row separately

    return result
