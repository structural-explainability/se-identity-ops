"""Compare the verified Lean status with Python and the exhaustive oracle.

`status-check` is compiled from Lean. It runs `statusCheck`, which is proved to
equal the `status` that the Lean semantics defines. These tests give the same
cases to that program, to the Python `Relation`, and to the enumeration in
`test_oracle.py`. All three stay separate implementations.

Four things can go wrong between a Python program and a Lean answer, and each
has its own test:

- serialization: Lean reads the case that Python wrote;
- input conversion: a `Relation` gives the commitments it was built from;
- execution: the three implementations give the same statuses;
- interpretation: the interpreter reports the status that Lean computes.

Agreement holds for the cases compared. It is not a proof about the Python code,
and it does not show that any commitment is correct.

REQ: Build the program first with `lake build status-check`.
OBS: Without it these tests are skipped, unless REQUIRE_LEAN_STATUS is set.
"""

from collections import Counter
from itertools import product
import os
from pathlib import Path
import random
import subprocess

import pytest

from se_identity_ops import parse, run_program
from se_identity_ops.relation import DistinctPair, Relation, SamePair

from .helpers import write_table
from .test_oracle import assignments_all, oracle_status, set_partitions

Pairs = list[tuple[int, int]]
Case = tuple[int, Pairs, Pairs]

WORDS = {"required", "forbidden", "undetermined", "inconsistent"}


# === Lean Program ===


def lean_program() -> Path:
    """Return the compiled program, or skip the test when it is not built."""
    folder = Path(__file__).parents[1] / ".lake" / "build" / "bin"
    for name in ("status-check", "status-check.exe"):
        if (folder / name).is_file():
            return folder / name
    message = "status-check is not built; run `lake build status-check`"
    if os.environ.get("REQUIRE_LEAN_STATUS"):
        pytest.fail(message)
    pytest.skip(message)


