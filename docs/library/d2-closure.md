# D2 closure (synthetic-data decision)

Status: CLOSED as **NO-GO on available synthetic data**. NOT VALIDATED on real traces.

## Question
Can routing/escalation policy (S2/S3 over S1) improve or hold accuracy without unacceptable p95 latency?

## Gate
Accept only if `delta_acc >= 0` and `p95 <= 1.20 * p95_S1`.

## Evidence (synthetic)
- Taskset: `docs/cycle-0/metrics/tasksets/d2_taskset_v1.jsonl` (canonical). H4/Track B synthetic result sets.
- Recomputed: 0/126 configurations pass the combined gate.
- S2: fails p95 (well above 1.20x S1 in tested scenarios).
- S3 default-like configs: p95 can improve vs S2 but accuracy drops (large points loss); the 30 configs that pass accuracy-only fail p95 (~1.72-1.76x).
- Selective escalation (simple rule: escalate when S1 output long/high-cost proxy) kept token p95 but lost ~0.05-0.10 percentage points accuracy in tested synthetic scenarios (no gate pass).

## What is closed
- Decision for current synthetic evidence: do not adopt S2/S3 as default. NO-GO on synthetic gate.

## What is not closed
- Real-trace validation (real workloads, real verifier cost, real failure modes).
- Any claim of production improvement.
- Selective policy family is not exhausted; only a simple rule was tested on synthetic data.

## Condition to reopen/close for real
Run the same gate on real traces with frozen policy, measured end-to-end latency (including verification), and report accuracy/p95 deltas with acceptance/rejection.
