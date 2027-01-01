# Language correctness — review baseline d69c360

- Division by zero (`SAY 1 / 0`): fixed in baseline; see tools/validate_division.py.
- Critical: missing block ending. Strict C89 reproduction below: check exited 1 at line 1; typecheck exited 0; run printed Hi three times and exited 0. All should reject before execution.

```claro
DO 2 TIMES
    SAY "Hi"
```

Local fix v2026.12.13.085243: execution previously treated a failed block search
as a usable loop boundary. Shared validation now rejects the example in all
three modes at line 1 (exit 1, no `Hi`). `tools/validate_block_endings.py`
covers missing and repaired endings, nesting, compatibility and import errors.
It also exercises indented `UNTIL YES`, previously read as the variable `NTIL`.

The full gate exposed a missing `END` in `typecheck_object_field_typed_good.claro`.
The baseline checker rejected that fixture while typecheck passed. Restored the
class ending without changing the typed assignment or its expected result.

The recursion guard used unsupported `ENDTEACH` and tried to catch an error
while requiring a failing exit. Use `END` and an uncaught recursive `CALL`;
require exit 1 and the unchanged 256-call diagnostic.

## Function arguments — v2026.12.13.085850

```claro
TEACH add a b
    RETURN a + b
END
DO add 2
```

Before: `check` and `run` exited 0; `typecheck` already rejected line 4.
The runtime supplied NONE for missing arguments and ignored extras. All three
now reject this call at line 4. Repair: `DO add 2 3`, then `SAY RESULT` prints 5.
`tools/validate_function_arity.py` tests exact diagnostics, no body output,
forward calls, recovery, quoted commas and both call spellings. Method counts
are enforced by the runtime and type checker; `check` does not infer object types.

## Shared expression syntax — v2026.12.13.090507

Before: `SAY 2 +`, `SAY (2 + 3` and `SAY 2 3` passed both checkers but
failed at runtime. `SAY "unfinished` passed typecheck. `SAY 2 + *` actually
printed `2*`. All now fail at the source line in all three modes.

`tools/validate_expression_syntax.py` checks syntax without looking up values
or evaluating arithmetic. It covers SAY, ordinary SET, IF, DO ... TIMES and
UNTIL. The runtime checks these before executing the file, except in TEACH
and TRY bodies, where errors remain catchable at their original line. Both
checkers inspect those bodies. A zero divisor is still a runtime error.
The syntax checker now registers `score`, not `score AS NUMBER`, after an
annotated SET. This pass does not extend preflight to field assignments,
RETURN, call arguments or every command-specific expression.

## Variable spelling — v2026.12.13.091100

```claro
SET score 5
SAY scroe
```

Before: `check` suggested `score` at line 2, `run` reported the unknown name
without a hint, and `typecheck` exited 0. Runtime and checker now share a
nearest-name search. Both reject line 2 with `Did you mean "score"?`.
`SAY score` prints 5. No automatic substitutions; tied names get no hint.
`tools/validate_variable_hints.py` also checks the file, line and caught error
inside an imported function. Typecheck does not perform this name check.

## Function scope — v2026.12.13.172910

`SET score 99` / `TEACH show score` / `SAY score` / `END` / `DO show 5` /
`SAY score` printed 5 twice. The old setter treated the first binding in an
empty frame as global. A fresh local binding now hides the global. The same
program prints 5 then 99. The checker drops function names introduced as
parameters or locals at the matching end. `tools/validate_function_scope.py`
exercises recursive calls, typed shadowing, method field writeback, error
unwinding, text returns, zero-argument locals and intentional global updates.

Separate findings: `SET temp "text"` is mistaken for a type annotation;
`check` reports a valid `SAY box.score` as unknown even though typecheck and
run succeed. Typecheck still does not generally diagnose unknown names.

## Decimal comparisons — v2026.12.13.130010

On the strict C89 Linux build, `SAY 0.1 + 0.2` printed `0.3`, but comparing
that sum to `0.3` gave `NO` for `=` and `IS`, `YES` for `!=` and `>`.
Even the printed difference was `0`. `num_to_string` formats display output;
`value_compare` compares the stored numbers. Retain exact numeric equality.
No parser, comparison, or formatting change. No native Windows claim.

`tools/validate_decimal_comparisons.py` runs the examples in `docs/DECIMALS.md`
through check, typecheck and run. Whole cents distinguish a one-cent difference;
explicit bounds accept both endpoints and reject readings on either side.

## Block diagnostics — v2027.01.01.151304

On 068e4fe, the two-ELSE example in docs/ERRORS.md printed both 2 and 3;
a second CATCH also passed. Track the first branch on each open IF or TRY.
Check, typecheck and run now flag the duplicate before any output, naming
the first branch line. Misplaced branches and wrong or extra endings now
suggest repairs. See tools/validate_block_endings.py and tests/error_examples.json.

## Quoted values and expressions — v2027.01.01.151628

After the block fix, `SET temp "number"` followed by `SAY temp` printed 0
and typecheck treated the literal as an incomplete declaration. Preserve the
opening quote before interpreting type words in short SET. All nine type words
are covered in tools/validate_expression_syntax.py, including case and spacing.

Both checkers accepted `ADD 2 + TO items` and `RETURN x +` in a function.
They now validate the item and return expressions without evaluating them.
`ADD (2 + 3 TO items` used to do nothing; it now reports the missing `)`.
When TRY caught a failed ADD, an empty list grew to one item. Do not append
on evaluation errors. The regression checks the line and unchanged count.

## Golden runner — v2027.01.01.152503

The old runner silently skipped unpaired scripts, passed empty suites and leaked
64 bytes on an isolated 01_hello run. The updated runner reports counts, frees
the runtime after each fixture and passes that isolated leak check. The new
44_language_correctness fixture covers quoted text and failed list additions.

Open Linux memory findings: `python3 tools/validate_test_runner.py --sanitize`
returned 1. All 52 outputs matched in normal mode. LeakSanitizer reported
9,596 bytes in 147 allocations across 15 isolated fixtures. These are observed
paths, not necessarily distinct causes. Reproduce before changing ownership.

Fixture | Bytes | Allocations
--- | ---: | ---:
`02_collections` | 492 | 7
`05_quotes_everywhere` | 518 | 7
`13_raise` | 5 | 1
`15_for_each_map` | 980 | 18
`17_stdlib_text` | 411 | 7
`19_stdlib_math_random_csv` | 2097 | 24
`20_csv_quotes` | 2939 | 34
`28_text_list_helpers` | 408 | 4
`32_text_polish` | 76 | 8
`35_type_hardening` | 514 | 10
`37_object_field_types` | 7 | 1
`38_network_mock` | 73 | 4
`39_http_save` | 38 | 2
`41_stdlib_path` | 116 | 7
`42_stdlib_collections` | 922 | 13

## Pilot recovery — v2027.01.01.153919

`PRNT "Hello!"` in the optional exercise previously gave the SAY hint only
in check. Typecheck reported success and run gave no repair. The three modes
now share the command hint. Runtime failures remain catchable. Experimental
SDL examples now report unavailable support rather than a false SAY hint.
The pilot tests keyboard input over pipes, not assistive technology or human
comprehension. No observations or participant results were generated.
