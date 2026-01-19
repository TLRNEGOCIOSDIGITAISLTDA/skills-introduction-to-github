#!/bin/bash
# Script para ver estatísticas rapidamente

echo "======================================"
echo "  ESTATÍSTICAS DO MONITOR"
echo "======================================"
echo ""

cd /home/user/skills-introduction-to-github/monitor_passagens

# Aguardar o processo anterior terminar
sleep 10

# Executar comando de estatísticas
python run.py --stats

echo ""
echo "======================================"
echo "  BANCO DE DADOS"
echo "======================================"

# Verificar se o banco existe
if [ -f "data/flights.db" ]; then
    echo "✓ Banco de dados criado: data/flights.db"
    ls -lh data/flights.db

    echo ""
    echo "Consultando banco..."
    sqlite3 data/flights.db <<EOF
SELECT COUNT(*) as 'Total de Voos' FROM flights;
SELECT COUNT(*) as 'Total de Preços' FROM prices;
SELECT COUNT(*) as 'Total de Promoções' FROM promotions;
SELECT MIN(price) as 'Menor Preço (R$)' FROM prices;
SELECT MAX(price) as 'Maior Preço (R$)' FROM prices;
SELECT AVG(price) as 'Preço Médio (R$)' FROM prices;
EOF
fi
