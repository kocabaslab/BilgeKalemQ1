#!/usr/bin/env bash
set -e

echo "=== BilgeKalemQ1 Kurulumu Başlatılıyor ==="
sudo apt update && sudo apt install -y python3-venv python3-pip texlive-latex-extra texlive-fonts-recommended libreoffice

python3 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/playwright install chromium

chmod +x BilgeKalemQ1MakalemiYaz
mkdir -p ~/.local/bin
ln -sf "$(pwd)/BilgeKalemQ1MakalemiYaz" ~/.local/bin/BilgeKalemQ1MakalemiYaz

if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com | sh
fi

ollama pull nomic-embed-text
ollama pull minicpm-v
ollama pull qwen2.5:14b
ollama pull deepseek-r1:14b

echo "=== Kurulum Tamamlandı! Makale yazmak için terminale: BilgeKalemQ1MakalemiYaz ==="
