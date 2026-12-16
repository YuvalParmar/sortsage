"""Plastic Agent for SortSage - handles plastic material inquiries"""

from typing import Any

# Plastic polymer database
PLASTIC_DATA = {
    "1": {
        "name": "PET",
        "resin_id": "Polyethylene Terephthalate",
        "common_items": ["beverage bottles", "food containers", "jar lids"],
    },
    "2": {
        "name": "HDPE",
        "resin_id": "High-Density Polyethylene",
        "common_items": [
            "milk jugs",
            "detergent bottles",
            "yogurt containers",
            "squeeze bottles",
        ],
    },
    "4": {
        "name": "LDPE",
        "resin_id": "Low-Density Polyethylene",
        "common_items": ["plastic bags", "stretch wrap", "frozen food bags"],
    },
    "5": {
        "name": "PP",
        "resin_id": "Polypropylene",
        "common_items": ["bottle caps", "straws", "yogurt lids", " medicine bottles"],
    },
    "6": {
        "name": "PS",
        "resin_id": "Polystyrene",
        "common_items": ["foam cups", "takeout containers", "meat trays"],
    },
    "7": {
        "name": "Other",
        "resin_id": "Other plastics",
        "common_items": ["sippy cups", "straws", "3D printing filament"],
    },
}


def get_plastic_info(polymer_code: str) -> dict[str, Any]:
    """Get detailed plastic information"""
    return PLASTIC_DATA.get(polymer_code, PLASTIC_DATA["7"])


def create_plastic_agent_response(
    polymer_code: str, city_rules: dict
) -> dict[str, Any]:
    """Create a response from the plastic agent"""
    info = get_plastic_info(polymer_code)
    city_accepts = city_rules.get("plastics", {}).get(polymer_code, False)

    return {
        "agent_type": "plastic_agent",
        "material": "Plastic",
        "polymer_code": polymer_code,
        "polymer_name": info["name"],
        "resin_id": info["resin_id"],
        "common_items": info["common_items"],
        "accepted_in_area": city_accepts,
        "tip": f"This {'is' if city_accepts else 'is not'} accepted in your curbside recycling",
        "confidence": 0.9,
    }
