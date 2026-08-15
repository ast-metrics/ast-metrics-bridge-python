.PHONY: help test lint check build smoke

PYTHON ?= python3

help:
	@echo "Available targets:"
	@echo "  test   - Run the test suite"
	@echo "  lint   - Check the syntax of every Python file"
	@echo "  check  - lint, then test"
	@echo "  build  - Build the sdist and wheel"
	@echo "  smoke  - Download the analyzer in a throwaway cache and run it"

test:
	@$(PYTHON) -m unittest discover -s tests -v

lint:
	@$(PYTHON) -m compileall -q src tests
	@echo "Syntax OK."

check: lint test

build:
	@$(PYTHON) -m build

# Exercises the part the suite cannot: a real download from GitHub, then a
# real run. Uses a throwaway cache, so it downloads every time.
smoke:
	@AST_METRICS_CACHE_DIR=$$(mktemp -d) PYTHONPATH=src $(PYTHON) -m ast_metrics version
