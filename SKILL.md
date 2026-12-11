---
name: caption-podcast-capcut
description: Merapikan caption/subtitle video pendek (shorts/reels) potongan podcast di proyek CapCut desktop - cek typo, ejaan dan istilah terhadap audio, pastikan semua caption tampil 1 baris, pecah caption di jeda bicara, buang filler, dan beri warna berbeda untuk narasumber vs pewawancara langsung di file proyek CapCut. Gunakan skill ini setiap kali pengguna menyebut caption, subtitle, teks otomatis, transkripsi, typo caption, caption 2 baris, warna pembicara, proyek/timeline CapCut untuk konten podcast mingguan, watermark/mask/logo, hook di depan short, hook text/judul, transisi, jeda antar short, atau memotong/merender export jadi short terpisah, walaupun tidak menyebut "skill" — termasuk "kerjakan podcast minggu ini", "cek caption short minggu ini", "rapikan subtitle proyek 1120", "pasang box dan watermark", "potong export jadi 10 file", atau "pelajari revisi saya di short 1".
---

# Caption podcast CapCut

Pengguna mengunggah potongan podcast setiap minggu. Beberapa video short (1.mp4, 2.mp4, …)
digabung jadi satu timeline CapCut, captionnya dibuat dengan transkripsi otomatis CapCut, lalu
direvisi. Skill ini mengerjakan paket mingguan langsung di file proyek CapCut: gaya + revisi
caption, watermark ber-mask + logo atas, hook + transisi + hook text di depan tiap short, jeda
antar short, lalu memotong hasil export jadi satu file per short.

Permintaan "kerjakan podcast minggu ini, proyek X" = seluruh paket, **urutannya penting**:
1. langkah 1–4 (caption), dengan `mics` + `audiotrack` (1b) sejak awal;
2. langkah 7 `overlay` (watermark ber-mask + logo) — **sebelum** hook, agar ikut tergeser ke setelah hook;
3. langkah 7b: hook (pengguna pasang contoh hook + transisi + SFX + hook text di short 1), lalu usulkan
   hook short lain, pasang hook text dari judul pengguna;
4. jeda 5 dtk antar short (`add_gaps.py`) paling akhir.
Setelah pengguna export: langkah 8 (potong). **Text box dan klik mouse tidak dipakai lagi sejak Des 2026.**

Gaya rumah (warna, penggalan, filler, ejaan) ada di `references/gaya-caption.md`. **Baca file itu
sebelum menyusun plan.** Isinya dipelajari dari revisi final pengguna, dan revisi pengguna
mengalahkan aturan tertulis: kalau pengguna merevisi dengan cara lain, ikuti dan perbarui file itu.

Semua pekerjaan teknis memakai `scripts/capcut_caption.py` (pustaka standar Python + ffmpeg +
whisper-cli). Sebut `S=~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py`.
Simpan file kerja (dump, words, plan, csv) di folder kerja pengguna atau scratchpad, bukan di
folder proyek CapCut.

## Prinsip keamanan file proyek

File proyek adalah kerja pengguna; kesalahan menulis bisa membuat proyek tidak bisa dibuka.
- Selalu `backup` sebelum menulis apa pun, dan sebut lokasi zip-nya ke pengguna.
- Tulis hanya saat CapCut tertutup (`status` memeriksa ini; `apply --write` menolak bila berjalan).
  Baca boleh kapan saja.
- CapCut menyimpan draft yang sama di beberapa salinan (`draft_info.json`, `.bak`, `template-2.tmp`,
  dan di `Timelines/<id>/`). Skrip menulis ke semuanya; jangan menulis manual ke satu file saja.
- `apply` menolak bila proyek berubah sejak `dump` (md5) — artinya pengguna mengedit lagi;
  dump ulang dan susun plan dari keadaan terbaru, jangan menimpa revisi pengguna.
- Jalankan `apply` tanpa `--write` dulu (dry-run), periksa laporannya, baru `--write`.

## Alur kerja

### 1. Kenali proyek
```
python3 $S find                 # proyek terbaru
python3 $S status <proyek>      # klip video, gaya, batas lebar, CapCut jalan/tidak
```
Konfirmasi ke pengguna proyek mana yang dimaksud bila ada keraguan (nama folder biasanya tanggal, mis. `MMDD`).

### 1b. Track audio sumber (mic terpisah) — wajib dicek
Mulai sekarang setiap file short berisi beberapa track audio: biasanya 3 = mic narasumber,
mic host, dan audio gabungan (hanya untuk render). Mic dipakai untuk **menentukan warna
caption**; QC akhir tetap oleh pengguna.
```
python3 $S mics <proyek> --csv mics.csv          # track tiap mic + warna/pecah/ragu per caption
python3 $S audiotrack <proyek>                  # dry-run: semua klip pakai track gabungan, lalu --write
```
- `mics` mengenali track dari isi suara, **bukan dari label** (label bisa tertukar; episode
  Tsamara: "HOST" ternyata mic narasumber). Gabungan = track yang paling mirip jumlah track
  lain; narasumber = mic yang paling lama dominan. Bila warna caption yang ada berlawanan
  dengan itu, skrip memberi PERINGATAN: tanyakan ke pengguna.
