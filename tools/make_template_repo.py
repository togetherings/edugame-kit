"""
Makes the files of the template repository (github.com/togetherings/edugame-template):
the starter game from "edugame new --github", and the README in tools/template-repo/.

    python tools/make_template_repo.py OUT_FOLDER

The workflow .github/workflows/template.yml runs this whenever the starter changes on main,
and pushes the result to the template repository. Standard library only.
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from edugame import cli  # noqa: E402


def make(out):
    if os.path.exists(out):
        shutil.rmtree(out)
    cli.main(["new", out, "--github", "--id", "org.example.my-game", "--title", "My game"])
    # The template repository's own README (how to use the template) instead of a game's. The starter's
    # edugame.json already keeps README.md and the other repository files out of the zips.
    shutil.copy(os.path.join(ROOT, "tools", "template-repo", "README.md"), os.path.join(out, "README.md"))
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    make(sys.argv[1])
