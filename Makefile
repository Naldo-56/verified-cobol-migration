PYTHON ?= python3
COBC   ?= cobc

.PHONY: all build test site clean

all: build test site

build: build/loancalc

build/loancalc: cobol/LOANCALC.cbl
	mkdir -p build
	$(COBC) -x -o $@ $<

test: build
	$(PYTHON) -m pytest -q

site: build
	@if [ -f tools/build_site.py ]; then $(PYTHON) tools/build_site.py; fi

clean:
	rm -rf build .pytest_cache
