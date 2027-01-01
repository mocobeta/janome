# Copyright 2015 moco_beta
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import importlib
import io
import os
import tomllib
import unittest
from contextlib import redirect_stdout
from unittest import mock

PYPROJECT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pyproject.toml")


class TestCli(unittest.TestCase):
    def test_console_script_entry_point(self):
        with open(PYPROJECT, "rb") as f:
            scripts = tomllib.load(f)["project"]["scripts"]
        module_name, _, attr = scripts["janome"].partition(":")
        func = getattr(importlib.import_module(module_name), attr)
        self.assertTrue(callable(func))

    def test_main_tokenizes_stdin(self):
        from janome.cli import main

        out = io.StringIO()
        # main() installs a SIGINT handler; keep it out of the test process.
        with (
            mock.patch("signal.signal"),
            mock.patch("sys.stdin", io.StringIO("すもももももももものうち\n")),
            redirect_stdout(out),
        ):
            main([])
        lines = out.getvalue().splitlines()
        self.assertEqual(7, len(lines))
        self.assertEqual("すもも\t名詞,一般,*,*,*,*,すもも,スモモ,スモモ", lines[0])
        self.assertEqual("うち\t名詞,非自立,副詞可能,*,*,*,うち,ウチ,ウチ", lines[-1])

    def test_main_decodes_stdin_with_enc(self):
        from janome.cli import main

        text = "すもももももももものうち\n"
        for enc in ("euc-jp", "cp932", "utf8"):
            with self.subTest(enc=enc):
                # The stream starts with another encoding, so the test fails if --enc is ignored.
                stdin = io.TextIOWrapper(io.BytesIO(text.encode(enc)), encoding="ascii")
                out = io.StringIO()
                with (
                    mock.patch("signal.signal"),
                    mock.patch("sys.stdin", stdin),
                    redirect_stdout(out),
                ):
                    main(["--enc", enc])
                surfaces = [line.split("\t")[0] for line in out.getvalue().splitlines()]
                self.assertEqual(["すもも", "も", "もも", "も", "もも", "の", "うち"], surfaces)


if __name__ == "__main__":
    unittest.main()
