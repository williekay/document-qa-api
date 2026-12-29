.PHONY: test demo serve docker-build docker-up clean
PYTHON ?= python3
export PYTHONPATH := src

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) scripts/demo.py

serve:
	$(PYTHON) -m document_qa_api serve

docker-build:
	docker build -t document-qa-api .

docker-up:
	docker compose up --build

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
