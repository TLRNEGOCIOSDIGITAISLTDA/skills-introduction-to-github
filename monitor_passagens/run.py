#!/usr/bin/env python3
"""
Script de entrada do Monitor de Passagens Aéreas
Ponto de entrada principal do sistema
"""

import sys
import argparse
import logging
from pathlib import Path

# Adicionar o diretório src ao path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config import get_config
from src.main import FlightMonitor, setup_logging
from src.scheduler import MonitorScheduler


def main():
    """Função principal"""
    parser = argparse.ArgumentParser(
        description='Monitor de Passagens Aéreas com Notificações WhatsApp',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python run.py --once                    Executa uma vez e sai
  python run.py --schedule                Executa em modo agendado 24/7
  python run.py --test-notifications      Testa envio de notificações
  python run.py --stats                   Exibe estatísticas do banco
  python run.py --cleanup --days 30       Remove dados com mais de 30 dias
        """
    )

    parser.add_argument(
        '--once',
        action='store_true',
        help='Executa uma única vez e sai (não aguarda próxima execução)'
    )

    parser.add_argument(
        '--schedule',
        action='store_true',
        help='Executa em modo agendado (roda continuamente conforme configuração)'
    )

    parser.add_argument(
        '--test-notifications',
        action='store_true',
        help='Testa o envio de notificações WhatsApp'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='Exibe estatísticas do banco de dados'
    )

    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='Remove dados antigos do banco de dados'
    )

    parser.add_argument(
        '--days',
        type=int,
        default=90,
        help='Número de dias para manter no cleanup (padrão: 90)'
    )

    parser.add_argument(
        '--config',
        type=str,
        help='Caminho para arquivo de configuração alternativo'
    )

    args = parser.parse_args()

    # Se nenhum argumento foi passado, mostrar help
    if len(sys.argv) == 1:
        parser.print_help()
        print("\n💡 Dica: Use --once para executar uma vez ou --schedule para modo contínuo")
        sys.exit(0)

    try:
        # Carregar configuração
        config = get_config(args.config)

        # Configurar logging
        setup_logging(config)

        logger = logging.getLogger(__name__)

        # Banner
        print_banner(config)

        # Inicializar monitor
        monitor = FlightMonitor(args.config)

        # Executar ação solicitada
        if args.test_notifications:
            logger.info("Modo: Teste de Notificações")
            monitor.test_notifications()

        elif args.stats:
            logger.info("Modo: Estatísticas")
            monitor._show_statistics()

        elif args.cleanup:
            logger.info(f"Modo: Limpeza de Dados (mantendo {args.days} dias)")
            monitor.cleanup_old_data(args.days)

        elif args.schedule:
            logger.info("Modo: Agendado (24/7)")
            scheduler = MonitorScheduler(config.config, monitor.run)
            scheduler.start()

        elif args.once:
            logger.info("Modo: Execução Única")
            monitor.run()

        else:
            # Padrão: execução única
            logger.info("Modo: Execução Única (padrão)")
            monitor.run()

        logger.info("Programa finalizado com sucesso")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrompido pelo usuário")
        sys.exit(0)

    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        logging.error(f"Erro fatal: {e}", exc_info=True)
        sys.exit(1)


def print_banner(config):
    """Exibe banner do sistema"""
    mode = config.get('mode').upper()
    mode_emoji = "🧪" if config.is_test_mode() else "🚀"

    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        ✈️  MONITOR DE PASSAGENS AÉREAS  ✈️                  ║
║                                                              ║
║  Sistema automático de monitoramento de preços               ║
║  com notificações via WhatsApp                               ║
║                                                              ║
║  Modo: {mode_emoji} {mode:^20} {mode_emoji}                              ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


if __name__ == "__main__":
    main()
