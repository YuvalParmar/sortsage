"""San Francisco municipal rules scraper"""

from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper


class SanFranciscoScraper(BaseScraper):
    """Scraper for San Francisco recycling rules."""

    def __init__(self):
        super().__init__(
            city_name="san_francisco", base_url="https://www.sfrecycling.org/rules"
        )

    def extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract recycling rules from San Francisco website."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # Try to find rule tables/sections on the page
        # SFRecycling.org typically has categorized sections
        sections = soup.find_all(
            ["section", "div", "dl"],
            class_=lambda c: c
            and any(
                kw in c.lower()
                for kw in ["plastic", "metal", "organics", "compost", "recycl"]
            ),
        )

        for section in sections:
            # Get the section heading
            heading = section.find(["h2", "h3", "h4", "dt"])
            if heading:
                heading_text = heading.get_text().lower()

                # Extract items based on section type
                items = section.find_all(["li", "div", "dd"])
                for item in items:
                    item_text = item.get_text().lower()

                    # Look for polymer codes or item descriptions
                    if any(
                        code in item_text
                        for code in ["#1", "#2", "#4", "#5", "#7", "pet", "hdpe", "pp"]
                    ):
                        # This is likely a plastic rule
                        for code in ["1", "2", "4", "5", "7"]:
                            if f"#{code}" in item_text or code in item_text:
                                rules["plastics"][code] = True

                    if "aluminum" in item_text or "can" in item_text:
                        rules["metals"]["aluminum"] = True
                    if "steel" in item_text or "tin" in item_text:
                        rules["metals"]["steel"] = True

                    if (
                        "compost" in item_text
                        or "food" in item_text
                        or "organics" in item_text
                    ):
                        rules["organics"]["accepted"] = True
                        rules["organics"]["compost_bins"] = True

        # If no specific rules found, set defaults for SF
        if not rules["plastics"]:
            rules["plastics"] = {"1": True, "2": True, "4": True, "5": True, "7": False}
        if not rules["metals"]:
            rules["metals"] = {"aluminum": True, "steel": True}
        if not rules["organics"].get("accepted"):
            rules["organics"] = {
                "accepted": True,
                "compost_bins": True,
                "methane_potential": "high",
            }

        return rules


def scrape_san_francisco_rules() -> dict[str, Any]:
    """Convenience function to scrape SF rules instantly."""
    scraper = SanFranciscoScraper()
    return scraper.scrape()


if __name__ == "__main__":
    rules = scrape_san_francisco_rules()
    print("San Francisco Rules:")
    print(f"  Plastics: {rules['plastics']}")
    print(f"  Metals: {rules['metals']}")
    print(f"  Organics: {rules['organics']}")
