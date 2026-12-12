# Dokumen dan label

| Dokumen | Fungsi dalam contoh | Kolom yang dibaca |
| --- | --- | --- |
| PIB | Pemberitahuan impor barang | Nomor pemberitahuan, uraian, kode HS, AWB, koli, berat bruto |
| PEB | Pemberitahuan ekspor barang | Nomor pemberitahuan, uraian, kode HS, AWB, koli, berat bruto |
| Manifest | Daftar muatan yang disampaikan pengangkut | AWB, koli, berat bruto, nomor penerbangan |
| AWB | Bukti pengangkutan udara dan referensi kiriman | Nomor AWB, koli, berat bruto |

Cocokkan angka dan nomor AWB pada dokumen yang merujuk ke kiriman yang sama. Pada dokumen asli, satu manifest dapat memuat banyak kiriman. Setiap manifest dalam contoh hanya memuat satu kiriman.

Setiap baris JSONL mewakili satu PDF. Setiap label menyimpan nama kolom, nilai persis seperti di PDF, halaman, nomor baris teks, dan kutipan sumber. Baris catatan memakai label kosong. Label HS menyatakan hasil yang diharapkan untuk pasangan kode dan uraian.

- `matched` berarti kode dan uraian cocok dengan contoh Bab 09.
- `malformed` berarti format kode gagal.
- `outside_catalog` berarti kode tidak ada dalam cuplikan lokal.
- `review` berarti uraian terlalu umum atau berbeda dari referensi.

Data dibuat dari skenario simulasi. Dataset memuat 24 kiriman pelatihan, 12 pengembangan, dan 16 pengujian. Setiap kiriman memiliki satu pemberitahuan, satu manifest, dan satu AWB. ID kiriman dan keluarga tata letak berbeda di tiap set.

Referensi: [Kamus Dokumen Bea Cukai](https://kendari.beacukai.go.id/mandatory/kamus-dokumen-bea-cukai.html), [BTKI dan Tarif](https://beacukai.go.id/btki-dan-tarif), dan [contoh kode Bab 09](https://jdih.kemenkeu.go.id/api/download/18115528-7bf0-4c9f-bab7-e11f681e352f/56~PMK.010~2022Per.pdf#page=65).
