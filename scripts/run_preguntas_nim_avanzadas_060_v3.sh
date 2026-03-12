#!/usr/bin/env bash
# Ejecuta pruebas NIM avanzadas v3 (Experto Geólogo) - Contrato 060/2005
# Programa Sísmico CHOCO 2D 2005 - Cuenca Atrato-San Juan
set -euo pipefail
exec python3 /home/user/ingesta/scripts/consulta_nim_avanzadas_060_v3.py --save-raw "$@"
