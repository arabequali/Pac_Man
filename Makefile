RUN    ?= uv run
CONFIG ?= config.json
MAIN    = pac-man.py

MYPY_FLAGS = --warn-return-any --warn-unused-ignores --ignore-missing-imports \
             --disallow-untyped-defs --check-untyped-defs

.PHONY: install run debug clean lint lint-strict package

install:
	uv sync

run:
	$(RUN) python3 $(MAIN) $(CONFIG)

debug:
	$(RUN) python3 -m pdb $(MAIN) $(CONFIG)

clean:
	find . -name .venv -prune -o -type d \
		\( -name __pycache__ -o -name .mypy_cache -o -name .pytest_cache \) \
		-exec rm -rf {} +
	rm -rf build dist

lint:
	$(RUN) flake8 .
	$(RUN) mypy . $(MYPY_FLAGS)

lint-strict:
	$(RUN) flake8 .
	$(RUN) mypy . --strict

package:
	$(RUN) --group package pyinstaller --noconfirm --clean pac-man.spec
	./package.sh
