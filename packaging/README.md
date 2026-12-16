# Building Student Planner 0.11.0

Start in the source root containing `app/` and `main.py`. Use a fresh working copy for each build. On macOS with Xcode command line tools, create an isolated environment and run the following commands.

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt PyQt6-Qt6==6.7.3 PyQt6-sip==13.13.1 QtPy==2.4.3 packaging==26.4 Pillow
python -m unittest discover -s tests
cd packaging
```

## macOS arm64

```sh
python -m pip install PyInstaller==6.22.3
sh macbuild.sh
```

This produces an ad hoc signed `dist/Student Planner.app` on Apple silicon.

## Windows and Linux x64

Put Zig on PATH. The scripts use Zig's C cross compiler and resource compiler, pip, and pbs-installer with metadata for CPython 3.13.18. The original standalone runtimes came from the 20261215 release.

```sh
python -m pip install pbs-installer
python icon.py
sh compile.sh
python fetch.py
python assemble.py
```

The C launcher resolves its own location and starts the bundled interpreter in isolated mode. The Python launcher loads Qt plugins from the adjacent packages directory. The two `used-*.txt` lists describe the native dependencies retained for this version. Review them if changing Qt modules or dependencies. Outputs are in `dist/windows/StudentPlanner` and `dist/linux/StudentPlanner`.

## Redistribution

Keep the complete runtime folders together. Include the user guide, license files, dependency notices, matching source and build scripts with the app. Preserve executable permissions and symbolic links when archiving macOS and Linux builds. The macOS app itself must remain unchanged after signing. Regenerate SHA-256 checksums after packaging.
