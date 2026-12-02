#!/usr/bin/env python3
"""Helper script for this repo. It was written by Claude and contains no answers.

    python3 tools/euler.py new 1 "Problem title"    start a problem from templates/
    python3 tools/euler.py run 1                    build, run and time both versions
    python3 tools/euler.py check                    check every problem

Every command also refreshes the progress table in README.md.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBLEMS = ROOT / "problems"
TEMPLATES = ROOT / "templates"
BUILD = ROOT / "build"
README = ROOT / "README.md"

FIRST, LAST = 1, 100  # this repo only covers problems 1-100
TIME_LIMIT = 60  # seconds, for each program
CXX = os.environ.get("CXX", "c++")
CXXFLAGS = ["-std=c++20", "-O2", "-Wall", "-Wextra"]

LANGUAGES = {"Python": "solution.py", "C++": "solution.cpp"}
NOTES = "README.md"

# Each template contains its marker. A file that still has it isn't finished.
CODE_TODO = "TODO: write your solution here"
NOTES_TODO = "TODO: explain your approach here"

TABLE_START = "<!-- progress:start -->"
TABLE_END = "<!-- progress:end -->"


class Failure(Exception):
    """A solution that didn't build, crashed, ran too long or printed nothing."""


@dataclass(frozen=True)
class Problem:
    number: int

    @property
    def name(self) -> str:
        return f"{self.number:03d}"

    @property
    def folder(self) -> Path:
        return PROBLEMS / self.name

    @property
    def url(self) -> str:
        return f"https://projecteuler.net/problem={self.number}"

    @property
    def title(self) -> str:
        """The title from the heading of the problem's README."""
        match = re.match(r"# Problem \d+: *(\S.*)", self._read(NOTES))
        return match.group(1).strip() if match else "(untitled)"

    def written_in(self, language: str) -> bool:
        code = self._read(LANGUAGES[language])
        return bool(code.strip()) and CODE_TODO not in code

    def explained(self) -> bool:
        notes = self._read(NOTES)
        return bool(notes.strip()) and NOTES_TODO not in notes

    def _read(self, filename: str) -> str:
        path = self.folder / filename
        return path.read_text(encoding="utf-8") if path.is_file() else ""


def all_problems() -> list[Problem]:
    problems = []
    for folder in sorted(PROBLEMS.iterdir()):
        if not folder.is_dir():
            continue
        if not re.fullmatch(r"[0-9]{3}", folder.name) or not FIRST <= int(folder.name) <= LAST:
            sys.exit(
                f"problems/{folder.name} doesn't belong in this repo. It only covers problems "
                f"{FIRST}-{LAST}, in folders named {FIRST:03d} to {LAST:03d}."
            )
        problems.append(Problem(int(folder.name)))
    return problems


def execute(problem: Problem, language: str) -> tuple[str, float]:
    """Build and run one version of a problem. Returns its answer and run time."""
    if language == "C++":
        BUILD.mkdir(exist_ok=True)
        program = [str(BUILD / problem.name)]
        compiler = [CXX, *CXXFLAGS, LANGUAGES[language], "-o", program[0]]
        try:
            build = subprocess.run(compiler, cwd=problem.folder, capture_output=True, text=True)
        except FileNotFoundError:
            raise Failure(f"the C++ compiler '{CXX}' isn't installed") from None
        if build.returncode != 0:
            raise Failure(f"didn't compile\n{build.stderr}")
        if build.stderr.strip():
            print(textwrap.indent(build.stderr.rstrip(), "    "))  # compiler warnings
    else:
        program = [sys.executable, LANGUAGES[language]]

    answer, seconds = launch(program, problem.folder)
    if seconds < 1:
        # macOS scans a new binary the first time it starts, which can take longer than
        # the program itself. So run quick programs again and keep the faster time.
        seconds = min(seconds, launch(program, problem.folder)[1])
    return answer, seconds


def launch(program: list[str], folder: Path) -> tuple[str, float]:
    """Run a program once, inside its problem's folder so it can open data files by name."""
    start = time.perf_counter()
    try:
        result = subprocess.run(
            program,
            cwd=folder,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=TIME_LIMIT,
        )
    except subprocess.TimeoutExpired:
        raise Failure(f"took longer than {TIME_LIMIT} seconds") from None
    seconds = time.perf_counter() - start

    if result.returncode != 0:
        raise Failure(f"crashed with exit code {result.returncode}\n{result.stderr}")
    answer = result.stdout.strip()
    if not answer:
        raise Failure("printed nothing")
    return answer, seconds


