"""Explicit installer for the optional Windows x64 U²-NetP component."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import ntpath
import platform
import stat
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, build_opener
from ssl import create_default_context
from zipfile import BadZipFile, ZipFile


# Pins the canonical manifest distributed with this version of the installer.
MANIFEST_SHA256 = "656686961edc1f2525475e6b2a64306ce61a87e4abe09d16871c99775a65b121"
HOSTS = {"files.pythonhosted.org", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "api.nuget.org"}
DIRECTML_PACKAGE = {'name': 'microsoft.ai.directml.1.15.4.nupkg', 'size': 202292617, 'url': 'https://api.nuget.org/v3-flatcontainer/microsoft.ai.directml/1.15.4/microsoft.ai.directml.1.15.4.nupkg', 'sha256': '4e7cb7ddce8cf837a7a75dc029209b520ca0101470fcdf275c1f49736a3615b9'}
DIRECTML_DLL_SHA256 = "9c9e6d822561c6c41b90e6994b3e8857cf1d66dbfb1e0c4c799c7c89b4e92da1"
DIRECTML_DLL_SIZE = 18527776
MAX_EXPANDED = 512 * 1024**2
MAX_ENTRIES = 20_000
REQUIRED = ("onnxruntime/__init__.py", "onnxruntime/capi/DirectML.dll",
            "numpy/__init__.py", "google/protobuf/__init__.py", "packaging/__init__.py",
            "flatbuffers/__init__.py", "sympy/__init__.py", "mpmath/__init__.py")


def validate_manifest(manifest):
    from kc_scale.i18n import tr
    serialized = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    if sha256(serialized).hexdigest() != MANIFEST_SHA256:
        raise ValueError(tr("Manifesto do componente não reconhecido."))


def verify_url(url):
    from kc_scale.i18n import tr
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username is not None
            or parsed.port not in (None, 443)):
        raise ValueError(tr("Origem do download não permitida."))


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        verify_url(newurl)
        return super().redirect_request(request, response, code, message, headers, newurl)


def download(entry, target, *, cancel=None, progress=None):
    from kc_scale.i18n import tr
    verify_url(entry["url"])
    opener = build_opener(OfficialRedirect(), HTTPSHandler(context=create_default_context()))
    digest = sha256()
    maximum = entry["size"]
    from kc_scale.components import checkpoint
    checkpoint(cancel)
    deadline = monotonic() + 900
    count = 0
    with opener.open(entry["url"], timeout=30 if cancel is not None else 45) as response, target.open("xb") as output:
        while block := response.read(256 * 1024):
            checkpoint(cancel)
            count += len(block)
            if count > maximum or monotonic() >= deadline:
                raise ValueError(tr("O download excedeu o limite de tamanho ou tempo."))
            digest.update(block)
            output.write(block)
            if progress is not None:
                progress(count)
    checkpoint(cancel)
    if count != maximum or digest.hexdigest() != entry["sha256"]:
        raise RuntimeError(tr("SHA-256 divergente em %1.", entry["name"]))


def extract_wheel(wheel, site, remaining, cancel=None):
    from kc_scale.components import checkpoint
    from kc_scale.i18n import tr

    def invalid():
        return ValueError(tr("Estrutura do componente inválida ou grande demais."))

    with ZipFile(wheel) as archive:
        members = archive.infolist()
        if len(members) > MAX_ENTRIES or sum(m.file_size for m in members) > remaining:
            raise invalid()
        paths = set()
        root = site.resolve()
        for member in members:
            checkpoint(cancel)
            name = member.orig_filename.rstrip("/")
            parts = name.split("/")
            mode = stat.S_IFMT(member.external_attr >> 16)
            if (any(not part or part in {".", ".."} or ntpath.isreserved(part) for part in parts)
                    or "\x00" in name or "\\" in name or mode not in {0, stat.S_IFREG, stat.S_IFDIR}):
                raise invalid()
            relative = PurePosixPath(*parts)
            if relative.as_posix().casefold() in paths:
                raise invalid()
            paths.add(relative.as_posix().casefold())
            destination = site.joinpath(*relative.parts)
            if not destination.resolve().is_relative_to(root):
                raise invalid()
            if member.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, destination.open("xb") as output:
                while block := source.read(256 * 1024):
                    checkpoint(cancel)
                    remaining -= len(block)
                    if remaining < 0:
                        raise invalid()
                    output.write(block)
    return remaining


def install_directml(workspace, site, remaining, fetch=None):
    fetch = fetch or download
    from kc_scale.i18n import tr

    package = workspace / DIRECTML_PACKAGE["name"]
    print(tr("Baixando %1 ...", DIRECTML_PACKAGE["name"]), flush=True)
    fetch(DIRECTML_PACKAGE, package)
    with ZipFile(package) as archive:
        members = archive.infolist()
        exact = "bin/x64-win/DirectML.dll"
        matches = [member for member in members
                   if member.filename.casefold() == exact.casefold()]
        if (len(matches) != 1 or matches[0].filename != exact
                or matches[0].file_size != DIRECTML_DLL_SIZE
                or DIRECTML_DLL_SIZE > remaining):
            raise ValueError(tr("Estrutura do componente inválida ou grande demais."))
        with archive.open(matches[0]) as source:
            binary = source.read(DIRECTML_DLL_SIZE + 1)
        if len(binary) != DIRECTML_DLL_SIZE or sha256(binary).hexdigest() != DIRECTML_DLL_SHA256:
            raise RuntimeError(tr("SHA-256 divergente em %1.", "DirectML.dll"))
    (site / "onnxruntime/capi/DirectML.dll").write_bytes(binary)


def install(root, manifest, *, fetch=None, cancel=None):
    fetch = fetch or download
    from kc_scale.i18n import tr
    validate_manifest(manifest)
    parent = root / "components"
    parent.mkdir(exist_ok=True)
    destination = parent / "background"
    with TemporaryDirectory(prefix="kc-fundo-", dir=parent) as directory:
        workspace = Path(directory)
        stage = workspace / "background"
        site = stage / "site"
        site.mkdir(parents=True)
        remaining = MAX_EXPANDED
        for entry in manifest:
            print(tr("Baixando %1 ...", entry["name"]), flush=True)
            if entry["name"].endswith(".whl"):
                wheel = workspace / entry["name"]
                fetch(entry, wheel)
                remaining = extract_wheel(wheel, site, remaining, cancel)
            else:
                fetch(entry, stage / entry["name"])
        if not all((site / path).is_file() for path in REQUIRED) or not (stage / "u2netp.onnx").is_file():
            raise ValueError(tr("Estrutura do componente inválida ou grande demais."))
        install_directml(workspace, site, remaining, fetch)
        backup = None
        if destination.exists():
            backup = parent / f"background-anterior-{datetime.now():%Y%m%d-%H%M%S-%f}"
            destination.rename(backup)
        try:
            stage.rename(destination)
        except OSError:
            if backup is not None:
                backup.rename(destination)
            raise


def main():
    from threading import Event
    from kc_scale.components import ComponentStore, catalog

    if catalog() is None:
        print("Catálogo ausente ou inválido. Extraia novamente o ZIP oficial.")
        return 1
    if input("Autorizar download de remoção de fundo? [s/N] ").strip().casefold() != "s":
        return 0
    ComponentStore(Path(__file__).resolve().parent).install(
        "background", Event(), lambda done, total, name: print(f"{done}/{total} · {name}", flush=True)
        if done == total else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


