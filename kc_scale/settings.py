from dataclasses import asdict
import json
import os
from tempfile import NamedTemporaryFile
from time import sleep
from pathlib import Path
from uuid import uuid4

from .imaging import Stamp, open_image


class Settings:
    def __init__(self, root):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = root / "settings.json"
        self.data = json.loads(self.path.read_text("utf-8")) if self.path.exists() else {}
        self.profiles = [Stamp(**profile) for profile in self.data.get("profiles", [])]

    def save(self):
        self.data["profiles"] = [asdict(profile) for profile in self.profiles]
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.root,
                                prefix=".settings-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                json.dump(self.data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            for attempt in range(5):
                try:
                    temporary.replace(self.path)
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    sleep(.02)
        finally:
            temporary.unlink(missing_ok=True)

    def add_logo(self, path):
        name = f"{uuid4().hex}.png"
        directory = self.root / "logos"
        directory.mkdir(exist_ok=True)
        open_image(path).save(directory / name)
        return name

    def logo(self, stamp):
        return open_image(self.root / "logos" / stamp.logo)
