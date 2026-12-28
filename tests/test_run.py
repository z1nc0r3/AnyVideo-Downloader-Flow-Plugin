"""Tests for run.py"""

import json
import os
import shutil
import subprocess
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Stands in for plugin/main.py: like pyflowlauncher, it opens a relative log on import.
STUB_MAIN = """
import json
import os

with open("plugin.log", "a"):
    pass


class plugin:
    @staticmethod
    def run():
        print(json.dumps(os.getcwd()))
"""


def test_runs_from_install_folder_whatever_the_working_directory(tmp_path):
    install_dir = tmp_path / "Plugins" / "AnyVideo Downloader-1.0.0"
    (install_dir / "plugin").mkdir(parents=True)
    (install_dir / "plugin" / "main.py").write_text(STUB_MAIN)
    shutil.copy(os.path.join(PROJECT_ROOT, "run.py"), install_dir)
    launch_dir = tmp_path / "launched from here"
    launch_dir.mkdir()

    # Flow Launcher starts Python plugins through runpy with the full path to run.py.
    code = (
        "import runpy; "
        f"runpy.run_path({str(install_dir / 'run.py')!r}, None, '__main__')"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=launch_dir,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0, result.stderr
    assert os.path.samefile(json.loads(result.stdout), install_dir)
    assert (install_dir / "plugin.log").exists()
    assert not (launch_dir / "plugin.log").exists()
