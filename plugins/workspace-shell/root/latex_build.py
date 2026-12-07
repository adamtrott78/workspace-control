"""Trusted entry point for the PADataset paper's unprivileged build profile."""

import os
from pathlib import Path
import re
import resource
import subprocess
import sys


OUTPUT = Path("/latex-output")
MANUSCRIPT = Path("/workspace/papers/dqnguard_journal_extension/manuscript")
COMMAND = [
    "/usr/bin/pdflatex",
    "-no-shell-escape",
    "-no-mktex=pk",
    "-no-mktex=tfm",
    "-interaction=nonstopmode",
    "-halt-on-error",
    "-file-line-error",
    f"-output-directory={OUTPUT}",
    "main.tex",
]
UNRESOLVED = re.compile(r"(?:citation|reference)[^\n]*undefined|undefined references", re.I)
MAX_FILE = 16 * 1024 * 1024


def main():
    if Path.cwd() != MANUSCRIPT:
        raise RuntimeError("unexpected manuscript directory")
    if any(not os.access(exe, os.X_OK) for exe in (COMMAND[0], "/usr/bin/bibtex")):
        raise RuntimeError("Lambda must already provide /usr/bin/pdflatex and /usr/bin/bibtex")
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE, MAX_FILE))
    env = dict(os.environ, TEXMFOUTPUT=str(OUTPUT), TEXMFVAR="/tmp/texmf-var", openout_any="p")
    bib_env = dict(env, BIBINPUTS=f"{MANUSCRIPT}{os.pathsep}")
    subprocess.run(COMMAND, env=env, check=True)
    subprocess.run(["/usr/bin/bibtex", "main"], cwd=OUTPUT, env=bib_env, check=True)
    for _ in range(2):
        subprocess.run(COMMAND, env=env, check=True)
    log = (OUTPUT / "main.log").read_text(encoding="utf-8", errors="replace")
    if UNRESOLVED.search(log):
        raise RuntimeError("final LaTeX pass contains unresolved citations or references")
    if "Overfull " in log:
        print("Review: final LaTeX pass reports an overfull box.", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"LATEX_BUILD_FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
