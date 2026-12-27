/-
Copyright (c) 2026 Denise M. Case. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Denise M. Case
-/
module

public import SE.IdentityOps

set_option autoImplicit false

/-!
# Finite Status Tests

`statusCheck` gives each of its four answers, and the answer carries back to
`status` by the correctness theorem.
-/

namespace SETest.IdentityOps

open SE.Persistence SE.IdentityOps

example : statusCheck [(0, 1), (1, 2)] [(2, 3)] 0 2 = Status.required := by decide
example : statusCheck [(0, 1), (1, 2)] [(2, 3)] 0 3 = Status.forbidden := by decide
example : statusCheck [(0, 1), (1, 2)] [(2, 3)] 0 4 = Status.undetermined := by decide
example : statusCheck [(0, 1), (1, 2)] [(0, 2)] 3 4 = Status.inconsistent := by decide

example : status (Listed [(0, 1), (1, 2)]) (Listed [(2, 3)]) 0 3 = Status.forbidden := by
  rw [← statusCheck_eq_status]
  decide

end SETest.IdentityOps
