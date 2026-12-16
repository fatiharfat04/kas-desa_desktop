# Master prompt — Pengaturan Logo Desa untuk desktop Python Tkinter

Implementasikan **Pengaturan Logo Desa** di halaman **Pengaturan Desa** pada aplikasi Kas Desa yang sedang dibuka. Kerjakan langsung di repositori aplikasi sampai fitur terhubung dengan bilah samping, penyimpanan, Audit Log, serta ekspor PDF dan Excel.

**Target platform hanya aplikasi desktop Python dengan Tkinter.** Gunakan `tkinter` dan `tkinter.ttk` sesuai pola proyek. Jika proyek memakai tema atau pembungkus Tkinter, pertahankan komponen yang sudah digunakan. Jangan membuat versi web, tampilan ponsel, layanan HTTP baru, atau aplikasi demo terpisah.

Gunakan `perubahan.png` sebagai referensi visual. Garis hijau terang hanya menandai cakupan perubahan dan tidak boleh ikut digambar. Pertahankan bahasa Indonesia pada seluruh antarmuka.

## 1. Telusuri proyek sebelum menulis kode

- Baca pedoman repositori dan identifikasi titik masuk aplikasi, jendela utama, halaman Pengaturan Desa, komponen bilah samping, serta mekanisme navigasi antarhalaman.
- Temukan aset logo bawaan, sumber identitas desa dan tahun anggaran, penyimpanan konfigurasi, hak akses, Audit Log, Backup & Restore, serta fungsi ekspor PDF dan Excel.
- Periksa versi Python, dependensi, tema, cara pengujian dan cara distribusi aplikasi. Gunakan pustaka yang sudah tersedia bila memadai. Jangan mengasumsikan nama berkas, skema SQLite, atau penggunaan PyInstaller.
- Sampaikan rencana singkat yang menyebutkan berkas yang ditemukan, lalu lanjutkan implementasi. Pertahankan perubahan lokal pengguna dan batasi perubahan kode pada fitur logo beserta integrasinya.

Terapkan prinsip KISS. Gunakan satu alur pemrosesan gambar bersama dan satu sumber konfigurasi tersimpan. Hindari pembuatan kelas, tabel, atau dependensi baru jika fungsi yang sama sudah tersedia.

## 2. Susun halaman sesuai referensi desktop

Tempatkan bagian baru **tepat di bawah catatan Audit Log** setelah kartu identitas desa. Tampilkan juga ketika identitas desa berada dalam mode baca. Pengguna yang berwenang dapat mengelola logo tanpa menekan **Ubah Pengaturan**. Simpan perubahan logo secara terpisah agar tidak ikut menyimpan atau mereset isian identitas dan saldo awal.

| Area | Spesifikasi visual |
| --- | --- |
| Kepala bagian | Judul **Pengaturan Logo Desa** di kiri dan tombol hijau **Unggah Logo** dengan ikon gambar di kanan. |
| Deskripsi | “Unggah lambang resmi desa untuk ditampilkan pada bilah samping aplikasi dan kepala laporan PDF/Excel.” |
| Kartu | Tepi kiri dan kanan sejajar dengan kartu identitas desa. Pada referensi 1647 × 850 piksel, lebar kartu sekitar 960 piksel. Ikuti lebar kontainer yang sudah ada. |
| Kolom kiri | Sekitar 58% lebar kartu. Urutannya adalah area unggah, contoh lambang, garis pembatas, lalu empat kelompok pengaturan. |
| Kolom kanan | Sekitar 42% lebar kartu. Gunakan latar netral muda, garis pemisah vertikal, contoh bilah samping di atas dan kop laporan di bawah. |
| Baris bawah | Membentang selebar kartu. Status di kiri. Tombol **Hapus Logo** dengan ikon tempat sampah merah dan **Simpan Logo** dengan ikon centang di kanan. |

Pertahankan tipografi, ikon, hijau utama, dan gaya tombol aplikasi. Gunakan ruang dalam sekitar 20 piksel dan garis tepi tipis. Jika tersedia, gunakan komponen kartu bersudut membulat milik aplikasi. Jangan mengganti seluruh tema hanya untuk meniru sudut kartu.

