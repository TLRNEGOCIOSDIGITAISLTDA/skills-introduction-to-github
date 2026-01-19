"""
WhatsApp Notifier
Envia notificações via WhatsApp usando Evolution API
"""

import requests
import logging
from typing import List, Dict
from datetime import datetime, timedelta


logger = logging.getLogger(__name__)


class WhatsAppNotifier:
    """Gerenciador de notificações WhatsApp via Evolution API"""

    def __init__(self, config: dict):
        """
        Inicializa o notificador WhatsApp

        Args:
            config: Dicionário com configurações
        """
        self.config = config
        whatsapp_config = config.get('whatsapp', {})

        self.enabled = whatsapp_config.get('enabled', False)
        self.api_url = whatsapp_config.get('api_url', '').rstrip('/')
        self.api_key = whatsapp_config.get('api_key', '')
        self.instance_name = whatsapp_config.get('instance_name', '')
        self.phone_numbers = whatsapp_config.get('phone_numbers', [])
        self.duplicate_interval = whatsapp_config.get('duplicate_notification_interval', 24)

        # Cache de notificações recentes para evitar duplicatas
        self._recent_notifications = {}

    def send_promotion_alert(self, promotion: Dict) -> bool:
        """
        Envia alerta de promoção

        Args:
            promotion: Dados da promoção

        Returns:
            True se enviado com sucesso
        """
        if not self.enabled:
            logger.info("Notificações WhatsApp desabilitadas")
            return False

        if not self._validate_config():
            logger.error("Configuração WhatsApp inválida")
            return False

        # Verificar duplicatas
        notification_key = self._get_notification_key(promotion)
        if self._is_duplicate(notification_key):
            logger.info(f"Notificação duplicada ignorada: {notification_key}")
            return False

        # Formatar mensagem
        message = self._format_promotion_message(promotion)

        # Enviar para todos os números configurados
        success = True
        for phone in self.phone_numbers:
            if phone:  # Ignorar números vazios
                if self._send_message(phone, message):
                    logger.info(f"Notificação enviada para {phone}")
                else:
                    logger.error(f"Falha ao enviar notificação para {phone}")
                    success = False

        # Registrar notificação enviada
        if success:
            self._recent_notifications[notification_key] = datetime.now()

        return success

    def send_daily_summary(self, promotions: List[Dict]) -> bool:
        """
        Envia resumo diário de promoções

        Args:
            promotions: Lista de promoções do dia

        Returns:
            True se enviado com sucesso
        """
        if not self.enabled or not promotions:
            return False

        message = self._format_daily_summary(promotions)

        success = True
        for phone in self.phone_numbers:
            if phone:
                if self._send_message(phone, message):
                    logger.info(f"Resumo diário enviado para {phone}")
                else:
                    logger.error(f"Falha ao enviar resumo para {phone}")
                    success = False

        return success

    def _send_message(self, phone: str, message: str) -> bool:
        """
        Envia mensagem via Evolution API

        Args:
            phone: Número do telefone (formato: 5511999999999)
            message: Texto da mensagem

        Returns:
            True se enviado com sucesso
        """
        try:
            url = f"{self.api_url}/message/sendText/{self.instance_name}"

            headers = {
                'Content-Type': 'application/json',
                'apikey': self.api_key
            }

            payload = {
                'number': phone,
                'text': message
            }

            response = requests.post(url, json=payload, headers=headers, timeout=30)

            if response.status_code == 200 or response.status_code == 201:
                logger.debug(f"Mensagem enviada com sucesso para {phone}")
                return True
            else:
                logger.error(f"Erro ao enviar mensagem: {response.status_code} - {response.text}")
                return False

        except requests.exceptions.RequestException as e:
            logger.error(f"Erro na requisição para Evolution API: {e}")
            return False
        except Exception as e:
            logger.error(f"Erro inesperado ao enviar mensagem: {e}")
            return False

    def _format_promotion_message(self, promotion: Dict) -> str:
        """
        Formata mensagem de promoção

        Args:
            promotion: Dados da promoção

        Returns:
            Mensagem formatada
        """
        origin = promotion.get('origin_name', promotion.get('origin'))
        destination = promotion.get('destination_name', promotion.get('destination'))
        departure_date = promotion.get('departure_date', '')
        airline = promotion.get('airline', 'N/A')
        price = promotion.get('new_price', 0)
        previous_price = promotion.get('previous_price')
        promotion_type = promotion.get('promotion_type', '')
        url = promotion.get('url', '')

        # Emoji de avião
        plane_emoji = "✈️"
        fire_emoji = "🔥"
        money_emoji = "💰"

        message = f"{fire_emoji} *PROMOÇÃO DE PASSAGEM AÉREA* {fire_emoji}\n\n"
        message += f"{plane_emoji} *Rota:* {origin} → {destination}\n"
        message += f"📅 *Data:* {departure_date}\n"
        message += f"🏢 *Companhia:* {airline}\n"
        message += f"{money_emoji} *Preço:* R$ {price:.2f}\n"

        if previous_price and previous_price > price:
            discount = ((previous_price - price) / previous_price) * 100
            message += f"📉 *Desconto:* {discount:.1f}% (era R$ {previous_price:.2f})\n"

        if promotion_type == 'historical_low':
            message += f"\n🎯 *MENOR PREÇO HISTÓRICO!*\n"
        elif promotion_type == 'max_price':
            message += f"\n💵 *PREÇO ABAIXO DO LIMITE!*\n"
        elif promotion_type == 'price_drop':
            message += f"\n📊 *QUEDA SIGNIFICATIVA DE PREÇO!*\n"

        if url:
            message += f"\n🔗 Link: {url}\n"

        message += f"\n⏰ Detectado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}"

        return message

    def _format_daily_summary(self, promotions: List[Dict]) -> str:
        """
        Formata resumo diário

        Args:
            promotions: Lista de promoções

        Returns:
            Mensagem formatada
        """
        message = "📊 *RESUMO DIÁRIO DE PROMOÇÕES* 📊\n\n"
        message += f"Total de promoções encontradas: {len(promotions)}\n\n"

        for i, promo in enumerate(promotions[:10], 1):  # Limitar a 10
            origin = promo.get('origin_name', promo.get('origin'))
            destination = promo.get('destination_name', promo.get('destination'))
            price = promo.get('new_price', 0)
            airline = promo.get('airline', 'N/A')

            message += f"{i}. {origin} → {destination}\n"
            message += f"   💰 R$ {price:.2f} - {airline}\n\n"

        if len(promotions) > 10:
            message += f"... e mais {len(promotions) - 10} promoções!\n"

        message += f"\n📅 {datetime.now().strftime('%d/%m/%Y')}"

        return message

    def _validate_config(self) -> bool:
        """Valida configuração do WhatsApp"""
        if not self.api_url:
            logger.error("URL da Evolution API não configurada")
            return False

        if not self.api_key:
            logger.error("API Key da Evolution API não configurada")
            return False

        if not self.instance_name:
            logger.error("Nome da instância não configurado")
            return False

        if not self.phone_numbers:
            logger.error("Nenhum número de telefone configurado")
            return False

        return True

    def _get_notification_key(self, promotion: Dict) -> str:
        """
        Gera chave única para notificação

        Args:
            promotion: Dados da promoção

        Returns:
            Chave única
        """
        origin = promotion.get('origin')
        destination = promotion.get('destination')
        date = promotion.get('departure_date')
        airline = promotion.get('airline')
        price = promotion.get('new_price')

        return f"{origin}_{destination}_{date}_{airline}_{price}"

    def _is_duplicate(self, notification_key: str) -> bool:
        """
        Verifica se é uma notificação duplicada

        Args:
            notification_key: Chave da notificação

        Returns:
            True se for duplicada
        """
        if notification_key in self._recent_notifications:
            last_sent = self._recent_notifications[notification_key]
            hours_passed = (datetime.now() - last_sent).total_seconds() / 3600

            if hours_passed < self.duplicate_interval:
                return True
            else:
                # Limpar da cache se passou o intervalo
                del self._recent_notifications[notification_key]

        return False

    def test_connection(self) -> bool:
        """
        Testa conexão com Evolution API

        Returns:
            True se conectado com sucesso
        """
        if not self._validate_config():
            return False

        try:
            # Endpoint de status da instância
            url = f"{self.api_url}/instance/connectionState/{self.instance_name}"

            headers = {
                'apikey': self.api_key
            }

            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                logger.info("Conexão com Evolution API OK")
                return True
            else:
                logger.error(f"Erro ao conectar com Evolution API: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Erro ao testar conexão: {e}")
            return False

    def __repr__(self) -> str:
        return f"WhatsAppNotifier(enabled={self.enabled}, phones={len(self.phone_numbers)})"
