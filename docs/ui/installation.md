# Installation

LUMA UI 0.8 uses the Python standard-library Tkinter binding. Install LUMA in a Python 3.10+ environment that includes Tcl/Tk support.

```bash
python -m pip install -e .
luma app init my-app
cd my-app
luma app dev
```

On many Linux distributions, Tk support is a separate system package (often python3-tk). macOS Python distributions should include Tk support; Windows python.org installers provide the Tcl/Tk option. A display server/window session is required to open a desktop window.

No third-party Python packages are required for the initial desktop renderer. Headless tests use the mock renderer and do not create a display.
