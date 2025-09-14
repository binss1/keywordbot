# Makefile for Keyword Bot Project
# 프로젝트 개발 환경 및 기본 인프라 구축

.PHONY: help setup install test clean lint format deploy

# Default target
help:
	@echo "Keyword Bot Project - Available Commands:"
	@echo "  setup     - Set up Python virtual environment"
	@echo "  install   - Install dependencies"
	@echo "  test      - Run tests"
	@echo "  clean     - Clean up temporary files"
	@echo "  lint      - Run code linting"
	@echo "  format    - Format code with black"
	@echo "  deploy    - Deploy to Google Cloud Run"

# Set up Python virtual environment
setup:
	@echo "Setting up Python virtual environment..."
	python -m venv venv
	@echo "Virtual environment created. Activate with: source venv/Scripts/activate (Windows) or source venv/bin/activate (Unix)"

# Install dependencies
install:
	@echo "Installing dependencies..."
	pip install --upgrade pip
	pip install -r requirements.txt
	@echo "Dependencies installed successfully"

# Run tests
test:
	@echo "Running tests..."
	pytest tests/ -v --cov=. --cov-report=html

# Clean up temporary files
clean:
	@echo "Cleaning up temporary files..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

# Run code linting
lint:
	@echo "Running code linting..."
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics
	mypy . --ignore-missing-imports

# Format code with black
format:
	@echo "Formatting code with black..."
	black . --line-length 127

# Deploy to Google Cloud Run (placeholder)
deploy:
	@echo "Deploying to Google Cloud Run..."
	@echo "Note: This is a placeholder. Actual deployment configuration will be added in later phases."

# Development workflow
dev: setup install
	@echo "Development environment ready!"
	@echo "Activate virtual environment and start coding!"

# Check environment
check-env:
	@echo "Checking environment setup..."
	@python -c "import sys; print(f'Python version: {sys.version}')"
	@python -c "import venv; print('Virtual environment module available')"
	@echo "Environment check complete"