### Tata letak Tkinter

- Tambahkan `Frame` anak di dalam halaman yang sudah ada. Gunakan satu `Tk()` dan satu `mainloop()` milik aplikasi. Jangan membuka jendela pengaturan baru.
- Di dalam kartu, gunakan `grid`, `sticky="nsew"` dan `columnconfigure` dengan bobot 58 dan 42. Gunakan grup `uniform` yang sama bila diperlukan untuk mempertahankan proporsi. Baris aksi memakai `columnspan=2`. Jangan mencampur `pack` dan `grid` pada induk yang sama.
- Gunakan ukuran alami widget dan pengaturan skala aplikasi. Hindari koordinat absolut untuk tata letak halaman. `Canvas` dapat digunakan untuk garis putus-putus atau detail pratinjau.
- Saat jendela diperkecil, pertahankan dua kolom selama muat. Bungkus teks panjang dan izinkan tombol berpindah baris. Jika ruang tidak cukup, susun panel secara vertikal di dalam halaman desktop. Gunakan gulir vertikal halaman agar semua aksi tetap terjangkau pada layar laptop. Jangan mengubah ukuran minimum seluruh aplikasi secara sepihak.

## 3. Implementasikan pemilihan logo dari komputer

Gunakan label **BERKAS LOGO** di kiri dan metadata aktual di kanan, misalnya `120 × 120 px · 2 KB`. Jika dimensi sumber tidak diketahui, tampilkan hanya informasi yang dapat diverifikasi.

Buat area bergaris putus-putus dengan ikon unggah dan dua baris teks berikut.

> **Klik untuk memilih berkas atau seret & lepas di sini**  
> Format PNG, JPG, SVG, atau WEBP · Maksimal 2 MB · Disarankan rasio 1:1

1. Hubungkan tombol **Unggah Logo**, klik pada area beserta ikon dan teksnya, serta tombol Enter atau Spasi saat area mendapat fokus ke `tkinter.filedialog.askopenfilename`. Tetapkan `parent` pada jendela aplikasi dan filter format gambar. Membatalkan dialog tidak mengubah draf.
2. Implementasikan seret-lepas berkas dari pengelola berkas desktop. Gunakan integrasi yang sudah ada atau `tkinterdnd2` bila kompatibel dengan jendela utama proyek. Daftarkan hanya area unggah sebagai target `DND_FILES`. Uraikan daftar jalur menggunakan `widget.tk.splitlist(event.data)` agar spasi dan karakter Unicode tetap utuh. Tolak beberapa berkas sekaligus.
3. Arahkan semua jalur pemilihan ke fungsi validasi yang sama. Jika dukungan seret-lepas gagal dimuat pada suatu instalasi, pastikan dialog tetap berfungsi dan ubah petunjuk menjadi **Klik untuk memilih berkas**. Laporkan keterbatasan tersebut dan jangan menganggap pengujian seret-lepas berhasil.
4. Impor gambar secara lokal. Jangan mengirim berkas ke internet. Memilih gambar hanya memperbarui draf dan pratinjau.

### Validasi dan pemrosesan gambar

- Terima PNG, JPG/JPEG, WEBP, dan SVG. Batasi ukuran hingga 2 MB. Gunakan batas proyek jika sudah didefinisikan, atau `2 * 1024 * 1024` byte secara konsisten. Rasio 1:1 adalah saran. Terima gambar persegi panjang tanpa meregangkannya.
- Untuk raster, gunakan Pillow bila belum ada utilitas setara. Periksa format aktual, batasi dimensi dan jumlah piksel sebelum dekode penuh, tangani gambar rusak, koreksi orientasi EXIF, dan pertahankan transparansi melalui RGBA. Tutup berkas sumber setelah gambar disalin ke memori.
- Untuk SVG, gunakan perender lokal yang kompatibel dengan distribusi desktop. Batasi dimensi keluaran, nonaktifkan skrip, entitas eksternal, dan akses ke sumber eksternal. Rasterisasi ke PNG transparan. Jika dukungan belum tersedia, integrasikan dependensi yang diperlukan dan uji pada aplikasi hasil distribusi. Jika tetap terkendala, tampilkan galat yang jelas untuk SVG dan nyatakan bagian ini belum selesai.
- Jika validasi gagal, pertahankan draf valid terakhir. Tampilkan pesan spesifik seperti **Ukuran berkas melebihi 2 MB** atau **Berkas tidak dapat dibaca sebagai gambar**. Jangan tampilkan traceback kepada pengguna.