def report(problem: Problem, show_answers: bool) -> bool:
    """Run every finished version of a problem. Returns False if anything failed."""
    print(f"Problem {problem.number}: {problem.title}")
    ok = True
    answers = []
    for language, filename in LANGUAGES.items():
        label = f"  {language:<6}  "
        if not problem.written_in(language):
            print(f"{label}not written yet ({filename} is missing, empty or still has its TODO line)")
            continue
        try:
            answer, seconds = execute(problem, language)
        except Failure as failure:
            first, _, details = str(failure).partition("\n")
            print(f"{label}FAILED: {first}")
            if details.strip():
                print(textwrap.indent(details.rstrip(), "    "))
            ok = False
            continue
        answers.append(answer)
        print(f"{label}{seconds:7.3f} s" + (f"   {answer}" if show_answers else ""))

    if len(answers) == len(LANGUAGES):
        if len(set(answers)) == 1:
            print("  Both versions print the same answer.")
        else:
            print("  FAILED: the two versions print different answers.")
            ok = False
    if answers and not problem.explained():
        print(f"  Reminder: the approach in problems/{problem.name}/{NOTES} isn't written yet.")
    return ok


def update_table() -> None:
    """Rewrite the progress table in README.md to match what's in problems/."""
    problems = all_problems()
    if problems:
        done = sum(all(p.written_in(language) for language in LANGUAGES) for p in problems)
        lines = [
            f"**{done} of {LAST}** done in both languages.",
            "",
            "| # | Problem | " + " | ".join(LANGUAGES) + " |",
            "|--:|:--|" + ":-:|" * len(LANGUAGES),
        ]
        for p in problems:
            title = p.title.replace("|", r"\|")
            cells = [
                f"[✓](problems/{p.name}/{filename})" if p.written_in(language) else ""
                for language, filename in LANGUAGES.items()
            ]
            lines.append(
                f"| [{p.number}]({p.url}) | [{title}](problems/{p.name}) | " + " | ".join(cells) + " |"
            )
        table = "\n".join(lines)
    else:
        table = "No answers yet."

    text = README.read_text(encoding="utf-8")
    before, start, rest = text.partition(TABLE_START)
    _, end, after = rest.partition(TABLE_END)
    if not start or not end:
        sys.exit(f"README.md needs a {TABLE_START} line followed by a {TABLE_END} line.")
    updated = f"{before}{start}\n{table}\n{end}{after}"
    if updated != text:
        README.write_text(updated, encoding="utf-8")


def new(args: argparse.Namespace) -> bool:
    problem = Problem(args.number)
    title = " ".join(args.title).strip()
    if not title:
        sys.exit("Give the problem's title too.")
    if problem.folder.exists():
        sys.exit(f"problems/{problem.name} already exists, so nothing was changed.")
    problem.folder.mkdir(parents=True)
    for filename in (NOTES, *LANGUAGES.values()):
        text = (TEMPLATES / filename).read_text(encoding="utf-8")
        text = text.replace("{number}", str(problem.number)).replace("{title}", title)
        (problem.folder / filename).write_text(text, encoding="utf-8")
    print(f"Created problems/{problem.name}. Delete each TODO line once that file is finished.")
    return True


def run(args: argparse.Namespace) -> bool:
    problem = Problem(args.number)
    if not problem.folder.is_dir():
        sys.exit(
            f"Problem {problem.number} isn't started yet. Start it with:\n"
            f'  python3 tools/euler.py new {problem.number} "Problem title"'
        )
    return report(problem, show_answers=True)


def check(args: argparse.Namespace) -> bool:
    """Check everything. Answers are never printed here, because CI logs are public."""
    problems = all_problems()
    failed = [p.number for p in problems if not report(p, show_answers=False)]
    if failed:
        print("\nFailed: problem " + ", ".join(map(str, failed)))
    elif problems:
        print(f"\nNo failures in {len(problems)} problem{'s' if len(problems) > 1 else ''}.")
    else:
        print("No problems to check yet.")
    return not failed


def problem_number(text: str) -> int:
    if not text.isdecimal() or not FIRST <= int(text) <= LAST:
        raise argparse.ArgumentTypeError(f"this repo only covers problems {FIRST}-{LAST}")
    return int(text)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("new", help="start a problem from templates/")
    command.add_argument("number", type=problem_number)
    command.add_argument("title", nargs="+")
    command.set_defaults(action=new)

    command = commands.add_parser("run", help="build, run and time both versions")
    command.add_argument("number", type=problem_number)
    command.set_defaults(action=run)

    command = commands.add_parser("check", help="check every problem")
    command.set_defaults(action=check)

    args = parser.parse_args()
    ok = args.action(args)
    update_table()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
