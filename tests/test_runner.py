import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ast_metrics.runner import StartupError, run


class ExitCodeTests(unittest.TestCase):
    def test_gives_back_the_exit_code_of_the_child(self):
        self.assertEqual(run(sys.executable, ["-c", "import sys; sys.exit(0)"]), 0)
        self.assertEqual(run(sys.executable, ["-c", "import sys; sys.exit(3)"]), 3)


class MissingBinaryTests(unittest.TestCase):
    def test_explains_a_missing_binary_instead_of_leaking_an_oserror(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(directory, "does-not-exist")
            with self.assertRaises(StartupError) as ctx:
                run(missing, [])
            self.assertIn("no such file", str(ctx.exception))
            self.assertIn(missing, str(ctx.exception))

    @unittest.skipIf(os.name == "nt", "executing a directory behaves differently on Windows")
    @unittest.skipIf(hasattr(os, "getuid") and os.getuid() == 0, "root can execute paths without an x bit")
    def test_explains_a_binary_that_is_there_but_not_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            # a directory can never be exec()'d: PermissionError, same family
            # of failure as a file missing its executable bit.
            with self.assertRaises(StartupError) as ctx:
                run(directory, [])
            self.assertIn("not executable", str(ctx.exception))


class ArgumentsTests(unittest.TestCase):
    def test_arguments_are_passed_through_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "argv.json")
            script = "import sys, json; json.dump(sys.argv[1:], open({!r}, 'w'))".format(output)
            args = ["--report-html=./report", "src", "a value with spaces"]

            code = run(sys.executable, ["-c", script] + args)

            self.assertEqual(code, 0)
            with open(output) as stream:
                self.assertEqual(json.load(stream), args)


class CwdTests(unittest.TestCase):
    def test_the_child_runs_in_the_given_cwd(self):
        with tempfile.TemporaryDirectory() as directory:
            script = "import os; open('cwd.txt', 'w').write(os.getcwd())"

            code = run(sys.executable, ["-c", script], cwd=directory)

            self.assertEqual(code, 0)
            with open(os.path.join(directory, "cwd.txt")) as stream:
                self.assertEqual(os.path.realpath(stream.read()), os.path.realpath(directory))


if __name__ == "__main__":
    unittest.main()
