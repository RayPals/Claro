# Claro First Hour

This is a simple first-hour lesson path for new learners. Keep each lesson short. Let the learner run the program after every change.

Use the same short forms throughout this guide. See [the syntax rules](SYNTAX.md)
for a small reference; older forms are kept in [compatibility syntax](COMPATIBILITY.md).

## 1. Say hello

```claro
SAY "Hello!"
```

## 2. Ask a question

```claro
ASK "What is your name?" name
SAY "Hello " + name
```

## 3. Store a variable

```claro
SET score 0
SAY score
```

## 4. Do simple math

```claro
SET score 0
SET score score + 1
SAY score
```

This prints `1`. Try changing `score + 1` to `score + 2` and predict the result.

If you write `SAY 2 +`, add a value after `+`. If you write `SAY 2 3`, put
an operator between the numbers. Both repairs can give you `SAY 2 + 3`,
which prints `5`. Match each `(` with a `)`, as in `SAY (2 + 3) * 4`.

Why can `0.1 + 0.2` print `0.3` but fail an equality test? Try the
[decimal lesson](DECIMALS.md) to compare prices and measurements.

## 5. Make a decision

```claro
ASK "What is 2 + 2?" answer

IF answer = 4
    SAY "Correct!"
ELSE
    SAY "The answer is 4."
END
```

Simple number-looking input can compare naturally with numbers.

## 6. Repeat something

```claro
DO 3 TIMES
    SAY "Practice helps"
END
```

You should see `Practice helps` three times. Change `3` to `2` and run it again.
If you forget `END`, Claro points to the `DO` line before running the file.
Put `END` on its own line after the last command you want to repeat.

## 7. Use a list

```claro
SET items LIST
ADD "milk" TO items
ADD "bread" TO items

FOR EACH item IN items
    SAY item
END
```

## 8. Teach a function

```claro
TEACH add a b
    RETURN a + b
END

DO add 2 3
SAY RESULT
```

Expected output:

```text
5
```

## 9. Save and load text

```claro
WRITE FILE "note.txt" WITH "Hello"
READ FILE "note.txt" AS text
SAY text
```

## 10. Build a tiny quiz

Try `examples/quiz.claro`.
