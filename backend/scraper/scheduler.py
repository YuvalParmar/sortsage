"""Scheduler for municipal rules scraper updates."""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any


class ScraperScheduler:
    """Manages scheduled updates for municipal rules scrapers."""

    def __init__(self, update_interval: int = 86400):  # 24 hours default
        """Initialize scheduler with update interval.

        Args:
            update_interval: Seconds between scheduled updates (default: 24h)
        """
        self.update_interval = update_interval
        self._scrapers: dict[str, Any] = {}
        self._running = False
        self._task: asyncio.Task | None = None
        self._callbacks: list[Callable] = []
        self.logger = logging.getLogger(__name__)

    def register_scraper(self, city: str, scraper_func: Callable) -> None:
        """Register a scraper function for a city.

        Args:
            city: City name
            scraper_func: Async function that returns rules dict
        """
        self._scrapers[city] = scraper_func
        self.logger.info(f"Registered scraper for {city}")

    def add_callback(self, callback: Callable) -> None:
        """Add a callback to run on each update cycle.

        Args:
            callback: Async function called after each update cycle
        """
        self._callbacks.append(callback)

    async def scrape_and_update(self, city: str) -> dict[str, Any]:
        """Scrape a single city and return the scraped data."""
        scraper_func = self._scrapers.get(city)
        if not scraper_func:
            return {"error": f"No scraper registered for {city}"}

        try:
            result = await scraper_func()
            self.logger.info(f"Successfully scraped rules for {city}")
            return result
        except Exception as e:
            self.logger.error(f"Failed to scrape {city}: {e}")
            return {"error": str(e)}

    async def _update_cycle(self) -> None:
        """Run one update cycle: scrape all registered cities."""
        self.logger.info(f"Starting update cycle ({len(self._scrapers)} cities)")

        tasks = []
        for city, scraper_func in self._scrapers.items():
            tasks.append(self._scrape_city(city, scraper_func))

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Log any errors
            for i, result in enumerate(results):
                city = list(self._scrapers.keys())[i]
                if isinstance(result, Exception):
                    self.logger.error(f"Scrape error for {city}: {result}")
                else:
                    self.logger.info(f"Updated rules for {city}: accepted")

        # Run callbacks
        for callback in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                self.logger.error(f"Callback error: {e}")

    async def _scrape_city(self, city: str, scraper_func: Callable) -> None:
        """Scrape rules for a single city."""
        try:
            result = await scraper_func()
            self.logger.info(f"Successfully scraped rules for {city}")
            # In production, would store in Supabase or Redis
        except Exception as e:
            self.logger.error(f"Failed to scrape {city}: {e}")

    async def start(self) -> None:
        """Start the scheduled update loop."""
        if self._running:
            self.logger.warning("Scheduler already running")
            return

        self._running = True
        self.logger.info(f"Starting scheduler with {self.update_interval}s interval")

        while self._running:
            try:
                await self._update_cycle()
            except Exception as e:
                self.logger.error(f"Update cycle error: {e}")

            # Sleep for the interval
            await asyncio.sleep(self.update_interval)

    async def stop(self) -> None:
        """Stop the scheduled update loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.logger.info("Scheduler stopped")

    def get_status(self) -> dict[str, Any]:
        """Get scheduler status."""
        return {
            "running": self._running,
            "update_interval": self.update_interval,
            "registered_cities": list(self._scrapers.keys()),
            "last_update": (
                datetime.utcnow().isoformat() if hasattr(self, "_last_update") else None
            ),
        }


# Convenience function for immediate use
async def run_immediate_scrape(scheduler: ScraperScheduler) -> None:
    """Run one immediate update cycle and stop."""
    await scheduler._update_cycle()


if __name__ == "__main__":
    # Example usage
    import logging

    logging.basicConfig(level=logging.INFO)

    async def test_scrape():
        print("Test scraper running...")

    scheduler = ScraperScheduler(update_interval=3600)  # 1 hour for testing
    scheduler.register_scraper("san_francisco", test_scrape)
    scheduler.register_scraper("new_york", test_scrape)

    # Just test status
    print(f"Scheduler status: {scheduler.get_status()}")