## 4. Tambahkan pilihan lambang dan pengaturan tampilan

Di bawah **CONTOH LAMBANG CEPAT**, tampilkan tiga opsi berjajar dengan ikon kecil dan nama **Lambang Bawaan**, **Perisai Padi & Kapas**, dan **Emblem Pendopo Desa**. Gunakan aset lokal aplikasi. Bila dua contoh terakhir belum tersedia, buat ilustrasi lokal sederhana dan orisinal. Jangan menyebut contoh tersebut sebagai lambang resmi desa.

Gunakan satu pilihan sumber aktif. Tandai contoh terpilih dengan garis hijau dan latar hijau muda. Memilih berkas sendiri melepaskan pilihan contoh. Memilih contoh mengganti draf tanpa menghapus berkas tersimpan.

Susun kontrol berikut dalam kisi dua kolom dan dua baris. Gunakan nilai awal di bawah hanya jika belum ada pengaturan tersimpan atau aturan proyek yang setara.

| Posisi dan label | Widget dan opsi | Nilai awal |
| --- | --- | --- |
| Kiri atas · Bentuk Bingkai | `StringVar` dan tombol pilihan tunggal bergaya segmen. Kotak Membulat, Lingkaran, Tanpa Bingkai | Kotak Membulat |
| Kanan atas · Latar Belakang Logo | `StringVar` dan tombol pilihan tunggal. Hijau Desa, Putih Bersih, Transparan | Hijau Desa |
| Kiri bawah · Skala Gambar | `tk.Scale` horizontal dengan `resolution=5` atau `ttk.Scale` yang dibulatkan ke kelipatan 5. Tampilkan persentase di kanan label. | 100%, rentang 50–150% |
| Kanan bawah · Lokasi Tampilan | Dua `ttk.Checkbutton` dengan `BooleanVar` terpisah. Bilah Samping dan Kop Laporan | Keduanya aktif |

## 5. Render logo dan kedua pratinjau

Buat satu fungsi komposisi gambar, misalnya `render_logo(source, style, size_px)`, yang menerima sumber dan pengaturan lalu menghasilkan gambar RGBA pada ukuran target. Gunakan hasilnya untuk pratinjau, bilah samping asli, dan kop ekspor. Render ulang dari sumber berkualitas penuh untuk setiap ukuran. Hindari memperbesar gambar kecil dari bilah samping untuk dicetak.

- Pada 100%, pusatkan seluruh lambang di dalam area aman dan pertahankan proporsinya. Untuk skala di atas 100%, batasi gambar pada wadahnya agar tidak menutupi teks. **Tanpa Bingkai** menghilangkan dekorasi bingkai. **Transparan** mempertahankan kanal alfa sumber.
- Tampilkan gambar dengan `ImageTk.PhotoImage` pada `Label` atau `Canvas`. Simpan referensi Python selama widget aktif, misalnya pada atribut objek tampilan, agar gambar tidak hilang setelah pembersihan memori.
- Perbarui pratinjau melalui `command` atau `trace_add`. Saat penggeser bergerak cepat, gabungkan pembaruan dengan `after_cancel` dan `after`. Batalkan callback tertunda ketika halaman ditutup. Jika pemrosesan berat dipindah ke thread pekerja, kembalikan hasil melalui antrean yang dibaca oleh thread utama. Semua operasi widget dan pembuatan `PhotoImage` dilakukan di thread utama Tkinter.

**PRATINJAU BILAH SAMPING** — Letakkan keterangan kecil **Tampilan Logo** di kanan. Tampilkan bilah hijau tua, logo di kiri, teks putih tebal **KAS DESA**, lalu nama desa dan tahun anggaran di bawahnya. Gunakan komponen identitas asli jika dapat dipakai ulang tanpa mengubah bilah samping aktif.

