DESIGN ?= design
KICAD ?= $(HOME)/Applications/KiCad
KPY := $(KICAD)/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
PYTHON ?= $(HOME)/.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python3
PCB := $(DESIGN)/rv3032_xiao
export PATH := $(HOME)/bin:$(PATH)

.PHONY: setup open check previews pcbway candidate extract
setup:
	"$(PYTHON)" -m venv .venv
	.venv/bin/python -m pip install --only-binary=:all: -r scripts/requirements.txt
	.venv/bin/python -m pip check
	kicad-cli version

open:
	@if test -f "$(PCB).kicad_pro"; then open -a "$(KICAD)/KiCad.app" "$(PCB).kicad_pro"; \
	else open -a "$(KICAD)/PCB Editor.app" "$(PCB).kicad_pcb"; fi

check previews pcbway:
	.venv/bin/python scripts/pcb.py $@ --design "$(DESIGN)"

candidate:
	"$(KPY)" -I -B scripts/candidate.py "$(EDIT)"

extract:
	"$(KPY)" -I -B scripts/extract.py
