"""
Flight Processor
Processa resultados de voos e identifica promoções
"""

import logging
from typing import List, Dict, Optional
from datetime import datetime
from .database import DatabaseManager


logger = logging.getLogger(__name__)


class FlightProcessor:
    """Processador de voos e detector de promoções"""

    def __init__(self, config: dict, db_manager: DatabaseManager):
        """
        Inicializa o processador

        Args:
            config: Dicionário com configurações
            db_manager: Gerenciador de banco de dados
        """
        self.config = config
        self.db = db_manager

        # Critérios de promoção
        criteria = config.get('promotion_criteria', {})
        self.max_price = criteria.get('max_price', 400.0)
        self.min_price_drop_percent = criteria.get('min_price_drop_percent', 15.0)
        self.check_historical_low = criteria.get('check_historical_low', True)
        self.historical_days = criteria.get('historical_days', 30)

    def process_flight_results(self, results: List[Dict]) -> List[Dict]:
        """
        Processa resultados de voos e salva no banco de dados

        Args:
            results: Lista de voos encontrados

        Returns:
            Lista de promoções detectadas
        """
        promotions = []

        for flight_data in results:
            # Adicionar voo ao banco
            flight_id = self.db.add_flight(flight_data)

            if flight_id is None:
                logger.warning(f"Não foi possível adicionar voo: {flight_data}")
                continue

            # Adicionar preço ao histórico
            price = flight_data.get('price')
            url = flight_data.get('url')

            if price is None:
                logger.warning(f"Voo sem preço: {flight_id}")
                continue

            price_id = self.db.add_price(flight_id, price, url)

            # Verificar se é promoção
            promotion = self._check_promotion(flight_id, price_id, flight_data)

            if promotion:
                promotions.append(promotion)

        logger.info(f"Processados {len(results)} voos, {len(promotions)} promoções detectadas")
        return promotions

    def _check_promotion(self, flight_id: int, price_id: int, flight_data: Dict) -> Optional[Dict]:
        """
        Verifica se um voo é uma promoção

        Args:
            flight_id: ID do voo
            price_id: ID do preço
            flight_data: Dados do voo

        Returns:
            Dados da promoção ou None
        """
        current_price = flight_data.get('price')

        # Critério 1: Preço absoluto máximo
        if current_price <= self.max_price:
            promotion_type = 'max_price'
            logger.info(f"Promoção detectada (preço baixo): Voo {flight_id} - R$ {current_price:.2f}")

            return self._create_promotion(
                flight_id, price_id, flight_data, promotion_type,
                current_price, None, None
            )

        # Critério 2: Queda de preço significativa
        previous_price_data = self._get_previous_price(flight_id)

        if previous_price_data:
            previous_price = previous_price_data[0]
            price_drop_percent = ((previous_price - current_price) / previous_price) * 100

            if price_drop_percent >= self.min_price_drop_percent:
                promotion_type = 'price_drop'
                logger.info(f"Promoção detectada (queda de preço): Voo {flight_id} - {price_drop_percent:.1f}% (R$ {previous_price:.2f} → R$ {current_price:.2f})")

                return self._create_promotion(
                    flight_id, price_id, flight_data, promotion_type,
                    current_price, previous_price, price_drop_percent
                )

        # Critério 3: Menor preço histórico
        if self.check_historical_low:
            lowest_price = self.db.get_lowest_price(flight_id, self.historical_days)

            if lowest_price and current_price < lowest_price:
                promotion_type = 'historical_low'
                logger.info(f"Promoção detectada (menor preço histórico): Voo {flight_id} - R$ {current_price:.2f} (era R$ {lowest_price:.2f})")

                return self._create_promotion(
                    flight_id, price_id, flight_data, promotion_type,
                    current_price, lowest_price, None
                )

        # Nenhuma promoção detectada
        return None

    def _get_previous_price(self, flight_id: int) -> Optional[tuple]:
        """
        Obtém o preço anterior do voo (antes do último)

        Args:
            flight_id: ID do voo

        Returns:
            Tupla (preço, data) ou None
        """
        history = self.db.get_price_history(flight_id, days=7)

        # Precisa ter pelo menos 2 registros (o atual e um anterior)
        if len(history) >= 2:
            # history[0] é o mais recente (atual)
            # history[1] é o anterior
            previous = history[1]
            return previous['price'], previous['checked_at']

        return None

    def _create_promotion(self, flight_id: int, price_id: int, flight_data: Dict,
                         promotion_type: str, new_price: float,
                         previous_price: Optional[float],
                         discount_percent: Optional[float]) -> Dict:
        """
        Cria registro de promoção

        Args:
            flight_id: ID do voo
            price_id: ID do preço
            flight_data: Dados do voo
            promotion_type: Tipo de promoção
            new_price: Preço novo
            previous_price: Preço anterior (opcional)
            discount_percent: Percentual de desconto (opcional)

        Returns:
            Dados da promoção
        """
        promotion_data = {
            'flight_id': flight_id,
            'price_id': price_id,
            'promotion_type': promotion_type,
            'new_price': new_price,
            'previous_price': previous_price,
            'discount_percent': discount_percent
        }

        # Salvar no banco
        promotion_id = self.db.add_promotion(promotion_data)

        # Adicionar dados do voo para notificação
        promotion_data['promotion_id'] = promotion_id
        promotion_data.update({
            'origin': flight_data.get('origin'),
            'destination': flight_data.get('destination'),
            'origin_name': flight_data.get('origin_name'),
            'destination_name': flight_data.get('destination_name'),
            'departure_date': flight_data.get('departure_date'),
            'return_date': flight_data.get('return_date'),
            'airline': flight_data.get('airline'),
            'source': flight_data.get('source'),
            'url': flight_data.get('url'),
            'detected_at': datetime.now().isoformat()
        })

        return promotion_data

    def get_pending_promotions(self) -> List[Dict]:
        """
        Obtém promoções pendentes de notificação

        Returns:
            Lista de promoções
        """
        return self.db.get_pending_promotions()

    def mark_promotion_notified(self, promotion_id: int):
        """
        Marca promoção como notificada

        Args:
            promotion_id: ID da promoção
        """
        self.db.mark_promotion_notified(promotion_id)

    def get_statistics(self) -> Dict:
        """
        Obtém estatísticas do processamento

        Returns:
            Dicionário com estatísticas
        """
        stats = self.db.get_stats()

        # Adicionar informações adicionais
        stats['criteria'] = {
            'max_price': self.max_price,
            'min_price_drop_percent': self.min_price_drop_percent,
            'check_historical_low': self.check_historical_low,
            'historical_days': self.historical_days
        }

        return stats

    def __repr__(self) -> str:
        stats = self.get_statistics()
        return f"FlightProcessor(flights={stats['total_flights']}, promotions={stats['total_promotions']})"
