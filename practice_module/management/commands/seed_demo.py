"""Seed lookup tables and a few practice problems for a demo.

Run: docker compose exec web python manage.py seed_demo
Safe to run more than once: rows are matched by id or title and updated.
"""
from django.core.management.base import BaseCommand
from django.core.management.color import no_style
from django.db import connection, transaction

from compete_module.models import CompetitionType, Status
from compiler_module.models import TestCaseStatus
from practice_module.models import (DifficultyLevel, PracticeMainTopic,
                                    PracticeProblem, PracticeSubTopic,
                                    ProblemInfo)

# The views and templates hardcode these ids, so they must match exactly.
LOOKUPS = [
    (DifficultyLevel, "difficulty", {1: "Easy", 2: "Medium", 3: "Hard"}),
    (TestCaseStatus, "status", {1: "Passed", 2: "Failed"}),
    (Status, "status", {1: "Upcoming", 2: "Ongoing", 3: "Completed"}),
    (CompetitionType, "type", {1: "Coding Competition"}),
]

# main topic -> subtopic (title, description) -> problems
# Each problem: title, difficulty id, score, tags, statement, constraints,
# sample (input, output), three test cases [(input, output)].
TOPICS = {
    "Python": {
        ("Basics", "Input, output and arithmetic with Python 3."): [
            dict(title="Sum of Two Numbers", difficulty=1, score=10, tags="math, io",
                 statement="Read two integers a and b on one line and print their sum.",
                 constraints="-10^9 <= a, b <= 10^9",
                 sample=("3 5", "8"),
                 tests=[("3 5", "8"), ("-4 10", "6"), ("1000000000 1000000000", "2000000000")]),
            dict(title="Even or Odd", difficulty=1, score=10, tags="math, conditionals",
                 statement="Read an integer n and print Even if it is even, otherwise Odd.",
                 constraints="-10^9 <= n <= 10^9",
                 sample=("7", "Odd"),
                 tests=[("7", "Odd"), ("10", "Even"), ("0", "Even")]),
        ],
        ("Strings", "Working with text: slicing, case and counting."): [
            dict(title="Reverse a String", difficulty=1, score=15, tags="strings",
                 statement="Read a single word and print it reversed.",
                 constraints="1 <= length <= 1000",
                 sample=("coderank", "knaredoc"),
                 tests=[("coderank", "knaredoc"), ("a", "a"), ("docker", "rekcod")]),
            dict(title="Palindrome Check", difficulty=2, score=20, tags="strings, two pointers",
                 statement="Read a word and print YES if it reads the same backwards, otherwise NO. Ignore case.",
                 constraints="1 <= length <= 1000",
                 sample=("Madam", "YES"),
                 tests=[("Madam", "YES"), ("python", "NO"), ("racecar", "YES")]),
        ],
    },
    "Algorithms": {
        ("Math", "Classic number problems."): [
            dict(title="Factorial", difficulty=2, score=20, tags="math, recursion",
                 statement="Read an integer n and print n! (n factorial).",
                 constraints="0 <= n <= 20",
                 sample=("5", "120"),
                 tests=[("5", "120"), ("0", "1"), ("10", "3628800")]),
            dict(title="Nth Fibonacci Number", difficulty=3, score=30, tags="math, dynamic programming",
                 statement="Read n and print the nth Fibonacci number, where F(0) = 0 and F(1) = 1.",
                 constraints="0 <= n <= 90",
                 sample=("10", "55"),
                 tests=[("10", "55"), ("1", "1"), ("50", "12586269025")]),
        ],
    },
}


class Command(BaseCommand):
    help = "Seed lookup tables and demo practice problems (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for model, field, rows in LOOKUPS:
            for pk, value in rows.items():
                model.objects.update_or_create(id=pk, defaults={field: value})

        # Postgres gotcha: inserting explicit ids does not move the id sequence,
        # so the next row added through the admin would collide with id 1.
        lookup_models = [m for m, _, _ in LOOKUPS]
        with connection.cursor() as cursor:
            for sql in connection.ops.sequence_reset_sql(no_style(), lookup_models):
                cursor.execute(sql)

        count = 0
        for main_title, subtopics in TOPICS.items():
            main, _ = PracticeMainTopic.objects.get_or_create(title=main_title)
            for (sub_title, sub_content), problems in subtopics.items():
                sub, _ = PracticeSubTopic.objects.update_or_create(
                    maintopic=main, title=sub_title, defaults={"content": sub_content})
                for p in problems:
                    self._save_problem(sub, p)
                    count += 1

        self.stdout.write(self.style.SUCCESS(
            "Seeded lookups, {} topics and {} problems.".format(len(TOPICS), count)))

    def _save_problem(self, subtopic, p):
        (in1, out1), (in2, out2), (in3, out3) = p["tests"]
        sample_in, sample_out = p["sample"]
        problem, _ = PracticeProblem.objects.update_or_create(
            subtopic=subtopic, problem_title=p["title"],
            defaults=dict(
                problem_description=p["statement"],
                problem_statement=p["statement"],
                problem_explanation="Read from standard input and print the answer to standard output.",
                problem_constraints=p["constraints"],
                sample_input=sample_in,
                input_explanation="The input is given on standard input.",
                sample_output=sample_out,
                output_explanation="Print only the answer, nothing else.",
                problem_testcase_one_input=in1, problem_testcase_one_output=out1,
                problem_testcase_two_input=in2, problem_testcase_two_output=out2,
                problem_testcase_three_input=in3, problem_testcase_three_output=out3,
                difficulty_id=p["difficulty"],
                score=p["score"],
            ))
        # The solve page reads ProblemInfo[0], so every problem needs one row.
        ProblemInfo.objects.update_or_create(problem=problem, defaults={"tags": p["tags"]})
