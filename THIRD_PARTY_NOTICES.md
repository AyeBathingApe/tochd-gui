# Third-Party Notices

`tochd-gui` is an independent project, but it acknowledges and depends on the
following third-party projects. None of them are redistributed in this
repository — they are listed here for credit and to help users find the
upstream sources.

---

## tochd (inspiration only)

- **Project:** https://github.com/thingsiplay/tochd
- **Author:** Tuncay D.
- **License:** MIT

`tochd-gui` was inspired by `tochd` and reuses the project name as a prefix
to acknowledge that. No source code from `tochd` is included in this
repository, and `tochd-gui` does not call `tochd.py` at runtime. If any code
from `tochd` is ever added in the future, it will be accompanied by the
original copyright notice and MIT license text as required.

The MIT license text from the original project is reproduced here for
reference:

```
MIT License

Copyright (c) 2022 Tuncay D.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## MAME / chdman (runtime dependency, user-supplied)

- **Project:** https://www.mamedev.org/
- **Source:** https://github.com/mamedev/mame
- **License:** BSD-3-Clause (with portions under GPL-2.0+; see MAME's COPYING)
- **Authors:** The MAME development team and contributors

`chdman.exe` is the conversion tool that performs the actual ISO→CHD work.
It is **not** included in this repository or in `tochd-gui.exe`. Users
download it themselves from the official MAME releases.

If you redistribute a bundle that includes `chdman.exe`, you must comply with
MAME's BSD-3-Clause license — at minimum, include MAME's `COPYING` file and
preserve the copyright notices. See the upstream project for details.

---

## PyInstaller (build-time only)

- **Project:** https://github.com/pyinstaller/pyinstaller
- **License:** GPL-2.0-or-later with a runtime exception that explicitly
  permits packaging non-GPL applications into stand-alone executables.

PyInstaller is used only to package `tochd_gui.py` into `tochd-gui.exe`.
It is not a runtime dependency of the produced executable in any way that
imposes licensing requirements on this project (per its bootloader
exception).

---

## Python Standard Library — Tkinter / Tcl-Tk

- **Project:** https://www.python.org/, https://www.tcl.tk/
- **License:** Python Software Foundation License / Tcl/Tk BSD-style license

Tkinter is part of CPython's standard library. The Tcl/Tk runtime needed for
the GUI is bundled by PyInstaller automatically when building `tochd-gui.exe`.