- Tepat 3 track: langsung pakai gabungan untuk render. **Lebih dari 3 track (atau bukan 2 mic +
  1 gabungan): selalu tanyakan ke pengguna** track mana untuk render (`--mix N` / `--index N`).
- Klip yang belum diatur memakai track 1 saja, jadi `audiotrack --write` wajib sebelum export.
- Cara pakai saat menyusun plan (langkah 3): kolom `mic` di `mics.csv` jadi penentu utama
  warna; isi ucapan hanya untuk caption yang mic-nya `?`. Setelah `apply`, jalankan `mics`
  lagi dan pastikan "warna beda dengan mic" = 0 (atau pakai `--plan plan_mics.json` lalu `apply`).
- Laporan `mics` punya tiga daftar untuk QC pengguna:
  - **WARNA BEDA** (selisih mentah > 6 dB): hampir pasti salah, perbaiki.
  - **SARAN PECAH**: dua pembicara berurutan dalam satu caption. Sering hanya sahutan "hmm"
    host di tengah penjelasan (tidak dicaption); pecah hanya bila lawan bicara mengucapkan kata.
  - **PERLU DICEK TELINGA**: mic tidak tegas (bicara bersamaan, sahutan satu kata).
- Hasil uji di Tsamara: warna dari mic cocok 99% dengan QC pengguna. Yang tetap butuh telinga:
  sahutan satu kata dan titik pecah yang tepat.

### 2. Ambil caption dan transkripsi pembanding
```
python3 $S dump <proyek> captions.json --text captions.txt
python3 $S words <proyek> words.json      # Whisper per kata, per klip video, waktu absolut
```
`captions.txt` adalah daftar ringkas per klip (nomor, waktu, pembicara A/B, teks) untuk dibaca.
`words.json` berisi kata+waktu dan transkrip utuh per klip. Model yang tersedia mungkin kecil
(base): bagus untuk menemukan perbedaan, tidak cukup untuk memutuskan sendiri. Bila Whisper dan
caption berbeda, putuskan dengan konteks + gaya rumah, dan tandai yang tetap ragu.

