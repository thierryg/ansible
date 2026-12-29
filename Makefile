# Entry point of the repository. "make help" lists the targets.
SHELL := /bin/bash
PYTHON ?= .venv/bin/python
CONVERT = $(PYTHON) tools/md2pdf.py
LABSH = labs/platform/lab.sh
DOCS_IMAGE = ansible-course/docs:1

.PHONY: help
help: ## Show this help
	@awk -F':.*## ' '/^[a-z-]+:.*## /{printf "  %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# --- Documents ---------------------------------------------------------------

.PHONY: setup slides handbook talk pdf pdf-docker check test
setup: ## Install the converter in .venv and tools/node_modules
	python3 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt
	cd tools && PUPPETEER_SKIP_DOWNLOAD=1 npm ci --no-audit --no-fund

slides: ## Build build/slides.pdf
	$(CONVERT) --format slides
handbook: ## Build build/handbook.pdf
	$(CONVERT) --format handbook
talk: ## Build build/slides-talk.pdf, the 2-hour version
	$(CONVERT) --format slides --track talk
pdf: slides handbook talk ## Build the three PDF files

pdf-docker: ## Build the three PDF files in a container, with nothing to install
	docker build -t $(DOCS_IMAGE) -f tools/Dockerfile .
	mkdir -p build
	docker run --rm --network none $(DOCS_IMAGE) | tar -C build -x

check: ## Check links, figures, excerpts, and slide overflow
	$(CONVERT) --check
test: ## Run the unit tests of the converter
	$(PYTHON) -m pytest -q tools/tests

# --- Labs --------------------------------------------------------------------

.PHONY: lab-build lab-up lab-sync lab-shell lab-reset lab-verify lab-test lab-down lab-clean
lab-build: ## Build the images of the lab platform
	$(LABSH) build
lab-up: ## Generate the keys and start the nodes
	$(LABSH) up
lab-sync: ## Copy your changes to the control node
	$(LABSH) sync
lab-shell: ## Copy your changes, then open a shell on the control node
	$(LABSH) shell
lab-reset: ## Give clean nodes to a lab: make lab-reset LAB=05
	$(LABSH) reset $(LAB)
lab-verify: ## Copy your changes, then check your work: make lab-verify LAB=05
	$(LABSH) verify $(LAB)
lab-test: ## Trainer: start must fail, solution must pass: make lab-test LAB=05
	$(LABSH) test $(LAB)
lab-down: ## Stop the lab
	$(LABSH) down
lab-clean: ## Stop the lab, remove its images and its keys
	$(LABSH) clean

# --- Quality -----------------------------------------------------------------

.PHONY: lint test-collection clean
lint: ## Lint the YAML files, the playbooks, and the shell scripts
	$(LABSH) sync
	docker compose -f labs/platform/compose.yml exec -T control bash -c 'cd /course && yamllint -s labs examples && ansible-lint --offline --strict'
	shellcheck labs/platform/*.sh labs/platform/*/*.sh
test-collection: ## Run the unit tests of the reference collection
	$(LABSH) sync
	docker compose -f labs/platform/compose.yml exec -T control bash -c 'cd /course/examples/collection/ansible_collections/acme/platform && pytest -q -p no:cacheprovider tests/unit'
clean: ## Remove the environments and the caches, keep the PDF files
	rm -rf .venv tools/node_modules build/cache build/tmp .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
