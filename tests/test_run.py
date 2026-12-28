"""Tests for run.pyw"""

import json
import os
import shutil
import subprocess
import sys

import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Stands in for plugin/main.py: like pyflowlauncher, it opens a relative log on import
# and reads the request from the first argument.
STUB_MAIN = """
import json
import os
import sys

with open("plugin.log", "a"):
    pass


class plugin:
    @staticmethod
    def run():
        print(json.dumps({"cwd": os.getcwd(), "request": json.loads(sys.argv[1])}))
"""

REQUEST = {"method": "query", "parameters": ["it's a test"]}


def entry_file():
    with open(os.path.join(PROJECT_ROOT, "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["ExecuteFileName"]


def install(folder, main_source=STUB_MAIN):
    folder.mkdir(parents=True)
    shutil.copy(os.path.join(PROJECT_ROOT, entry_file()), folder)
    if main_source is not None:
        (folder / "plugin").mkdir()
        (folder / "plugin" / "main.py").write_text(main_source)
    return folder


def launch(install_dir, cwd):
    """Start the plugin the way Flow Launcher starts entry files that are not .py."""
    result = subprocess.run(
        [sys.executable, "-B", str(install_dir / entry_file()), json.dumps(REQUEST)],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_entry_file_exists_and_avoids_flow_launcher_py_wrapper():
    # The wrapper Flow Launcher uses for .py files breaks on apostrophes in the path.
    assert os.path.isfile(os.path.join(PROJECT_ROOT, entry_file()))
    assert not entry_file().lower().endswith(".py")


@pytest.mark.parametrize("parent", ["Plugins", "Sam's PC"])
def test_runs_from_install_folder_whatever_the_working_directory(tmp_path, parent):
    install_dir = install(tmp_path / parent / "AnyVideo Downloader-1.0.0")
    launch_dir = tmp_path / "launched from here"
    launch_dir.mkdir()

    response = launch(install_dir, launch_dir)

    assert os.path.samefile(response["cwd"], install_dir)
    assert response["request"] == REQUEST
    assert (install_dir / "plugin.log").exists()
    assert not (launch_dir / "plugin.log").exists()


@pytest.mark.parametrize(
    "main_source, missing",
    [
        (None, "plugin"),
        ("import module_missing_from_lib", "module_missing_from_lib"),
    ],
)
def test_missing_files_show_reinstall_message(tmp_path, main_source, missing):
    install_dir = install(tmp_path / "AnyVideo Downloader-1.0.0", main_source)

    results = launch(install_dir, tmp_path)["Result"]

    assert len(results) == 1
    assert "not fully installed" in results[0]["Title"]
    assert f"Missing: {missing}." in results[0]["SubTitle"]
    assert results[0]["JsonRPCAction"]["Method"] == "Flow.Launcher.OpenUrl"
