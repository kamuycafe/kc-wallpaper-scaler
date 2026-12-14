"""Generate Qt TS sources and compile QM catalogs with the bundled lrelease."""
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

DIRECTORY = Path(__file__).resolve().parent
LOCALES = ("pt_BR", "en_US", "es_ES", "ja_JP", "ru_RU", "it_IT", "ko_KR", "zh_CN", "de_DE")
PLURAL_COUNTS = (2, 2, 2, 1, 3, 2, 1, 1, 2)
PLACEHOLDER = re.compile(r"%Ln|%n|%p%|%[1-9]\d*|\{\}")
PORTUGUESE = {
    "%Ln de %1 selecionada(s)": "%Ln de %1 selecionada~%Ln de %1 selecionadas",
    "Buy us a coffee!": "Pague um café para nós!",
}


def load_table():
    table = {}
    for number, line in enumerate((DIRECTORY / "messages.tsv").read_text("utf-8-sig").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("|")
        if len(fields) != len(LOCALES) or not all(fields):
            raise ValueError(f"Linha {number}: esperado texto-fonte e oito traduções preenchidas.")
        source, *translations = (field.replace(r"\n", "\n") for field in fields)
        if source in table:
            raise ValueError(f"Linha {number}: mensagem duplicada: {source}")
        table[source] = [PORTUGUESE.get(source, source), *translations]
    return table


def build(executable):
    table = load_table()
    for index, locale in enumerate(LOCALES):
        root = ET.Element("TS", version="2.1", language=locale, sourcelanguage="pt_BR")
        context = ET.SubElement(root, "context")
        ET.SubElement(context, "name").text = "KCScale"
        for source, translations in sorted(table.items()):
            numerus = "%Ln" in source or "%n" in source
            message = ET.SubElement(context, "message", {"numerus": "yes"} if numerus else {})
            ET.SubElement(message, "source").text = source
            translated = ET.SubElement(message, "translation")
            value = translations[index] if translations[index] != "=" else source
            forms = value.split("~") if numerus else [value]
            if numerus and len(forms) != PLURAL_COUNTS[index]:
                raise ValueError(f"{locale}: quantidade de formas inválida em {source}")
            for form in forms:
                if Counter(PLACEHOLDER.findall(source)) != Counter(PLACEHOLDER.findall(form)):
                    raise ValueError(f"{locale}: variáveis incorretas em {source}")
                if numerus:
                    ET.SubElement(translated, "numerusform").text = form
                else:
                    translated.text = form
        ET.indent(root, space="  ")
        filename = DIRECTORY / f"kc_scale_{locale}.ts"
        filename.write_text('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n'
                            + ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")
        subprocess.run([str(executable), str(filename), "-qm", str(filename.with_suffix(".qm"))], check=True)
    print(f"{len(table)} mensagens em {len(LOCALES)} catálogos.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        lrelease = Path(sys.argv[1]).resolve()
    else:
        import PySide6
        lrelease = Path(PySide6.__file__).parent / "lrelease.exe"
    build(lrelease)
