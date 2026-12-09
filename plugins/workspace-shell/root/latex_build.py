"""Trusted entry point for the PADataset paper's unprivileged build profile."""

import hashlib
import os
from pathlib import Path
import re
import resource
import subprocess
import sys


OUTPUT = Path("/latex-output")
MANUSCRIPT = Path("/workspace/papers/dqnguard_journal_extension/manuscript")
HERO_DIR = MANUSCRIPT.parent / "figures"
FIG02_STEM = "fig02_surrogate_dependence"
FIG02_SCRIPT = "make_fig02_surrogate_dependence.py"
FIG03_STEM = "fig03_geometry_adaptive_regime"
FIG03_SCRIPT = "make_fig03_geometry_adaptive_regime.py"
FIG04_STEM = "fig04_residual_risk"
FIG04_SCRIPT = "make_fig04_residual_risk.py"
HERO_NAME = "hero_dqnguard_geometry_pipeline_v4.tex"
HERO_SHA256 = "e21d5466046036db706dfe4002d2f04276c01049354fdf869f00c8a1f65a802a"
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


def compile_hero():
    if Path.cwd() != HERO_DIR:
        raise RuntimeError("unexpected Figure 1 directory")
    if any(not os.access(exe, os.X_OK) for exe in (COMMAND[0], "/usr/bin/pdftoppm")):
        raise RuntimeError("Figure 1 requires /usr/bin/pdflatex and /usr/bin/pdftoppm")
    source = HERO_DIR / HERO_NAME
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 64 * 1024:
        raise RuntimeError("Figure 1 source must be a regular file within its size budget")
    if hashlib.sha256(source.read_bytes()).hexdigest() != HERO_SHA256:
        raise RuntimeError("Figure 1 source does not match the locked v4 digest")
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE, MAX_FILE))
    env = dict(os.environ, TEXMFOUTPUT=str(OUTPUT), TEXMFVAR="/tmp/texmf-var", openout_any="p")
    subprocess.run([*COMMAND[:-1], "-jobname=main", HERO_NAME], env=env, check=True)
    preview(OUTPUT / "main.pdf", env)


def preview(pdf, env):
    subprocess.run([
        "/usr/bin/pdftoppm", "-f", "1", "-l", "1", "-scale-to", "1400", "-png", "-singlefile",
        str(pdf), str(OUTPUT / "preview"),
    ], env=env, check=True)


def render_figure_two():
    render_publication_plot(FIG02_SCRIPT, FIG02_STEM)


def render_figure_three():
    render_publication_plot(FIG03_SCRIPT, FIG03_STEM)


def render_figure_four():
    render_publication_plot(FIG04_SCRIPT, FIG04_STEM)


def render_publication_plot(script_name, stem):
    if Path.cwd() != HERO_DIR:
        raise RuntimeError("unexpected publication figure directory")
    if any(not os.access(exe, os.X_OK) for exe in ("/usr/bin/python3", "/usr/bin/pdftoppm")):
        raise RuntimeError("publication figure requires system Python 3 and pdftoppm")
    script = HERO_DIR / script_name
    if script.is_symlink() or not script.is_file():
        raise RuntimeError("missing regular publication figure renderer")
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE, MAX_FILE))
    env = dict(os.environ, MPLBACKEND="Agg", MPLCONFIGDIR="/tmp/dqnguard-mpl")
    # Match the existing bounded Python profile: the sandbox does not mount
    # the host ld.so cache that normally locates Ubuntu's BLAS alternatives.
    # Ubuntu's system configuration under /etc is outside the sandbox.
    # Use the distribution defaults already present on the read-only /usr mount.
    plot_env = dict(env, MATPLOTLIBRC="/usr/share/matplotlib/matplotlib.conf/matplotlibrc", LD_LIBRARY_PATH=(
        "/usr/lib/x86_64-linux-gnu/blas:"
        "/usr/lib/x86_64-linux-gnu/lapack:"
        "/usr/lib/x86_64-linux-gnu:"
        "/lib/x86_64-linux-gnu"
    ))
    subprocess.run(
        ["/usr/bin/python3", "-I", "-B", str(script), "--output-dir", str(OUTPUT)],
        env=plot_env, check=True,
    )
    table = OUTPUT / "data" / f"{stem}.csv"
    expected_table = HERO_DIR / "data" / f"{stem}.csv"
    if table.read_bytes() != expected_table.read_bytes():
        raise RuntimeError("generated publication figure plotting CSV differs from the verified table")
    preview(OUTPUT / f"{stem}.pdf", env)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["compile-hero"]:
            compile_hero()
        elif sys.argv[1:] == ["render-fig02"]:
            render_figure_two()
        elif sys.argv[1:] == ["render-fig03"]:
            render_figure_three()
        elif sys.argv[1:] == ["render-fig04"]:
            render_figure_four()
        elif not sys.argv[1:]:
            main()
        else:
            raise RuntimeError("unknown fixed LaTeX operation")
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"LATEX_BUILD_FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
