"""Recipe test: `bmad-loop` runs the release, then a source copy, then the release again. It reads no network."""

import subprocess
import sys
import venv
from importlib import metadata
from pathlib import Path

SOURCE = Path(sys.prefix) / "share" / "bmad-loop" / "source"
RELEASE = metadata.version("bmad-loop")


def run(*command: str) -> str:
    done = subprocess.run(command, capture_output=True, text=True)
    assert done.returncode == 0, (command, done.stdout, done.stderr)
    return done.stdout.strip()


assert RELEASE in run("bmad-loop", "--version")
assert run("bmad-loop-install", "--status") == f"bmad-loop runs the packaged release, {RELEASE}"

newest = run("bmad-loop-install", "--dry-run")
assert "--no-deps" in newest and newest.count("git+https://github.com/bmad-code-org/bmad-loop.git") == 1
assert "bmad-loop.git@v1.2.3" in run("bmad-loop-install", "--ref", "v1.2.3", "--dry-run")
assert not SOURCE.exists(), "a dry run wrote something"

# A stand-in for the source copy, so that the switch is tested without a download.
venv.create(SOURCE, system_site_packages=True, with_pip=False)
(packages,) = SOURCE.glob("**/site-packages")
(packages / "bmad_loop").mkdir()
(packages / "bmad_loop" / "__init__.py").write_text("")
(packages / "bmad_loop" / "cli.py").write_text(
    "import sys\n\ndef main():\n    print('source copy', sys.argv[0], sys.argv[1:])\n    return 0\n"
)
said = run("bmad-loop", "run", "--dry-run")
assert said.startswith("source copy") and said.endswith("['run', '--dry-run']"), said
assert str(SOURCE) not in said, f"hooks would name the source copy, which --pinned removes: {said}"
assert run("bmad-loop-install", "--status").startswith("bmad-loop runs the source copy")

assert run("bmad-loop-install", "--pinned") == f"bmad-loop runs the packaged release, {RELEASE}"
assert not SOURCE.exists()
assert RELEASE in run("bmad-loop", "--version")
print("bmad-loop switches between the release and a source copy")
