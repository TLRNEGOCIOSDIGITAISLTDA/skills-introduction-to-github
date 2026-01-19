"""
Módulo de Scrapers
Implementa web scrapers para diferentes sites de passagens aéreas
"""

from .base_scraper import BaseScraper
from .google_flights import GoogleFlightsScraper
from .kayak import KayakScraper
from .latam import LatamScraper
from .gol import GolScraper
from .azul import AzulScraper
from .mock_scraper import MockScraper

__all__ = [
    'BaseScraper',
    'GoogleFlightsScraper',
    'KayakScraper',
    'LatamScraper',
    'GolScraper',
    'AzulScraper',
    'MockScraper'
]
