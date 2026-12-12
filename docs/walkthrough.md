# Pemeriksaan kiriman kopi

1. Buka contoh **Impor · cocok**. Lihat nomor AWB, jumlah koli, dan berat bruto pada PIB, manifest, dan AWB.
2. Pada PIB, lihat halaman, nomor baris, dan kutipan sumber di bawah salah satu kolom. Unduh PDF untuk melihat dokumen asal.
3. Pilih **Selesaikan pemeriksaan** lalu **Unduh JSON**.
4. Buka contoh **Ekspor · perlu ditinjau**. Manifest mencatat berat bruto yang berbeda. Uraian “Kopi kemasan” juga belum cukup untuk mencocokkan kode HS dengan contoh referensi.
5. Pada dokumen simulasi ini, angka di PEB dan AWB sama. Gunakan angka itu untuk contoh koreksi pada manifest. Untuk uraian barang, lanjutkan contoh dengan informasi tambahan bahwa barangnya biji kopi Arabika sangrai utuh dan tidak didekafein. Pilih **Selesaikan pemeriksaan**. Unduh JSON setelah kedua masalah selesai.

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

Kedua metode memperoleh hasil yang sama pada PDF simulasi dengan tata letak yang ditahan dari pelatihan. Uji HS memakai pasangan kode dan uraian dari label. Keempat kategori masing-masing berisi empat kasus. Keenam belas kasus diberi hasil yang benar, dengan nol kasus peringatan yang keliru dianggap cocok. PDF nyata dapat memiliki banyak baris barang, tabel, atau hanya gambar. Angka di atas berlaku untuk contoh pengujian ini.

## Temuan QA dan uji ulang

- Langkah: beri parser dua baris dengan label “Berat bruto” dan nilai 38,20 serta 42,20.
- Hasil awal: model memilih 38,20 meski kedua baris mengisi kolom yang sama.
- Perubahan: kosongkan saran ketika ada nilai berbeda dengan label yang sama atau skor yang berdekatan. Petugas mengisi kolom dari dokumen sumber.
- Uji ulang: kedua metode menahan saran pada kasus ini. Alur ekspor JSON tetap memerlukan pengisian kolom wajib dan pemeriksaan yang selesai.
