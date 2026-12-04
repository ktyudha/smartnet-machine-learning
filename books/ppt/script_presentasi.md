# Naskah Presentasi (6 slide konten, sekitar 8–9 menit)

Naskah ini juga dimasukkan ke *speaker notes* pada file PPT (Slide Show → Presenter View). Bahasanya sengaja
lisan; ubah sesuai gayamu. Angka sudah sesuai hasil di buku.

## Slide 1 — Judul

Terima kasih, Bapak/Ibu. Saya Kurniawan Try Yudha. Penelitian saya berjudul "Implementasi Machine Learning
untuk Prediksi Kualitas Link pada Jaringan LoRa dalam Menentukan Aktivasi Relay".
Pertanyaan utamanya sederhana: gateway bisa membaca kualitas link dari RSSI dan SNR, jadi bisa tidak gateway
memutuskan kapan relay perlu menyala? Dan yang paling penting, apakah keputusan itu sudah valid?
Saya akan jawab dalam enam slide: desain sistem, cara kerja relay, batas kategori, hasil model, hasil uji
lapangan, lalu status validitasnya.

## Slide 3 — Desain sistem

Ini arsitektur sistemnya. Di lahan ada LoRa node: ESP32 dengan modul RFM95 dan sensor tanah. Node mengirim data
ke LoRa gateway, yaitu RAK3172 yang dijalankan lewat Raspberry Pi. Di antaranya ada LoRa relay, juga RAK3172,
yang tugasnya meneruskan paket. Dari gateway data dikirim lewat MQTT ke server, disimpan di database, lalu
ditampilkan di aplikasi.
Satu catatan supaya tidak membingungkan: di gambar ini model Decision Tree digambar di server, tetapi pada
implementasi saat ini model dijalankan di sisi gateway, di Raspberry Pi. Gateway-lah yang mengambil keputusan
relay, jadi tidak perlu menunggu server.

## Slide 4 — Cara kerja relay

Cara kerjanya begini. Node mengirim data secara broadcast. Gateway selalu membaca RSSI dan SNR dari
paket langsung node, garis hijau ini. Dari tiga pembacaan terakhir, model memprediksi kategori kualitas link
berikutnya.
Kategori itu tidak langsung mengubah relay. Ada hysteresis: relay baru berganti status setelah dua prediksi
berturut-turut searah. Kalau berganti, gateway mengirim perintah RELAY_ON atau RELAY_OFF ke relay.
Saat relay ON, ia meneruskan paket node ke gateway, garis oranye. Tetapi gateway tetap membaca link langsung node
untuk prediksi, jadi ia tahu kapan link sudah membaik. Setelah dua prediksi berturut-turut baik, relay dimatikan
lagi.
Satu batasan jujur: kalau paket langsung hilang total, tidak ada pembacaan baru, jadi status relay tidak
berubah. Kasus ini belum saya uji secara khusus.

## Slide 5 — Batas kategori

Model memprediksi lima kategori: Excellent, Good, Fair, Weak, dan Poor. Batasnya ada di skala ini. RSSI
menentukan tingkat dasar: di atas minus 65 Excellent, minus 85 sampai minus 65 Good, minus 97 sampai minus 85
Fair, minus 108 sampai minus 97 Weak, dan di bawah minus 108 Poor.
SNR dipakai untuk mengoreksi. Kalau SNR terukur selisihnya lebih dari 5 dB dari nilai yang diharapkan pada
tingkat itu, kategori naik atau turun satu tingkat.
Kategori Weak dan Poor yang membuat relay ON. Label yang dipelajari model adalah kategori pembacaan berikutnya,
bukan pembacaan saat ini. Batas ini saya kalibrasi dari rata-rata RSSI dan SNR tiap kategori pada dataset
lapangan awal.

## Slide 6 — Hasil model

Di kiri, confusion matrix pada 1.710 data uji. Akurasinya 79,47% dan F1-score makro 0,795. Kesalahan terbanyak
terjadi di kategori yang bertetangga, misalnya Fair dengan Weak, dan itu wajar karena batas antarkategori
memang berdekatan.
Untuk memastikan implementasinya benar, saya hitung ulang secara manual: penelusuran pohon cocok dengan keluaran
program pada 1.710 dari 1.710 sampel.
Di kanan, efek hysteresis. Pada sinyal yang berada tepat di batas kategori, hysteresis dua menurunkan
pergantian relay dari 2,69 menjadi 1,27 per sesi, turun 53%.
Catatan penting: dataset latih saya sintetis, dibangkitkan simulator yang dikalibrasi dari data lapangan awal,
sehingga angka 79,47% mengukur kemampuan model mengikuti aturan label, bukan akurasi di lapangan.

