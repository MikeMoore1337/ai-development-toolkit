"""Synthetic evidence and an optional real, isolated pytest round trip."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qa_change_impact as qa


class JUnitTests(unittest.TestCase):
    node = "tests/sub/test_api.py::TestA::test_ok"
    case = '<testcase classname="tests.sub.test_api.TestA" name="test_ok">{}</testcase>'
    head = "b" * 40

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.mapping = {"schema_version": 1, "entries": [
            {"prefix": "backend/auth/", "id": "auth", "check_ids": ["auth-boundary", "change-review"],
             "test_ids": [self.node], "requirement_ids": ["AC-1"]}]}

    def analyze(self, *xml, sha=head, revision=head, nodes=None):
        data = {"schema_version": 1, "source": "demo", "revision": revision,
                "nodeids": nodes if nodes is not None else [self.node]}
        plan = qa.plan(["backend/auth/session.py"], base="a" * 40, head=self.head,
                       source="LOCAL_GIT_DIFF", test_map=self.mapping)
        report = qa.add_collection_evidence(plan, data)
        paths = []
        for i, body in enumerate(xml):
            path = self.root / str(i)
            path.write_text(body, encoding="utf-8")
            paths.append(path)
        qa.add_junit(report, data, paths, sha)
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["gate"])
        return report["junit"]

    def suite(self, content="", props=""):
        return "<testsuite>" + props + self.case.format(content) + "</testsuite>"

    def test_revision_and_execution(self):
        for body, opts, expected in [
            (self.suite(), {}, "PASSED"), (self.suite("<failure/>"), {}, "FAILED"),
            (self.suite("<error/>"), {}, "ERROR"), (self.suite("<skipped/>"), {}, "SKIPPED"),
            ("<testsuite/>", {}, "NOT_RUN"), (self.suite(), {"sha": None}, "REVISION_NOT_VERIFIED"),
            (self.suite(), {"sha": "a"*40}, "STALE"),
            (self.suite(), {"revision": "c"*40}, "REVISION_NOT_VERIFIED"),
            (self.suite(), {"nodes": []}, "MISSING_OR_RENAMED"),
            (self.suite(), {"nodes": [self.node]*2}, "AMBIGUOUS"),
        ]:
            with self.subTest(expected=expected):
                result = self.analyze(body, **opts)
                self.assertEqual(expected, result["tests"][self.node]["status"])
                self.assertEqual(2 if expected == "PASSED" else 0, result["summary"]["confirmed_checks"])
                if expected == "PASSED":
                    self.assertEqual(1, result["summary"]["attempts"])

    def test_revision_properties(self):
        xml = self.suite(props=f'<properties><property name="git_sha" value="{self.head}"/></properties>')
        self.assertEqual("MATCH", next(iter(self.analyze(xml, sha=None)["sources"].values()))["revision_status"])
        self.assertEqual("CONFLICTING_REVISIONS", self.analyze(xml, sha="c"*40)["tests"][self.node]["status"])

    def test_retries_and_duplicates(self):
        a = self.suite("<failure/>").replace("<testsuite>", '<testsuite run_id="a">')
        b = self.suite().replace("<testsuite>", '<testsuite run_id="b">')
        result = self.analyze(a, b, b)
        self.assertEqual(result, self.analyze(b, a, b))
        self.assertEqual(1, result["duplicate_reports"])
        self.assertEqual(2, result["summary"]["attempts"])
        row = result["tests"][self.node]
        self.assertEqual("CONFLICTING_RESULTS", row["status"])
        self.assertTrue(row["possible_flake"])
        self.assertEqual(2, row["distinct_runs"])

    def test_worker_order_and_parameter_identity(self):
        values = ("a::b", "same0", "same1")
        nodes = [f"{self.node}[{value}]" for value in values]
        self.mapping["entries"][0]["test_ids"] = nodes
        cases = [
            self.case.replace("test_ok", f"test_ok[{value}]").format(body)
            for value, body in zip(values, ("", "<failure/>", "<skipped/>"))
        ]
        for order in (cases, cases[::-1]):
            xml = "<testsuites><testsuite>" + "".join(order) + "</testsuite></testsuites>"
            result = self.analyze(xml, nodes=nodes)
            self.assertEqual(["PASSED", "FAILED", "SKIPPED"],
                             [result["tests"][node]["status"] for node in nodes])
            self.assertEqual(3, result["summary"]["attempts"])
            self.assertEqual(0, result["summary"]["confirmed_checks"])

    def test_rerun_records_are_not_independent_runs(self):
        # pytest 9.2.0 + pytest-rerunfailures 16.7 emitted two empty
        # cases for setup error then success. XML lost the first outcome.
        pair = "<testsuite>" + self.case.format("") * 2 + "</testsuite>"
        result = self.analyze(pair, pair)
        row = result["tests"][self.node]
        self.assertEqual(2, len(row["observations"]))
        self.assertEqual(0, row["distinct_runs"])
        self.assertEqual(1, result["duplicate_reports"])
        self.assertEqual("AMBIGUOUS", row["status"])
        self.assertEqual("AMBIGUOUS_RETRIES", row["reason"])
        self.assertFalse(row["possible_flake"])
        self.assertEqual(0, result["summary"]["confirmed_checks"])
        # A visible failure from another file must still block credit.
        failure = self.suite("<failure/>")
        for files in ((failure, pair), (pair, failure)):
            result = self.analyze(*files)
            self.assertEqual(3, result["summary"]["attempts"])
            self.assertEqual("CONFLICTING_RESULTS", result["tests"][self.node]["status"])
            self.assertEqual(0, result["summary"]["confirmed_checks"])

    def test_pass_evidence_by_source_and_run(self):
        checks = ["auth-boundary", "privacy-boundary"]
        self.mapping["entries"][0]["check_ids"] = checks
        one = self.suite()
        a = one.replace("<testsuite>", '<testsuite run_id="a">')
        b = a.replace('run_id="a"', 'run_id="b"')
        pair = "<testsuites>" + a + a + "</testsuites>"
        for files, attempts, runs, credit in [
            ([one], 1, 0, True), ([one, one], 1, 0, True),
            ([a, b, a], 2, 2, True), ([a, a + " "], 2, 1, False),
            ([one, one + " "], 2, 0, False), ([one, a], 2, 1, False),
            ([a, b.replace('run_id="b"', 'run_id=" "')], 2, 1, False),
            ([pair], 2, 1, False), ([pair, b], 3, 2, False),
            (["<testsuites>" + a + b + "</testsuites>"], 2, 0, False),
            (["<testsuite>" + self.case.format("") * 3 + "</testsuite>"], 3, 0, False),
        ]:
            with self.subTest(files=files):
                result = self.analyze(*files)
                self.assertEqual(result, self.analyze(*reversed(files)))
                row = result["tests"][self.node]
                self.assertEqual(runs, row["distinct_runs"])
                self.assertEqual(["PASSED"] * attempts, [o["result"] for o in row["observations"]])
                self.assertEqual("PASSED" if credit else "AMBIGUOUS", row["status"])
                self.assertEqual(None if credit else "AMBIGUOUS_RETRIES", row.get("reason"))
                self.assertFalse(row["possible_flake"])
                summary = result["summary"]
                self.assertEqual(2 if credit else 0, summary["confirmed_checks"])
                for check in checks:
                    self.assertEqual(not credit, check in summary["unconfirmed_check_ids"])

    def test_visible_results_take_precedence(self):
        tags = {"P": "", "F": "<failure/>", "E": "<error/>", "S": "<skipped/>"}
        for sequence in ("FP", "EP", "FF", "EE", "SP", "SS", "FE", "PPF", "PPE"):
            expected = {"FF": "FAILED", "EE": "ERROR", "SS": "SKIPPED"}.get(
                sequence, "CONFLICTING_RESULTS")
            for order in (sequence, sequence[::-1]):
                with self.subTest(order=order):
                    cases = "".join(self.case.format(tags[k]) for k in order)
                    result = self.analyze("<testsuite>" + cases + "</testsuite>")
                    self.assertEqual(expected, result["tests"][self.node]["status"])
                    self.assertEqual(len(order), result["summary"]["attempts"])
                    self.assertEqual(0, result["summary"]["confirmed_checks"])

    def test_ambiguity_is_local_and_preserves_revision_checks(self):
        other = self.node.replace("TestA", "TestB")
        self.mapping["entries"].append(dict(self.mapping["entries"][0], id="other",
                                            test_ids=[other], check_ids=["auth-boundary", "privacy-boundary"]))
        pair = self.case.format("") * 2
        single = self.case.format("").replace("TestA", "TestB")
        for content in (pair + single, single + pair):
            result = self.analyze("<testsuite>" + content + "</testsuite>", nodes=[self.node, other])
            self.assertEqual("PASSED", result["tests"][other]["status"])
            self.assertEqual(1, result["summary"]["confirmed_checks"])
            gaps = result["summary"]["unconfirmed_check_ids"]
            self.assertIn("auth-boundary", gaps)
            self.assertNotIn("privacy-boundary", gaps)
        for sha, expected in [(None, "REVISION_NOT_VERIFIED"), ("a" * 40, "STALE")]:
            result = self.analyze("<testsuite>" + pair + "</testsuite>", sha=sha)
            self.assertEqual(expected, result["tests"][self.node]["status"])
            self.assertEqual(0, result["summary"]["confirmed_checks"])

    def test_collision_and_partial_identity(self):
        nodes = [self.node, self.node.replace("TestA", "TestB"), self.node.replace("sub", "other")]
        self.mapping["entries"][0]["test_ids"] = nodes
        xml = "<testsuites>" + self.suite() + self.suite("<error/>").replace("TestA", "TestB") + "</testsuites>"
        result = self.analyze(xml, nodes=nodes)
        self.assertEqual(["PASSED", "ERROR", "NOT_RUN"], [result["tests"][n]["status"] for n in nodes])
        self.assertEqual(0, result["summary"]["confirmed_checks"])
        xml = '<testsuite><testcase name="test_ok"/></testsuite>'
        self.assertEqual({"AMBIGUOUS": 1}, self.analyze(xml, nodes=nodes)["unresolved"])
        self.assertEqual({"UNKNOWN": 1}, self.analyze(xml)["unresolved"])
        exact = xml.replace('name=', f'nodeid="{self.node}" name=')
        self.assertEqual("PASSED", self.analyze(exact, nodes=nodes)["tests"][self.node]["status"])

    def test_invalid_or_excessive(self):
        for xml in ["", "<", "<suite/>", "<testsuite>" + " " * qa.XML_LIMIT,
                    '<!DOCTYPE testsuite SYSTEM "file:///unused"><testsuite/>',
                    "<testsuite><?include src?></testsuite>", self.suite("<rerunFailure/>"),
                    "<testsuite>"*17 + "</testsuite>"*17,
                    "<testsuite>" + "<testcase/>"*30000 + "</testsuite>",
                    self.suite().replace("classname", 'file="../bad.py" classname')]:
            with self.subTest(size=len(xml)), self.assertRaises(qa.ImpactInputError):
                self.analyze(xml)

    def test_no_map_and_no_code_execution(self):
        self.mapping = None
        with patch.object(qa.subprocess, "run", side_effect=AssertionError):
            result = self.analyze(self.suite("<system-out>private</system-out>"))
        self.assertFalse(result["tests"])
        self.assertGreater(result["summary"]["checks_without_tests"], 0)
        self.assertNotIn("private", json.dumps(result))

    def test_link(self):
        link = self.root / "link"
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("symlink unavailable")
        (self.root / "file").touch()
        with self.assertRaises(qa.ImpactInputError):
            qa._regular_input(link / "file")

    @unittest.skipUnless(sys.platform == "win32", "Windows junction")
    def test_junction(self):
        target = self.root / "target"
        target.mkdir()
        (target / "report").touch()
        link = self.root / "junction"
        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(link), str(target)],
                       capture_output=True, check=True)
        with self.assertRaises(qa.ImpactInputError):
            qa._regular_input(link / "report")

    def test_real_pytest(self):
        def run(*cmd, code=0):
            proc = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, timeout=40)
            self.assertEqual(code, proc.returncode, proc.stdout + proc.stderr)
            return proc.stdout.strip()

        if subprocess.run([sys.executable, "-I", "-m", "pytest", "--version"], cwd=self.root,
                          capture_output=True).returncode:
            self.skipTest("optional pytest unavailable")
        run("git", "init", "-q")
        test = self.root / "test_demo.py"
        test.write_text("""import pytest
