# One command reproduces the paper. Each stage writes only its own outputs.
PY ?= python3
.PHONY: all validate run-scored run-dryrun experiments analysis figures paper check clean
all: validate experiments analysis figures paper
validate:    ; $(PY) experiments/validate.py
run-scored:  ; $(PY) experiments/run.py --guard && $(PY) experiments/run.py --scored --all   # D4 guard first; evaluation stage
run-dryrun:  ; $(PY) experiments/run.py --dry-run   # calibration days only -> results/pilot/dryrun/
experiments: ; $(PY) experiments/run.py
analysis:    ; $(PY) analysis/analyse.py      # writes tables and paper/numbers.tex
figures:     ; for f in figures/scripts/*.py; do [ -e "$$f" ] && $(PY) "$$f"; done; true
paper:       ; cd paper && latexmk -pdf -interaction=nonstopmode main.tex
check:       ; python3 $${CANLABS_OS:-$$HOME/.claude/plugins/canlabs-research-os}/tools/labcheck.py .
clean:       ; cd paper && latexmk -C
