PYTHON ?= python3
WORKERS ?= 2
WIDTH ?= 1920
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export PYTHONPATH=src

.PHONY: all prepare test render verify closeup
all: test render
	$(PYTHON) src/verify.py out

prepare:
	$(PYTHON) src/assets.py

test: prepare
	$(PYTHON) -m unittest discover -s tests -v

render: prepare
	$(PYTHON) src/render.py --workers $(WORKERS) --width $(WIDTH)

verify:
	$(PYTHON) src/verify.py out

closeup: prepare
	$(PYTHON) src/closeup.py
