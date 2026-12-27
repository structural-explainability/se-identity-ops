/-
Copyright (c) 2026 Denise M. Case. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Denise M. Case
-/
module

public import SE.IdentityOps.Semantics

set_option autoImplicit false

/-!
# Finite Status

SE.IdentityOps.Finite

`statusCheck` computes the status of a pair from finite lists of
same-commitments and distinct-commitments. It gives the same answer as `status`
for every pair of lists, including inconsistent commitments
(`statusCheck_eq_status`).

The checks come from `SE.Persistence.Commitment.Finite`. This module adds the
order in which the four answers are considered, which `status` fixes.

`status` is the specification and is unchanged. This module does not compute
`step` or `run`, and it says nothing about the Python interpreter. Agreement
with Python is tested (SEMANTICS.md, "Correspondence").
-/

namespace SE.IdentityOps

open SE.Persistence

@[expose] public section

variable {C : Type}

-- RR.DEFINES: IDOPS.DEF.STATUS_CHECK
/-- The status of `(x, y)`, computed from listed commitments. -/
def statusCheck [DecidableEq C] (same distinct : List (C × C)) (x y : C) : Status :=
  if consistentCheck same distinct = false then Status.inconsistent
  else if requiredCheck same x y = true then Status.required
  else if forbiddenCheck same distinct x y = true then Status.forbidden
  else Status.undetermined

-- RR.DEFINES: IDOPS.THM.STATUS_CHECK_EQ_STATUS
/-- The computed status is the status of the listed commitments. -/
theorem statusCheck_eq_status [DecidableEq C] (same distinct : List (C × C)) (x y : C) :
    statusCheck same distinct x y = status (Listed same) (Listed distinct) x y := by
  have hc := consistentCheck_eq_true_iff same distinct
  have hr := requiredCheck_eq_true_iff same x y
  have hf := forbiddenCheck_eq_true_iff same distinct x y
  unfold statusCheck status
  by_cases h1 : Consistent (Listed same) (Listed distinct) <;>
    by_cases h2 : Required (Listed same) x y <;>
    by_cases h3 : Forbidden (Listed same) (Listed distinct) x y <;>
    simp_all

-- RR.DEFINES: IDOPS.THM.STATUS_CHECK_EQ_STATUS_OF_MEM_IFF
/--
The computed status is the status under any commitments `P` and `D` whose pairs
are exactly the listed ones.
-/
theorem statusCheck_eq_status_of_mem_iff [DecidableEq C] {P D : C → C → Prop}
    {same distinct : List (C × C)} (hP : ∀ x y, P x y ↔ (x, y) ∈ same)
    (hD : ∀ x y, D x y ↔ (x, y) ∈ distinct) (x y : C) :
    statusCheck same distinct x y = status P D x y := by
  have hP' : P = Listed same := funext fun a => funext fun b => propext (hP a b)
  have hD' : D = Listed distinct := funext fun a => funext fun b => propext (hD a b)
  rw [hP', hD', statusCheck_eq_status]

end

end SE.IdentityOps
