# Evidence-consistency diagnostic for AUTOMAT-0067

This is a limited Harbor integration diagnostic. Its reward measures evidence consistency, and does not establish successful scientific reproduction or eligibility for benchmark curation. Read the original AutoMat claim at `/app/agent_view/claim.txt`; this diagnostic does not replace that scientific objective.

Analyze `/app/agent_view/assets/input_data/W-32.dat`. The first line is a comment; subsequent whitespace-delimited rows contain strain in column 2 and stress in GPa in column 3 (1-based). Fit an ordinary least-squares line with an intercept on the first **20** rows. Construct the reference's 0.2% offset line as `slope * (strain - 0.002)`, without adding the fitted intercept. Find the first nonnegative-to-negative crossing of `stress - offset_stress` whose left zero-based index is at least 19, and linearly interpolate strain and stress between the bracketing rows.

Write `/app/output/analysis.py`, an executable Python analysis; `report.md`, explaining the method, discrepancy from the approximate 0.30 GPa claim, and why the scientific verdict remains uncalibrated; `curve.csv`, with exactly `strain,stress_gpa,offset_stress_gpa` columns for every input row; and `result.json` with:

`schema_version` (1), `claim_id` (`AUTOMAT-0067`), `source_sha256` (SHA-256 of original input bytes), `row_count`, `elastic_fit_points` (20), `elastic_slope_gpa`, `elastic_intercept_gpa`, `offset_strain` (0.002), `crossing_left_index`, `yield_strain`, `yield_stress_gpa`, `claim_target_gpa` (0.30), `difference_from_claim_gpa`, and `scientific_claim_verdict` (`uncalibrated`).

The first-crossing interpolation convention and machine-readable outputs are explicit additions for this diagnostic. The original plot-only reference does not specify a numerical extraction rule or scientific acceptance tolerance. Report your computed result even if it differs from the claim. No fresh MD simulation is requested in this diagnostic.
