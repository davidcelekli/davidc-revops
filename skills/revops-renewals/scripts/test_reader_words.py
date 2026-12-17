"""What a reader sees: no option, setting, skill name or path in any report (stdlib only)."""
import ast
import glob
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import renewals as m  # noqa: E402

SCRIPT = os.path.join(HERE, "renewals.py")
SETTINGS = "|".join(sorted((k for k in m.DEFAULTS if "_" in k), key=len, reverse=True))
LEAK = re.compile(r"(?<![\w-])--[a-z][a-z-]+|(?<![\w/-])revops-[a-z-]+|\b[\w-]+/[\w./-]+\.(?:md|json|csv|py)\b|\bSKILL\.md|\bconfig\b|"
                  rf"(?<![\w:/.-])(?:{SETTINGS})(?![\w/]|\.\w|-\w)")


def leaks(text):
    return sorted(set(LEAK.findall(re.sub(r"\(https?://[^)\s]*\)", "()", text))))


class ReaderWords(unittest.TestCase):
    def test_kept_reports(self):
        files = [f for f in glob.glob(os.path.join(HERE, "..", "..", "..", "examples", "renewals", "**", "*.md"), recursive=True)
                 if not os.path.basename(f).lower().startswith(("readme", "prep"))]
        self.assertTrue(files)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                self.assertEqual(leaks(fh.read()), [], f)

    def test_a_run_with_the_least_input_says_what_is_missing_in_plain_words(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "in.csv"), os.path.join(d, "o")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write('contract_id,account,owner,start_date,end_date,annual_value,currency,notice_days,auto_renew\nC1,Oak,Ana,2025-02-01,2027-01-31,1000,SEK,30,yes\n')
            p = subprocess.run([sys.executable, SCRIPT, "--contracts", src, "--as-of", "2026-12-01", "--out", out],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            text = ""
            for f in glob.glob(os.path.join(out, "*.md")):
                with open(f, encoding="utf-8") as fh:
                    text += fh.read()
        self.assertEqual(leaks(text), [])
        for said in ['needs a customer activity file']:
            self.assertIn(said, text)

    def test_every_sentence_in_the_code_comes_out_plain(self):
        with open(SCRIPT, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value.strip() and "\\" not in n.value \
                    and n.value != m.__doc__:
                self.assertEqual(leaks(m.for_reader(n.value)), [], f"line {n.lineno}: {n.value[:90]}")

    def test_the_readers_own_words_stay(self):
        for text in ("Acme--Nord (acme.com/price-list.pdf) pays 3--4 invoices", "column close_date, row 4 of deals.csv",
                     "[operator](https://example.com/wiki/areas/x.md)"):
            self.assertEqual(m.for_reader(text), text)
        flag, noun = next(iter(m.INPUT_WORDS.items()))
        self.assertEqual(m.for_reader(f"no {noun} (--{flag}); needs --{flag}; in --{flag}"),
                         f"no {noun}; needs {'an' if noun[0] in 'aeio' else 'a'} {noun}; in the {noun}")


if __name__ == "__main__":
    unittest.main()
