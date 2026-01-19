"""
Mock Scraper
Scraper de teste que gera dados aleatórios (usado no modo test)
"""

import random
from typing import List, Dict, Optional
from datetime import date
from .base_scraper import BaseScraper


class MockScraper(BaseScraper):
    """Scraper que gera dados mockados para testes"""

    AIRLINES = ['LATAM', 'GOL', 'Azul', 'Avianca', 'Copa Airlines']

    def __init__(self, config: dict, source_name: str = 'Mock'):
        """
        Inicializa o mock scraper

        Args:
            config: Dicionário com configurações
            source_name: Nome da fonte (para simular diferentes scrapers)
        """
        super().__init__(config)
        self.name = source_name
        self.num_results = config.get('test_mode', {}).get('mock_results_per_site', 5)
        self.simulate_promotions = config.get('test_mode', {}).get('simulate_promotions', True)
        self.promotion_chance = config.get('test_mode', {}).get('promotion_chance', 30)

    def search_flights(self, origin: str, destination: str, departure_date: date,
                      return_date: Optional[date] = None) -> List[Dict]:
        """
        Gera dados mockados de voos

        Args:
            origin: Código IATA da origem
            destination: Código IATA do destino
            departure_date: Data de ida
            return_date: Data de volta (opcional)

        Returns:
            Lista de voos mockados
        """
        self._log_search(origin, destination, departure_date)
        self._wait()

        results = []

        for i in range(self.num_results):
            # Gera preço aleatório
            base_price = random.randint(200, 1200)

            # Simula promoções
            if self.simulate_promotions and random.randint(1, 100) <= self.promotion_chance:
                # Chance de ser uma promoção
                price = random.randint(150, 400)
            else:
                price = base_price

            airline = random.choice(self.AIRLINES)
            flight_number = f"{airline[:2].upper()}{random.randint(1000, 9999)}"

            flight_data = self._create_flight_data(
                origin=origin,
                destination=destination,
                origin_name=self._get_city_name(origin),
                destination_name=self._get_city_name(destination),
                departure_date=departure_date.isoformat(),
                return_date=return_date.isoformat() if return_date else None,
                airline=airline,
                flight_number=flight_number,
                price=price,
                currency='BRL',
                url=f"https://mock.example.com/flight/{flight_number}"
            )

            results.append(flight_data)

        self._log_results(results)
        return results

    def _get_city_name(self, code: str) -> str:
        """
        Converte código IATA para nome da cidade

        Args:
            code: Código IATA

        Returns:
            Nome da cidade
        """
        cities = {
            'GRU': 'São Paulo',
            'RIO': 'Rio de Janeiro',
            'SSA': 'Salvador',
            'FOR': 'Fortaleza',
            'BSB': 'Brasília',
            'CNF': 'Belo Horizonte',
            'POA': 'Porto Alegre',
            'REC': 'Recife',
            'CWB': 'Curitiba',
            'MAO': 'Manaus'
        }
        return cities.get(code, code)
