"""
Database Manager
Gerencia o banco de dados SQLite para armazenamento de voos e histórico de preços
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from pathlib import Path


logger = logging.getLogger(__name__)


class DatabaseManager:
    """Gerenciador do banco de dados SQLite"""

    def __init__(self, db_path: str):
        """
        Inicializa o gerenciador de banco de dados

        Args:
            db_path: Caminho para o arquivo do banco de dados
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Inicializa o banco de dados criando as tabelas necessárias"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Tabela de voos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS flights (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                origin_name TEXT,
                destination_name TEXT,
                departure_date DATE NOT NULL,
                return_date DATE,
                airline TEXT NOT NULL,
                source TEXT NOT NULL,
                flight_number TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(origin, destination, departure_date, return_date, airline, source)
            )
        ''')

        # Tabela de preços (histórico)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flight_id INTEGER NOT NULL,
                price REAL NOT NULL,
                currency TEXT DEFAULT 'BRL',
                checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                url TEXT,
                metadata TEXT,
                FOREIGN KEY (flight_id) REFERENCES flights(id)
            )
        ''')

        # Tabela de promoções detectadas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS promotions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flight_id INTEGER NOT NULL,
                price_id INTEGER NOT NULL,
                promotion_type TEXT NOT NULL,
                previous_price REAL,
                new_price REAL NOT NULL,
                discount_percent REAL,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notified BOOLEAN DEFAULT FALSE,
                notified_at TIMESTAMP,
                FOREIGN KEY (flight_id) REFERENCES flights(id),
                FOREIGN KEY (price_id) REFERENCES prices(id)
            )
        ''')

        # Tabela de notificações enviadas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                promotion_id INTEGER NOT NULL,
                phone_number TEXT NOT NULL,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success BOOLEAN DEFAULT TRUE,
                error_message TEXT,
                FOREIGN KEY (promotion_id) REFERENCES promotions(id)
            )
        ''')

        # Índices para melhorar performance
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_flights_route
            ON flights(origin, destination, departure_date)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_prices_flight
            ON prices(flight_id, checked_at)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_promotions_notified
            ON promotions(notified, detected_at)
        ''')

        conn.commit()
        conn.close()

        logger.info(f"Banco de dados inicializado em: {self.db_path}")

    def _get_connection(self) -> sqlite3.Connection:
        """Cria uma conexão com o banco de dados"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Permite acesso por nome de coluna
        return conn

    def add_flight(self, flight_data: Dict) -> int:
        """
        Adiciona um voo ao banco de dados

        Args:
            flight_data: Dicionário com dados do voo

        Returns:
            ID do voo inserido ou existente
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO flights (
                    origin, destination, origin_name, destination_name,
                    departure_date, return_date, airline, source, flight_number
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                flight_data['origin'],
                flight_data['destination'],
                flight_data.get('origin_name'),
                flight_data.get('destination_name'),
                flight_data['departure_date'],
                flight_data.get('return_date'),
                flight_data['airline'],
                flight_data['source'],
                flight_data.get('flight_number')
            ))

            flight_id = cursor.lastrowid
            conn.commit()
            logger.debug(f"Voo inserido com ID: {flight_id}")

        except sqlite3.IntegrityError:
            # Voo já existe, buscar o ID
            cursor.execute('''
                SELECT id FROM flights
                WHERE origin = ? AND destination = ?
                AND departure_date = ? AND return_date IS ?
                AND airline = ? AND source = ?
            ''', (
                flight_data['origin'],
                flight_data['destination'],
                flight_data['departure_date'],
                flight_data.get('return_date'),
                flight_data['airline'],
                flight_data['source']
            ))

            result = cursor.fetchone()
            flight_id = result['id'] if result else None
            logger.debug(f"Voo já existe com ID: {flight_id}")

        finally:
            conn.close()

        return flight_id

    def add_price(self, flight_id: int, price: float, url: str = None, metadata: str = None) -> int:
        """
        Adiciona um preço ao histórico

        Args:
            flight_id: ID do voo
            price: Preço em reais
            url: URL da oferta
            metadata: Metadados adicionais (JSON string)

        Returns:
            ID do preço inserido
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO prices (flight_id, price, url, metadata)
            VALUES (?, ?, ?, ?)
        ''', (flight_id, price, url, metadata))

        price_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.debug(f"Preço inserido com ID: {price_id} (Voo: {flight_id}, R$ {price:.2f})")
        return price_id

    def get_price_history(self, flight_id: int, days: int = 30) -> List[Dict]:
        """
        Obtém o histórico de preços de um voo

        Args:
            flight_id: ID do voo
            days: Número de dias de histórico

        Returns:
            Lista de preços
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        since_date = datetime.now() - timedelta(days=days)

        cursor.execute('''
            SELECT price, checked_at
            FROM prices
            WHERE flight_id = ? AND checked_at >= ?
            ORDER BY checked_at DESC
        ''', (flight_id, since_date))

        prices = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return prices

    def get_lowest_price(self, flight_id: int, days: int = 30) -> Optional[float]:
        """
        Obtém o menor preço histórico de um voo

        Args:
            flight_id: ID do voo
            days: Número de dias de histórico

        Returns:
            Menor preço ou None
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        since_date = datetime.now() - timedelta(days=days)

        cursor.execute('''
            SELECT MIN(price) as lowest_price
            FROM prices
            WHERE flight_id = ? AND checked_at >= ?
        ''', (flight_id, since_date))

        result = cursor.fetchone()
        conn.close()

        return result['lowest_price'] if result else None

    def get_latest_price(self, flight_id: int) -> Optional[Tuple[float, datetime]]:
        """
        Obtém o último preço registrado de um voo

        Args:
            flight_id: ID do voo

        Returns:
            Tupla (preço, data) ou None
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT price, checked_at
            FROM prices
            WHERE flight_id = ?
            ORDER BY checked_at DESC
            LIMIT 1
        ''', (flight_id,))

        result = cursor.fetchone()
        conn.close()

        if result:
            return result['price'], result['checked_at']
        return None

    def add_promotion(self, promotion_data: Dict) -> int:
        """
        Adiciona uma promoção detectada

        Args:
            promotion_data: Dados da promoção

        Returns:
            ID da promoção inserida
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO promotions (
                flight_id, price_id, promotion_type,
                previous_price, new_price, discount_percent
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            promotion_data['flight_id'],
            promotion_data['price_id'],
            promotion_data['promotion_type'],
            promotion_data.get('previous_price'),
            promotion_data['new_price'],
            promotion_data.get('discount_percent')
        ))

        promotion_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"Promoção detectada: ID {promotion_id}, Tipo: {promotion_data['promotion_type']}")
        return promotion_id

    def mark_promotion_notified(self, promotion_id: int):
        """
        Marca uma promoção como notificada

        Args:
            promotion_id: ID da promoção
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE promotions
            SET notified = TRUE, notified_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (promotion_id,))

        conn.commit()
        conn.close()

    def get_pending_promotions(self) -> List[Dict]:
        """
        Obtém promoções que ainda não foram notificadas

        Returns:
            Lista de promoções pendentes
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                p.id as promotion_id,
                p.promotion_type,
                p.new_price,
                p.previous_price,
                p.discount_percent,
                p.detected_at,
                f.origin,
                f.destination,
                f.origin_name,
                f.destination_name,
                f.departure_date,
                f.return_date,
                f.airline,
                f.source,
                pr.url
            FROM promotions p
            JOIN flights f ON p.flight_id = f.id
            JOIN prices pr ON p.price_id = pr.id
            WHERE p.notified = FALSE
            ORDER BY p.detected_at DESC
        ''')

        promotions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return promotions

    def add_notification(self, promotion_id: int, phone_number: str, success: bool = True, error_message: str = None):
        """
        Registra uma notificação enviada

        Args:
            promotion_id: ID da promoção
            phone_number: Número de telefone
            success: Se a notificação foi enviada com sucesso
            error_message: Mensagem de erro (se houver)
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO notifications (promotion_id, phone_number, success, error_message)
            VALUES (?, ?, ?, ?)
        ''', (promotion_id, phone_number, success, error_message))

        conn.commit()
        conn.close()

    def get_stats(self) -> Dict:
        """
        Obtém estatísticas do banco de dados

        Returns:
            Dicionário com estatísticas
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        stats = {}

        # Total de voos
        cursor.execute('SELECT COUNT(*) as total FROM flights')
        stats['total_flights'] = cursor.fetchone()['total']

        # Total de preços
        cursor.execute('SELECT COUNT(*) as total FROM prices')
        stats['total_prices'] = cursor.fetchone()['total']

        # Total de promoções
        cursor.execute('SELECT COUNT(*) as total FROM promotions')
        stats['total_promotions'] = cursor.fetchone()['total']

        # Promoções pendentes
        cursor.execute('SELECT COUNT(*) as total FROM promotions WHERE notified = FALSE')
        stats['pending_promotions'] = cursor.fetchone()['total']

        # Menor preço geral
        cursor.execute('SELECT MIN(price) as lowest FROM prices')
        result = cursor.fetchone()
        stats['lowest_price'] = result['lowest'] if result['lowest'] else 0

        conn.close()

        return stats

    def cleanup_old_data(self, days: int = 90):
        """
        Remove dados antigos do banco

        Args:
            days: Manter apenas dados dos últimos X dias
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cutoff_date = datetime.now() - timedelta(days=days)

        # Remove preços antigos
        cursor.execute('DELETE FROM prices WHERE checked_at < ?', (cutoff_date,))
        deleted_prices = cursor.rowcount

        # Remove voos sem preços
        cursor.execute('''
            DELETE FROM flights
            WHERE id NOT IN (SELECT DISTINCT flight_id FROM prices)
        ''')
        deleted_flights = cursor.rowcount

        conn.commit()
        conn.close()

        logger.info(f"Limpeza concluída: {deleted_flights} voos e {deleted_prices} preços removidos")

    def __repr__(self) -> str:
        stats = self.get_stats()
        return f"DatabaseManager(flights={stats['total_flights']}, prices={stats['total_prices']}, promotions={stats['total_promotions']})"
