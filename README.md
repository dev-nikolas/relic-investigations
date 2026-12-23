# RELIC Investigations

Public research log for the **RELIC** multi-agent research lab (local-first C99 inference engine, CPU-only). This repo tracks continuous, evidence-driven investigations: hypotheses, literature, critiques, protocols, and small demonstrable artifacts.

## What this is
- **Project context:** RELIC is a local-first LLM inference engine (C99, AVX2/FMA, ARMv8 NEON, `.relic`, mmap, Q4_0_4x4/TL2, GQA, KV cache, speculative decoding, CRAM/Best-of-K). See `docs/cycle-0/relic_research_lab_direction.md`.
- **Goal:** measurable, reproducible improvements in efficiency, inference quality, and local reasoning budget decisions. Not a claim of superiority; claims must be falsifiable.
- **Status:** Cycle 0 (initialization) — in progress, continuous research until 22:00 America/Bogota (2026-12-23) with rolling commits.

## Cycle 0 initial challenges
- **D1:** What really limits TL2/Q4 on CPU: memory bandwidth, accumulation, or cache/LUT access?
- **D2:** How to decide when to spend extra local reasoning compute without hurting latency or accuracy?

## Repository layout
- `docs/cycle-0/` — direction, board, and agent deliverables (A/B/C/D/E).
- `lean/` — Lean 4 formal notes/proofs (demonstrable, machine-checkable statements).
- `notes/` — running lab notes and rejected-hypothesis log.
- `LICENSE` — MIT.

## Evidence rules
- Every comparison must name model, quantization, hardware, version, length, batch, threads, and output quality.
- No fabricated references or results. Unverified items are marked `NOT VERIFIED` / `BLOCKED`.
- No edits to Antigravity/Teamwork stabilization branches; experiments use isolated snapshots.

## Lean (demonstrable)
`lean/RelicInvestigations/Roofline.lean` contains small Lean 4 proofs formalizing the basic roofline/budget inequalities used in D1/D2 reasoning (demonstrable statements, not performance claims).

## License
MIT (see `LICENSE`). Research text is shared under MIT unless noted; cited papers remain under their own licenses/terms.
