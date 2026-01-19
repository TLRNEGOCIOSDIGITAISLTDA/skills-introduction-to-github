"""
Base Scraper
Classe abstrata base para todos os scrapers de passagens aéreas
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime, date
import logging
import time


logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Classe abstrata base para scrapers"""

    def __init__(self, config: dict):
        """
        Inicializa o scraper

        Args:
            config: Dicionário com configurações
        """
        self.config = config
        self.name = self.__class__.__name__.replace('Scraper', '')
        self.delay = config.get('scraping', {}).get('delay_between_requests', 3)
        self.timeout = config.get('scraping', {}).get('page_timeout', 30)
        self.headless = config.get('scraping', {}).get('headless', True)

    @abstractmethod
    def search_flights(self, origin: str, destination: str, departure_date: date,
                      return_date: Optional[date] = None) -> List[Dict]:
        """
        Busca voos entre duas cidades

        Args:
            origin: Código IATA da origem (ex: GRU)
            destination: Código IATA do destino (ex: RIO)
            departure_date: Data de ida
            return_date: Data de volta (opcional, None para só ida)

        Returns:
            Lista de dicionários com informações dos voos encontrados
        """
        pass

    def _create_flight_data(self, **kwargs) -> Dict:
        """
        Cria um dicionário padronizado com dados do voo

        Args:
            **kwargs: Campos do voo

        Returns:
            Dicionário com dados do voo
        """
        return {
            'origin': kwargs.get('origin'),
            'destination': kwargs.get('destination'),
            'origin_name': kwargs.get('origin_name'),
            'destination_name': kwargs.get('destination_name'),
            'departure_date': kwargs.get('departure_date'),
            'return_date': kwargs.get('return_date'),
            'airline': kwargs.get('airline'),
            'source': self.name,
            'flight_number': kwargs.get('flight_number'),
            'price': kwargs.get('price'),
            'currency': kwargs.get('currency', 'BRL'),
            'url': kwargs.get('url'),
            'scraped_at': datetime.now().isoformat()
        }

    def _wait(self):
        """Aguarda o delay configurado entre requisições"""
        time.sleep(self.delay)

    def _log_search(self, origin: str, destination: str, departure_date: date):
        """Registra a busca no log"""
        logger.info(f"[{self.name}] Buscando: {origin} → {destination} em {departure_date}")

    def _log_results(self, results: List[Dict]):
        """Registra os resultados no log"""
        if results:
            prices = [r['price'] for r in results if 'price' in r]
            if prices:
                min_price = min(prices)
                logger.info(f"[{self.name}] Encontrados {len(results)} voos. Menor preço: R$ {min_price:.2f}")
            else:
                logger.info(f"[{self.name}] Encontrados {len(results)} voos")
        else:
            logger.warning(f"[{self.name}] Nenhum voo encontrado")

    def get_name(self) -> str:
        """Retorna o nome do scraper"""
        return self.name

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name})"
