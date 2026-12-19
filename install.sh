#!/usr/bin/env bash
# Instalación en Linux Mint / Debian / Ubuntu.
set -euo pipefail
cd "$(dirname "$0")"

sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install -e .

echo
echo "Listo. Activa el entorno con:  source .venv/bin/activate"
echo "Prueba sin enviar nada con:    avisos-clientes validar"
