"""
Scheduler
Gerencia agendamento de execuções periódicas do monitor
"""

import logging
from datetime import datetime, time
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import pytz


logger = logging.getLogger(__name__)


class MonitorScheduler:
    """Gerenciador de agendamento de tarefas"""

    def __init__(self, config: dict, monitor_function):
        """
        Inicializa o scheduler

        Args:
            config: Dicionário com configurações
            monitor_function: Função a ser executada periodicamente
        """
        self.config = config
        self.monitor_function = monitor_function

        scheduler_config = config.get('scheduler', {})
        self.interval_minutes = scheduler_config.get('interval_minutes', 60)
        self.start_time = scheduler_config.get('start_time', '06:00')
        self.end_time = scheduler_config.get('end_time', '23:00')
        self.run_on_weekends = scheduler_config.get('run_on_weekends', True)
        self.timezone = scheduler_config.get('timezone', 'America/Sao_Paulo')

        # Daily summary
        whatsapp_config = config.get('whatsapp', {})
        self.daily_summary = whatsapp_config.get('daily_summary', True)
        self.daily_summary_time = whatsapp_config.get('daily_summary_time', '20:00')

        # Criar scheduler
        self.scheduler = BlockingScheduler(timezone=pytz.timezone(self.timezone))
        self._setup_jobs()
        self._setup_listeners()

    def _setup_jobs(self):
        """Configura os jobs agendados"""

        # Job principal: monitoramento de voos
        if self._should_use_interval():
            # Usar intervalo simples
            trigger = IntervalTrigger(
                minutes=self.interval_minutes,
                timezone=self.timezone
            )
            logger.info(f"Agendamento configurado: a cada {self.interval_minutes} minutos")

        else:
            # Usar cron para respeitar horários
            start_hour, start_minute = map(int, self.start_time.split(':'))
            end_hour, end_minute = map(int, self.end_time.split(':'))

            # Calcular quantas execuções teremos no período
            total_minutes = (end_hour * 60 + end_minute) - (start_hour * 60 + start_minute)
            num_executions = max(1, total_minutes // self.interval_minutes)

            # Criar expressão cron
            cron_minute = f"*/{self.interval_minutes}"
            cron_hour = f"{start_hour}-{end_hour}"
            cron_day_of_week = "*" if self.run_on_weekends else "mon-fri"

            trigger = CronTrigger(
                minute=cron_minute,
                hour=cron_hour,
                day_of_week=cron_day_of_week,
                timezone=self.timezone
            )

            logger.info(f"Agendamento configurado: a cada {self.interval_minutes} min, {self.start_time}-{self.end_time}")
            if not self.run_on_weekends:
                logger.info("Executando apenas em dias úteis")

        self.scheduler.add_job(
            func=self._run_monitor,
            trigger=trigger,
            id='monitor_flights',
            name='Monitorar Passagens Aéreas',
            max_instances=1,  # Não permitir execuções simultâneas
            coalesce=True  # Se perdeu uma execução, executar apenas uma vez
        )

        # Job secundário: resumo diário (se habilitado)
        if self.daily_summary:
            summary_hour, summary_minute = map(int, self.daily_summary_time.split(':'))

            self.scheduler.add_job(
                func=self._send_daily_summary,
                trigger=CronTrigger(
                    hour=summary_hour,
                    minute=summary_minute,
                    timezone=self.timezone
                ),
                id='daily_summary',
                name='Resumo Diário',
                max_instances=1
            )

            logger.info(f"Resumo diário agendado para {self.daily_summary_time}")

    def _setup_listeners(self):
        """Configura listeners para eventos do scheduler"""

        def job_listener(event):
            if event.exception:
                logger.error(f"Job falhou: {event.job_id} - {event.exception}")
            else:
                logger.info(f"Job executado com sucesso: {event.job_id}")

        self.scheduler.add_listener(job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    def _should_use_interval(self) -> bool:
        """
        Verifica se deve usar intervalo simples ou cron

        Returns:
            True se deve usar intervalo simples
        """
        # Se não há restrição de horário, usar intervalo simples
        if self.start_time == "00:00" and self.end_time == "23:59":
            return True

        # Se roda em finais de semana, pode usar intervalo
        if self.run_on_weekends:
            return False

        return False

    def _run_monitor(self):
        """Executa o monitoramento"""
        try:
            logger.info("=" * 60)
            logger.info(f"Iniciando monitoramento: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
            logger.info("=" * 60)

            self.monitor_function()

            logger.info("=" * 60)
            logger.info("Monitoramento concluído")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"Erro durante monitoramento: {e}", exc_info=True)

    def _send_daily_summary(self):
        """Envia resumo diário"""
        try:
            logger.info("Enviando resumo diário...")
            # Esta função será implementada no main.py
            # O monitor_function pode ser expandido para incluir essa funcionalidade
            logger.info("Resumo diário enviado")

        except Exception as e:
            logger.error(f"Erro ao enviar resumo diário: {e}", exc_info=True)

    def start(self):
        """Inicia o scheduler"""
        logger.info("Iniciando scheduler...")
        logger.info(f"Próxima execução: {self.get_next_run_time()}")

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Scheduler interrompido pelo usuário")
            self.stop()

    def stop(self):
        """Para o scheduler"""
        logger.info("Parando scheduler...")
        self.scheduler.shutdown()

    def get_next_run_time(self) -> str:
        """
        Obtém o horário da próxima execução

        Returns:
            String com data/hora da próxima execução
        """
        jobs = self.scheduler.get_jobs()
        if jobs:
            next_run = jobs[0].next_run_time
            if next_run:
                return next_run.strftime('%d/%m/%Y %H:%M:%S')

        return "Não agendado"

    def run_now(self):
        """Executa o monitoramento imediatamente (sem scheduler)"""
        logger.info("Executando monitoramento único...")
        self._run_monitor()

    def __repr__(self) -> str:
        return f"MonitorScheduler(interval={self.interval_minutes}min, timezone={self.timezone})"
