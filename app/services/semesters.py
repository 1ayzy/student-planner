"""Архивы семестров и обратимые операции над вложениями."""
import json
import re
import shutil
import tempfile
from weakref import finalize
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from app.utils import paths


def directory():
    root = paths.backups_dir() / "semesters"
    root.mkdir(exist_ok=True,parents=True)
    return root


def attachment(name):
    if not name or Path(name).name != name or name in (".","..") or "/" in name or "\\" in name:
        raise ValueError("Недопустимое имя файла")
    path = paths.files_dir()/name
    if path.is_symlink() or paths.files_dir().is_symlink():
        raise ValueError("Ссылки на внешние файлы не поддерживаются")
    return path


class FileMove:
    """Обратимое перемещение. Существующий файл никогда не перезаписываем."""
    def __init__(self,source=None,target=None):
        self.temp = None
        if source is None or target is None:
            self.temp = tempfile.TemporaryDirectory(dir=paths.app_data_dir(),prefix=".undo-")
            finalize(self,self.temp.cleanup)
            slot = Path(self.temp.name)/"file"
            source,target = source or slot,target or slot
        self.source,self.target = source,target

    def swap(self):
        if self.target.exists() or self.target.is_symlink():
            raise FileExistsError(f"Файл уже существует · {self.target.name}")
        self.source.rename(self.target)
        self.source,self.target = self.target,self.source


class SemesterFiles:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(dir=paths.app_data_dir(),prefix=".semester-")
        finalize(self,self.temp.cleanup)
        self.folder = Path(self.temp.name)/"files"
        self.folder.mkdir()

    def swap(self):
        live = paths.files_dir()
        old = self.folder.with_name("previous") if self.folder.name=="files" else self.folder.with_name("files")
        live.rename(old)
        try:
            self.folder.rename(live)
        except OSError:
            old.rename(live)
            raise
        self.folder = old


def archive(data,label=""):
    folder = paths.files_dir()
    if folder.is_symlink():
        raise ValueError("Папка вложений не должна быть ссылкой")
    for record in data["files"]:
        if not attachment(record["rel_path"]).is_file():
            raise ValueError("Не найден файл · "+record["original_name"])
    stamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
    title = re.sub(r"[^\w .()-]+","",label).strip()[:65] or "Семестр"
    dest = directory()/f"{stamp} · {title}.zip"
    with tempfile.TemporaryDirectory(dir=directory()) as tmp:
        pending = Path(tmp)/"pending.zip"
        with ZipFile(pending,"w",ZIP_DEFLATED,strict_timestamps=False) as z:
            z.writestr("data.json",json.dumps(data,ensure_ascii=False,indent=2))
            for f in folder.iterdir():
                if f.is_symlink() or not f.is_file():
                    raise ValueError("В папке вложений есть вложенная папка или ссылка · "+f.name)
                z.write(attachment(f.name),"files/"+f.name)
        with ZipFile(pending) as z:
            if z.testzip() or json.loads(z.read("data.json"))!=data:
                raise ValueError("Архив не прошёл проверку")
        pending.rename(dest)
    return dest


def unpack(path,folder):
    with ZipFile(path) as z:
        data = json.loads(z.read("data.json"))
        required = {"tasks":("title","status","priority","important"),
                    "subjects":("name","assessment_type"),"materials":("title","url"),
                    "files":("original_name","rel_path"),"marks":("name",)}
        for key,fields in required.items():
            records = data.get(key)
            if not isinstance(records,list) or not all(isinstance(r,dict) and r.get("id")
                    and all(field in r for field in fields) for r in records):
                raise ValueError("Некорректный архив семестра")
        for member in z.infolist():
            if member.filename=="data.json":
                continue
            if not member.filename.startswith("files/"):
                raise ValueError("Неизвестный формат архива")
            name = attachment(member.filename[6:]).name
            with z.open(member) as src,(folder/name).open("xb") as dst:
                shutil.copyfileobj(src,dst)
        for record in data["files"]:
            if not (folder/attachment(record["rel_path"]).name).is_file():
                raise ValueError("В архиве отсутствует вложение")
        return data
