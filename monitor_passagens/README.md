# ✈️ Monitor de Passagens Aéreas

Sistema automático de monitoramento de preços de passagens aéreas com notificações via WhatsApp.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

## 📋 Índice

- [Sobre o Projeto](#sobre-o-projeto)
- [Funcionalidades](#funcionalidades)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Como Usar](#como-usar)
- [Deploy na Railway](#deploy-na-railway)
- [Modo de Teste](#modo-de-teste)
- [Troubleshooting](#troubleshooting)
- [Contribuindo](#contribuindo)
- [Licença](#licença)

## 🎯 Sobre o Projeto

O **Monitor de Passagens Aéreas** é um sistema completo que automatiza a busca por passagens aéreas baratas em múltiplos sites, identifica promoções com base em critérios configuráveis e envia alertas via WhatsApp em tempo real.

### Por que usar este sistema?

- ⏰ **Economia de tempo**: Não precisa mais ficar checando sites manualmente
- 💰 **Economize dinheiro**: Receba alertas quando os preços caírem
- 📱 **Notificações instantâneas**: Alertas direto no WhatsApp
- 🔧 **Totalmente configurável**: Defina suas próprias rotas e critérios
- 🆓 **100% Gratuito**: Pode rodar na Railway gratuitamente

## ✨ Funcionalidades

### Principais

- 🔍 **Web Scraping Multi-Sites**
  - Google Flights
  - Kayak
  - LATAM
  - GOL
  - Azul

- 🎯 **Detecção Inteligente de Promoções**
  - Preço absoluto máximo (ex: R$ 400)
  - Queda percentual de preço (ex: 15%)
  - Menor preço histórico

- 📲 **Notificações WhatsApp**
  - Alertas instantâneos via Evolution API
  - Resumo diário opcional
  - Evita notificações duplicadas

- 📊 **Histórico e Estatísticas**
  - Banco SQLite local
  - Histórico de preços
  - Estatísticas detalhadas

- ⏱️ **Agendamento Inteligente**
  - Execução periódica 24/7
  - Configuração de horários
  - Suporte a fuso horário

### Extras

- 🧪 Modo de teste (mock) para desenvolvimento
- 🗂️ Limpeza automática de dados antigos
- 📝 Logging detalhado
- ⚙️ Configuração via arquivo YAML

## 🛠️ Tecnologias

- **Python 3.11+**
- **Selenium** - Web scraping
- **SQLite** - Banco de dados (sem servidor)
- **Evolution API** - WhatsApp (gratuito)
- **APScheduler** - Agendamento de tarefas
- **PyYAML** - Configuração
- **Requests** - HTTP requests

## 📁 Estrutura do Projeto

```
monitor_passagens/
├── config/
│   └── settings.yaml           # Configurações do sistema
├── src/
│   ├── scrapers/               # Web scrapers
│   │   ├── base_scraper.py     # Classe base
│   │   ├── mock_scraper.py     # Scraper de teste
│   │   ├── google_flights.py   # Google Flights
│   │   ├── kayak.py            # Kayak
│   │   ├── latam.py            # LATAM
│   │   ├── gol.py              # GOL
│   │   └── azul.py             # Azul
│   ├── database/               # Banco de dados
│   │   └── db_manager.py       # Gerenciador SQLite
│   ├── notifications/          # Notificações
│   │   └── whatsapp.py         # WhatsApp via Evolution API
│   ├── config.py               # Gerenciador de configuração
│   ├── processor.py            # Processador de voos/promoções
│   ├── scheduler.py            # Agendador de tarefas
│   └── main.py                 # Orquestrador principal
├── logs/                       # Arquivos de log
├── data/                       # Banco de dados SQLite
├── run.py                      # Script de entrada
├── requirements.txt            # Dependências Python
├── .env.example                # Exemplo de variáveis de ambiente
├── .gitignore                  # Arquivos ignorados pelo Git
└── README.md                   # Este arquivo
```

## 🚀 Instalação

### Pré-requisitos

- Python 3.11 ou superior
- pip (gerenciador de pacotes Python)
- Git

### Passo a Passo

1. **Clone o repositório**

```bash
git clone https://github.com/seu-usuario/monitor-passagens.git
cd monitor-passagens/monitor_passagens
```

2. **Crie um ambiente virtual**

```bash
# Linux/Mac
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

3. **Instale as dependências**

```bash
pip install -r requirements.txt
```

4. **Configure as variáveis de ambiente**

```bash
cp .env.example .env
# Edite o arquivo .env com suas credenciais
```

## ⚙️ Configuração

### 1. Variáveis de Ambiente

Edite o arquivo `.env`:

```env
EVOLUTION_API_URL=https://sua-evolution-api.com
EVOLUTION_API_KEY=sua_api_key
EVOLUTION_INSTANCE_NAME=sua_instancia
WHATSAPP_PHONE_NUMBER=5511999999999
```

### 2. Configuração do Sistema

Edite o arquivo `config/settings.yaml`:

#### Modo de Operação

```yaml
# 'test' para dados mockados ou 'production' para scraping real
mode: test
```

#### Rotas a Monitorar

```yaml
routes:
  - origin: "GRU"
    destination: "RIO"
    origin_name: "São Paulo"
    destination_name: "Rio de Janeiro"
```

#### Critérios de Promoção

```yaml
promotion_criteria:
  max_price: 400.00              # Preço máximo em R$
  min_price_drop_percent: 15.0   # Mínimo de queda de preço (%)
  check_historical_low: true     # Verificar menor preço histórico
  historical_days: 30            # Dias de histórico
```

#### Agendamento

```yaml
scheduler:
  interval_minutes: 60    # Executar a cada 60 minutos
  start_time: "06:00"     # Início
  end_time: "23:00"       # Fim
  run_on_weekends: true   # Executar nos finais de semana
```

### 3. Evolution API (WhatsApp)

A Evolution API é **gratuita** e open source. Você pode:

#### Opção 1: Railway (Recomendado - Grátis)

1. Acesse [Railway.app](https://railway.app)
2. Crie uma conta (pode usar GitHub)
3. Clique em "New Project"
4. Busque por "Evolution API" nos templates
5. Clique em "Deploy"
6. Após o deploy, copie:
   - URL da API
   - API Key (gerada automaticamente)
7. Crie uma instância:
   ```bash
   curl -X POST https://sua-url.railway.app/instance/create \
     -H "apikey: SUA_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"instanceName": "monitor-passagens"}'
   ```
8. Conecte o WhatsApp escaneando o QR Code

#### Opção 2: Docker (Local)

```bash
git clone https://github.com/EvolutionAPI/evolution-api
cd evolution-api
docker-compose up -d
```

## 📖 Como Usar

### Modo de Teste (Recomendado para Começar)

```bash
# Executar uma vez com dados mockados
python run.py --once

# Testar notificações WhatsApp
python run.py --test-notifications

# Ver estatísticas
python run.py --stats
```

### Modo de Produção

1. **Altere o modo no `config/settings.yaml`**:
   ```yaml
   mode: production
   ```

2. **Execute em modo agendado**:
   ```bash
   python run.py --schedule
   ```

### Comandos Disponíveis

```bash
# Executa uma vez e sai
python run.py --once

# Executa em modo agendado 24/7
python run.py --schedule

# Testa envio de notificações
python run.py --test-notifications

# Exibe estatísticas do banco
python run.py --stats

# Remove dados antigos (mantém últimos 30 dias)
python run.py --cleanup --days 30

# Usa arquivo de configuração alternativo
python run.py --config /caminho/para/config.yaml
```

## 🌐 Deploy na Railway

A Railway oferece hospedagem gratuita para rodar seu monitor 24/7.

### Passo a Passo

1. **Crie uma conta na Railway**
   - Acesse [railway.app](https://railway.app)
   - Faça login com GitHub

2. **Prepare o Projeto**

Crie um arquivo `Procfile` na raiz:
```
worker: python monitor_passagens/run.py --schedule
```

Crie um arquivo `runtime.txt`:
```
python-3.11.7
```

3. **Configure Variáveis de Ambiente**
   - No dashboard da Railway
   - Vá em "Variables"
   - Adicione todas as variáveis do `.env`

4. **Deploy**
   ```bash
   # Instale Railway CLI
   npm i -g @railway/cli

   # Login
   railway login

   # Link ao projeto
   railway link

   # Deploy
   railway up
   ```

5. **Monitore os Logs**
   ```bash
   railway logs
   ```

### Custos

- **Plano Gratuito**: 500 horas/mês (suficiente para rodar 24/7)
- **Plano Hobby**: $5/mês (horas ilimitadas)

## 🧪 Modo de Teste

O sistema possui um modo de teste completo que gera dados mockados:

### Ativação

```yaml
# config/settings.yaml
mode: test

test_mode:
  generate_mock_data: true
  mock_results_per_site: 5
  simulate_promotions: true
  promotion_chance: 30  # 30% de chance de promoção
```

### Vantagens

- ✅ Não precisa de scraping real
- ✅ Não precisa de ChromeDriver
- ✅ Testa toda a lógica do sistema
- ✅ Ideal para desenvolvimento
- ✅ Pode testar notificações

## 🔧 Troubleshooting

### Problema: "Erro ao enviar notificação"

**Solução**:
1. Verifique se a Evolution API está online
2. Confirme API Key e Instance Name
3. Teste conexão: `python run.py --test-notifications`

### Problema: "Nenhum voo encontrado" (Modo Produção)

**Solução**:
1. Verifique se o ChromeDriver está instalado
2. Confirme que os sites estão acessíveis
3. Aumente o timeout em `settings.yaml`
4. Use modo headless: false para debug

### Problema: "Database locked"

**Solução**:
1. Não execute múltiplas instâncias simultaneamente
2. Verifique permissões da pasta `data/`
3. Delete o arquivo `.db-journal` se existir

### Problema: Muitas notificações duplicadas

**Solução**:
1. Aumente `duplicate_notification_interval` em `settings.yaml`
2. Ajuste os critérios de promoção

## 📊 Estrutura do Banco de Dados

### Tabelas

- **flights**: Voos monitorados
- **prices**: Histórico de preços
- **promotions**: Promoções detectadas
- **notifications**: Notificações enviadas

### Consultas Úteis

```bash
# Instale sqlite3
sudo apt-get install sqlite3

# Abra o banco
sqlite3 data/flights.db

# Ver todas as promoções
SELECT * FROM promotions;

# Ver estatísticas
SELECT COUNT(*) FROM flights;
SELECT AVG(price) FROM prices;
```

## 🤝 Contribuindo

Contribuições são bem-vindas!

1. Fork o projeto
2. Crie uma branch: `git checkout -b feature/nova-feature`
3. Commit: `git commit -m 'Adiciona nova feature'`
4. Push: `git push origin feature/nova-feature`
5. Abra um Pull Request

## 📝 Roadmap

- [ ] Interface web com Flask/FastAPI
- [ ] Suporte a mais sites (Decolar, MaxMilhas)
- [ ] Notificações via Telegram
- [ ] Sistema de alertas por email
- [ ] Dashboard com gráficos
- [ ] API REST
- [ ] Suporte a voos internacionais
- [ ] Machine Learning para previsão de preços

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

## 👨‍💻 Autor

Desenvolvido com ❤️ para ajudar você a encontrar passagens baratas!

## 🙏 Agradecimentos

- [Evolution API](https://github.com/EvolutionAPI/evolution-api) - WhatsApp API
- [Selenium](https://www.selenium.dev/) - Web Scraping
- [APScheduler](https://apscheduler.readthedocs.io/) - Task Scheduling

---

**⭐ Se este projeto te ajudou, deixe uma estrela no GitHub!**

**📧 Dúvidas?** Abra uma [issue](https://github.com/seu-usuario/monitor-passagens/issues)
