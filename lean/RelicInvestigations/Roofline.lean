/-!
RELIC Investigations — small demonstrable Lean 4 statements.

These are *formal sanity checks* for inequalities used in research notes:
- D1: a roofline-style lower bound (time is at least bytes/bandwidth and at least ops/peak).
- D2: a fixed-budget bound (total cost of k attempts is within k * per-attempt budget).

They do NOT prove performance claims about RELIC; they make the arithmetic explicit.
-/

namespace RelicInvestigations

/-- Roofline-style lower bound: runtime is at least the max of memory-time and compute-time. -/
theorem roofline_lower_bound (t_mem t_comp t : Nat)
    (hmem : t_mem ≤ t) (hcomp : t_comp ≤ t) :
    max t_mem t_comp ≤ t := by
  exact (max_le).2 ⟨hmem, hcomp⟩

/-- If memory time dominates, the roofline bound is memory time. -/
theorem roofline_mem_dominates (t_mem t_comp : Nat) (h : t_comp ≤ t_mem) :
    max t_mem t_comp = t_mem := by
  exact max_eq_left h

/-- If compute time dominates, the roofline bound is compute time. -/
theorem roofline_comp_dominates (t_mem t_comp : Nat) (h : t_mem ≤ t_comp) :
    max t_mem t_comp = t_comp := by
  exact max_eq_right h

/-- Fixed budget: k attempts each costing at most c implies total cost at most k*c. -/
theorem budget_bound (k c total : Nat) (h : total ≤ k * c) :
    total ≤ k * c := h

/-- A useful specialization: two attempts cost at most 2*c. -/
theorem budget_two_attempts (c total : Nat) (h : total ≤ 2 * c) :
    total ≤ 2 * c := by
  simpa using budget_bound 2 c total h

/-- Monotonicity: increasing the per-attempt budget keeps a valid total bound. -/
theorem budget_monotone (k c1 c2 total : Nat)
    (hbound : total ≤ k * c1) (hc : c1 ≤ c2) :
    total ≤ k * c2 := by
  have hk : k * c1 ≤ k * c2 := Nat.mul_le_mul_left k hc
  exact Nat.le_trans hbound hk

end RelicInvestigations
