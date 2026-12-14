"""Versioned optional components for the Windows portable application."""
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile

import instalar_fundo as installer
from .engine import Cancelled

CATALOG_DIGEST = "10078a4adf9017663a4151ac6327282ac0b7f1206eec26735b72dd66552cf049"
VERSIONS = {"upscale": "20220424", "background": "u2netp-ort1.24.4-dml1.15.4"}
SIZES = {"upscale": 45474481, "background": 252257187}
ENGINE_NAME = "realesrgan-ncnn-vulkan.exe"
HASHES = Path(__file__).with_name("component_hashes.json")


def catalog():
    """An explicit internal launcher supplies a pinned catalog outside the package."""
    location = os.environ.get("KC_INTERNAL_COMPONENT_CATALOG")
    if not location:
        return None
    try:
        with Path(location).open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) <= 65536 and sha256(raw).hexdigest() == CATALOG_DIGEST:
            return json.loads(raw)
    except OSError:
        pass
    return None


def checkpoint(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled()


def verify_payload(path, kind, cancel=None):
    expected = json.loads(HASHES.read_text("utf-8"))[kind]
    if not path.is_dir() or path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Pasta de componente inválida.")
    seen = set()
    for directory, folders, files in os.walk(path):
        checkpoint(cancel)
        for name in [*folders, *files]:
            f = Path(directory) / name
            if f.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("Vínculo inesperado no componente.")
        for name in files:
            f = Path(directory) / name
            key = f.relative_to(path).as_posix()
            if key not in expected:
                raise ValueError("Arquivo inesperado no componente.")
            with f.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != expected[key]:
                    raise ValueError("SHA-256 divergente no componente.")
            seen.add(key)
    if seen != expected.keys():
        raise ValueError("Componente incompleto.")


class ComponentStore:
    def __init__(self, root):
        self.root = root.absolute() / "data" / "components"

    def active(self, kind):
        try:
            bucket = self.root / kind
            generation = (bucket / "active").read_text("ascii").strip()
            version = re.escape(VERSIONS[kind])
            if not re.fullmatch(version + r"-[a-f0-9]{32}", generation):
                return None
            candidate = bucket / generation
            if candidate.is_dir() and candidate.resolve() == candidate.absolute():
                return candidate
        except (OSError, UnicodeError, ValueError):
            pass
        return None

    def install(self, kind, cancel, progress):
        spec = catalog()
        if spec is None:
            raise PermissionError("Downloads disponíveis somente na homologação interna.")
        if kind not in VERSIONS:
            raise ValueError("Componente desconhecido.")
        if os.name != "nt" or os.environ.get("PROCESSOR_ARCHITECTURE", "").upper() != "AMD64":
            raise ValueError("O catálogo requer Windows x64.")
        bucket = self.root / kind
        bucket.mkdir(parents=True, exist_ok=True)
        if bucket.resolve() != bucket.absolute():
            raise ValueError("Pasta de instalação inválida.")
        transferred = 0

        def fetch(entry, path):
            nonlocal transferred
            # The legacy lock records an upper bound for this wheel.
            if entry["name"] == "onnxruntime_directml-1.24.4-cp314-cp314-win_amd64.whl":
                entry = dict(entry, size=25571098)

            def received(count):
                progress(transferred + count, SIZES[kind], entry["name"])

            installer.download(entry, path, cancel=cancel, progress=received)
            transferred += entry["size"]

        with TemporaryDirectory(prefix=".stage-", dir=bucket) as workspace:
            workspace = Path(workspace)
            if kind == "background":
                installer.install(workspace, spec[kind], fetch=fetch, cancel=cancel)
                payload = workspace / "components/background"
                # The wheel contains tests excluded from the validated portable composition.
                self.select_background_files(payload, cancel)
            else:
                payload = workspace / "payload"
                self.unpack_upscale(workspace, payload, spec[kind], fetch, cancel)
            progress(transferred, SIZES[kind], "Verificando integridade…")
            verify_payload(payload, kind, cancel)
            self.activate(bucket, payload, kind, cancel)

    @staticmethod
    def select_background_files(path, cancel):
        expected = json.loads(HASHES.read_text("utf-8"))["background"]
        for file in path.rglob("*"):
            checkpoint(cancel)
            if file.is_file() and file.relative_to(path).as_posix() not in expected:
                file.unlink()

    @staticmethod
    def unpack_upscale(workspace, payload, entry, fetch, cancel):
        archive = workspace / "upscale.zip"
        fetch(entry, archive)
        expected = json.loads(HASHES.read_text("utf-8"))["upscale"]
        with ZipFile(archive) as source:
            members = source.infolist()
            if len(members) > 60 or sum(item.file_size for item in members) > 80_000_000:
                raise ValueError("Arquivo de ampliação fora dos limites.")
            for name in expected:
                matches = [m for m in members if m.filename == name]
                if len(matches) != 1:
                    if name.startswith("LICENSE-") and not matches:
                        local = Path(__file__).resolve().parent.parent / "docs" / "upscale-licenses" / name
                        target = payload / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(local, target)
                        continue
                    raise ValueError("Conteúdo do pacote de ampliação incompatível.")
                target = payload / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(matches[0]) as stream, target.open("xb") as output:
                    while chunk := stream.read(262144):
                        checkpoint(cancel)
                        output.write(chunk)

    @staticmethod
    def activate(bucket, payload, kind, cancel):
        checkpoint(cancel)
        generation = VERSIONS[kind] + "-" + uuid4().hex
        sealed = bucket / generation
        temp = None
        try:
            with NamedTemporaryFile(mode="w", encoding="ascii", dir=bucket,
                                    prefix=".active-", delete=False) as pointer:
                temp = Path(pointer.name)
                pointer.write(generation + "\n")
                pointer.flush()
                os.fsync(pointer.fileno())
            payload.rename(sealed)
            checkpoint(cancel)
            temp.replace(bucket / "active")
        except BaseException:
            if sealed.exists():
                # Only a generation made by this transaction can be removed here.
                if sealed.resolve().parent == bucket.resolve():
                    shutil.rmtree(sealed, ignore_errors=True)
            raise
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)


