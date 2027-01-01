CC = gcc
CFLAGS = -std=c89 -pedantic-errors -Werror=implicit-function-declaration -O0
LDFLAGS = -lm
PROGRAM = claro
ifeq ($(OS),Windows_NT)
PROGRAM = claro.exe
LDFLAGS += -Wl,--stack,16777216
endif

.PHONY: all test check fmt clean package-linux-x64 package-windows-x64
all: $(PROGRAM)

$(PROGRAM): src/claro.c
	$(CC) $(CFLAGS) -o $@ src/claro.c $(LDFLAGS)

test: $(PROGRAM)
	./$(PROGRAM) test

check: $(PROGRAM)
	./$(PROGRAM) check examples/quiz.claro
	./$(PROGRAM) check lessons/01_hello.claro
	./$(PROGRAM) check lessons/03_variables.claro
	./$(PROGRAM) check lessons/08_functions.claro

fmt: $(PROGRAM)
	./$(PROGRAM) fmt tests/22_fmt_input.claro

clean:
	rm -f $(PROGRAM)
# Explicit distribution builds; never relabel a host executable.
PYTHON ?= python3
DIST ?= dist
package-linux-x64:
	$(PYTHON) tools/build_distribution.py --target linux-x86_64 --output "$(DIST)"

package-windows-x64:
	$(PYTHON) tools/build_distribution.py --target windows-x86_64 --output "$(DIST)"
