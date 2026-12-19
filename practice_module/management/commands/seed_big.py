"""Fill an EMPTY, separate database with large, consistent fake data.

Run: docker compose exec -e DB_NAME=coderankv1_big web python manage.py seed_big
Every account is user1..userN or institute1..institute20, password abcd1234.
"""
import csv
import io
import random
import re
import signal
import sys
import time
from contextlib import redirect_stdout
from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.apps import apps
from django.db import connection
from django.utils import timezone
from django.utils.text import slugify

from practice_module.management.seed_catalog import CATALOG, MUTATIONS

PASSWORD = "abcd1234"
INSTITUTES = 20
VARIANTS = range(2, 12)
SCORES = {1: 10, 2: 20, 3: 30}
COMPETITIONS = [(3, 130), (2, 8), (1, 12)]  # (status id, how many)
BATCH = 50000
WORDS = ("code rank python docker array string stack queue graph tree hash binary search sort "
         "merge loop index value pointer memory kernel thread socket database transaction "
         "container algorithm recursion").split()
HEAD = "# {who} - {when}\n"

PROBLEM_COLS = ("problem_title problem_description problem_statement problem_explanation "
                "problem_constraints sample_input input_explanation sample_output output_explanation "
                "problem_testcase_one_input problem_testcase_two_input problem_testcase_three_input "
                "problem_testcase_one_output problem_testcase_two_output problem_testcase_three_output "
                "score slug").split()
RESULT_COLS = ("useroutputone useroutputtwo useroutputthree useroutputonestatus_id "
               "useroutputtwostatus_id useroutputthreestatus_id score code problem_id user_id "
               "date_posted slug testcaseonetime testcasetwotime testcasethreetime "
               "testcaseonememory testcasetwomemory testcasethreememory").split()


def copy_rows(table, columns, rows):
    """Bulk load with Postgres COPY. Foreign keys are still checked."""
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n").writerows(rows)
    buf.seek(0)
    with connection.cursor() as cur:
        cur.copy_expert("COPY {} ({}) FROM STDIN WITH (FORMAT csv)".format(
            table, ", ".join(columns)), buf)


def between(start, end):
    return start + (end - start) * random.random()


def _timeout(*_):
    raise TimeoutError


def execute(code, stdin):
    """Run one of our own catalogue solutions; return its output, or None if it fails."""
    out, old = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(stdin)
    signal.signal(signal.SIGALRM, _timeout)
    signal.setitimer(signal.ITIMER_REAL, 0.5)
    try:
        with redirect_stdout(out):
            exec(code, {"__name__": "__main__"})
    except Exception:
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        sys.stdin = old
    return out.getvalue()


def points(score, ok):
    """Same rule as compiler_module.views.SubmitCode, including int() truncation."""
    if all(ok):
        return score
    if ok[0] and (ok[1] or ok[2]):
        return int(score - score / 3)
    return int(score - score / 3 - score / 3)


def make_input(kind, low, high):
    if kind == "n":
        return str(random.randint(low, high))
    if kind == "ab":
        return "{} {}".format(random.randint(low, high), random.randint(low, high))
    if kind == "nums":
        return " ".join(str(random.randint(low, high)) for _ in range(random.randint(12, 16)))
    if kind == "word":
        return "".join(random.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(random.randint(low, high)))
    if kind == "digits":
        return str(random.randint(1, 9)) + "".join(
            random.choice("0123456789") for _ in range(random.randint(low, high) - 1))
    return " ".join(random.choice(WORDS) for _ in range(random.randint(low, high)))


def wrap(body, statement, sample_in, sample_out, style):
    """Turn a solution body into a full program, in one of three coding styles."""
    doc = "{}\n\nExample input:\n{}\nExample output:\n{}".format(statement, sample_in, sample_out)
    indented = "".join("    " + line + "\n" for line in body.split("\n"))
    if style == 0:
        return ('"""\n{}\n"""\nimport sys\n\n\ndef solve(data):\n{}\n\nif __name__ == "__main__":\n'
                "    # read everything once, then split on whitespace\n"
                "    tokens = sys.stdin.read().split()\n    print(solve(tokens))\n").format(doc, indented)
    if style == 1:
        notes = "".join("# " + line + "\n" for line in doc.split("\n"))
        return ("{}\ndef solution(data):\n{}\n\ndata = input().split()\nanswer = solution(data)\n"
                "# print only the answer, the judge compares the exact text\nprint(answer)\n").format(notes, indented)
    return ('import sys\n\n\nclass Solution:\n    """\n    {}\n    """\n\n    def run(self, data):\n{}\n\n'
            "def main():\n    data = sys.stdin.readline().split()\n    print(Solution().run(data))\n\n\nmain()\n"
            ).format(doc.replace("\n", "\n    "), "".join("        " + l + "\n" for l in body.split("\n")))


