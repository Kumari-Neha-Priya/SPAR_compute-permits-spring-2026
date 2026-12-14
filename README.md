# Compute Permits for Frontier AI Safety: Spring 2026 Simulations

This repository contains the simulation code behind the revised tables and figures in the SPAR Spring 2026 report *Market-Based Compute Permits for Frontier AI Safety*, revised 6 December 2026.

It covers two models:

- **Enforcement:** a one-period permit market with imperfect monitoring. It gives permit prices, compute and evasion across caps, fines and audit rates, and the exact minimum fine and audit rate for full compliance (Sections 3.3–3.5 of the report).
- **Banking:** a lab choosing when to use its permits under no banking, unlimited banking, decay and a withdrawal limit (Section 3.2 of the report).

## Repository structure

- `src/`: model code, parameters and figure code
- `scripts/`: reproduction and validation commands
- `notebooks/`: enforcement (04) and banking (05) analyses
- `outputs/tables/`: result tables (E: enforcement; B: banking)
- `outputs/figures/`: report figures (F5–F7: enforcement; B_F1–B_F4: banking)
- `tests/`: regression tests
- `docs/`: correction note listing the findings that changed from the May 2026 version
- `validation/`: record of the latest validation run

## Run the analyses

From the repository root:

```bash
python -m pip install -r requirements.txt
python scripts/validate_research.py
```

This regenerates every table and figure, runs the tests and notebooks, and writes the record to `validation/validation_output.txt`. To run the parts separately:

```bash
python scripts/reproduce_corrected.py
python -m pytest -q
python scripts/verify_notebooks.py
```

The models use stylized parameters. They do not estimate actual AI lab behavior.
