#!make
SHELL := /bin/bash

help:
	@echo "Setup"
	@echo "  install                        Install dependencies with pipenv"
	@echo "  pipenv-to-pip                  Regenerate lambda/proxy/requirements.txt from Pipfile"
	@echo ""
	@echo "Run"
	@echo "  sam-run                        Build and run SAM locally"
	@echo ""
	@echo "Debug"
	@echo "  sam-debug-pycharm              Run SAM with PyCharm debugger (ports 6000/6001)"
	@echo "                                   → start both PyCharm debug server configs first"
	@echo "  sam-debug-vscode               Run SAM with VSCode/Cursor debugger (ports 6000/6001)"
	@echo "                                   → start both VSCode listen configs first"

install:
	pipenv install --dev

pipenv-to-pip:
	echo "# GENERATED with 'make pipenv-to-pip' while Pipfile remains the main source of truth" > lambda/proxy/requirements.txt
	pipenv requirements >> lambda/proxy/requirements.txt

sam-build:
	sam build

sam-run: sam-build
	sam local start-api --warm-containers eager

# Before: start both PyCharm "Python Debug Server" configs in Debug mode (sam_debug_auth on 6000, sam_debug_proxy on 6001)
sam-debug-pycharm: sam-build init-debug
	@printf '\nif __import__("os").getenv("DEBUG_PORT"):\n    import debugger_pycharm\n' \
		>> .aws-sam/build/AuthFunction/auth.py
	@printf '\nif __import__("os").getenv("DEBUG_PORT"):\n    import debugger_pycharm\n' \
		>> .aws-sam/build/ProxyFunction/proxy.py
	sam local start-api --warm-containers eager --env-vars env-debug-pycharm.json --parameter-overrides Timeout=900

# Before: start both VSCode listen configs (sam_debug_auth on 6000, sam_debug_proxy on 6001), then run this target
sam-debug-vscode: sam-build init-debug
	@printf '\nif __import__("os").getenv("DEBUG_PORT"):\n    import debugger_vscode\n' \
		>> .aws-sam/build/AuthFunction/auth.py
	@printf '\nif __import__("os").getenv("DEBUG_PORT"):\n    import debugger_vscode\n' \
		>> .aws-sam/build/ProxyFunction/proxy.py
	sam local start-api --warm-containers eager --env-vars env-debug-vscode.json --parameter-overrides Timeout=900

DEBUG_DIR := .aws-sam/debug
DEBUG_REQS_FILE := $(DEBUG_DIR)/.debug_requirements.txt
DEBUG_MARKER := $(DEBUG_DIR)/.debug_installed

init-debug:
	@mkdir -p $(DEBUG_DIR)
	@grep -E '^(debugpy|pydevd-pycharm)' Pipfile.lock 2>/dev/null | grep -oP '"version": "\*\*\K[^"]+' > $(DEBUG_REQS_FILE) || \
		echo -e "debugpy\npydevd-pycharm" > $(DEBUG_REQS_FILE)
	@if [ -f "$(DEBUG_MARKER)" ]; then \
		echo "Debug libs already installed, skipping"; \
	else \
		echo "Installing debug libs..."; \
		pip install debugpy pydevd-pycharm -t $(DEBUG_DIR); \
		touch $(DEBUG_MARKER); \
	fi
	cp debugger_*.py $(DEBUG_DIR)/
	cp -r $(DEBUG_DIR)/* .aws-sam/build/AuthFunction/
	cp -r $(DEBUG_DIR)/* .aws-sam/build/ProxyFunction/
