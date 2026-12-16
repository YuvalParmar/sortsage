"""Seattle municipal rules scraper"""

from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper


class SeattleScraper(BaseScraper):
    """Scraper for Seattle recycling rules."""

    def __init__(self):
        super().__init__(
            city_name="seattle",
            base_url="https://www.seattle.gov/utilities/recycling%20composting/what-can-i-recycle",
        )

    def extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract recycling rules from Seattle website."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # Seattle Public Utilities has clear categorization
        sections = soup.find_all(
            ["div", "section"],
            class_=lambda c: c
            and any(
                kw in c.lower()
                for kw in ["plastic", "metal", "organics", "recycl", "compost"]
            ),
        )

        for section in sections:
            heading = section.find(["h2", "h3", "h4", "p"])
            if heading:
                heading_text = heading.get_text().lower()

                items = section.find_all(["li", "div"])
                for item in items:
                    item_text = item.get_text().lower()

                    # Plastic rules
                    if any(
                        code in item_text
                        for code in ["#1", "#2", "#5", "#7", "pet", "hdpe", "pp"]
                    ):
                        for code in ["1", "2", "5", "7"]:
                            if f"#{code}" in item_text or (
                                code in item_text and "plastic" in item_text
                            ):
                                rules["plastics"][code] = True

                    # Metal rules
                    if "aluminum" in item_text or "can" in item_text:
                        rules["metals"]["aluminum"] = True
                    if "steel" in item_text or "tin" in item_text:
                        rules["metals"]["steel"] = True

                    # Organic rules
                    if (
                        "food" in item_text
                        or "compost" in item_text
                        or "organics" in item_text
                    ):
                        rules["organics"]["accepted"] = True
                        rules["organics"]["compost_bins"] = True

        # Seattle defaults if no specific rules found
        if not rules["plastics"]:
            rules["plastics"] = {"1": True, "2": True, "5": True, "7": False}
        if not rules["metals"]:
            rules["metals"] = {"aluminum": True, "steel": True}
        if not rules["organics"].get("accepted"):
            rules["organics"] = {
                "accepted": True,
                "compost_bins": True,
                "methane_potential": "high",
            }

        return rules


def scrape_seattle_rules() -> dict[str, Any]:
    """Convenience function to scrape Seattle rules instantly."""
    scraper = SeattleScraper()
    return scraper.scrape()


if __name__ == "__main__":
    rules = scrape_seattle_rules()
    print("Seattle Rules:")
    print(f"  Plastics: {rules['plastics']}")
    print(f"  Metals: {rules['metals']}")
    print(f"  Organics: {rules['organics']}")
