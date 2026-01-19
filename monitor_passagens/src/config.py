"""
Módulo de Configuração
Carrega e gerencia as configurações do sistema a partir do arquivo settings.yaml
"""

import os
import yaml
import re
from pathlib import Path
from typing import Any, Dict
from datetime import datetime, timedelta


class Config:
    """Classe para gerenciar configurações do sistema"""

    def __init__(self, config_path: str = None):
        """
        Inicializa a configuração

        Args:
            config_path: Caminho para o arquivo de configuração YAML
        """
        if config_path is None:
            # Usa o caminho padrão
            base_dir = Path(__file__).parent.parent
            config_path = base_dir / "config" / "settings.yaml"

        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._resolve_env_variables()
        self._validate_config()

    def _load_config(self) -> Dict[str, Any]:
        """Carrega o arquivo de configuração YAML"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _resolve_env_variables(self):
        """Resolve variáveis de ambiente no formato ${VAR_NAME}"""
        self._resolve_dict(self.config)

    def _resolve_dict(self, d: Dict):
        """Resolve variáveis de ambiente recursivamente em um dicionário"""
        for key, value in d.items():
            if isinstance(value, dict):
                self._resolve_dict(value)
            elif isinstance(value, list):
                d[key] = [self._resolve_value(item) for item in value]
            elif isinstance(value, str):
                d[key] = self._resolve_value(value)

    def _resolve_value(self, value: str) -> str:
        """Resolve uma variável de ambiente em uma string"""
        if not isinstance(value, str):
            return value

        # Procura por padrão ${VAR_NAME}
        pattern = r'\$\{([^}]+)\}'
        matches = re.findall(pattern, value)

        for var_name in matches:
            env_value = os.getenv(var_name, '')
            value = value.replace(f'${{{var_name}}}', env_value)

        return value

    def _validate_config(self):
        """Valida as configurações básicas"""
        # Valida modo de operação
        if self.config['mode'] not in ['test', 'production']:
            raise ValueError("Modo deve ser 'test' ou 'production'")

        # Cria diretórios necessários
        base_dir = Path(__file__).parent.parent

        # Diretório de logs
        log_file = base_dir / self.config['logging']['file']
        log_file.parent.mkdir(parents=True, exist_ok=True)

        # Diretório de dados
        db_path = base_dir / self.config['database']['path']
        db_path.parent.mkdir(parents=True, exist_ok=True)

    def get(self, key: str, default: Any = None) -> Any:
        """
        Obtém um valor de configuração usando notação de ponto

        Args:
            key: Chave no formato 'section.subsection.key'
            default: Valor padrão se a chave não existir

        Returns:
            Valor da configuração
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value

    def is_test_mode(self) -> bool:
        """Verifica se está em modo de teste"""
        return self.config['mode'] == 'test'

    def is_production_mode(self) -> bool:
        """Verifica se está em modo de produção"""
        return self.config['mode'] == 'production'

    def get_enabled_scrapers(self) -> list:
        """Retorna lista de scrapers habilitados"""
        scrapers = self.config.get('scrapers', {})
        return [name for name, config in scrapers.items() if config.get('enabled', False)]

    def get_routes(self) -> list:
        """Retorna lista de rotas a monitorar"""
        return self.config.get('routes', [])

    def get_date_range(self) -> tuple:
        """
        Retorna o range de datas a monitorar

        Returns:
            Tupla (data_inicio, data_fim) no formato YYYY-MM-DD
        """
        dates_config = self.config.get('dates', {})

        start_date = dates_config.get('start_date')
        if start_date is None:
            start_date = datetime.now().date()
        else:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()

        end_date = dates_config.get('end_date')
        if end_date is None:
            end_date = start_date + timedelta(days=60)
        else:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()

        return start_date, end_date

    def get_database_path(self) -> Path:
        """Retorna o caminho completo do banco de dados"""
        base_dir = Path(__file__).parent.parent
        return base_dir / self.config['database']['path']

    def get_log_file_path(self) -> Path:
        """Retorna o caminho completo do arquivo de log"""
        base_dir = Path(__file__).parent.parent
        return base_dir / self.config['logging']['file']

    def __repr__(self) -> str:
        return f"Config(mode={self.config['mode']}, scrapers={len(self.get_enabled_scrapers())})"


# Instância global de configuração
_config_instance = None


def get_config(config_path: str = None) -> Config:
    """
    Obtém a instância global de configuração (Singleton)

    Args:
        config_path: Caminho para o arquivo de configuração (apenas na primeira chamada)

    Returns:
        Instância de Config
    """
    global _config_instance

    if _config_instance is None:
        _config_instance = Config(config_path)

    return _config_instance


if __name__ == "__main__":
    # Teste do módulo
    config = get_config()
    print(f"Configuração carregada: {config}")
    print(f"Modo: {config.get('mode')}")
    print(f"Scrapers habilitados: {config.get_enabled_scrapers()}")
    print(f"Rotas: {len(config.get_routes())}")