**PRATINJAU KOP LAPORAN** — Letakkan keterangan **PDF / Excel** di kanan. Gunakan lembar putih bertepi tipis dengan logo di kiri. Pusatkan identitas pemerintah kabupaten/kota, kecamatan, nama desa dan alamat terhadap lebar kop. Tambahkan garis pemisah dan contoh judul **LAPORAN BUKU KAS UMUM · TA {tahun}**.

Ambil identitas tersimpan dan tahun anggaran aktif dari aplikasi. Jangan menanam nama desa, wilayah, tanggal, tahun, atau saldo pada gambar referensi ke dalam kode. Bila lokasi dinonaktifkan, sembunyikan logonya dan rapikan teks. Kedua lokasi boleh dinonaktifkan tanpa menghapus gambar.

## 6. Pisahkan draf dan konfigurasi tersimpan

| Peristiwa | Hasil yang diharapkan |
| --- | --- |
| Halaman dibuka | Muat konfigurasi desa aktif dan salin ke draf. Jika belum tersedia, pertahankan tampilan bawaan aplikasi. Tombol simpan nonaktif dan belum ada pesan sukses. |
| Draf berubah | Perbarui kedua pratinjau saja. Aktifkan **Simpan Logo** hanya jika draf valid dan berbeda dari data tersimpan. |
| Simpan ditekan | Cegah klik ganda dan tampilkan **Menyimpan…**. Validasi ulang data serta izin pada fungsi penyimpanan. |
| Simpan berhasil | Perbarui konfigurasi aktif dan gambar bilah samping tanpa memulai ulang aplikasi. Nonaktifkan tombol simpan. Tampilkan status sesuai lokasi yang dipilih, termasuk **Logo disimpan tanpa ditampilkan** jika keduanya mati. |
| Simpan gagal | Pertahankan konfigurasi lama dan draf valid. Tampilkan alasan kegagalan dan aktifkan kembali aksi yang sesuai. |
| Hapus ditekan | Gunakan `messagebox.askyesno` dengan induk jendela yang benar. Jelaskan bahwa logo dan gaya kustom akan dikembalikan ke bawaan, termasuk pembuangan draf yang belum disimpan. Jika dibatalkan, pertahankan seluruh keadaan. |
| Hapus dikonfirmasi | Pulihkan lambang dan gaya bawaan dengan pilihan lokasi tersimpan tetap berlaku. Perbarui tampilan setelah penyimpanan berhasil. Nonaktifkan **Hapus Logo** jika tidak ada logo atau gaya kustom tersimpan. |
| Berpindah halaman | Ikuti mekanisme proyek untuk draf yang belum disimpan. Jangan menyimpan diam-diam. Pastikan membuka ulang halaman tidak menggandakan callback atau ikatan peristiwa. |

## 7. Simpan secara permanen dan hubungkan ke laporan

1. **Penyimpanan lokal.** Ikuti mekanisme data aplikasi. Simpan ID contoh atau salinan gambar yang dikelola aplikasi, bentuk bingkai, latar, skala, dan dua penanda lokasi. Jika memakai berkas, gunakan direktori data aplikasi yang dapat ditulis dan jalur relatif terhadap direktori itu. Jika proyek menyimpan gambar dalam basis data, ikuti pola tersebut. Logo harus tetap tersedia meski gambar asli dipindahkan atau dihapus oleh pengguna.
2. **Konsistensi data.** Gunakan transaksi jika tersedia. Untuk penyimpanan berbasis berkas, tulis aset baru dengan nama unik sebelum memperbarui referensinya. Jika proses gagal, bersihkan aset sementara dan pertahankan data lama. Hapus hanya aset kustom milik aplikasi yang tidak lagi dirujuk. Jangan menghapus gambar asli pengguna atau aset bawaan.
3. **Kompatibilitas.** Ikuti cakupan desa dan tahun anggaran proyek. Sediakan nilai bawaan untuk data lama. Jika perlu perubahan skema, gunakan migrasi yang aman dijalankan ulang. Pastikan Backup & Restore yang sudah ada menyertakan konfigurasi dan aset logo tanpa merusak cadangan lama.
4. **Izin dan Audit Log.** Gunakan hak akses Pengaturan Desa pada UI dan fungsi perubahan data. Catat pelaku, waktu, desa, tindakan, serta ringkasan perubahan yang berhasil. Jangan merekam isi gambar atau mencatat setiap pergerakan penggeser.
5. **PDF dan Excel.** Gunakan fungsi pembuat laporan yang sudah ada. Saat Kop Laporan aktif, sematkan logo dari konfigurasi tersimpan pada setiap jalur ekspor yang menggunakan kop desa. Gunakan gambar dengan resolusi yang sesuai untuk dicetak. Jangan menautkan jalur gambar lokal ke dokumen. Saat lokasi mati, rapikan ruang kop. Pertahankan rumus, nilai, format angka, judul, dan batas cetak.
6. **Distribusi desktop.** Pisahkan aset bawaan yang dibundel dari data pengguna yang dapat ditulis. Jika proyek memakai PyInstaller, sertakan aset dan pustaka native yang diperlukan dalam konfigurasi build. Jangan menyimpan data pengguna di `sys._MEIPASS`, direktori kerja sementara, atau lokasi instalasi yang tidak dapat ditulis. Bila aset tersimpan hilang, gunakan logo bawaan di lokasi aktif dan tampilkan peringatan tanpa menghentikan aplikasi.

