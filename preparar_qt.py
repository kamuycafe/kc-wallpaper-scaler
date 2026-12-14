"""One-time setup from official PyPI wheels, independent of AI downloads."""
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4
import sys
from tempfile import TemporaryDirectory
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'runtime/Lib/site-packages'
TARGET = SITE / 'kc-qt'
INDEX = 'c8ea48861f765008d869b61341027181c3944fb9ddd68bdf1a6f75c6018dd5c7'
FILES = 'd531b8d62938190f89a3df044608bf9186dec7e5b5386742803a6e489b2ac6a5'


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(path.name + ': SHA-256')
    return data.decode('utf-8-sig')


def install(folder=None, repair=False):
    if TARGET.is_symlink() or TARGET.is_junction() or (TARGET.exists() and not repair):
        raise FileExistsError('kc-qt já existe. A instalação atual foi preservada.')
    manifest = checked(ROOT / 'qt.sha256', FILES)
    expected = {name: digest for digest, name in
                (row.split('  ', 1) for row in manifest.splitlines())}
    sources = json.loads(checked(ROOT / 'docs/WHEELS-QT.json', INDEX))
    transferred = 0
    size = sum(spec["bytes"] for spec in sources)
    with TemporaryDirectory(dir=SITE, prefix='.preparar-') as tmp:
        work = Path(tmp)
        stage = work / 'qt'
        for spec in sources:
            name, url = spec['nome'], spec['url']
            if urlsplit(url).netloc != 'files.pythonhosted.org' or not url.startswith('https://'):
                raise ValueError('Origem inválida')
            print(name, flush=True)
            archive = work / name
            total, h = 0, sha256()
            with (folder.joinpath(name).open('rb') if folder is not None else
                  build_opener(DirectOnly()).open(url, timeout=45)) as source, archive.open('xb') as out:
                while chunk := source.read(262144):
                    total += len(chunk)
                    if total > spec['bytes']:
                        raise ValueError('Tamanho inválido')
                    h.update(chunk)
                    out.write(chunk)
                    print("PROGRESS", (transferred + total)*95//size, flush=True)
            if total != spec['bytes'] or h.hexdigest() != spec['sha256_esperado']:
                raise ValueError(name + ': SHA-256')
            transferred += total
            with ZipFile(archive) as wheel:
                for key in list(expected):
                    if key not in wheel.NameToInfo:
                        continue
                    content = wheel.read(key)
                    if sha256(content).hexdigest() != expected.pop(key):
                        raise ValueError(key + ': SHA-256')
                    dst = stage / key
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(content)
        if expected:
            raise ValueError('Conjunto incompleto')
        print("PROGRESS 98", flush=True)
        previous = None
        if repair and TARGET.is_dir():
            previous = SITE / ("kc-qt-backup-" + uuid4().hex)
            TARGET.rename(previous)
        try:
            stage.rename(TARGET)
        except OSError:
            if previous is not None:
                previous.rename(TARGET)
            raise
        print("PROGRESS 100", flush=True)


def main():
    if "--gui" in sys.argv:
        install(ROOT / "wheels" if "--local" in sys.argv else None, repair=True)
        return 0
    local = ROOT / 'wheels'
    if local.is_dir():
        print('Instalar Qt de wheels locais? / Install Qt from local wheels?')
    else:
        print('KC Wallpaper Scaler 2.0.2 | Qt, PySide6 Essentials + Shiboken6 6.12.1')
        print('Baixar do PyPI? / Download from PyPI? 83.2 MB (files.pythonhosted.org)')
    print('LGPLv3 | docs/FONTES-LGPL.md | S/Y = Sim/Yes, Enter = Cancelar/Cancel')
    if input('> ').strip().lower() not in ('s', 'y', 'sim', 'yes'):
        return 1
    install(local if local.is_dir() else None, repair=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as error:
        print('Falha / Setup failed:', error)
        if "--gui" not in sys.argv and sys.stdin.isatty():
            input('Enter')
        sys.exit(2)
