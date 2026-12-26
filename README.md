# Android Explorer

[![Demo Android 14](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml/badge.svg)](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml)

[Mulai dari HP](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml) · [Atur sumber APK](https://github.com/vickvam/Android-Explorer/settings/secrets/actions)

Jelajahi aplikasi uji dari HP lewat GitHub Actions. Emulator Android 14 berjalan sementara di Linux. Hasilnya berupa galeri, urutan langkah JSON dan cuplikan video hingga 150 detik jika perekaman tersedia.

## Coba tanpa APK

Perubahan skrip Python atau workflow di main menjalankan demo dengan menggulir Pengaturan Android hingga tiga tampilan. Buka **Actions → Android Explorer → run terbaru → Artifacts → android-report**. Ekstrak ZIP, lalu report.7z. Buka results/index.html atau lihat PNG langsung.

## Uji APK sendiri

1. Gunakan APK tunggal tepercaya yang boleh kamu uji, kompatibel dengan x86_64. Gunakan data simulasi. Jangan simpan APK di repo publik.
2. Pada **Settings → Secrets and variables → Actions → New repository secret**, simpan APK_URL berisi tautan HTTPS unduhan langsung sementara dan REPORT_PASSWORD berisi kata sandi acak unik minimal 16 karakter. Simpan kata sandi di pengelola sandi.
3. Pilih **Actions → Android Explorer → Run workflow** pada main. Pilih apk dan mulai dari 12 langkah. Periksa hasil sebelum menaikkan batas ke 40 atau 100.
4. Unduh laporan dalam satu hari. Gunakan aplikasi pembuka 7z yang mendukung AES untuk mengekstrak laporan dengan kata sandi tadi. Hapus rahasia setelah selesai dan cabut tautan sementara.

## Membaca hasil

| Berkas | Isi |
| --- | --- |
| `results/index.html` | Galeri berurutan. Ketuk gambar untuk memperbesar. |
| `results/alur.json` | Nomor halaman asal, aksi, tujuan dan teks yang terbaca. |
| `results/1.png`, `2.png`, … | Satu gambar per tampilan unik yang terdeteksi. |
| `results/preview.mp4` | Cuplikan awal bila perangkat mendukung perekaman. |

Jika hanya ada satu halaman, cek gambar pertama. Aplikasi bisa menunggu login, menggunakan tombol tanpa label, atau membutuhkan jaringan. Jika instalasi gagal, periksa tautan, ukuran maksimal 300 MiB, dan kompatibilitas APK.

## Batas pengujian

Repo, log dan arsip hasil dapat diakses publik. Hanya arsip mode apk yang dienkripsi. Periksa perubahan workflow sebelum menjalankan kode dengan secrets. Jangan gunakan akun asli, APK rahasia atau data sensitif. Perintah penonaktifan Wi-Fi dan data seluler tidak menjamin emulator terisolasi dari jaringan.

Skrip membaca UI Automator, memilih label navigasi tertentu, menggulir dan mencoba kembali. Halaman serupa bisa tergabung. Tombol tanpa label, WebView, login, dialog izin dan aplikasi online dapat menghentikan eksplorasi. Periksa efek samping sebelum menguji. Hasil tidak menjamin semua fitur terjelajahi. Tidak tersedia kontrol langsung.

## Pengembangan

Jalankan `python3 -m unittest -v` untuk tes lokal. Workflow membatasi satu job hingga 40 menit.

### 0.1.0 · 26 Desember 2026 · Pratinjau

Versi awal dengan demo, pemilihan navigasi, galeri dan laporan 7z. [Demo Android 14 berhasil](https://github.com/vickvam/Android-Explorer/actions/runs/51875607862) dengan 3 tampilan Pengaturan dan berkas video. Mode APK eksternal belum diuji.