### 3. Susun plan
Plan adalah JSON yang menyebut caption mana yang diubah, nomor = `idx` dari dump:
```json
{
  "dump": "captions.json",
  "captions": {
    "12": ["A|jadi menurut aku", "A|itu penting"],
    "22": ["B|terus gimana", "A|ya tergantung"],
    "57": [],
    "90": ["=|ternyata begitu"]
  }
}
```
- Setiap entri = daftar potongan berurutan; `A|` narasumber (oranye #FF8000), `B|` pewawancara (peach),
  `=|` pertahankan warna yang ada. Daftar kosong = hapus caption.
- Teks potongan boleh memperbaiki typo, membuang filler, atau mengganti kata; skrip
  menyejajarkan kata lama-baru untuk menentukan waktu tiap potongan.
- Caption yang tidak disebut tidak disentuh.

Yang dipertimbangkan per caption (detail di `references/gaya-caption.md`):
1. Typo/ejaan/istilah — bandingkan dengan transkrip Whisper.
2. Pembicara — tentukan dari isi: pertanyaan dan sahutan host = B, penjelasan narasumber = A.
   Pakai kolom `mic` dari `mics.csv` (langkah 1b); tebak dari isi hanya bila mic `?`
   atau sumber hanya punya satu track audio.
   Sahutan pendek sering salah tebak: masukkan ke daftar "perlu dicek".
3. Penggalan 1–4 kata di jeda bicara; setiap ganti pembicara = caption baru.
4. Filler pembuka dibuang, kata lisan bermakna dipertahankan.

Untuk timeline panjang, kerjakan per klip agar plan tetap terbaca.

### 4. Terapkan
```
python3 $S backup <proyek> <folder-kerja>
python3 $S apply <proyek> plan.json --words words.json            # dry-run
python3 $S apply <proyek> plan.json --words words.json --write
python3 $S dump <proyek> captions_after.json                       # untuk perbandingan berikutnya
```
Waktu potongan diambil dari timestamp kata CapCut bila teks belum diedit, lalu dari Whisper,
terakhir proporsi panjang teks. Pinggiran caption asli tidak digeser. Laporan dry-run menyebut
sumber waktu tiap potongan — potongan "proporsi" sebutkan ke pengguna sebagai yang perlu dicek
telinga. Bila ada PERINGATAN lebar, pecah lagi potongan itu.

### 5. Verifikasi dari export
Minta pengguna membuka proyek di CapCut (memastikan proyek terbuka normal) lalu export (720p cukup).
```
python3 $S lines <proyek> <export.mp4> lines.csv [--from 0 --to 120] [--frames frames/]
```
Menghitung jumlah baris dan warna yang terlihat di tengah durasi tiap caption. Lihat beberapa
frame dengan mata untuk memastikan deteksinya benar. Jika gaya caption baru (font/ukuran/kanvas
lain) dan `status` menyebut belum dikalibrasi: jalankan `lines` pada export yang memiliki caption
1 dan 2 baris, lalu `python3 $S calibrate <proyek> lines.csv`.

### 6. Belajar dari revisi pengguna
Bila pengguna bilang sudah merevisi sebagian (mis. "short 1 sudah final"):
```
python3 $S dump <proyek> captions_final.json
python3 $S compare captions_after.json captions_final.json
```
Rangkum polanya ke pengguna (penggalan, pembicara yang dikoreksi, kata yang diubah, filler,
timing), terapkan ke klip yang belum final, dan perbarui `references/gaya-caption.md` dengan
pelajaran baru yang berlaku umum (bukan contoh satu kalimat saja).

### 7. Gaya, watermark + logo (dari template); text box & klik mouse sudah tidak dipakai
Sejak Des 2026 pengguna **tidak memakai text box lagi**: jangan jalankan `boxes` atau meminta PNG box
kecuali pengguna memintanya lagi. **Klik mouse juga tidak dipakai lagi** (dulu dipasang bersama box).
Template ada di `templates/kpods.json` (gaya caption Poppins ExtraBold Italic 11 + posisi,
box PNG ber-crop 1:1 + keyframe scale + durasi 5 dtk, klik "Mouse click 1" dari pustaka CapCut,
watermark.mov). Semua perintah dry-run dulu, lalu `--write`; backup dulu sebelum menulis.
```
python3 $S restyle <proyek>                      # caption masih gaya bawaan CapCut -> gaya rumah
python3 $S boxes <proyek> <folder-png>           # PNG ...-01.png di awal klip 1, -02 di klip 2, dst + klik mouse
python3 $S overlay <proyek> [--file watermark.mov] [--logo logo.png]   # watermark (ber-mask) + logo atas, sepanjang tiap klip
```
- Patokan sejak Des 2026 (revisi pengguna di short Yudi Lesmana #1): watermark diberi **mask**
  dan ada **layer logo atas** (PNG) sepanjang tiap klip. Keduanya ada di template (`overlay` membawa
  mask, bagian `logo`), jadi `overlay` memasang keduanya. Logo bawaan template:
  `UNLOCKING-LOGO ATAS (PUTIH).png`; episode dengan logo lain (mis. `KPODS-LOGO ATAS (PUTIH).png`)
  pakai `--logo`. Bila ragu logo mana untuk episode ini, tanyakan ke pengguna.
- Bila pengguna merevisi mask/layer di satu short saja, salin ke short lain dengan
  `scripts/copy_mask_layer.py <proyek>` (dry-run, lalu `--write`), lalu `template-save --parts overlay,logo`.
- `restyle` dijalankan **sebelum** `apply` (batas lebar 1 baris dikalibrasi untuk gaya rumah),
  lalu `dump` ulang karena md5 berubah.
- Box/klik/overlay yang sudah ada di awal klip dilewati, jadi aman dijalankan ulang atau bila
  pengguna sudah memasang contoh di klip 1.
- `boxes` memeriksa isi PNG masih di dalam area crop template; bila PERINGATAN muncul, posisi
  kotak di PNG baru berbeda — tanyakan ke pengguna sebelum menulis.
- Klik mouse memakai file cache CapCut. Bila cache hilang, skrip berhenti dan meminta pengguna
  drag "Mouse click 1" sekali dari CapCut ke proyek; skrip lalu memakai file itu.
- Bila pengguna mengganti desain (box, durasi, animasi, watermark baru, gaya caption): minta dia
  pasang satu contoh di klip 1, lalu `python3 $S template-save <proyek>` (opsi `--parts box,click`).

### 7b. Hook di depan tiap short (patokan sejak Des 2026)
Pola dari revisi pengguna (Yudi Lesmana #1): **hook 4–9 dtk** dipotong dari isi short itu sendiri,
ditaruh di depan; lalu `Transisi 2.mov` dengan **marker tepat di titik potong** (mulai 0,233 dtk
sebelum potong) + SFX `ES_Keys Lock Door` (mulai 0,633 dtk sebelum potong); watermark + logo mulai
setelah hook. Caption hook disalin ke track teks tersendiri.
- Pilih hook: kalimat narasumber yang paling menarik/mengejutkan, **utuh** (mulai dan berakhir di
  jeda, tidak terpotong nanggung), masih punya konteks tanpa pertanyaan host, bukan kalimat pembuka.
- Pengguna pasang contoh di short 1 (sekali), lalu tulis `hooks.json` {"2":[mulai,akhir], ...} detik
  relatif awal short (pakai waktu caption, sisakan jeda ±0,1–0,3 dtk), dan:
  `python3 scripts/add_hooks.py <proyek> hooks.json` (dry-run) lalu `--write`.
- Laporkan teks tiap hook ke pengguna; dia bisa geser/ganti di CapCut.
- Pelajaran pilihan hook (Yudi Lesmana): pengguna menolak hook yang hanya potongan jawaban tanpa
  daya tarik ("kalau penelitinya Harvard / kardio / strength training") dan tips datar ("bikin time
  box…"); yang dipilih: cerita/contoh konkret yang mengejutkan ("CEO main golf … ngobrol nggak pakai
  slide") dan klaim manfaat yang bikin penasaran ("gym … membuat kita lebih bagus pemikirannya"),
  walau 9–10 dtk. Hook yang diterima langsung: angka/fakta mengejutkan ("hilang 50%"), kontras
  ("bukan lupa, dia nggak teratur aja"), sebab-akibat ("otak belajar dari kesalahan").
  Bila ragu, beri 2–3 opsi dengan teks dan durasinya.
- **Hook text (judul)** sepanjang hook: contoh di short 1 — Poppins Black 14, putih, HURUF KAPITAL,
  posisi atas y≈0,74, **latar `#BB5B21`** (cokelat-oranye; sebelumnya #E07100, #FF8000), stroke hitam 0,08,
  **shadow lembut** (jarak 0, blur ±0,017, alpha 0,4; bukan shadow bergeser). Skrip menyalin style
  dari contoh short 1, jadi pastikan contohnya sudah style terbaru. Judul dari pengguna; tulis `titles.json` {"2":"BARIS 1\nBARIS 2"}
  — **selalu 2 baris**, putus di batas frasa (jangan sisakan kata nanggung: "CARA OTAK / MENYIMPAN
  INFORMASI", bukan "CARA OTAK MENYIMPAN / INFORMASI"), lalu `python3 scripts/add_hook_titles.py <proyek> titles.json`.
  Skrip menolak baris yang melebihi lebar 1 baris.
- Hook ganti: `scripts/remove_hooks.py <proyek> 6,8 --write` lalu `add_hooks.py` dengan rentang baru
  (lepas hook text-nya juga bila sudah dipasang).
- `split` mengelompokkan segmen berurutan dari file sama = satu short (hook ikut di file short-nya).
- Pengguna suka **jeda kosong 5 dtk di antara short** agar enak direvisi: `scripts/add_gaps.py <proyek> --write`
  (mematikan magnet track utama CapCut agar jeda tidak menutup). `split` membuang jeda ini.

### 8. Potong export jadi satu file per short
Pengguna export **seluruh** timeline sekali dari CapCut, lalu:
```
python3 $S split <proyek> <export.mp4> <folder-keluar> --name "Nama Narasumber"
```
Hasil `<nama> - 01.mp4` … tepat di batas frame tiap klip (codec mengikuti export, bitrate
±1,4×). Skrip menolak bila durasi export ≠ timeline, dan mencetak jumlah frame tiap file (harus OK).

## Laporan ke pengguna
Bahasa Indonesia, ringkas, berisi:
- Apa yang berubah (jumlah caption sebelum → sesudah per klip, contoh penggalan, typo diperbaiki).
- Tabel "perlu dicek" untuk QC akhir pengguna: waktu (mm:ss), teks, warna yang dipilih, alasan
  ragu — gabungkan tiga daftar `mics` (beda/pecah/ragu) dengan potongan berwaktu "proporsi".
- Track mana narasumber/host/gabungan, dan bahwa semua klip sudah memakai track gabungan.
- Lokasi backup dan apa yang belum diverifikasi (mis. belum di-export).
Buat juga CSV pembicara bila pengguna ingin mengecek di spreadsheet.

## Batasan yang perlu disampaikan bila relevan
- Tanpa track mic terpisah, pembicara ditebak dari isi ucapan; model pemisah suara (diarization)
  belum terpasang. Bila pengguna ingin, tawarkan memasang model offline (mis. sherpa-onnx) — perlu izin unduh.
- Versi CapCut baru bisa mengubah/mengenkripsi format draft; skrip akan berhenti dengan pesan.
- Skrip mengharapkan satu track teks dan caption satu gaya per teks.
- Track video pertama = klip utama; overlay (box, watermark) ada di track video berikutnya.
- CapCut tidak bisa di-export dari luar aplikasi: export selalu dilakukan pengguna.
