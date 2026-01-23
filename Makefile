PY ?= python3

.PHONY: run

run:
	$(PY) -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
