import re

BTKI_SOURCE = "https://beacukai.go.id/btki-dan-tarif"
CODE_SOURCE = "https://jdih.kemenkeu.go.id/api/download/18115528-7bf0-4c9f-bab7-e11f681e352f/56~PMK.010~2022Per.pdf#page=65"
EDITION = "BTKI 2022 · contoh Bab 09"
CATALOG = {
    "09011120": "Biji kopi Arabika mentah, tidak dekafein",
    "09011130": "Biji kopi Robusta mentah, tidak dekafein",
    "09012111": "Biji kopi Arabika sangrai utuh, tidak dekafein",
    "09012112": "Biji kopi Robusta sangrai utuh, tidak dekafein",
}
HS_LABELS = {
    "matched": "Cocok dengan contoh referensi",
    "malformed": "Format kode tidak valid",
    "outside_catalog": "Di luar contoh referensi",
    "review": "Uraian perlu ditinjau",
}
GOODS_ALIASES = {
    "09011120": "green whole arabica coffee not decaffeinated",
    "09011130": "green whole robusta coffee not decaffeinated",
    "09012111": "roasted whole arabica coffee not decaffeinated",
    "09012112": "roasted whole robusta coffee not decaffeinated",
}


def validate_hs(raw: str, goods: str) -> tuple[str, str]:
    code = raw.strip()
    if not re.fullmatch(r"[0-9]{8}|[0-9]{4}\.[0-9]{2}\.[0-9]{2}", code):
        return "malformed", ""
    code = code.replace(".", "")
    if code not in CATALOG:
        return "outside_catalog", ""
    normalized_goods = " ".join(goods.casefold().split())
    aligned = normalized_goods in {CATALOG[code].casefold(), GOODS_ALIASES[code]}
    return ("matched" if aligned else "review"), CATALOG[code]
