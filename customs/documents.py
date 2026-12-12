from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError

FIELDS = {
    "awb": "Nomor AWB",
    "packages": "Jumlah koli",
    "weight": "Berat bruto (kg)",
    "declaration": "Nomor pemberitahuan",
    "goods": "Uraian barang",
    "hs": "Kode HS",
    "flight": "Nomor penerbangan",
}
COMMON = ("awb", "packages", "weight")
DECLARATION = ("declaration", "goods", "hs", *COMMON)
SCHEMAS = {"PIB": DECLARATION, "PEB": DECLARATION, "Manifest": (*COMMON, "flight"), "AWB": COMMON}
ABOUT = {
    "PIB": "Pemberitahuan impor barang. Periksa uraian, kode HS, dan data pengiriman.",
    "PEB": "Pemberitahuan ekspor barang. Periksa uraian, kode HS, dan data pengiriman.",
    "Manifest": "Daftar muatan pengangkut. Cocokkan AWB, jumlah koli, dan berat bruto.",
    "AWB": "Dokumen pengangkutan udara. Gunakan nomor AWB untuk mencocokkan dokumen.",
}


class UnreadablePDF(ValueError):
    pass


@dataclass(frozen=True)
class Candidate:
    key: str
    value: str
    page: int
    line: int
    source: str


def read_candidates(pdf: bytes) -> list[Candidate]:
    try:
        reader = PdfReader(BytesIO(pdf))
        if reader.is_encrypted or len(reader.pages) > 12:
            raise UnreadablePDF("Gunakan PDF tanpa sandi dengan maksimal 12 halaman.")
        result = []
        has_text = False
        for page_number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            has_text = has_text or bool(text.strip())
            for line_number, line in enumerate(text.splitlines(), 1):
                key, separator, value = line.replace(" | ", ": ", 1).partition(":")
                if separator and key.strip() and value.strip():
                    result.append(Candidate(key.strip(), value.strip(), page_number, line_number, line.strip()))
        if not has_text:
            raise UnreadablePDF("PDF tanpa teks. Buka sumber dan isi kolom secara manual.")
        return result
    except (PdfReadError, ValueError, TypeError, KeyError, OSError, RecursionError) as error:
        if isinstance(error, UnreadablePDF):
            raise
        raise UnreadablePDF("PDF tidak dapat dibaca. Buka sumber dan periksa dokumen.") from error
