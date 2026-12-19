"""New York municipal rules scraper"""

from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper


class NewYorkScraper(BaseScraper):
    """Scraper for New York City recycling rules."""

    def __init__(self):
        super().__init__(
            city_name="new_york",
            base_url="https://www.nyc.gov/site/dsny/collections/recycling.page",
        )

    def extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract recycling rules from NYC website."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # Extract text content
        text = self._get_text_content(soup)

        # Extract polymer codes from text
        import re

        # Find all polymer codes mentioned on the page
        polymer_codes = re.findall(r"#(\d)", text)
        for code in polymer_codes:
            code_str = str(code)
            if code_str in ["1", "2", "5"]:
                rules["plastics"][code_str] = True

        # Also look for explicit polymer type mentions
        polymer_mentions = {
            "#1": "1",
            "#2": "2",
            "#5": "5",
        }

        for pattern, code in polymer_mentions.items():
            if pattern in text.lower():
                rules["plastics"][code] = True

        # Extract metal rules
        metals_text = text.lower()
        if any(kw in metals_text for kw in ["aluminum", "aluminium", "can", "metal"]):
            rules["metals"]["aluminum"] = True
        if any(kw in metals_text for kw in ["steel", "tin"]):
            rules["metals"]["steel"] = True

        # Extract organic/rules
        org_text = text.lower()
        if any(kw in org_text for kw in ["food", "compost", "organics"]):
            rules["organics"]["accepted"] = True
            rules["organics"]["compost_bins"] = True

        # If no specific rules found, set defaults for NYC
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

    @staticmethod
    def _get_text_content(soup: BeautifulSoup) -> str:
        """Extract clean text from BeautifulSoup object."""
        # Remove script and style elements
        for script in soup(["script", "style", "noscript"]):
            script.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        return text.lower()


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