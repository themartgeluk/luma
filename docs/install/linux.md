# Linux installation

## Supported build

The Phase 24 packaging workflow targets x86_64 on Ubuntu 24.04. The output is a portable TAR.GZ archive, not a DEB or RPM package. Other distributions may work, but are not claimed as tested by this workflow.

## Install

Extract the archive and run:

```sh
sh install.sh
```

The default destination is ~/.local/opt/luma and the command symlink is ~/.local/bin/luma. The installer does not edit shell profile files. If necessary, add:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

Run luma version, luma setup --check and luma hello.luma.

The portable distribution bundles Python for interpreter execution. It does not bundle a C compiler. Install GCC or Clang separately only if you intend to use luma build. The LUMA UI currently uses Tkinter; some Linux systems may require their distribution's Tk package for GUI applications.

## Remove

Run luma setup --uninstall and confirm, or run uninstall.sh from the installation directory. It removes only the symlink that points into this LUMA installation and the installation directory. It preserves user configuration and project files.
