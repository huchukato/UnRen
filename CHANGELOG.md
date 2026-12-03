# Changelog

### v0.9.2
- Removed Ren'Py SDK path configuration: the bundled unrpyc v2.x decompiler is self-contained (fake renpy package) and no longer needs the SDK
- Removed the interactive SDK path prompt and the misleading "requires Ren'Py SDK" warning
- unrpyc decompiler updated with Ren'Py 8.5/8.6 testsuite decompilation support (works with games built on Ren'Py SDK up to 8.6.2)

### v0.9.1
- Added option to copy URM (Universal Ren'Py Mod) to game folder
- Added URM credits and documentation
- Added automatic OS detection for cross-platform support (Linux/macOS)
- Now uses xdg-open on Linux and open on macOS for opening directories

### v0.9.0
- Major upgrade: Updated to Python 3
- Updated to unrpyc v2.x (Python 3)
- Updated rpatool for Python 3
- Added Ren'Py SDK configuration
- Interactive input for SDK path
- Improved decompiler warnings
- Verbose output for RPA extraction

### v0.8.2
- Switch shell back to bash
- Various fixes and improvements

(For complete changelog of previous versions, see comments in UnRen.command file)
