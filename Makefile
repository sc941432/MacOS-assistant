.PHONY: install test lint format clean help

help:
	@echo "MacDoctor Development Commands"
	@echo ""
	@echo "  make install    - Install package in development mode"
	@echo "  make test       - Run tests"
	@echo "  make lint       - Run linter"
	@echo "  make format     - Format code"
	@echo "  make clean      - Clean build artifacts"

install:
	pip install -e .

test:
	pytest

lint:
	flake8 macdoctor/
	mypy macdoctor/

format:
	black macdoctor/
	isort macdoctor/

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete

