"""
Main Module
Orquestrador principal do sistema de monitoramento de passagens
"""

import logging
from typing import List, Dict
from datetime import datetime, timedelta

from .config import get_config
from .database import DatabaseManager
from .processor import FlightProcessor
from .notifications import WhatsAppNotifier
from .scrapers import (
    MockScraper,
    GoogleFlightsScraper,
    KayakScraper,
    LatamScraper,
    GolScraper,
    AzulScraper
)


logger = logging.getLogger(__name__)


class FlightMonitor:
    """Orquestrador principal do monitor de passagens"""

    def __init__(self, config_path: str = None):
        """
        Inicializa o monitor

        Args:
            config_path: Caminho para arquivo de configuração
        """
        # Carregar configuração
        self.config = get_config(config_path)

        # Inicializar componentes
        self.db = DatabaseManager(str(self.config.get_database_path()))
        self.processor = FlightProcessor(self.config.config, self.db)
        self.notifier = WhatsAppNotifier(self.config.config)

        # Inicializar scrapers
        self.scrapers = self._init_scrapers()

        logger.info(f"Monitor inicializado em modo: {self.config.get('mode')}")
        logger.info(f"Scrapers ativos: {len(self.scrapers)}")

    def _init_scrapers(self) -> List:
        """
        Inicializa os scrapers configurados

        Returns:
            Lista de scrapers ativos
        """
        scrapers = []

        # Se em modo de teste, usar apenas mock scrapers
        if self.config.is_test_mode():
            logger.info("Modo de teste: usando scrapers mockados")

            # Criar mock scraper para cada site habilitado
            enabled = self.config.get_enabled_scrapers()

            for scraper_name in enabled:
                mock = MockScraper(self.config.config, source_name=scraper_name.replace('_', ' ').title())
                scrapers.append(mock)

            return scrapers

        # Modo produção: usar scrapers reais
        logger.info("Modo de produção: usando scrapers reais")

        scraper_classes = {
            'google_flights': GoogleFlightsScraper,
            'kayak': KayakScraper,
            'latam': LatamScraper,
            'gol': GolScraper,
            'azul': AzulScraper
        }

        enabled = self.config.get_enabled_scrapers()

        for scraper_name in enabled:
            if scraper_name in scraper_classes:
                scraper_class = scraper_classes[scraper_name]
                scraper = scraper_class(self.config.config)
                scrapers.append(scraper)
                logger.info(f"Scraper inicializado: {scraper.get_name()}")

        return scrapers

    def run(self):
        """Executa uma rodada completa de monitoramento"""
        logger.info("=" * 70)
        logger.info(f"INICIANDO MONITORAMENTO - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        logger.info("=" * 70)

        try:
            # 1. Buscar voos em todos os sites
            all_results = self._search_all_flights()

            # 2. Processar resultados e detectar promoções
            promotions = self.processor.process_flight_results(all_results)

            # 3. Enviar notificações
            if promotions:
                self._send_notifications(promotions)
            else:
                logger.info("Nenhuma promoção detectada nesta rodada")

            # 4. Exibir estatísticas
            self._show_statistics()

            logger.info("Monitoramento concluído com sucesso")

        except Exception as e:
            logger.error(f"Erro durante monitoramento: {e}", exc_info=True)

        finally:
            logger.info("=" * 70)

    def _search_all_flights(self) -> List[Dict]:
        """
        Busca voos em todos os scrapers configurados

        Returns:
            Lista consolidada de todos os voos encontrados
        """
        all_results = []

        routes = self.config.get_routes()
        start_date, end_date = self.config.get_date_range()

        # Verificar se é ida e volta
        dates_config = self.config.get('dates', {})
        is_round_trip = dates_config.get('round_trip', False)
        trip_duration = dates_config.get('trip_duration_days', 7)

        trip_type = "ida e volta" if is_round_trip else "só ida"
        logger.info(f"Buscando voos para {len(routes)} rotas ({trip_type})")
        logger.info(f"Período: {start_date} até {end_date}")
        if is_round_trip:
            logger.info(f"Duração da viagem: {trip_duration} dias")

        # Para cada rota configurada
        for route in routes:
            origin = route['origin']
            destination = route['destination']

            # Buscar para datas dentro do range
            # Para não fazer muitas buscas, vamos buscar algumas datas específicas
            dates_to_search = self._get_dates_to_search(start_date, end_date)

            for departure_date in dates_to_search:
                # Calcular data de retorno se for ida e volta
                return_date = None
                if is_round_trip:
                    return_date = departure_date + timedelta(days=trip_duration)

                # Buscar em todos os scrapers
                for scraper in self.scrapers:
                    try:
                        results = scraper.search_flights(
                            origin=origin,
                            destination=destination,
                            departure_date=departure_date,
                            return_date=return_date
                        )

                        if results:
                            all_results.extend(results)

                    except Exception as e:
                        logger.error(f"Erro no scraper {scraper.get_name()}: {e}")

        logger.info(f"Total de voos encontrados: {len(all_results)}")
        return all_results

    def _get_dates_to_search(self, start_date, end_date, max_dates: int = 10):
        """
        Gera lista de datas para buscar

        Args:
            start_date: Data inicial
            end_date: Data final
            max_dates: Número máximo de datas

        Returns:
            Lista de datas
        """
        dates = []
        current = start_date
        total_days = (end_date - start_date).days

        # Se o período for muito longo, buscar apenas algumas datas distribuídas
        if total_days > max_dates:
            step = total_days // max_dates
            while current <= end_date and len(dates) < max_dates:
                dates.append(current)
                current = current + timedelta(days=step)
        else:
            # Buscar todas as datas
            while current <= end_date:
                dates.append(current)
                current = current + timedelta(days=1)

        return dates[:max_dates]

    def _send_notifications(self, promotions: List[Dict]):
        """
        Envia notificações para as promoções detectadas

        Args:
            promotions: Lista de promoções
        """
        logger.info(f"Enviando notificações para {len(promotions)} promoções")

        for promotion in promotions:
            try:
                success = self.notifier.send_promotion_alert(promotion)

                if success:
                    # Marcar como notificada
                    promotion_id = promotion.get('promotion_id')
                    if promotion_id:
                        self.processor.mark_promotion_notified(promotion_id)

                        # Registrar notificação no banco
                        phone_numbers = self.config.get('whatsapp.phone_numbers', [])
                        for phone in phone_numbers:
                            if phone:
                                self.db.add_notification(promotion_id, phone, success=True)

            except Exception as e:
                logger.error(f"Erro ao enviar notificação: {e}")

    def _show_statistics(self):
        """Exibe estatísticas do sistema"""
        stats = self.processor.get_statistics()

        logger.info("=" * 70)
        logger.info("ESTATÍSTICAS DO SISTEMA")
        logger.info("=" * 70)
        logger.info(f"Total de voos monitorados: {stats['total_flights']}")
        logger.info(f"Total de preços registrados: {stats['total_prices']}")
        logger.info(f"Total de promoções encontradas: {stats['total_promotions']}")
        logger.info(f"Promoções pendentes de notificação: {stats['pending_promotions']}")

        if stats['lowest_price'] > 0:
            logger.info(f"Menor preço encontrado: R$ {stats['lowest_price']:.2f}")

        logger.info("=" * 70)

    def test_notifications(self):
        """Testa o envio de notificações"""
        logger.info("Testando notificações WhatsApp...")

        # Testar conexão
        if self.notifier.test_connection():
            logger.info("✓ Conexão com Evolution API OK")

            # Enviar mensagem de teste
            test_promotion = {
                'origin': 'GRU',
                'destination': 'RIO',
                'origin_name': 'São Paulo',
                'destination_name': 'Rio de Janeiro',
                'departure_date': '2026-02-15',
                'airline': 'LATAM',
                'new_price': 299.00,
                'previous_price': 450.00,
                'promotion_type': 'price_drop',
                'url': 'https://example.com/flight'
            }

            success = self.notifier.send_promotion_alert(test_promotion)

            if success:
                logger.info("✓ Notificação de teste enviada com sucesso")
            else:
                logger.error("✗ Falha ao enviar notificação de teste")

        else:
            logger.error("✗ Falha na conexão com Evolution API")

    def cleanup_old_data(self, days: int = 90):
        """
        Remove dados antigos do banco

        Args:
            days: Manter apenas dados dos últimos X dias
        """
        logger.info(f"Limpando dados com mais de {days} dias...")
        self.db.cleanup_old_data(days)

    def __repr__(self) -> str:
        return f"FlightMonitor(mode={self.config.get('mode')}, scrapers={len(self.scrapers)})"


def setup_logging(config):
    """
    Configura o sistema de logging

    Args:
        config: Objeto de configuração
    """
    log_config = config.get('logging', {})

    # Nível de log
    level = getattr(logging, log_config.get('level', 'INFO'))

    # Formato
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler para arquivo
    log_file = config.get_log_file_path()
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    # Handler para console (se habilitado)
    handlers = [file_handler]

    if log_config.get('console_output', True):
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(level)
        handlers.append(console_handler)

    # Configurar root logger
    logging.basicConfig(
        level=level,
        handlers=handlers
    )

    # Reduzir verbosidade de bibliotecas externas
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


if __name__ == "__main__":
    # Para testes diretos
    config = get_config()
    setup_logging(config)

    monitor = FlightMonitor()
    monitor.run()
