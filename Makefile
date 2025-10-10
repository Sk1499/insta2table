
.PHONY: install test build wheel sdist clean publish

install:
	python -m pip install --upgrade pip
	pip install -e .[ocr,genai]

test:
	pip install pytest
	pytest -q

build:
	python -m pip install --upgrade build
	python -m build

wheel: build
	@echo "Wheel built in dist/"

sdist: build
	@echo "sdist built in dist/"

clean:
	rm -rf build dist *.egg-info .pytest_cache .cache

publish:
	@echo "Publishing via Twine (manual). Prefer GitHub Actions trusted publishing."
	python -m pip install --upgrade twine
	twine upload dist/*
