# Project Euler

[![check](../../actions/workflows/check.yml/badge.svg)](../../actions/workflows/check.yml)

My answers to [Project Euler](https://projecteuler.net) problems 1–100, each written in both Python and C++.

> [!NOTE]
> **Disclosure:** The setup of this repo was done by [Claude](https://claude.com/claude-code), Anthropic's AI assistant, but the answers are my own.
>
> Claude's setup is this README, the templates, the helper script, and the automated check. My answers are in [`problems`](problems).

## Progress

<!-- progress:start -->
No answers yet.
<!-- progress:end -->

## How it's organized

```
problems/
  001/
    README.md      how I approached the problem
    solution.py
    solution.cpp
templates/         what each new problem folder starts from
tools/euler.py     helper script
```

Each solution file starts as a copy of a template, which has only a header, an empty `solve` function, and a line that prints the result.

Problem statements and numeric answers aren't listed here. Each folder links to its problem, and running the code prints the answer.

## Running the code

You need Python 3.9 or newer and a C++20 compiler (`clang++` or `g++`). There is nothing else to install.

```bash
# Build, run and time both versions of problem 1
python3 tools/euler.py run 1

# Check every problem
python3 tools/euler.py check
```

`check` makes sure that each solution builds, finishes within 60 seconds, and prints the same answer in Python and C++. It also runs on GitHub after every push.

## Starting a new problem

```bash
python3 tools/euler.py new 1 "Problem title"
```

This creates `problems/001` from the templates and adds the problem to the table above. A file counts as finished once its `TODO` line is gone.

Programs run from inside their problem's folder, so a problem's data file can go there too.
