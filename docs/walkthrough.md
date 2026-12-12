# Pemeriksaan kiriman kopi

1. Buka contoh **Impor · cocok**. Lihat nomor AWB, jumlah koli, dan berat bruto pada PIB, manifest, dan AWB.
2. Pada PIB, lihat halaman, nomor baris, dan kutipan sumber di bawah salah satu kolom. Unduh PDF untuk melihat dokumen asal.
3. Pilih **Selesaikan pemeriksaan** lalu **Unduh JSON**.
4. Buka contoh **Ekspor · perlu ditinjau**. Manifest mencatat berat bruto yang berbeda. Uraian “Kopi kemasan” juga belum cukup untuk mencocokkan kode HS dengan contoh referensi.
5. Untuk kiriman contoh ini, gunakan berat yang tercatat pada PEB dan AWB untuk mengoreksi nilai pada manifest. Isi uraian dengan “Biji kopi Arabika sangrai utuh, tidak dekafein”, lalu pilih **Selesaikan pemeriksaan** dan unduh JSON.

## Cara kerja

Aplikasi membaca baris teks dari PDF dan menyimpan halaman serta kutipan asal. Model dilatih dari pasangan baris dan label kolom, memakai potongan karakter pada nama kolom dan pola nilai. Pemeriksaan lintas dokumen membandingkan nilai yang sudah diseragamkan. Pemeriksaan HS memeriksa format, keanggotaan kode dalam cuplikan referensi, dan kecocokan dengan uraian contoh.

## Hasil uji

| Dokumen | Jumlah PDF | Kolom benar, model | Kolom benar, aturan |
| --- | ---: | ---: | ---: |
| PIB | 8 | 48/48 | 48/48 |
| PEB | 8 | 48/48 | 48/48 |
| Manifest | 16 | 64/64 | 64/64 |
| AWB | 16 | 48/48 | 48/48 |
| Total | 48 | 208/208 | 208/208 |

Kedua metode memperoleh hasil yang sama pada 48 PDF contoh dengan tata letak di luar data pelatihan. Uji HS memakai pasangan kode dan uraian dari label. Semua 16 kasus mendapat hasil yang sesuai, dengan nol peringatan yang keliru dianggap cocok. Hasil ini berlaku untuk data contoh. PDF dengan banyak baris barang, tabel, atau tanpa lapisan teks perlu diperiksa langsung.

## Temuan QA dan uji ulang

- Langkah: beri parser dua baris dengan label “Berat bruto” dan nilai 38,20 serta 42,20.
- Hasil awal: model memilih 38,20 meski kedua baris mengisi kolom yang sama.
- Perubahan: kosongkan saran ketika ada nilai berbeda dengan label yang sama atau skor yang berdekatan. Petugas mengisi kolom dari dokumen sumber.
- Uji ulang: kedua metode menahan saran pada kasus ini. Alur ekspor JSON tetap memerlukan pengisian kolom wajib dan pemeriksaan yang selesai.