def test_ok(): pass
def test_bad(): assert False
def test_skip(): pytest.skip()
@pytest.mark.parametrize('n', [1, 2], ids=['privateA', 'privateB'])
def test_param(n): assert n == 1
@pytest.fixture
def broken(): raise ValueError('private message')
def test_error(broken): pass
""", encoding="utf-8")
        run("git", "add", ".")
        commit = ["git", "-c", "user.name=Demo", "-c", "user.email=demo@example.org", "commit", "-qm"]
        run(*commit, "base")
        base = run("git", "rev-parse", "HEAD")
        path = self.root / "backend/auth/session.py"
        path.parent.mkdir(parents=True)
        path.write_text("raise RuntimeError('never import')", encoding="utf-8")
        run("git", "add", ".")
        run(*commit, "head")
        head = run("git", "rev-parse", "HEAD")
        pytest = [sys.executable, "-I", "-m", "pytest", "-q"]
        nodes = [s for s in run(*pytest, "--collect-only").splitlines() if s.startswith("test_demo.py::")]
        self.assertEqual(6, len(nodes))
        run(*pytest, "--junitxml=run.xml", code=1)
        self.mapping["entries"][0]["test_ids"] = nodes + ["test_demo.py::test_deleted"]
        for file, data in [("map", self.mapping), ("collection", {"schema_version": 1, "source": "demo",
                                                                "revision": head, "nodeids": nodes})]:
            (self.root / file).write_text(json.dumps(data), encoding="utf-8")
        before = run("git", "status", "--porcelain")
        args = [sys.executable, str(Path(qa.__file__).resolve()), "--git-base", base, "--git-head", head,
                "--inspect-diff", "--test-map", "map", "--pytest-collection", "collection"]
        self.assertNotIn("junit", json.loads(run(*args)))
        for sha in [head, base]:
            raw = run(*args, "--junit-xml", "run.xml", "--junit-sha", sha)
            self.assertNotIn("private", raw)
            result = json.loads(raw)["junit"]
            self.assertEqual(6, result["summary"]["attempts"])
            self.assertCountEqual([v["status"] for v in result["tests"].values()],
                                  ["MISSING_OR_RENAMED"] + (["STALE"] * 6 if sha == base else
                                  ["PASSED", "FAILED", "SKIPPED", "PASSED", "FAILED", "ERROR"]))
        self.assertEqual(before, run("git", "status", "--porcelain"))
