# Android Explorer

[![Demo Android 14](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml/badge.svg)](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml)

[Mulai dari HP](https://github.com/vickvam/Android-Explorer/actions/workflows/explore.yml) · [Atur sumber APK](https://github.com/vickvam/Android-Explorer/settings/secrets/actions)

Jelajahi aplikasi uji dari HP lewat GitHub Actions. Emulator Android 14 berjalan sementara di Linux. Hasilnya berupa galeri, urutan langkah JSON dan cuplikan video hingga 150 detik jika perekaman tersedia.

## Coba tanpa APK

Perubahan skrip Python atau workflow di main menjalankan demo dengan menggulir Pengaturan Android hingga tiga tampilan. Buka **Actions → Android Explorer → run terbaru → Artifacts → android-report**. Ekstrak ZIP, lalu report.7z. Buka results/index.html atau lihat PNG langsung.

## Bandingkan Android 14 dan 15 · 26 Desember 2026

[Buka pengujian penonton](https://github.com/vickvam/Android-Explorer/actions/workflows/viewer.yml) · [Lihat perbandingan pertama](https://github.com/vickvam/Android-Explorer/actions/runs/51919926576)

1. Siapkan secret sementara `YOUTUBE_APK_URL` sesuai petunjuk di bawah. Gunakan hanya file yang cocok dengan versi dan sidik jari di workflow.
2. Pilih **Run workflow**. Opsi **both** menjalankan dua emulator terpisah. Opsi **34** untuk Android 14 dan **35** untuk Android 15.
3. Setelah semua job melewati **Verify matching build before launching emulator**, hapus secret sementara. Jangan memasukkan kredensial Google.
4. Pada tiap job buka **Check viewer controls** dan cari `PROBE`. Label `verification required` menghentikan alur terkait. Periksa hasil setiap langkah meskipun job sukses.

Pengujian mencoba mengakses pengingat, bahasa aplikasi, Mode Terbatas, Jelajah, pencarian kosong, channel, video dan Shorts. Pemeriksaan bahasa bisa membuka setelan sistem secara langsung. Pemeriksaan Mode Terbatas hanya mencoba mengaktifkan kontrol yang awalnya mati lalu mengembalikannya pada emulator sekali pakai. Tidak ada perubahan pada HP pengguna. Log hanya mencatat kategori kontrol, status teknis dan pengukuran. Perbedaan antarsesi belum tentu disebabkan oleh versi Android.

Tes lokal tambahan tersedia lewat `python3 checks/test_viewer.py`.

## Uji YouTube sebagai tamu

[Hasil uji navigasi](https://github.com/vickvam/Android-Explorer/actions/runs/51877567179) · [Jalankan pemeriksaan](https://github.com/vickvam/Android-Explorer/actions/workflows/youtube.yml)

Gunakan alur khusus ini hanya untuk YouTube 21.51.370 yang cocok dengan SHA-256 di workflow. Android 14 edisi Google Play mendukung instalasi versi tersebut di atas aplikasi bawaan. Pengujian berjalan dengan jaringan aktif dan tanpa akun.

1. Masukkan URL HTTPS langsung atau tautan berbagi Drive yang dapat diunduh tanpa login ke secret `YOUTUBE_APK_URL`. Jangan tempel tautan ke kode atau issue.
2. Buka **YouTube 21.51.370 guest navigation → Run workflow → main**. Pilih **Uji halaman channel, koleksi, setelan dan batas login** untuk pengujian katalog. Opsi ini diprioritaskan. Jika dinonaktifkan, **Fokus pencarian dan filter saja** bisa dipilih untuk membatasi uji ke pencarian. Secara bawaan, mode khusus menu aktif. Hapus centang **Hanya pencarian dan menu** untuk menyertakan tautan video dan Shorts, lalu tekan **Run workflow**. Ukuran, SHA-256, tanda tangan, dan versi terpasang diperiksa sebelum pengujian navigasi.
3. Buka **explore → Explore guest screens and measure playback** dan cari `PROBE`. Periksa hasil per langkah walaupun job berwarna hijau.
4. Hapus secret sementara dan batasi kembali akses sumber setelah pengujian. Workflow ini tidak mengunggah APK, tangkapan layar, rekaman, atau isi halaman.

### Uji lanjutan penonton · 26 Desember 2026

Buka [workflow YouTube](https://github.com/vickvam/Android-Explorer/actions/workflows/youtube.yml) dan pilih **Run workflow**. Gunakan APK dan secret sementara seperti petunjuk di atas. Mode lanjutan tidak membutuhkan login Google.

| Tujuan | Pilihan |
| --- | --- |
| Bahasa, pengingat dan pemutaran di feed | Centang **Hanya setelan bahasa, pengingat dan feed**. Opsi ini didahulukan. |
| Filter dan pencarian tanpa hasil | Centang **Uji lanjutan penonton tanpa akun** dan **Fokus pencarian dan filter saja**. |
| Pemeriksaan penonton lengkap | Centang **Uji lanjutan penonton tanpa akun**. Hapus centang pembatasan pencarian serta menu. Biarkan opsi lain nonaktif. |

Mode lanjutan didahulukan dari katalog. Saat pembatasan menu aktif, mode lanjutan hanya menguji pencarian. Gunakan mode lanjutan untuk menghindari pemeriksaan katalog lama yang mencakup halaman kreator dan pembelian. Workflow hanya berjalan manual.

- `selection visible` memeriksa nilai pilihan setelah dialog kembali. Periksa juga umur dan durasi hasil yang bisa dibaca.
- `empty-marker` melaporkan penanda hasil kosong. Tidak adanya kartu saja belum cukup untuk menyatakan pencarian kosong.
- `Sign in to confirm`, `Video unavailable` dan `ERROR` menandakan alur terkait belum dapat dikonfirmasi. Jangan memasukkan informasi login pribadi ke runner.
- Perubahan aksesibilitas berlangsung di emulator sementara. Skrip tidak menyimpan tangkapan layar sebagai artefak dan tidak memublikasikan alamat sumber APK.

Untuk menguji skrip lokal, jalankan `python3 -m unittest test_explore checks.test_guest` dan `python3 checks/test_remaining.py`.

### Cara membaca bukti pengujian

| Penanda log | Makna dan batasnya |
| --- | --- |
| `tap` | Tombol ditemukan dan perintah ketuk dikirim. Pastikan layar berikutnya sesuai tujuan. |
| `UI` | Label yang cocok dengan daftar pemeriksaan. Awalan # menunjukkan potongan nama komponen, bukan bukti fitur berfungsi. |
| `frameDiff` | Gambar layar berbeda dari sampel sebelumnya. Jam, animasi, atau indikator muat juga bisa memicunya. Gambar diproses di memori runner. |
| `cards` | Jumlah label unik dengan kata view atau views. Ini hanya petunjuk kasar tentang hasil berbahasa Inggris. |
| `media` | Dua pengamatan status sesi media Android, posisi milidetik dan laju pemutaran. Status ERROR atau posisi tetap tidak membuktikan video berjalan. |
| `shorts content counts` | Perbandingan label sebelum geser naik, setelah naik, dan setelah kembali. Perubahan angka belum membuktikan video berikutnya diputar. |
| `missing` atau `focus unavailable` | Tindakan dilewati karena kontrol tidak cocok atau YouTube tidak terkonfirmasi sebagai aplikasi aktif. |

Skrip mencoba pencarian, filter, tautan video langsung, Shorts, komentar jika tersedia, notifikasi, subscription, profil dan setelan. Tidak ada langkah login, posting, pembelian atau langganan. Jika layanan meminta verifikasi, catat batas tersebut. Aplikasi dapat menawarkan menu yang berbeda menurut bahasa, jaringan, akun, dan konfigurasi server.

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

Jalankan `python3 -m unittest -v test_explore checks.test_guest` untuk tes lokal. Workflow membatasi satu job hingga 40 menit.

### 0.4.0 · 26 Desember 2026 · Pratinjau

Mode katalog menelusuri 15 tautan aplikasi, memeriksa navigasi dari tab Anda, dan membuka dialog setelan tanpa memilih nilai baru. Mode ini berjalan sebagai tamu. Setiap tujuan memakai peluncuran baru. Lihat label dan penanda pada layar yang terbuka untuk mendeteksi pengalihan, permintaan login, dan halaman tidak tersedia. Tautan yang diterima Android belum membuktikan bahwa daftar atau kontennya berhasil dimuat.

### 0.3.0 · 26 Desember 2026 · Pratinjau

Menambahkan pencarian dengan teks, gestur vertikal, pembacaan sesi media dan pengujian bersyarat untuk panel komentar. Tujuh tes tambahan memeriksa kecocokan label, batas layar, tindakan yang dikecualikan, fokus aplikasi, kepemilikan pop-up dan pembacaan status media.

### 0.2.0 · 26 Desember 2026 · Pratinjau

Pengujian khusus YouTube dengan tautan Drive, verifikasi versi, penelusuran menu tamu dan pemeriksaan submenu setelan. Alur generik tetap terpisah.

### 0.1.0 · 26 Desember 2026 · Pratinjau

Versi awal dengan demo, pemilihan navigasi, galeri dan laporan 7z. [Demo Android 14 berhasil](https://github.com/vickvam/Android-Explorer/actions/runs/51875607862) dengan 3 tampilan Pengaturan dan berkas video. Mode APK eksternal belum diuji.