## 8. Uji hasil sebelum menyatakan fitur selesai

Jalankan pengujian yang tersedia dalam proyek. Tambahkan pengujian terfokus untuk validasi berkas, komposisi gambar, perubahan draf, dan penyimpanan. Gunakan data uji sementara agar data kas asli tidak berubah.

| Skenario desktop | Kriteria penerimaan |
| --- | --- |
| Tampilan | Bandingkan dengan referensi pada 1647 × 850 jika tersedia. Uji laptop 1366 × 768, mode maksimal, pemulihan ukuran jendela, dan skala tampilan 100% serta 125% bila didukung. Semua aksi dapat dijangkau. |
| Masukan | Uji dialog, pembatalan, Enter, Spasi, seret-lepas, jalur dengan spasi dan Unicode, dan beberapa berkas sekaligus. Periksa semua format yang dijanjikan. |
| Validasi | Uji ukuran tepat di batas dan melebihi batas, ekstensi palsu, gambar rusak, SVG dengan konten aktif, gambar transparan, dan gambar nonpersegi. Draf valid terakhir tetap aman. |
| Pratinjau | Coba ketiga contoh, semua bentuk dan latar, serta skala minimum, normal, dan maksimum. Ulangi buka-tutup halaman dan geser skala dengan cepat. Gambar tidak hilang, UI tetap tanggap, dan tidak ada galat callback Tkinter. |
| Persistensi | Simpan gambar uji, pindahkan berkas sumber uji, tutup seluruh aplikasi, lalu buka lagi. Verifikasi logo, gaya, dan kedua pilihan lokasi. Uji juga pemulihan cadangan jika tersedia. |
| Integrasi | Uji empat kombinasi lokasi. Untuk masing-masing, cocokkan bilah samping dengan PDF dan Excel yang benar-benar dibuat dan dibuka secara luring. Periksa perubahan sebelum dan sesudah menyimpan. |
| Kegagalan dan izin | Uji batal hapus, konfirmasi hapus, kegagalan tulis, aset hilang, dan akun tanpa izin. Periksa Audit Log, saldo awal, transaksi, dan total laporan. |
| Aplikasi terdistribusi | Jika proyek memiliki build desktop, jalankan hasil build dari lokasi kerja berbeda. Periksa aset, pemilihan gambar, seret-lepas, render SVG, simpan, dan buka ulang. |

## 9. Laporkan hasil pekerjaan

Berikan ringkasan implementasi, daftar berkas yang diubah beserta fungsinya, dependensi baru dan alasannya, serta perintah menjalankan dan menguji aplikasi sesuai lingkungan proyek. Sertakan bukti tampilan desktop jika dapat diambil dengan data uji. Bedakan pengujian yang lulus, gagal, dan belum dijalankan. Jika sesi tidak memiliki layar grafis, jalankan pengujian logika yang memungkinkan dan jelaskan bagian GUI yang belum diverifikasi.
