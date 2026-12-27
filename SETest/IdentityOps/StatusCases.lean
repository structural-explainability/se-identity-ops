/-
Copyright (c) 2026 Denise M. Case. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Denise M. Case
-/
module

public import SE.IdentityOps

set_option autoImplicit false

/-!
# Status Cases

The `status-check` program. It reads cases from standard input, runs
`statusCheck`, and writes the answers, so that `tests/test_lean_status.py` can
compare them with the Python implementation and the exhaustive oracle.

One case per line: `size;same;distinct`. Items are the numbers below `size`.
A list is empty or has the form `0-1,1-2`.

The answer for a case is one line with the status of every ordered pair, by
first item and then by second item. With the argument `echo`, the program
writes back each case that it read and computes nothing.

A line that does not have this form, or that names an item outside the carrier,
stops the program with exit code 1. No case is skipped.

The reading and writing code here is tested. It is not covered by the
correctness theorem, which is about `statusCheck`.
-/

namespace SETest.IdentityOps

open SE.IdentityOps

public section

/-- A finite carrier and its listed commitments. -/
structure StatusCase where
  /-- Items are the numbers below `size`. -/
  size : Nat
  /-- Listed same-commitments. -/
  same : List (Nat × Nat)
  /-- Listed distinct-commitments. -/
  distinct : List (Nat × Nat)

/-- Read one pair, such as `0-1`, of items below `size`. -/
def readPair (size : Nat) (text : String) : Option (Nat × Nat) :=
  match (text.splitOn "-").map String.toNat? with
  | [some a, some b] => if a < size ∧ b < size then some (a, b) else none
  | _ => none

/-- Read a list of pairs. The empty text is the empty list. -/
def readPairs (size : Nat) (text : String) : Option (List (Nat × Nat)) :=
  if text = "" then some [] else (text.splitOn ",").mapM (readPair size)

/-- Read one case. -/
def readCase (line : String) : Option StatusCase :=
  match line.splitOn ";" with
  | [size, same, distinct] => do
    let size ← size.toNat?
    let same ← readPairs size same
    let distinct ← readPairs size distinct
    return { size, same, distinct }
  | _ => none

/-- Write a list of pairs. -/
def writePairs (pairs : List (Nat × Nat)) : String :=
  ",".intercalate (pairs.map fun p => s!"{p.1}-{p.2}")

/-- Write one case. -/
def writeCase (c : StatusCase) : String :=
  s!"{c.size};{writePairs c.same};{writePairs c.distinct}"

/-- The word for a status, as in the Python interpreter. -/
def statusWord : Status → String
  | .required => "required"
  | .forbidden => "forbidden"
  | .undetermined => "undetermined"
  | .inconsistent => "inconsistent"

/-- The status of every ordered pair of items. -/
def answerCase (c : StatusCase) : String :=
  let items := List.range c.size
  " ".intercalate <| items.flatMap fun x =>
    items.map fun y => statusWord (statusCheck c.same c.distinct x y)

end

end SETest.IdentityOps

open SETest.IdentityOps in
/-- Answer each case on standard input. -/
public def main (args : List String) : IO UInt32 := do
  let answer ← match args with
    | [] => pure answerCase
    | ["echo"] => pure writeCase
    | _ =>
      IO.eprintln "usage: status-check [echo]"
      return 2
  let input ← (← IO.getStdin).readToEnd
  let output ← IO.getStdout
  let lines := input.splitOn "\n"
  let lines := if lines.getLast? = some "" then lines.dropLast else lines
  let mut number := 0
  for line in lines do
    number := number + 1
    match readCase line with
    | some c => output.putStr (answer c ++ "\n")
    | none =>
      IO.eprintln s!"line {number}: not a status case: {line}"
      return 1
  return 0
