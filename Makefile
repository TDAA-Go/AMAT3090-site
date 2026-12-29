.PHONY: all build pdfs course-pdfs pages styles assets check-site serve serve-only clean watch help

TYPST ?= typst
SITE_DIR := _site
PDF_DIR := $(SITE_DIR)/pdfs
ASSET_DIR := $(SITE_DIR)/assets
FIG_MAIN_SRC := .github/templates/assets/fig-main.svg

COURSE_SOURCE_DIR ?= tests/fixtures/course
COURSE_SOURCE_ROOT := $(abspath $(COURSE_SOURCE_DIR))
TUTOR_SKILL_SRC := $(shell [ -f "$(COURSE_SOURCE_ROOT)/.claude/skills/tutor/SKILL.md" ] && echo "$(COURSE_SOURCE_ROOT)/.claude/skills/tutor/SKILL.md" || echo "tests/fixtures/course/.claude/skills/tutor/SKILL.md")

PORT ?= 8000
PORT_SCAN_LIMIT ?= 100
SERVE_PORT = $(shell python3 scripts/find_free_port.py $(PORT) $(PORT_SCAN_LIMIT))

COURSE_DOCS := $(shell find "$(COURSE_SOURCE_ROOT)/coursedesign" -maxdepth 1 -type f -name "*.typ" -print 2>/dev/null | sort -V)
LEARNING_SHEETS := $(shell find "$(COURSE_SOURCE_ROOT)"/week* -maxdepth 1 -type f -name "*.learning-sheet.typ" -print 2>/dev/null | sort -V)

all: build

build: course-pdfs pdfs styles assets pages check-site
	@echo "✅ Website built in $(SITE_DIR)/! Run 'make serve' to preview locally."

$(SITE_DIR):
	mkdir -p $(SITE_DIR)

$(PDF_DIR): $(SITE_DIR)
	mkdir -p $(PDF_DIR)

$(ASSET_DIR): $(SITE_DIR)
	mkdir -p $(ASSET_DIR)

course-pdfs: $(PDF_DIR)
	@echo "📋 Compiling course overview documents to PDF..."
	@for file in $(COURSE_DOCS); do \
		basename=$$(basename "$$file" .typ); \
		echo "  → $$file"; \
		$(TYPST) compile --root "$(COURSE_SOURCE_ROOT)" "$$file" "$(PDF_DIR)/$${basename}.pdf" || exit $$?; \
	done

pdfs: $(PDF_DIR)
	@echo "📄 Compiling weekly learning sheets to PDF..."
	@for file in $(LEARNING_SHEETS); do \
		dir=$$(dirname "$$file"); \
		basename=$$(basename "$$file" .typ); \
		week=$$(basename "$$dir"); \
		echo "  → $$file"; \
		$(TYPST) compile --root "$(COURSE_SOURCE_ROOT)" "$$file" "$(PDF_DIR)/$${week}-$${basename}.pdf" || exit $$?; \
	done

styles: $(SITE_DIR)
	@echo "🎨 Copying styles..."
	cp .github/templates/styles.css $(SITE_DIR)/styles.css

assets: $(ASSET_DIR) $(FIG_MAIN_SRC)
	@echo "🖼️  Copying static assets..."
	cp $(FIG_MAIN_SRC) $(ASSET_DIR)/fig-main.svg

pages: course-pdfs pdfs styles assets
	@echo "🏠 Rendering HTML pages & viewers..."
	@python3 scripts/render_site.py \
		--templates .github/templates \
		--course-root "$(COURSE_SOURCE_ROOT)" \
		--site-dir "$(SITE_DIR)"
	@python3 scripts/publish_tutor_skill.py "$(TUTOR_SKILL_SRC)" "$(SITE_DIR)/student-guide.html"

check-site:
	@python3 scripts/check_public_site_artifacts.py "$(SITE_DIR)"

serve: build
	@echo "🌐 Starting local server at http://localhost:$(SERVE_PORT)"
	@echo "   Press Ctrl+C to stop"
	@cd $(SITE_DIR) && python3 ../scripts/serve_nocache.py $(SERVE_PORT)

serve-only:
	@echo "🌐 Starting local server at http://localhost:$(SERVE_PORT)"
	@echo "   Press Ctrl+C to stop"
	@cd $(SITE_DIR) && python3 ../scripts/serve_nocache.py $(SERVE_PORT)

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf $(SITE_DIR)

help:
	@echo "AMAT 3090 Public Site Shell"
	@echo "  make build COURSE_SOURCE_DIR=tests/fixtures/course"
	@echo "  make build COURSE_SOURCE_DIR=vendor/course-source"
	@echo "  make serve"
	@echo "  make clean"