class Problem:
    """One variant of a catalogue problem, with its tests and executed solutions."""

    def __init__(self, subtopic, entry, k):
        _, kind, (low, high), self.difficulty, title, statement, body = entry
        self.subtopic, self.k = subtopic, k
        self.title = re.sub(r"\bK(?=\b|th)", str(k), title)
        statement = statement.replace("Kth", "%d%s" % (k, {2: "nd", 3: "rd"}.get(k, "th")))
        self.statement = re.sub(r"(\d?)K(?=\b|th)",
                                lambda m: (m.group(1) + " * " if m.group(1) else "") + str(k), statement)
        self.score = SCORES[self.difficulty]
        self.constraints = {"n": "{} <= n <= {}", "ab": "{} <= a, b <= {}", "nums": "{} <= each value <= {}",
                            "word": "{} <= length <= {}", "digits": "{} <= length <= {}",
                            "words": "{} <= number of words <= {}"}[kind].format(low, high)
        self.inputs = []
        while len(self.inputs) < 3:
            candidate = make_input(kind, low, high)
            if candidate not in self.inputs:
                self.inputs.append(candidate)
        self.body = self.fill(body)
        plain = self.program(self.body, 0, "")
        self.expected = [execute(plain, i).rstrip() for i in self.inputs]
        # solutions: (code, outputs, passed flags)
        self.good = [self.run(self.program(self.body, s)) for s in range(3)]
        self.bad = []
        for old, new in MUTATIONS:
            if old in body:
                mutated = self.fill(body.replace(old, new))
                result = self.run(self.program(mutated, len(self.bad) % 3))
                if result and 0 < sum(result[2]) < 3:
                    self.bad.append(result)
        if not self.bad:  # the classic cheat: answer the sample input only
            cheat = 'if " ".join(data) == "{}":\n    return "{}"\nreturn 0'.format(
                self.inputs[0], self.expected[0])
            self.bad.append(self.run(self.program(cheat, 0)))
        if not all(g and all(g[2]) for g in self.good) or not all(self.bad):
            raise CommandError("Catalogue problem is broken: " + self.title)

    def fill(self, body):
        return re.sub(r"\bK\b", str(self.k), body)

    def program(self, body, style, sample_out=None):
        sample = self.expected[0] if sample_out is None else sample_out
        return wrap(body, self.statement, self.inputs[0], sample, style)

    def run(self, code):
        outputs = [execute(code, i) for i in self.inputs]
        if None in outputs:
            return None
        return code, outputs, [o.rstrip() == e for o, e in zip(outputs, self.expected)]

    def row(self, title):
        s = self.statement
        return [title, s, s, "Read the input, apply the rule and print only the answer.",
                self.constraints, self.inputs[0], "The whole input is on one line.", self.expected[0],
                "This is the answer for the sample input."] + self.inputs + self.expected + [
                self.score, slugify(title)]

    def submission(self, good, problem_id, user_id, username, when):
        code, outputs, ok = random.choice(self.good if good else self.bad)
        earned = points(self.score, ok)
        memory = random.randint(8200, 9900)
        row = outputs + [1 if o else 2 for o in ok] + [
            earned, HEAD.format(who=username, when=when.strftime("%d %b %Y")) + code,
            problem_id, user_id, when.isoformat(), slugify(str(when))]
        row += ["0.0%d" % random.randint(1, 9) for _ in range(3)]
        row += [str(memory + random.randint(-90, 90)) for _ in range(3)]
        return row, earned


