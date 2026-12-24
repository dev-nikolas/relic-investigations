# Knowledge Library

This folder gathers the current knowledge from the RELIC CPU-local research work in one place. It is meant to be the readable entry point for what was tried, what was measured, what is still unproven, and why each change was committed.

## What this library contains

- [`findings.md`](findings.md) — consolidated findings, with status labels.
- [`evidence.md`](evidence.md) — index of evidence artifacts and what each one proves (and does not prove).
- [`progress-log.md`](progress-log.md) — progress record with the reason for each commit.
- [`repro.md`](repro.md) — how to reproduce the local measurements that exist so far.

## Status labels

- **VERIFIED (local):** executed on this machine with a saved log/artifact.
- **SYNTHETIC / REPLAY:** executed, but using synthetic or simulated data; not a real RELIC workload.
- **BLOCKED / NOT VERIFIED:** not executed on the required real target, or missing required evidence.

## Ground rules

- No claim is promoted without a reproducible command/log.
- Synthetic results are never presented as real hardware/model results.
- Every commit should add a progress note and the reason for the change.
