# Simple Functions

Claro teaches functions with plain words.

Preferred beginner style:

```claro
TEACH greet name
    SAY "Hello " + name
END

DO greet "Jon"
```

`TEACH` defines an action. `DO` runs it. `END` closes the definition.
This prints `Hello Jon`. Try replacing `"Jon"` with your name.

`greet` has one space to fill: `name`. The value you give it is called an
**argument**. If you write `DO greet` without a name, Claro points to that
line and asks for the missing argument. Give it exactly one value, such as
`DO greet "Ada Lovelace"`. The words inside the quotes count as one value.

## When two names match

Try `SET name "Ada"` before the `TEACH` example. After `DO greet "Jon"`,
add `SAY name`. You get `Hello Jon` and then `Ada`. The `name` in `greet`
is a **parameter**: it belongs to that call, not to the whole program.

New variables created inside a function disappear when the call ends.
If you use `SET` on an existing outside variable that isn't a parameter,
the function can still change it. To send a value back explicitly, use
`RETURN` inside the function and read `RESULT` after the call.

Older programs are still supported; see [compatibility syntax](COMPATIBILITY.md)
only when reading one.
