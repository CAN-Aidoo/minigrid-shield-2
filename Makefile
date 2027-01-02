# One command reproduces the paper. Each stage writes only its own outputs.
PY ?= python3
.PHONY: all revalidate run-scored run-dryrun experiments analysis figures paper check clean
# `make all` rebuilds every number, table, figure and the PDF from the stored scored results (results/raw/).
# Re-running the scored experiments takes days on 2 cores: use `make experiments` (resumable; finished cells are skipped).
all: analysis figures paper
# revalidate OVERWRITES results/validation.json (the frozen records are in git and in results/heldout_prep/);
# V12(c) depends on wall time, so a rerun can fail it. Not part of `all`.
revalidate:  ; $(PY) experiments/validate.py
run-scored:  ; $(PY) experiments/run.py --guard && $(PY) experiments/run.py --scored --all   # D4 guard first; evaluation stage
run-dryrun:  ; $(PY) experiments/run.py --dry-run   # calibration days only -> results/pilot/dryrun/
experiments: ; $(PY) experiments/run.py --guard && $(PY) experiments/run.py --scored --all && MGS2_HELDOUT_UNLOCK_POST_G2=1 $(PY) experiments/run.py --scored --stage heldout --all   # held-out stage needs G2 approved in .lab/gates.json
analysis:    ; $(PY) analysis/analyse.py      # writes tables and paper/numbers.tex
figures:     ; for f in figures/scripts/*.py; do [ -e "$$f" ] && $(PY) "$$f"; done; true
paper:       ; cd paper && latexmk -pdf -interaction=nonstopmode main.tex
check:       ; python3 $${CANLABS_OS:-$$HOME/.claude/plugins/canlabs-research-os}/tools/labcheck.py .
clean:       ; cd paper && latexmk -C
