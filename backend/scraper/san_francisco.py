"""San Francisco municipal rules scraper"""

from typing import Any

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper


class SanFranciscoScraper(BaseScraper):
    """Scraper for San Francisco recycling rules."""

    def __init__(self):
        super().__init__(
            city_name="san_francisco", base_url="https://sfenvironment.org/recycling-composting"
        )

    def extract_rules(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract recycling rules from San Francisco website."""
        rules = {"plastics": {}, "metals": {}, "organics": {}}

        # Extract text content
        text = self._get_text_content(soup)

        # Extract polymer codes from text
        import re

        # Find all polymer codes mentioned on the page
        polymer_codes = re.findall(r"#(\d)", text)
        for code in polymer_codes:
            code_str = str(code)
            if code_str in ["1", "2", "4", "5", "7"]:
                rules["plastics"][code_str] = True

        # Also look for explicit polymer type mentions
        polymer_mentions = {
            "#1": "1",
            "#2": "2",
            "#4": "4",
            "#5": "5",
            "#7": "7",
        }

        for pattern, code in polymer_mentions.items():
            if pattern in text.lower():
                rules["plastics"][code] = True

        # Extract metal rules
        metals_text = text.lower()
        if any(
            kw in metals_text
            for kw in ["aluminum", "aluminium", "can", "metal"]
        ):
            rules["metals"]["aluminum"] = True
        if any(kw in metals_text for kw in ["steel", "tin"]):
            rules["metals"]["steel"] = True

        # Extract organic/compost rules
        org_text = text.lower()
        if any(kw in org_text for kw in ["compost", "organics", "food scraps"]):
            rules["organics"]["accepted"] = True
            rules["organics"]["compost_bins"] = True
        # SF always has organics accepted
        if not rules["organics"].get("accepted"):
            rules["organics"] = {
                "accepted": True,
                "compost_bins": True,
                "methane_potential": "high",
            }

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

    @staticmethod
    def _get_text_content(soup: BeautifulSoup) -> str:
        """Extract clean text from BeautifulSoup object."""
        from bs4 import BeautifulSoup

        # Remove script and style elements
        for script in soup(["script", "style", "noscript"]):
            script.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        return text.lower()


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