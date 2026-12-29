.PHONY: all build pdfs course-pdfs pages styles assets check-site serve serve-only compile-tests dump-solutions sync-chamber clean watch help

TYPST ?= typst
SITE_DIR := _site
PDF_DIR := $(SITE_DIR)/pdfs
ASSET_DIR := $(SITE_DIR)/assets
TEST_OUT_DIR := output/tests
FIG_MAIN_SRC := .github/templates/assets/fig-main.svg

COURSE_SOURCE_DIR ?= tests/fixtures/course
COURSE_SOURCE_ROOT = $(shell python3 -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "$(COURSE_SOURCE_DIR)")
COURSE_DOC_SLUGS := course-plan schedule syllabus

HOST ?= 127.0.0.1
PORT ?= 8000
PORT_SCAN_LIMIT ?= 100
SERVE_PORT = $(shell python3 scripts/find_free_port.py $(PORT) $(PORT_SCAN_LIMIT))

all: build

# Run check_public_site_artifacts.py inside build's recipe so parallel `make -j`
# always validates AFTER all PDFs, assets, and HTML pages finish generating.
build: course-pdfs pdfs styles assets pages
	@python3 scripts/check_public_site_artifacts.py "$(SITE_DIR)"
	@echo "✅ Website built in $(SITE_DIR)/! Run 'make serve' to preview locally."

$(SITE_DIR):
	mkdir -p "$(SITE_DIR)"

$(PDF_DIR): $(SITE_DIR)
	mkdir -p "$(PDF_DIR)"

$(ASSET_DIR): $(SITE_DIR)
	mkdir -p "$(ASSET_DIR)"

$(TEST_OUT_DIR):
	mkdir -p "$(TEST_OUT_DIR)"

course-pdfs: $(PDF_DIR)
	@echo "📋 Compiling approved course overview documents to PDF..."
	@root="$(COURSE_SOURCE_ROOT)"; \
	for slug in $(COURSE_DOC_SLUGS); do \
		file="$$root/coursedesign/$${slug}.typ"; \
		rm -f "$(PDF_DIR)/$${slug}.pdf"; \
		if [ -f "$$file" ]; then \
			echo "  → $$file"; \
			"$(TYPST)" compile --root "$$root" "$$file" "$(PDF_DIR)/$${slug}.pdf" || exit $$?; \
		fi; \
	done

pdfs: $(PDF_DIR)
	@echo "📄 Compiling weekly learning sheets to PDF..."
	@rm -f "$(PDF_DIR)"/week*.pdf
	@root="$(COURSE_SOURCE_ROOT)"; \
	for wdir in "$$root"/week*; do \
		[ -d "$$wdir" ] || continue; \
		week=$$(basename "$$wdir"); \
		wnum=$${week#week}; \
		case "$$wnum" in ''|*[!0-9]*) continue ;; esac; \
		file="$$wdir/$${wnum}.learning-sheet.typ"; \
		[ -f "$$file" ] || continue; \
		echo "  → $$file"; \
		"$(TYPST)" compile --root "$$root" "$$file" "$(PDF_DIR)/$${week}-$${wnum}.learning-sheet.pdf" || exit $$?; \
	done

styles: $(SITE_DIR)
	@echo "🎨 Copying styles..."
	cp .github/templates/styles.css "$(SITE_DIR)/styles.css"

assets: $(ASSET_DIR) $(FIG_MAIN_SRC)
	@echo "🖼️  Copying static assets..."
	cp "$(FIG_MAIN_SRC)" "$(ASSET_DIR)/fig-main.svg"

pages: course-pdfs pdfs styles assets
	@echo "🏠 Rendering HTML pages & viewers..."
	@root="$(COURSE_SOURCE_ROOT)"; \
	tutor_src="$$root/.claude/skills/tutor/SKILL.md"; \
	if [ ! -f "$$tutor_src" ] && [ -f "tests/fixtures/course/.claude/skills/tutor/SKILL.md" ]; then \
		tutor_src="tests/fixtures/course/.claude/skills/tutor/SKILL.md"; \
	fi; \
	python3 scripts/render_site.py \
		--templates .github/templates \
		--course-root "$$root" \
		--site-dir "$(SITE_DIR)"; \
	python3 scripts/publish_tutor_skill.py "$$tutor_src" "$(SITE_DIR)/student-guide.html"

