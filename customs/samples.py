"""Build deterministic example PDFs and span labels from a shipment specification."""

import argparse
import json
import random
from io import BytesIO
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from .catalog import CATALOG, GOODS_ALIASES
from .documents import SCHEMAS, read_candidates

KEYS = {
    "awb": ("Nomor AWB", "Kode AWB", "Referensi AWB", "AWB pengiriman"),
    "packages": ("Jumlah koli", "Total koli", "Total koli kiriman", "Jumlah koli kiriman"),
    "weight": ("Berat bruto", "Gross weight", "Berat bruto kiriman", "Gross weight kiriman"),
    "declaration": ("Nomor pemberitahuan", "Referensi deklarasi", "No. pemberitahuan", "Nomor deklarasi barang"),
    "goods": ("Uraian barang", "Deskripsi barang", "Uraian komoditas", "Deskripsi barang kiriman"),
    "hs": ("Kode HS", "Pos tarif HS", "Kode HS barang", "Pos tarif HS barang"),
    "flight": ("Nomor penerbangan", "Kode penerbangan", "Nomor penerbangan kargo", "Kode penerbangan kargo"),
}
SPLIT_LAYOUTS = {"train": (0, 1), "dev": (2,), "test": (3,)}
PACKET_COUNTS = {"train": 24, "dev": 12, "test": 16}
DEMOS = {"import": "Impor · cocok", "export": "Ekspor · perlu ditinjau"}


def make_pdf(kind: str, fields: dict[str, str], layout: int, number: int) -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=(595, 842), invariant=1)
    canvas.setTitle(f"{kind} - Contoh pengiriman")
    canvas.setFont("Helvetica-Bold", 19)
    canvas.drawString(54, 782, f"{kind} / Contoh pengiriman")
    canvas.setFont("Helvetica", 11)
    canvas.drawString(54, 752, "Dokumen simulasi")
    entries = list(fields)
    if layout:
        random.Random(number + layout).shuffle(entries)
    joiner = " | " if layout in (1, 3) else ": "
    y = 700
    for field in entries:
        canvas.drawString(54, y, joiner.join((KEYS[field][layout], fields[field])))
        y -= 27
    canvas.drawString(54, y, "Catatan: Pemeriksaan dokumen")
    canvas.showPage()
    canvas.save()
    return output.getvalue()


def packet(number: int, layout: int, declaration: str, scenario: str = "matched"):
    code = list(CATALOG)[number % len(CATALOG)]
    common = {"awb": f"999-{10000000 + number}", "packages": str(4 + number % 19),
              "weight": f"{27 + number * 1.23:.2f}"}
    goods = CATALOG[code] if number % 2 else GOODS_ALIASES[code]
    hs = code if number % 2 else f"{code[:4]}.{code[4:6]}.{code[6:]}"
    if scenario == "review":
        goods = "Kopi kemasan"
    elif scenario == "malformed":
        hs = "0901-AB"
    elif scenario == "outside_catalog":
        hs = "09012220"
    declared = {"declaration": f"{declaration}-{number:06d}", "goods": goods, "hs": hs, **common}
    manifest = {**common, "flight": f"ZZ{100 + number % 800}"}
    if scenario == "review":
        manifest["weight"] = f"{float(common['weight']) + 4:.2f}"
    for kind, fields in ((declaration, declared), ("Manifest", manifest), ("AWB", common)):
        assert tuple(fields) == SCHEMAS[kind]
        yield kind, make_pdf(kind, fields, layout, number), fields


def demo_documents(name: str):
    if name == "import":
        return packet(901, 1, "PIB")
    if name == "export":
        return packet(902, 3, "PEB", "review")
    raise KeyError(name)


def generate(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with (destination / "labels.jsonl").open("w", encoding="utf-8") as labels:
        for group, (split, layouts) in enumerate(SPLIT_LAYOUTS.items(), 1):
            for index in range(PACKET_COUNTS[split]):
                number = 100 * group + index
                layout = layouts[index % len(layouts)]
                shipment = f"{split}-{number}"
                case = ("matched", "review", "malformed", "outside_catalog")[index // 2 % 4]
                declaration = ("PIB", "PEB")[index % 2]
                for kind, pdf, fields in packet(number, layout, declaration, case):
                    path = destination / shipment / f"{kind}.pdf"
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(pdf)
                    spans = []
                    key_to_field = {keys[layout]: field for field, keys in KEYS.items()}
                    for row in read_candidates(pdf):
                        field = key_to_field.get(row.key)
                        if field:
                            assert fields[field] == row.value
                        spans.append({"field": field, "key": row.key, "value": row.value,
                                      "page": row.page, "line": row.line, "source": row.source})
                    assert {span["field"] for span in spans if span["field"]} == set(fields)
                    label = {"document": path.relative_to(destination).as_posix(), "kind": kind,
                             "shipment": shipment, "layout": f"{kind}-{layout}", "split": split,
                             "hs_check": case if kind == declaration else None, "spans": spans}
                    labels.write(json.dumps(label, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path, default=Path(".runtime/dataset"))
    generate(parser.parse_args().destination)
