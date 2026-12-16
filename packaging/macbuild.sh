set -e
py=python
export PYTHONPATH="$(cd .. && pwd)"
export PYINSTALLER_CONFIG_DIR="$PWD/pyinstaller-cache"
"$py" -B icon.py
iconutil -c icns Planner.iconset
"$py" -B -m PyInstaller --windowed --name 'Student Planner' --target-arch arm64 --icon Planner.icns --osx-bundle-identifier com.layzy.studentplanner --add-data ../app/resources:app/resources --hidden-import PyQt6.QtSvg --hidden-import PyQt6.QtSvgWidgets --hidden-import qtpy.QtWidgets --hidden-import qtpy.QtGui --hidden-import qtpy.QtCore --exclude-module tkinter --exclude-module PIL --exclude-module reportlab --exclude-module PyQt6.QtWebEngineCore --exclude-module PyQt6.QtWebEngineWidgets --workpath macbuild --distpath dist ../main.py > macbuild.log 2>&1 || { tail -38 macbuild.log; exit 1; }
tail -10 macbuild.log

app='dist/Student Planner.app'
for field in CFBundleShortVersionString CFBundleVersion; do
    plutil -replace "$field" -string 0.11.0 "$app/Contents/Info.plist"
done
codesign --force --deep --sign - "$app"
codesign --verify --strict --deep "$app"
