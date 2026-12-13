# Why does Claro print 0.3 but say NO?

Run each example as a separate program. First, predict the second line.

```claro
SET total 0.1 + 0.2
SAY total
SAY total = 0.3
```

Output on the tested build:

```text
0.3
NO
```

The math is right: one tenth plus two tenths is three tenths. The computer
stores numbers in binary. Just as `1/3` repeats in decimal, `0.1` repeats
in binary, so only an approximation fits. Adding the stored values here
gives a number slightly larger than the stored `0.3`.

`SAY` shortens the number for display. `=` compares the stored values, not
the printed digits. Even `SAY total - 0.3` can print `0` because the
difference is so small. Try `SAY 0.25 + 0.5 = 0.75` instead. It prints
`YES` because these fractions fit exactly in binary.

## Money: count whole cents

If you need to know whether you have exactly 30 cents, start with cents.

```claro
SET cents 10 + 20
SAY cents = 30
```

Output:

```text
YES
```

Change `20` to `21`. Now you have 31 cents and the answer is `NO`.
Start with whole cents rather than multiplying an approximate dollar total
by 100 after the calculation.

## Measurements: choose an acceptable range

Suppose a reading should be 0.300 metres, and one millimetre either way
is acceptable. The lowest acceptable reading is 0.299 and the highest
is 0.301. Use `>=` and `<=` to include both endpoints.

```claro
SET reading 0.1 + 0.2
SAY (reading >= 0.299) AND (reading <= 0.301)
SET reading 0.302
SAY (reading >= 0.299) AND (reading <= 0.301)
```

Output:

```text
YES
NO
```

Try `0.299` or `0.301` for the first reading. Both pass. Try `0.298` and
it fails. The range comes from the measurement rule, not a built-in margin
that Claro applies to every comparison.
