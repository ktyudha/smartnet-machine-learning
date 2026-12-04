PYTHON := python3.12
VENV := .venv
PIP := $(VENV)/bin/pip
PYTHON_VENV := $(VENV)/bin/python

.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make install   Create virtualenv & install dependencies"
	@echo "  make run       Run application"
	@echo "  make freeze    Update requirements.txt"
	@echo "  make clean     Remove virtual environment"

.PHONY: install
install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

.PHONY: run
run:
	$(PYTHON_VENV) main.py

.PHONY: freeze
freeze:
	$(PIP) freeze > requirements.txt

.PHONY: clean
clean:
	rm -rf $(VENV)

# --- LoRa P2P mentah (ping-pong) ---
.PHONY: p2p-ping
p2p-ping:
	python3 scripts/p2p_pingpong.py ping

.PHONY: p2p-pong
p2p-pong:
	python3 scripts/p2p_pingpong.py pong

.PHONY: p2p-listen
p2p-listen:
	python3 scripts/p2p_pingpong.py listen

.PHONY: p2p-send
p2p-send:
	python3 scripts/p2p_pingpong.py send "$(MSG)"

.PHONY: p2p-chat
p2p-chat:
	python3 scripts/p2p_pingpong.py chat $(ARGS)

# Pakai library LoRa proyek ini (frame beralamat). Contoh: make lora-chat TO=2 ARGS="--every 5"
TO ?= 2
.PHONY: lora-chat
lora-chat:
	python3 -m src.lora.chat --to $(TO) $(ARGS)
