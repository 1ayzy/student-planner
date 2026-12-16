import os,sys,stat,tarfile,shutil,hashlib,zipfile
from pathlib import Path
src=Path('..')
for platform in ('windows','linux'):
    win=platform=='windows'
    d=Path('dist')/platform/'StudentPlanner'
    d.mkdir(exist_ok=True,parents=True)
    (d/'planner').mkdir()
    for f in (src/'app').rglob('*'):
        if f.is_file() and f.suffix in ('.py','.qss','.svg'):
            target=d/'planner'/f.relative_to(src)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(f,target)
    shutil.copyfile(src/'main.py',d/'planner/main.py')
    shutil.copyfile('launch.py',d/'planner/launch.py')
    for name in ('README.md','LICENSE','Licenses','THIRD_PARTY_NOTICES.md'):
        path=src/name
        if path.is_dir(): shutil.copytree(path,d/name)
        else: shutil.copyfile(path,d/name)
    shutil.copy2('StudentPlanner'+('.exe' if win else ''),d)
    if not win:shutil.copyfile('Planner.iconset/icon_512x512.png',d/'StudentPlanner.png')
    runtime=d/'runtime'
    if not runtime.exists():
        with tarfile.open('downloads/'+platform+'.tar.gz') as z:
            members=[]
            for member in z:
                path=Path(member.name)
                rel=path.parts[1:]
                if not rel or not member.isfile():continue
                if any(x in rel for x in ('__pycache__','test','site-packages','ensurepip','tkinter','idlelib','turtledemo','config-3.13-x86_64-linux-gnu')):continue
                if win:
                    if rel[0] in ('include','libs','tcl','Scripts'):continue
                else:
                    if rel[0] != 'lib' and rel!=('bin','python3.13'):continue
                member.name=str(Path(*rel))
                members.append(member)
            z.extractall(runtime,members=members,filter="data")
        if not win:
            assert (runtime/'lib/libpython3.13.so.1.0').is_file()
            (runtime/'bin/python3.13').chmod(0o755)
            (runtime/'lib/libpython3.13.so').symlink_to('libpython3.13.so.1.0')
    for wh in sorted((Path('downloads')/platform).glob('*.whl')):
        with zipfile.ZipFile(wh) as z:
            for path in z.namelist():
                if path.endswith(('.pyi','.sip')) or path.startswith(('PyQt6/bindings/','PyQt6/Qt6/qml/','PyQt6/Qt6/translations/','PyQt6/Qt6/libexec/','PyQt6/Qt6/resources/','PyQt6/uic/','qtawesome/tests/','qtpy/tests/')):continue
                if path.startswith('PyQt6/Qt6/plugins/') and path.split('/')[3] not in ('platforms','platformthemes','imageformats','iconengines','styles','xcbglintegrations','wayland-shell-integration','wayland-decoration-client','wayland-graphics-integration-client','wayland-egl','platforminputcontexts'):continue
                if path.startswith('PyQt6/') and path.count('/')==1 and path.endswith(('.pyd','.so')):
                    if Path(path).name.split('.')[0] not in ('QtCore','QtGui','QtWidgets','QtSvg','QtSvgWidgets','QtDBus','QtNetwork','QtPrintSupport','sip'):continue
                z.extract(path,d/'packages')
    assert all((d/'planner'/x).exists() for x in ['app/resources/styles/planner.qss','app/dialogs/tutorial.py','app/config.py'])
    assert not list(d.rglob('data.json')) and not list(d.rglob('settings.json'))
    print(d,len(list(d.rglob('*'))))

for sysname in ('windows','linux'):
    used=set(Path('used-'+sysname+'.txt').read_text().splitlines())
    root=Path('dist')/sysname/'StudentPlanner'
    win=sysname=='windows'
    extra=Path('unused')/sysname
    extra.mkdir(exist_ok=True,parents=True)
    for lib in (root/'packages/PyQt6/Qt6'/('bin' if win else 'lib')).iterdir():
        name=lib.name.lower() if win else lib.name
        if name.startswith(('qt6','libQt6')) and name not in used and 'opengl' not in name.lower():
            shutil.move(lib,extra/lib.name)
    info=('''Student Planner 0.11.0 · Windows x64

Распакуй папку StudentPlanner целиком. Запусти StudentPlanner.exe.
Оставь рядом папки runtime, packages и planner. Устанавливать Python не нужно.
Данные хранятся в %APPDATA%\\StudentPlanner.

Extract the whole folder. Run StudentPlanner.exe. Keep runtime, packages
and planner beside the executable. No separate Python installation is needed.
''' if win else '''Student Planner 0.11.0 · Linux x86_64

Распакуй архив целиком и запусти ./StudentPlanner из распакованной папки.
Если файловый менеджер сбросил права, выполни chmod +x StudentPlanner runtime/bin/python3.13
Оставь папки runtime, packages и planner рядом с исполняемым файлом.
Python и Qt входят в комплект. Требуется графический сеанс X11 или Wayland
на системе с glibc. При ошибке xcb проверь системные пакеты ниже.
Данные хранятся в $XDG_DATA_HOME/StudentPlanner или ~/.local/share/StudentPlanner.

Extract the entire archive and run ./StudentPlanner. Keep runtime, packages
and planner alongside it. Python and Qt are bundled. Use a glibc desktop
with X11 or Wayland. If the xcb plugin cannot load, check your distribution's
desktop libraries. Common Debian and Ubuntu package names include

libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0
libxcb-xkb1 libxkbcommon-x11-0 libgl1 libegl1 libdbus-1-3 libfontconfig1
''')
    (root/'START.txt').write_text(info+'\nREADME.md — руководство пользователя / user guide.\n',encoding='utf-8-sig' if win else 'utf8')
    for f in root.rglob('*'):
        if f.is_file() and ('__pycache__' in f.parts or f.name in ['data.json','settings.json','.DS_Store']):raise ValueError(f)
