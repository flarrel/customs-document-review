# Customs Document Review

A local review tool for Indonesian air cargo documents. Upload the PIB or PEB, manifest, and airway bill for one shipment. Trace extracted fields to the source PDF, resolve differences in weight or package count, check the declared HS code against the included reference, and export the reviewed shipment as JSON.

## Run locally

Requires Python 3.12.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app customs.app run --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000 and choose **Impor · cocok**. The app should show that the required fields are complete and the documents agree. Choose **Selesaikan pemeriksaan**, then **Unduh JSON**. The **Ekspor · perlu ditinjau** sample flags a weight discrepancy and a vague goods description.

The app generates its sample dataset when needed and trains a small classifier at startup. Uploaded PDFs, review records, and generated data are stored under `.runtime/`. Enter fields manually when a PDF has no text layer.

- [Panduan dokumen dan label](docs/documents.md)
- [Contoh pemeriksaan dan hasil uji](docs/walkthrough.md)

## Check the app

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m customs.evaluate
```

The included reference covers four coffee codes from BTKI 2022. For other products or ambiguous descriptions, consult the applicable tariff reference before completing the review. The bundled shipments are generated examples.
