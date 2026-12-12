from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfWriter

from customs.app import create_app
from customs.catalog import CATALOG, validate_hs
from customs.documents import Candidate
from customs.extract import dataset, extract, train
from customs.samples import demo_documents


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Path(".runtime").mkdir(exist_ok=True)
        cls.temp = TemporaryDirectory(dir=".runtime")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.app = create_app(cls.temp.name)

    def setUp(self):
        self.client = self.app.test_client()
        self.assertEqual(self.client.get("/").status_code, 200)
        with self.client.session_transaction() as session:
            self.token = session["csrf"]

    def form(self, name, revision):
        result = {"csrf": self.token, "revision": str(revision), "action": "finish"}
        for kind, _, fields in demo_documents(name):
            result.update({f"{kind}.{key}": value for key, value in fields.items()})
        return result

    def demo(self, name):
        response = self.client.post(f"/demo/{name}", data={"csrf": self.token})
        self.assertEqual(response.status_code, 303)
        return response.headers["Location"]

    def test_import_review_and_export(self):
        page = self.demo("import")
        self.assertIn("Kolom wajib lengkap", self.client.get(page).text)
        self.assertIn("Hal. 1, baris", self.client.get(page).text)
        self.assertEqual(self.client.get(page + "/export").status_code, 409)
        self.assertEqual(self.client.get(page + "/pdf/PIB").mimetype, "application/pdf")
        self.assertEqual(self.client.post(page, data=self.form("import", 0)).status_code, 303)
        response = self.client.get(page + "/export")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([doc["kind"] for doc in response.json["documents"]], ["PIB", "Manifest", "AWB"])
        self.assertEqual(self.client.post(page, data=self.form("import", 0)).status_code, 409)

    def test_export_flow_catches_and_resolves_disagreement(self):
        page = self.demo("export")
        text = self.client.get(page).text
        self.assertIn("Berat bruto (kg) berbeda", text)
        self.assertIn("Uraian perlu ditinjau", text)
        form = self.form("export", 0)
        self.assertEqual(self.client.post(page, data=form).status_code, 303)
        self.assertEqual(self.client.get(page + "/export").status_code, 409)
        form.update({"revision": "1", "Manifest.weight": form["PEB.weight"],
                     "PEB.goods": CATALOG[form["PEB.hs"].replace(".", "")]})
        self.assertEqual(self.client.post(page, data=form).status_code, 303)
        self.assertEqual(self.client.get(page + "/export").status_code, 200)

    def test_upload_and_manual_entry_for_unreadable_pdf(self):
        _, declaration, _ = next(demo_documents("import"))
        writer = PdfWriter()
        writer.add_blank_page(595, 842)
        blank = BytesIO()
        writer.write(blank)
        blank.seek(0)
        _, manifest, _ = list(demo_documents("import"))[1]
        result = self.client.post("/upload", data={"csrf": self.token, "direction": "PIB",
                                                  "declaration": (BytesIO(declaration), "PIB.pdf"),
                                                  "manifest": (BytesIO(manifest), "Manifest.pdf"),
                                                  "awb": (blank, "AWB.pdf")})
        self.assertEqual(result.status_code, 303)
        page = result.headers["Location"]
        self.assertIn("PDF tanpa teks", self.client.get(page).text)
        self.assertEqual(self.client.post(page, data=self.form("import", 0)).status_code, 303)
        self.assertEqual(self.client.get(page + "/export").status_code, 200)

    def test_rejects_mutations_without_form_token(self):
        self.assertEqual(self.client.post("/demo/import").status_code, 400)

    def test_conflicting_candidates_need_manual_review(self):
        rows = [Candidate("Berat bruto", value, 1, line, f"Berat bruto: {value}")
                for line, value in enumerate(("38.20", "42.20"), 2)]
        model = train(dataset(Path(self.temp.name) / "dataset"))
        self.assertNotIn("weight", extract("Manifest", rows, model))
        self.assertNotIn("weight", extract("Manifest", rows))

    def test_hs_checks(self):
        self.assertEqual(validate_hs("0901.11.20", CATALOG["09011120"])[0], "matched")
        self.assertEqual(validate_hs("0901-AB", "Kopi")[0], "malformed")
        self.assertEqual(validate_hs("0901.22.20", "Kopi")[0], "outside_catalog")
        self.assertEqual(validate_hs("0901.11.20", "Kopi kemasan")[0], "review")

    def test_layouts_and_shipments_do_not_cross_splits(self):
        labels = dataset(Path(self.temp.name) / "dataset")
        self.assertEqual(len(labels), 156)
        for field in ("layout", "shipment"):
            splits = [{row[field] for row in labels if row["split"] == split}
                      for split in ("train", "dev", "test")]
            self.assertEqual(sum(map(len, splits)), len(set.union(*splits)))