class Command(BaseCommand):
    help = "Fill an empty *_big database with consistent fake data up to --target-mb."

    def add_arguments(self, parser):
        parser.add_argument("--target-mb", type=int, default=2048)
        parser.add_argument("--users", type=int, default=5000)

    def handle(self, *args, **options):
        name = connection.settings_dict["NAME"]
        if not name.endswith("_big"):
            raise CommandError("Refusing to run on '{}': use a database named *_big.".format(name))
        with connection.cursor() as cur:
            cur.execute("SELECT count(*) FROM auth_user")
            if cur.fetchone()[0]:
                raise CommandError("'{}' already has users; start from an empty database.".format(name))
        random.seed(42)
        self.began, self.now = time.time(), timezone.now()
        self.target = options["target_mb"] * 1024 * 1024

        self.seed_lookups()
        self.seed_users(options["users"])
        self.seed_problems()
        self.seed_tutorials()
        self.seed_blogs()
        self.seed_competitions()
        self.seed_submissions()
        self.reset_sequences()
        with connection.cursor() as cur:
            cur.execute("VACUUM ANALYZE")
        self.log("done")

    def size(self):
        with connection.cursor() as cur:
            cur.execute("SELECT pg_database_size(current_database())")
            return cur.fetchone()[0]

    def log(self, text):
        self.stdout.write("[{:6.1f}s {:7.1f} MB] {}".format(
            time.time() - self.began, self.size() / 1048576, text))
        self.stdout.flush()

    def seed_lookups(self):
        copy_rows("practice_module_difficultylevel", ["id", "difficulty"],
                  [(1, "Easy"), (2, "Medium"), (3, "Hard")])
        copy_rows("compiler_module_testcasestatus", ["id", "status"], [(1, "Passed"), (2, "Failed")])
        copy_rows("compete_module_status", ["id", "status"],
                  [(1, "Upcoming"), (2, "Ongoing"), (3, "Completed")])
        copy_rows("compete_module_competitiontype", ["id", "type"], [(1, "Coding Competition")])

    def seed_users(self, count):
        # One hash for everybody: same password, and hashing 5,000 times is slow.
        password = make_password(PASSWORD)
        first_day = self.now - timedelta(days=1200)
        self.joined = [None] + sorted(
            between(first_day, self.now - timedelta(days=10)) for _ in range(count))
        self.count = count
        rows = [(i, password, False, "user%d" % i, "User", str(i), "user%d@example.com" % i,
                 False, True, self.joined[i].isoformat()) for i in range(1, count + 1)]
        rows += [(count + i, password, False, "institute%d" % i, "Institute", str(i),
                  "institute%d@example.com" % i, False, True, first_day.isoformat())
                 for i in range(1, INSTITUTES + 1)]
        copy_rows("auth_user", ["id", "password", "is_superuser", "username", "first_name", "last_name",
                                "email", "is_staff", "is_active", "date_joined"], rows)
        copy_rows("admin_module_institutionprofile",
                  ["user_id", "image", "institution_name", "bio", "slug", "address", "phone_number"],
                  [(count + i, "default.jpg", "Demo Institute %d" % i, "Hosts coding competitions.",
                    "demo-institute-%d" % i, "%d Example Street" % i, "00000%05d" % i)
                   for i in range(1, INSTITUTES + 1)])
        self.log("{} users".format(count + INSTITUTES))

    def seed_problems(self):
        self.problems, self.subtopics, mains, subs = [], [], [], []
        for main, entries in CATALOG.items():
            mains.append((len(mains) + 1, main, slugify(main)))
            for entry in entries:
                sub_id = len(subs) + 1
                subs.append((sub_id, mains[-1][0], entry[0],
                             "Practice {} with Python 3.".format(entry[0].lower()), slugify(entry[0])))
                batch = [Problem(entry[0], entry, k) for k in VARIANTS]
                self.subtopics.append((sub_id, mains[-1][0], entry[0], main, batch[0]))
                self.problems += [(sub_id, main, p) for p in batch]
        copy_rows("practice_module_practicemaintopic", ["id", "title", "slug"], mains)
        copy_rows("practice_module_practicesubtopic", ["id", "maintopic_id", "title", "content", "slug"], subs)
        copy_rows("practice_module_practiceproblem",
                  ["id", "subtopic_id", "difficulty_id", "isbookmarked"] + PROBLEM_COLS,
                  [[i, sub, p.difficulty, False] + p.row(p.title)
                   for i, (sub, _, p) in enumerate(self.problems, 1)])
        self.log("{} problems, every solution executed".format(len(self.problems)))

    def seed_tutorials(self):
        kinds = [("Introduction", "{s} is a core part of {m}. A typical task: {q}"),
                 ("Worked Example", "Let us solve one problem step by step. {q}"),
                 ("Common Mistakes", "Most wrong answers in {s} are off-by-one errors. Keep this task in mind: {q}"),
                 ("Testing", "Test {s} code with the smallest input first, then a large one. Task: {q}"),
                 ("Summary", "You can now solve {s} problems from {m}. Try this one again without help: {q}")]
        subs, contents, by_subtopic = [], [], {}
        for sub_id, main_id, title, main, p in self.subtopics:
            for kind, text in kinds:
                tid = len(subs) + 1
                subs.append((tid, sub_id, title + " " + kind, slugify(title + " " + kind)))
                contents.append((tid, text.format(s=title, m=main, q=p.statement),
                                 p.body, "Input: {}\nOutput: {}".format(p.inputs[1], p.expected[1])))
                by_subtopic.setdefault(sub_id, []).append(tid)
        copy_rows("tutorial_module_tutorialsubtopic", ["id", "subtopic_id", "title", "slug"], subs)
        copy_rows("tutorial_module_tutorialcontent",
                  ["tutorialsubtopic_id", "content", "exampleone", "exampletwo"], contents)

        done_t, done_s, done_m = [], [], []
        main_of = {s[0]: s[1] for s in self.subtopics}
        for user in range(1, self.count + 1):
            finished = {}
            for sub_id in random.sample(list(main_of), random.randint(0, 12)):
                read = random.choice([1, 2, 3, 4, 5, 5, 5])
                done_t += [(user, t, True) for t in by_subtopic[sub_id][:read]]
                if read == 5:
                    done_s.append((user, sub_id, True))
                    finished[main_of[sub_id]] = finished.get(main_of[sub_id], 0) + 1
            done_m += [(user, m, True) for m, n in finished.items() if n == 4]
        copy_rows("tutorial_module_tutorialsubtopiccompletedstatus",
                  ["user_id", "tutorialsubtopic_id", "iscompleted"], done_t)
        copy_rows("tutorial_module_subtopiccompletedstatus", ["user_id", "subtopic_id", "iscompleted"], done_s)
        copy_rows("tutorial_module_maintopiccompletedstatus", ["user_id", "maintopic_id", "iscompleted"], done_m)
        self.log("{} tutorials, {} completions".format(len(subs), len(done_t)))

    def seed_blogs(self):
        patterns = ["How I Solved {}", "{}: Common Mistakes", "Understanding {} in Python",
                    "Optimising My Solution to {}", "Interview Notes: {}"]
        rows = []
        for _, main, p in self.problems:
            for pattern in patterns:
                author = random.randint(1, self.count)
                title = pattern.format(p.title)
                content = ("This post is about {t}, from the {s} section of {m}.\n\nThe task: {q}\n\n"
                           "My solution:\n\n{b}\n\nFor the input {i} it prints {o}. "
                           "My first attempt failed on an edge case, so I tested the smallest input "
                           "by hand before submitting again.").format(
                    t=p.title, s=p.subtopic, m=main, q=p.statement, b=p.body, i=p.inputs[0], o=p.expected[0])
                rows.append((title, content, between(self.joined[author], self.now).isoformat(),
                             author, slugify(title)))
        copy_rows("blog_module_blogmodel", ["title", "content", "date_posted", "author_id", "slug"], rows)
        self.log("{} blogs".format(len(rows)))

    def seed_competitions(self):
        series = ["Weekly Challenge", "Code Sprint", "Campus Coding Cup", "Algorithm Arena"]
        comps, problems, regs, subs, results, ongoing = [], [], [], [], [], []
        for status, how_many in COMPETITIONS:
            for _ in range(how_many):
                cid = len(comps) + 1
                if status == 3:
                    start = between(self.now - timedelta(days=1000), self.now - timedelta(days=20))
                elif status == 2:
                    start = self.now - timedelta(days=random.uniform(1, 3))
                else:
                    start = self.now + timedelta(days=random.uniform(5, 30))
                end = start + timedelta(days=7)
                reg_start, reg_end = start - timedelta(days=40), start
                minutes = random.choice([45, 60, 90])
                title = "{} {}".format(series[cid % 4], cid)
                picked = [p for _, _, p in random.sample(self.problems, 3)]
                comps.append((cid, self.count + random.randint(1, INSTITUTES), title,
                              "Three problems: {}. You have {} minutes.".format(
                                  ", ".join(p.title for p in picked), minutes),
                              reg_start.isoformat(), reg_end.isoformat(), start.isoformat(), end.isoformat(),
                              minutes, (reg_start - timedelta(days=1)).isoformat(), status, 1, slugify(title)))
                first_pid = len(problems) + 1
                for p in picked:
                    problems.append([len(problems) + 1, cid] + p.row("{}: {}".format(title, p.title)))
                if status == 2:
                    ongoing.append((cid, end.isoformat()))

                cutoff = min(reg_end, self.now)
                eligible = [u for u in range(1, self.count + 1) if self.joined[u] < cutoff]
                for user in random.sample(eligible, min(random.randint(600, 1300), len(eligible) // 2)):
                    regs.append((user, cid, between(max(reg_start, self.joined[user]), cutoff).isoformat()))
                    if status == 1 or random.random() > 0.4:
                        continue
                    latest = min(end, self.now) - timedelta(minutes=minutes)
                    began = between(start, latest)
                    solved = sorted(random.sample(range(3), random.randint(1, 3)))
                    marks = sorted(random.uniform(3, minutes - 1) for _ in solved)
                    total = 0
                    for index, mark in zip(solved, marks):
                        row, earned = picked[index].submission(
                            random.random() < 0.6, first_pid + index, user, "user%d" % user,
                            began + timedelta(minutes=mark))
                        subs.append(row + [cid])
                        total += earned
                    results.append((user, cid, total, (began + timedelta(minutes=marks[-1])).isoformat(),
                                    int(marks[-1])))
        copy_rows("compete_module_competemodel",
                  ["id", "posted_by_id", "competition_title", "competition_description",
                   "registration_start_date", "registration_end_date", "competition_start_date",
                   "competition_end_date", "assessment_time", "date_posted", "status_id", "type_id", "slug"], comps)
        copy_rows("compete_module_competitionownproblem", ["id", "competition_id"] + PROBLEM_COLS, problems)
        copy_rows("compete_module_ongoingcompetition", ["competition_id", "endtime"], ongoing)
        copy_rows("compete_module_registeredusercompete", ["user_id", "competition_id", "registeredon"], regs)
        copy_rows("compete_module_competitionresult",
                  ["user_id", "competition_id", "score", "completedon", "timetaken"], results)
        copy_rows("compiler_module_competeproblemresult", RESULT_COLS + ["competition_id"], subs)
        self.log("{} competitions, {} registrations, {} submissions".format(len(comps), len(regs), len(subs)))

    def seed_submissions(self):
        """Practice submissions fill the database up to the target size."""
        users = range(1, self.count + 1)
        activity = [random.lognormvariate(0, 0.8) for _ in users]  # few very active, many casual
        skill = [None] + [random.uniform(0.45, 0.95) for _ in users]
        score = [0] * (self.count + 1)
        tried, passed = [0] * (len(self.problems) + 1), [0] * (len(self.problems) + 1)
        total = 0
        while self.size() < self.target:
            rows = []
            for user in random.choices(users, weights=activity, k=BATCH):
                pid = random.randint(1, len(self.problems))
                good = random.random() < skill[user]
                row, earned = self.problems[pid - 1][2].submission(
                    good, pid, user, "user%d" % user, between(self.joined[user], self.now))
                rows.append(row)
                score[user] += earned
                tried[pid] += 1
                passed[pid] += good
            copy_rows("compiler_module_practiceproblemresult", RESULT_COLS, rows)
            total += BATCH
            self.log("{} practice submissions".format(total))

        copy_rows("login_module_profile", ["user_id", "image", "bio", "score", "work_experience", "slug"],
                  [(u, "default.jpg", "Hi, I am user%d and I practise Python on CodeRank." % u, score[u],
                    "%d years" % random.randint(1, 9), "user%d" % u) for u in users])
        copy_rows("practice_module_probleminfo", ["problem_id", "tags", "attempted", "accuracy"],
                  [(i, "{}, {}".format(main.lower(), p.subtopic.lower()), tried[i],
                    round(100 * passed[i] / tried[i]) if tried[i] else 0)
                   for i, (_, main, p) in enumerate(self.problems, 1)])

    def reset_sequences(self):
        """COPY with explicit ids does not move the id counters, so do it here."""
        models = [m for m in apps.get_models() if m._meta.managed]
        with connection.cursor() as cur:
            for sql in connection.ops.sequence_reset_sql(no_style(), models):
                cur.execute(sql)
