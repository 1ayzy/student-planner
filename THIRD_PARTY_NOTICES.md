# Student Planner 0.11.0

[MIT](LICENSE) covers the author's original Student Planner code. The application combined with the GPL edition of PyQt6 is distributed under [GNU GPL version 3](Licenses/GPL-3.0.txt), without warranty. You may copy, modify and redistribute it under those terms. Each dependency retains its own copyright and license.

MIT относится к авторскому коду Student Planner. Приложение в комплекте с GPL-версией PyQt6 распространяется по [GNU GPL версии 3](Licenses/GPL-3.0.txt) без гарантий. Его можно копировать, изменять и распространять на условиях этой лицензии. У сторонних компонентов сохраняются свои лицензии и авторские права.

## Source code / Исходники

Each release archive includes the planner sources, tests and build scripts in `Source/` and the Python package source archives in `Source/dependencies/`. To rebuild, read `Source/packaging/README.md`. The original upstream sources are linked below.

В каждом архиве приложения папка `Source/` содержит исходники планера, тесты и скрипты сборки. В `Source/dependencies/` находятся исходные архивы пакетов Python. Инструкция по сборке лежит в `Source/packaging/README.md`. Ниже даны ссылки на исходники компонентов, включая Qt.

| Component | License and upstream source |
| --- | --- |
| PyQt6 6.7.1 © Riverbank Computing Limited | [GPLv3](Licenses/GPL-3.0.txt) · [Source](https://pypi.org/project/PyQt6/6.7.1/#files) |
| Qt 6.7.3 © The Qt Company Ltd and contributors | [Qt license notices](Licenses/PyQt6_Qt6-LICENSE) · [Qt 6.7.3 source archive](https://download.qt.io/archive/qt/6.7/6.7.3/single/qt-everywhere-src-6.7.3.tar.xz) · [Third-party notices](https://doc.qt.io/qt-6.7/licenses-used-in-qt.html) |
| PyQt6-sip 13.13.1 | [BSD](Licenses/pyqt6_sip-LICENSE) · [Source](https://pypi.org/project/PyQt6-sip/13.13.1/#files) |
| QtAwesome 1.3.1 and icon fonts | [MIT for the Python code](Licenses/QtAwesome-LICENSE.txt) · [Source and font credits](https://github.com/spyder-ide/qtawesome/tree/v1.3.1) |
| QtPy 2.4.3 | [MIT](Licenses/QtPy-LICENSE.txt) · [Source](https://pypi.org/project/QtPy/2.4.3/#files) |
| packaging 26.4 | [Apache 2.0](Licenses/packaging-LICENSE.APACHE) or [BSD](Licenses/packaging-LICENSE.BSD) · [Source](https://pypi.org/project/packaging/26.4/#files) |
| CPython for Windows and Linux | [Python license](Licenses/Python-3.13.txt) · [3.13.18](https://github.com/python/cpython/tree/v3.13.18) · [Standalone builds](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) |
| CPython for macOS | [Python license](Licenses/Python-3.14.txt) · [3.14.10](https://github.com/python/cpython/tree/v3.14.10) |
| PyInstaller bootloader for macOS | [Source and license with bootloader exception](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) |

Qt is dynamically linked. The Qt libraries can be replaced with compatible builds. Changes to a macOS application bundle require signing it again.

## Icon fonts included by QtAwesome

The upstream QtAwesome archive contains the original font credits. The following fonts are redistributed unchanged.

* Font Awesome 4.7 and 5.15.4 by Dave Gandy and Fonticons, Inc. and Elusive Icons 2.0 by Aristath Fellas use the [SIL Open Font License](Licenses/OFL-1.1.txt).
* Phosphor 1.3.0 by Phosphor Icons uses the [MIT license](Licenses/Phosphor-LICENSE).
* Material Design Icons 5.9.55 and 6.9.96 by Pictogrammers and Remix Icon 2.5.0 by Remix Design use [Apache 2.0](Licenses/packaging-LICENSE.APACHE).
* [Codicons](https://github.com/microsoft/vscode-codicons) 0.0.35 by Microsoft Corporation use [CC BY 4.0](Licenses/CC-BY-4.0.txt).