check-site:
	@python3 scripts/check_public_site_artifacts.py "$(SITE_DIR)"

# Closed-book weekly tests compile to output/tests/ (never inside _site/)
compile-tests: $(TEST_OUT_DIR)
	@echo "📝 Compiling closed-book weekly tests to $(TEST_OUT_DIR)/..."
	@root="$(COURSE_SOURCE_ROOT)"; \
	for wdir in "$$root"/week*; do \
		[ -d "$$wdir" ] || continue; \
		week=$$(basename "$$wdir"); \
		wnum=$${week#week}; \
		case "$$wnum" in ''|*[!0-9]*) continue ;; esac; \
		file="$$wdir/$${wnum}.test.typ"; \
		[ -f "$$file" ] || continue; \
		echo "  → $$file"; \
		"$(TYPST)" compile --root "$$root" "$$file" "$(TEST_OUT_DIR)/$${week}-$${wnum}.test.pdf" || exit $$?; \
	done

dump-solutions: $(TEST_OUT_DIR)
	@echo "📝 Compiling weekly test answer keys to $(TEST_OUT_DIR)/..."
	@root="$(COURSE_SOURCE_ROOT)"; \
	for wdir in "$$root"/week*; do \
		[ -d "$$wdir" ] || continue; \
		week=$$(basename "$$wdir"); \
		wnum=$${week#week}; \
		case "$$wnum" in ''|*[!0-9]*) continue ;; esac; \
		file="$$wdir/$${wnum}.test.typ"; \
		[ -f "$$file" ] || continue; \
		echo "  → $$file (solutions)"; \
		"$(TYPST)" compile --root "$$root" --input hide-solution=false "$$file" "$(TEST_OUT_DIR)/$${week}-$${wnum}.test-solution.pdf" || exit $$?; \
	done

sync-chamber:
	@./scripts/sync_cryochamber.sh

serve: build
	@echo "🌐 Starting local server at http://$(HOST):$(SERVE_PORT)"
	@echo "   Press Ctrl+C to stop"
	@cd "$(SITE_DIR)" && python3 ../scripts/serve_nocache.py "$(SERVE_PORT)" "$(HOST)"

serve-only: check-site
	@echo "🌐 Starting local server at http://$(HOST):$(SERVE_PORT)"
	@echo "   Press Ctrl+C to stop"
	@cd "$(SITE_DIR)" && python3 ../scripts/serve_nocache.py "$(SERVE_PORT)" "$(HOST)"

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf "$(SITE_DIR)" "$(TEST_OUT_DIR)"

watch:
	@command -v entr >/dev/null 2>&1 || { echo "Error: 'entr' is not installed." >&2; exit 1; }
	@echo "👀 Watching for changes..."
	@while true; do \
		find . -name "*.typ" -o -name "*.html" -o -name "*.css" | grep -v "^./$(SITE_DIR)" | entr -d $(MAKE) build; \
		status=$$?; \
		[ "$$status" -eq 2 ] || exit "$$status"; \
	done

help:
	@echo "AMAT 3090: Quantum Computation — Build & Preview"
	@echo ""
	@echo "Usage:"
	@echo "  make build            Build _site/ (course docs + Weeks 1-12 learning sheets + HTML)"
	@echo "  make serve            Build and serve locally on loopback (http://127.0.0.1:8000)"
	@echo "  make serve-only       Validate _site/ and serve without rebuilding"
	@echo "  make compile-tests    Compile closed-book test PDFs to output/tests/"
	@echo "  make dump-solutions   Compile test answer keys to output/tests/"
	@echo "  make sync-chamber     Sync public materials mirror for Cryochamber (excludes tests)"
	@echo "  make check-site       Verify _site/ contains zero private or test artifacts"
	@echo "  make clean            Remove _site/ and output/tests/"