def call_lean(text: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run the program on text, and return the finished process."""
    done = subprocess.run(
        [str(lean_program()), *args],
        input=text.encode(),  # WHY: Text mode would write \r\n on Windows.
        capture_output=True,
        check=False,
        timeout=60,
    )
    return subprocess.CompletedProcess(
        done.args, done.returncode, done.stdout.decode(), done.stderr.decode()
    )


def write_case(case: Case) -> str:
    """Return the line that states a case."""
    size, same, distinct = case
    listed = [",".join(f"{a}-{b}" for a, b in pairs) for pairs in (same, distinct)]
    return f"{size};{listed[0]};{listed[1]}\n"


def lean_statuses(cases: list[Case]) -> list[list[str]]:
    """Return the Lean status of every ordered pair, for each case."""
    done = call_lean("".join(map(write_case, cases)))
    assert done.returncode == 0, done.stderr
    answers = [line.split() for line in done.stdout.splitlines()]
    assert len(answers) == len(cases)
    assert all(len(a) == c[0] ** 2 for a, c in zip(answers, cases, strict=True))
    return answers


# === Python Relation ===


def relation_of(case: Case) -> Relation:
    """Return the Python relation for a case."""
    size, same, distinct = case
    names = tuple(f"i{n}" for n in range(size))
    return Relation(
        names,
        None,
        "",
        tuple(SamePair(names[a], names[b], "judgment", "s", "") for a, b in same),
        tuple(DistinctPair(names[a], names[b], "d", "") for a, b in distinct),
    )


def case_of(relation: Relation) -> Case:
    """Return the listed commitments of a relation, with items as positions.

    An item with a key is listed with the first item that has the same key.
    """
    index = relation.index
    same: Pairs = []
    first: dict[str, int] = {}
    for position, key in enumerate(relation.keys or ()):
        if key:
            same.append((first.setdefault(key, position), position))
    same += [(index[p.first], index[p.second]) for p in relation.same_pairs]
    distinct = [(index[p.first], index[p.second]) for p in relation.distinct_pairs]
    return len(relation.items), same, distinct


def python_statuses(relation: Relation) -> list[str]:
    """Return the Python status of every ordered pair."""
    return [relation.status(x, y) for x, y in product(relation.items, repeat=2)]


# === Cases ===


def cases_ordered_three() -> list[Case]:
    """Return every assignment of none, same, or distinct to the 9 ordered pairs of 3 items.

    These include an item related to itself and a pair stated in both orders.
    """
    pairs = [(x, y) for x in range(3) for y in range(3)]
    return [
        (
            3,
            [p for p, mark in zip(pairs, marks, strict=True) if mark == 1],
            [p for p, mark in zip(pairs, marks, strict=True) if mark == 2],
        )
        for marks in product(range(3), repeat=9)
    ]


def cases_sampled(size: int, count: int) -> list[Case]:
    """Return a fixed pseudo-random sample with repeated and conflicting pairs."""
    generator = random.Random(20261227 + size)

    def draw(most: int) -> Pairs:
        return [
            (generator.randrange(size), generator.randrange(size))
            for _ in range(generator.randint(0, most))
        ]

    return [(size, draw(size), draw(3)) for _ in range(count)]


def all_cases() -> list[Case]:
    """Return the shared cases."""
    return [
        *((size, [], []) for size in (0, 1, 2)),
        *cases_ordered_three(),
        *((4, same, distinct) for same, distinct in assignments_all(4)),
        *cases_sampled(5, 1500),
        *cases_sampled(6, 300),
    ]


# === Serialization ===


def test_lean_reads_the_cases_that_python_writes() -> None:
    """Lean writes back every case exactly as Python stated it."""
    text = "".join(map(write_case, all_cases()))
    done = call_lean(text, "echo")
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == text.splitlines()


@pytest.mark.parametrize(
    "line",
    [
        "",
        "3",
        "3;0-1",
        "3;0-1;;",
        "3;0-3;",
        "3;;0-3",
        "3;0;",
        "3;a-b;",
        "x;;",
        "3;0-1,;",
    ],
)
def test_lean_refuses_a_malformed_case(line: str) -> None:
    """A line that is not a case stops the program and names the line."""
    done = call_lean(f"2;;\n{line}\n2;;\n")
    assert done.returncode == 1
    assert "line 2" in done.stderr
    assert len(done.stdout.splitlines()) == 1


# === Input Conversion ===


def test_a_relation_gives_the_commitments_it_was_built_from() -> None:
    """Pairs keep their order, direction, and repetitions."""
    case: Case = (4, [(1, 0), (1, 0), (2, 2)], [(3, 0)])
    assert case_of(relation_of(case)) == case


def test_a_key_column_gives_same_commitments() -> None:
    """Items with an equal key are listed together, and an empty key lists nothing."""
    keys = ("k", "", "m", "k", "m", "")
    names = tuple("abcdef")
    pair = SamePair("b", "c", "judgment", "s", "")
    relation = Relation(names, keys, "key", (pair,), (DistinctPair("a", "f", "d", ""),))
    case = case_of(relation)
    assert case == (6, [(0, 0), (2, 2), (0, 3), (2, 4), (1, 2)], [(0, 5)])
    assert lean_statuses([case]) == [python_statuses(relation)]


# === Execution ===


def test_lean_python_and_the_oracle_agree() -> None:
    """The three implementations give the same status for every ordered pair."""
    cases = all_cases()
    partitions = {size: set_partitions(size) for size in range(7)}
    seen: Counter[str] = Counter()
    for case, lean in zip(cases, lean_statuses(cases), strict=True):
        size, same, distinct = case
        python = python_statuses(relation_of(case))
        oracle = [
            oracle_status(partitions[size], same, distinct, x, y)
            for x, y in product(range(size), repeat=2)
        ]
        assert lean == python == oracle, case
        seen.update(lean)
    assert set(seen) == WORDS
    assert seen.total() == 1 + 4 + 19683 * 9 + 729 * 16 + 1500 * 25 + 300 * 36


# === Interpretation ===


def test_the_interpreter_reports_the_status_that_lean_computes(tmp_path: Path) -> None:
    """Judgments and status checks in a program give the Lean statuses."""
    digest = write_table(tmp_path, "evidence", ["note"], [["unit test evidence"]])
    names = ("a", "b", "c")
    cases: list[Case] = [(3, same, distinct) for same, distinct in assignments_all(3)]
    seen: set[str] = set()
    for (_, same, distinct), lean in zip(cases, lean_statuses(cases), strict=True):
        judgments = [("same", p) for p in same] + [("distinct", p) for p in distinct]
        lines = [
            f'source s file "evidence.csv" sha256 "{digest}"',
            "carrier c items a b c",
            'regime r on c explicit source s meaning "unit test"',
            *(
                f'judge j{n} {word} {names[a]} {names[b]} under r from s scope "t"'
                for n, (word, (a, b)) in enumerate(judgments)
            ),
        ]
        queries = [(x, y) for x, y in product(range(3), repeat=2) if x != y]
        lines += [
            f"check q{x}{y} status {names[x]} {names[y]} under r" for x, y in queries
        ]
        run = run_program(parse("\n".join(lines) + "\n"), tmp_path)
        for x, y in queries:
            word = run.result(f"q{x}{y}").word
            assert word == lean[3 * x + y], (same, distinct, x, y)
            seen.add(word)
    assert seen == WORDS