## Slide 7 — Hasil uji lapangan

Ini pengukuran lapangan pada jarak 50 sampai 200 meter. Garis menunjukkan RSSI terhadap waktu, dan area oranye
adalah saat relay ON.
Pada kondisi LOS, RSSI rata-rata minus 79 sampai minus 91 dBm, dan relay tidak menyala. Pada NLOS dengan dinding
beton, RSSI sekitar minus 110 dBm, mendekati batas sensitivitas, dan relay menyala berulang kali. Jadi relay aktif
sesuai yang diinginkan.
Perhatikan juga jeda pada grafik NLOS, yaitu bagian tanpa garis: tidak ada paket yang diterima gateway.
Saya mencatat ini sebagai temuan, tetapi penyebabnya belum saya telusuri. Pengukuran masih satu sesi per jarak,
dan NLOS 200 meter hanya 10 paket.

## Slide 8 — Sudah valid atau belum?

Jadi, sudah valid atau belum? Saya bagi dua.
Yang sudah: implementasi model cocok dengan hitungan manual, relay bisa ON dan OFF sesuai aturan kategori, dan
hysteresis menstabilkan relay.
Yang belum: pertama, akurasi di lapangan, karena data latih sintetis. Kedua, klaim bahwa relay aktif lebih awal
daripada sistem reaktif. Saya uji dengan simulasi 300 sesi, dan selisih waktu aktivasinya sekitar nol paket,
karena model 97% bergantung pada pembacaan terkini. Ketiga, pengukuran masih satu sesi per jarak.
Pengujian saat ini baru sebatas percobaan bahwa relay bisa aktif sesuai yang diinginkan. Belum ada uji PDR,
energi, dan latency, dan ada temuan paket gagal yang belum ditelusuri.
Langkah berikutnya: nomor urut paket di node untuk mengukur PDR, menelusuri paket yang gagal dengan
membandingkan log node dan gateway, pengukuran berulang, dan melatih ulang model dengan data lapangan.

## Slide 9 — Penutup

Kesimpulannya, sistem sudah bisa menentukan aktivasi relay dengan keputusan yang stabil, tetapi validitasnya
di lapangan masih perlu pengujian lanjutan. Terima kasih, saya siap menerima pertanyaan.

---

## Antisipasi pertanyaan

**Kenapa data latihnya sintetis?**
Data lapangan awal bersifat deskriptif: labelnya dari pembacaan yang sama, sehingga model hanya menghafal
aturan. Saya bangkitkan data berurutan dengan label pembacaan berikutnya, dikalibrasi dari rata-rata data
lapangan. Konsekuensinya akurasi belum mewakili lapangan, dan itu saya nyatakan di buku.

**Apakah relay benar-benar aktif lebih awal (proaktif)?**
Belum terbukti. Simulasi 300 sesi menunjukkan selisih sekitar nol paket (model lebih awal 27% sesi, sama 46%,
lebih lambat 27%). Kontribusi yang terbukti adalah keputusan yang stabil.

**Kenapa hysteresis dua?**
Dua adalah kompromi: menurunkan relay flap 53%, sedangkan tiga menurunkan 69% tetapi respons lebih lambat.
Nilai terbaik di lapangan belum saya uji.

**Apa yang terjadi kalau link langsung putus total?**
Gateway tidak menerima pembacaan langsung, jadi tidak ada prediksi baru dan status relay tidak berubah.
Belum diuji khusus; ini bagian dari saran.

**Soal PDR yang gagal?**
Terlihat sebagai jeda tanpa paket pada log NLOS. Log gateway tidak punya nomor urut paket, sehingga PDR belum bisa
dihitung. Langkah berikutnya: nomor urut dari node dan perbandingan log node dengan gateway.

**Kenapa akurasinya hanya 79%?**
Karena label ditentukan dari pembacaan berikutnya yang mengandung derau, dan batas kategori berdekatan. Setelah
dituning, akurasi naik dari 75,38% menjadi 79,47%.
