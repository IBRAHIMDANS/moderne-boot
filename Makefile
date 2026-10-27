PYTHON ?= python3
VERSION := $(shell sed -n 's/__version__ = "\(.*\)"/\1/p' src/moderne_boot/__init__.py)
DATA := src/moderne_boot/data
DIST := dist
EXPORT ?= $(HOME)/moderne-boot-dist
RUN := PYTHONPATH=src $(PYTHON) -m moderne_boot

.PHONY: all assets test bin deb tarball dist export previews clean

all: dist

$(DATA)/.built: $(shell find tools/build_assets themes -type f -not -path "*/__pycache__/*")
	$(PYTHON) tools/build_assets $(DATA)
	touch $@

$(DATA)/previews: $(shell find docs/screenshots -type f)
	mkdir -p $@
	cp -r docs/screenshots/. $@/
	touch $@

assets: $(DATA)/.built $(DATA)/previews

test: assets
	$(PYTHON) -m unittest discover -s tests

bin: assets
	PYTHONPATH=src $(PYTHON) -c "from moderne_boot import bundle; bundle.build(\"$(DIST)/moderne-boot\")"

deb: bin
	packaging/build-deb.sh $(DIST)

tarball:
	mkdir -p $(DIST)
	git archive --format=tar.gz --prefix=moderne-boot-$(VERSION)/ -o $(DIST)/moderne-boot-$(VERSION).tar.gz HEAD

dist: bin deb tarball export

export:
	mkdir -p $(EXPORT)
	cp $(DIST)/moderne-boot $(DIST)/moderne-boot_$(VERSION)_all.deb $(DIST)/moderne-boot-$(VERSION).tar.gz $(EXPORT)/
	@echo "Copied to $(EXPORT)"

previews: assets
	tools/make-previews.sh

clean:
	rm -f $(DIST)/moderne-boot $(DIST)/*.deb $(DIST)/*.tar.gz
