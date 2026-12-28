# This file is .pyw on purpose. Flow Launcher runs ".py" entry files through generated
# code that breaks when the install path contains an apostrophe (e.g. C:\Users\Sam's PC).
# Any other extension is executed directly.
import os
import sys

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


if __name__ == "__main__":
    from plugin.main import plugin
    plugin.run()
