"""New York municipal rules scraper"""

from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper


class NewYorkScraper(BaseScraper):
    """Scraper for New York City recycling rules."""

    def __init__(self):
        super().__init__(
            city_name="new_york",
            base_url="https://www.nyc.gov/site/dsny/recycling/what-can-i-recycle.page",
        )

    def extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract recycling rules from NYC website."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # NYC DSNY page has specific recycling categories
        # Look for the "Metal" and "Plastic" sections
        sections = soup.find_all(
            ["section", "div"],
            class_=lambda c: c
            and any(kw in c.lower() for kw in ["metal", "plastic", "glass", "paper"]),
        )

        for section in sections:
            heading = section.find(["h2", "h3", "h4"])
            if heading:
                heading_text = heading.get_text().lower()

                items = section.find_all(["li", "div"])
                for item in items:
                    item_text = item.get_text().lower()

                    # Plastic rules - look for polymer codes
                    if any(
                        code in item_text
                        for code in ["#1", "#2", "#5", "pet", "hdpe", "pp"]
                    ):
                        for code in ["1", "2", "5"]:
                            if f"#{code}" in item_text or (
                                code in item_text and "plastic" in item_text
                            ):
                                rules["plastics"][code] = True

                    # Metal rules
                    if "aluminum" in item_text or (
                        "can" in item_text and "metal" not in item_text
                    ):
                        rules["metals"]["aluminum"] = True
                    if "steel" in item_text or "tin" in item_text:
                        rules["metals"]["steel"] = True

                    # Organic/rules
                    if (
                        "food" in item_text
                        or "compost" in item_text
                        or "organics" in item_text
                    ):
                        rules["organics"]["accepted"] = True
                        rules["organics"]["compost_bins"] = True

        # NY defaults if no specific rules found
        if not rules["plastics"]:
            rules["plastics"] = {"1": True, "2": True, "5": False}
        if not rules["metals"]:
            rules["metals"] = {"aluminum": True, "steel": False}
        if not rules["organics"].get("accepted"):
            rules["organics"] = {
                "accepted": False,
                "compost_bins": False,
                "methane_potential": "N/A",
            }

        return rules


def scrape_new_york_rules() -> dict[str, Any]:
    """Convenience function to scrape NY rules instantly."""
    scraper = NewYorkScraper()
    return scraper.scrape()


if __name__ == "__main__":
    rules = scrape_new_york_rules()
    print("New York Rules:")
    print(f"  Plastics: {rules['plastics']}")
    print(f"  Metals: {rules['metals']}")
    print(f"  Organics: {rules['organics']}")
