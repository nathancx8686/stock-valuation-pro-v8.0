# STEPS 1-4 PIPELINE ORCHESTRATOR
# Claude Code Execution Entry Point
# Version: v9.0
# Replaces: v8.0 step-1-4-qualitative.md (single-file approach)

---

## Architecture

v8.0 Problem: Single call consuming 8 JSON files → Token overload → Format degradation (tables degrade to prose)
v9.0 Solution: 3 serial Micro-Skills, max 3 files per call, mandatory HANDOFF_JSON context passing

Pipeline Structure:
  Micro-A (Step 1+2) → HANDOFF_JSON_A → Micro-B (Step 3) → HANDOFF_JSON_B → Micro-C (Step 4)

---

## EXECUTION SEQUENCE

### Pre-flight: Verify Required Files

Before starting the pipeline, verify these files exist:
  - cache/{TICKER}/profile.json
  - cache/{TICKER}/revenue_product_segments.json
  - cache/{TICKER}/revenue_geo_segments.json
  - cache/{TICKER}/key_metrics_annual.json
  - cache/{TICKER}/financial_growth.json
  - cache/{TICKER}/grades_consensus.json
  - cache/moat_benchmark.json

If any file is missing → execute Step 0 data prep first.

---

## CALL 1 OF 3 — MICRO-SKILL A (Steps 1+2)

Rule file: executors/step-1-2-micro-skill-A.md

Data inputs (3 files only):
  1. cache/{TICKER}/profile.json
  2. cache/{TICKER}/revenue_product_segments.json
  3. cache/{TICKER}/revenue_geo_segments.json

Produces: Step 1 Business Profile table + Step 2 Revenue tables (2A/2B/2C) + HANDOFF_JSON

### Success Criteria:
  - Step 1 Business Profile table (6 rows)
  - Step 2A Product segment table with CAGR + Stability Score
  - Step 2B Geographic table with Flags
  - Step 2C Concentration risk table
  - HANDOFF_JSON block with 8 fields
  - [MICRO-A COMPLETE] marker

### Failure Recovery:
  If output contains prose instead of tables → re-invoke citing LOCK-A4 violation.

---

## CALL 2 OF 3 — MICRO-SKILL B (Step 3)

Rule file: executors/step-3-micro-skill-B.md

Data inputs (2 files + 1 JSON):
  1. cache/{TICKER}/key_metrics_annual.json
  2. cache/moat_benchmark.json
  3. HANDOFF_JSON from Micro-A output

Produces: 5-dimension Moat Matrix table + HANDOFF_JSON_B

### Success Criteria:
  - 5 dimensions with Logic Gate reasoning (Gate 1-4 each)
  - No progress bars, visual meters, or emoji score displays
  - "Why NOT 2" and "Why NOT 0" columns populated for every score
  - Peer Benchmark Comparison table
  - HANDOFF_JSON_B with moat_breakdown (5 items)
  - [MICRO-B COMPLETE] marker

### Failure Recovery:
  If any dimension lacks Logic Gate → re-invoke requesting Gate-1 through Gate-4 for that dimension.

---

## CALL 3 OF 3 — MICRO-SKILL C (Step 4)

Rule file: executors/step-4-micro-skill-C.md

Data inputs (2 files + 2 JSON blocks):
  1. cache/{TICKER}/financial_growth.json
  2. cache/{TICKER}/grades_consensus.json
  3. HANDOFF_JSON from Micro-A
  4. HANDOFF_JSON_B from Micro-B

Produces: 3 Pros + 3 Cons with 3-Part Chain + Pre-Flight Check + PIPELINE_SUMMARY

### Success Criteria:
  - Exactly 3 Pros + 3 Cons (no more, no less)
  - Each has complete 3-Part Chain (Evidence + Peer Comparison + Financial Transmission)
  - Financial Transmission includes specific numbers (bps / $ / % / multiple)
  - Peer Comparison names specific companies (not "industry average")
  - Pre-Flight Check table (6 rows)
  - PIPELINE_SUMMARY JSON
  - [MICRO-C COMPLETE — PIPELINE STEPS 1-4 FINISHED] marker

### Failure Recovery:
  If Financial Transmission lacks numbers → re-invoke requesting quantified impact for that item.

---

## PIPELINE ERROR HANDLING

| Error Type | Detection | Resolution |
| :--- | :--- | :--- |
| Format degradation (table→prose) | >3 lines of continuous prose in output | Cite violated LOCK rule, request regeneration |
| HANDOFF_JSON missing | No JSON block at end of output | Request HANDOFF_JSON per rule file format |
| Score without evidence | Score cell has no metric citation | Request specific metric source |
| Unnamed peer | "vs peers" without company name | Request specific peer ticker |
| Exceeded file limit | Called a FORBIDDEN file | Stop and re-invoke with FORBIDDEN INPUTS reminder |

---

## FILE MAPPING (v8.0 → v9.0)

| v8.0 File | v9.0 Replacement | Change |
| :--- | :--- | :--- |
| executors/step-1-4-qualitative.md (single) | step-1-2-micro-skill-A.md | Steps 1+2 only, 3 file inputs |
| (same) | step-3-micro-skill-B.md | Step 3 only, 2 files + JSON |
| (same) | step-4-micro-skill-C.md | Step 4 only, 2 files + JSON |
| (none) | steps-1-4-pipeline-orchestrator.md | This file — dispatch controller |

---

## Claude Code Execution Model

In Claude Code, the pipeline runs as a single continuous flow:
  1. Read Micro-A rule file + 3 data files → execute Steps 1+2 → capture HANDOFF_JSON
  2. Read Micro-B rule file + 2 data files + HANDOFF_JSON → execute Step 3 → capture HANDOFF_JSON_B
  3. Read Micro-C rule file + 2 data files + both HANDOFFs → execute Step 4 → capture PIPELINE_SUMMARY

The HANDOFF_JSON structures are carried in context between steps.
No manual copy-paste needed — Claude Code manages the context flow automatically.

---

*Version: v9.0 | Replaces v8.0 single-file approach*
*Core improvement: 3-Micro Pipeline, max 3 files per call, format degradation risk reduced from ~60% to <10%*
