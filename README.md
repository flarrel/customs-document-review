# Customs Document Review

A local review workspace for Indonesian air cargo documents. Check a PIB or PEB against its manifest and airway bill, review the extracted values, and export the checked shipment as JSON.

## Run locally

Requires Python 3.12.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app customs.app run --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000 and choose **Impor · cocok**. The app should show that the required fields are complete and the documents agree. Choose **Selesaikan pemeriksaan**, then **Unduh JSON**. The **Ekspor · perlu ditinjau** sample flags a weight discrepancy and a vague goods description.

The app generates its example data and trains a small classifier on first launch. Uploaded PDFs, review records, and generated data are stored under `.runtime/`. PDFs with no text layer can be reviewed by entering the fields manually.

- [Panduan dokumen dan label](docs/documents.md)
- [Contoh pemeriksaan dan hasil uji](docs/walkthrough.md)

## Check the app

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m customs.evaluate
```

The review screen uses a four-code BTKI 2022 coffee subset. For other products or ambiguous descriptions, consult the applicable reference before completing the review. The demo uses simulated shipment records.
