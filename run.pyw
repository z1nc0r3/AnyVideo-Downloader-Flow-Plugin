# This file is .pyw on purpose. Flow Launcher runs ".py" entry files through generated
# code that breaks when the install path contains an apostrophe (e.g. C:\Users\Sam's PC).
# Any other extension is executed directly.
import json
import os
import sys

RELEASES_URL = "https://github.com/z1nc0r3/AnyVideo-Downloader-Flow-Plugin/releases"

plugindir = os.path.abspath(os.path.dirname(__file__))
for path in (
    plugindir,
    os.path.join(plugindir, "lib"),
    os.path.join(plugindir, "plugin"),
):
    if path not in sys.path:
        sys.path.insert(0, path)

# pyflowlauncher opens "plugin.log" relative to the working directory on import.
# Flow Launcher can start us from a non-writable one (e.g. System32), so switch to
# the folder this file is installed in first.
os.chdir(plugindir)


def incomplete_install_response(missing_module):
    """Build a query response asking the user to reinstall the plugin."""
    return {
        "Result": [
            {
                "Title": "AnyVideo Downloader is not fully installed",
                "SubTitle": (
                    f"Missing: {missing_module}. Please reinstall the plugin. If it "
                    "happens again, check if your antivirus blocked its files."
                ),
                "IcoPath": "Images/error.png",
                "JsonRPCAction": {
                    "Method": "Flow.Launcher.OpenUrl",
                    "Parameters": [RELEASES_URL],
                },
            }
        ]
    }


if __name__ == "__main__":
    # When Flow Launcher fails to copy a file during installation, it deletes that
    # file's whole folder but keeps the rest, so "plugin" or "lib" can be missing.
    try:
        from plugin.main import plugin
    except ModuleNotFoundError as error:
        print(json.dumps(incomplete_install_response(error.name)))
    else:
        plugin.run()
