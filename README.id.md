# OmniSort

Susun file yang sudah kamu punya berdasarkan jenisnya — sekaligus berdasarkan
sistem operasi mana yang memiliki format itu. Windows, macOS, dan Linux, dari
satu perintah.

`532 ekstensi · 26 kategori · 29 nama tanpa ekstensi · 15 bundel direktori · tanpa dependensi`

OmniSort membaca folder yang kamu tentukan, lalu memisahkannya ke kelompok
seperti `Images`, `Installers`, atau `Disk Images`. Setiap format juga punya
"pemilik": `Windows`, `macOS`, `Linux`, `Cross-platform`, atau `Unknown`.
Penyusunan `--by os` menjawab pertanyaan yang jarang ditanyakan organizer lain —
*file mana di sini yang sebenarnya cuma berguna di sistem lain?*

```
$ omnisort plan ~/Downloads --by os --recursive

  GROUP                          FILES        SIZE
  ------------------------------------------------
  Cross-platform                    14       2.1 GB
  Windows                            8       740 MB
  macOS                              8        96 MB
  Linux                              7       310 MB
  Unknown                            2        12 MB
```

Tidak ada file yang dihapus, tidak ada yang ditimpa, dan setiap batch bisa
 dibatalkan.

## Instalasi

Butuh Python 3.10 atau lebih baru. Tidak ada paket pihak ketiga.

```bash
git clone https://github.com/danielprtg18-glitch/OmniSort.git
cd OmniSort
python -m omnisort --version
```

Atau pasang perintahnya ke PATH:

```bash
pip install .
omnisort --help
```

## Cara pakai

Mulai dari `plan`. Perintah ini hanya membaca dan menunjukkan persis apa yang akan
terjadi.

```bash
omnisort plan ~/Downloads                     # kelompokkan menurut jenis file
omnisort plan ~/Downloads --by os             # menurut OS pemilik format
omnisort plan ~/Downloads --by kind-os        # Images/macOS, Installers/Windows ...
omnisort plan D:\Downloads --by ext -r        # semua ekstensi, termasuk subfolder
omnisort plan ~/Desktop --by date --json out.json --csv out.csv
```

Kalau hasilnya sudah sesuai, jalankan baris yang sama dengan `apply`:

```bash
omnisort apply ~/Downloads --by kind-os --recursive --include-bundles
```

`apply` meminta konfirmasi lebih dulu, lalu memindahkan file ke folder baru
`OmniSort-Organized` di sebelah file aslimu dan mencatat jurnalnya.

```bash
omnisort undo ~/Downloads        # kembalikan semuanya seperti semula
omnisort report ~/Downloads      # isi folder, tanpa rencana perpindahan
omnisort catalog --search dmg    # bagaimana file ini diklasifikasikan, dan kenapa
```

### Strategi pengelompokan

| `--by` | Kelompok | Cocok untuk |
| --- | --- | --- |
| `kind` (bawaan) | `Images`, `Audio`, `Installers` … | merapikan folder seperti biasa |
| `os` | `Windows`, `macOS`, `Linux`, `Cross-platform`, `Unknown` | membersihkan drive bersama atau hasil migrasi |
| `kind-os` | `Disk Images/macOS`, `Libraries/Windows` … | butuh dua sudut sekaligus |
| `ext` | `PDF`, `TAR.GZ`, `NO EXTENSION` | mendata format yang benar-benar kamu punya |
| `date` | `2026-12` | mengarsipkan berdasarkan tanggal ubah terakhir |
| `size` | `Medium (1 - 100 MB)` | mencari penghuni terbesar di disk |

## Kenapa aman dijalankan

| Perlindungan | Perilaku |
| --- | --- |
| Uji coba dulu | `plan` tidak pernah menulis. Hanya `apply` yang memindahkan. |
| Tidak menimpa | Nama yang bentrok mendapat `.2`, `.3` … sebelum ekstensi, bukan mengganti file. |
| Undo sejak awal | Setiap batch menulis jurnal sebelum perpindahan pertama; `undo` membaliknya. |
| Tidak menghapus | File duplikat dilaporkan, bukan dibuang. |
| Daftar jaga OS | `C:\Windows`, `~/Library`, `/etc` dan sejenisnya ditolak, baik sebagai target maupun sebagai folder yang dimasuki. |
| Link diabaikan | Symlink, junction Windows, dan reparse point dilewati; penelusuran tidak pernah mengikutinya. |
| Tersembunyi tetap tersembunyi | Dotfile dan file dengan atribut hidden/system Windows dilewati kecuali kamu memakai `--include-hidden`. |
| Keluaran sendiri dikecualikan | `OmniSort-Organized` dan `.omnisort` tidak pernah dipindai ulang. |
| Menolak mode root | `apply` berhenti saat dijalankan sebagai root atau Administrator kecuali kamu memakai `--allow-root`. |
| Cek isi file | `--sniff` membaca beberapa byte awal dan melaporkan file yang isinya bertentangan dengan ekstensinya. |

## Batasi ruang lingkup

```bash
-r, --recursive          masuk ke subfolder (bawaan: hanya level atas)
--max-depth N            berhenti pada kedalaman tertentu
--min-size 10MB          abaikan file kecil
--ext pdf --ext epub     hanya pertimbangkan ekstensi ini
--exclude '*.tmp'        lewati nama yang cocok dengan glob
--exclude-dir Vault      lewati folder berdasarkan nama
--include-bundles        pindahkan folder .app dan .framework sebagai satu unit
--keep-tree              pertahankan struktur subfolder asal di dalam tiap kelompok
--out DIR                tulis hasil ke tempat lain
```

Paket macOS dan folder plugin (`.app`, `.framework`, `.kext`, `.vst3` …) dikenali
sebagai satu satuan dan tidak pernah dimasuki, baik dengan maupun tanpa opsi itu.

## Cara file diklasifikasikan

1. Aturan nama persis menang lebih dulu, jadi `Dockerfile`, `Thumbs.db`, dan
   `.DS_Store` tetap dikenali walau ekstensinya tidak membantu.
2. Kalau tidak cocok, ekstensi dipakai, termasuk ekstensi majemuk seperti `tar.gz`.
3. Ekstensi tidak dikenal masuk ke `Unsorted`, tidak ditebak-tebak.

Kepemilikan OS terpisah dari jenis. `.dmg` adalah `Disk Image` milik `macOS`;
`.iso` adalah `Disk Image` yang tidak milik sistem tertentu. Lihat
[docs/CATEGORIES.md](docs/CATEGORIES.md) untuk tabel lengkap dan
[docs/OS_SUPPORT.md](docs/OS_SUPPORT.md) untuk catatan per platform.

## Keterbatasan, dikatakan apa adanya

- Heuristik yang konservatif, bukan batas keamanan. Daftar jaga menutupi folder
  sistem umum, bukan perlindungan OS yang menyeluruh.
- Tidak ada transaksi atomik untuk banyak file. Jika proses berhenti di tengah,
  sebagian file sudah pindah; jurnalnya tetap bisa membatalkan yang selesai.
- `--sniff` hanya memeriksa sejumlah signature. Kontainer ZIP (`.docx`, `.key`)
  sengaja tidak ditandai.
- Pemindahan lintas volume memakai salin-lalu-hapus. Kalau terputus, bisa ada
  dua salinan; periksa jurnal sebelum menghapus salah satunya.
- Path lebih dari 260 karakter butuh dukungan long path di Windows.
- Folder cloud dan jaringan (OneDrive, Dropbox, SMB, NFS) tidak didukung:
  file bisa berupa placeholder dan folder bisa berubah saat rencana dibuat.
- Sistem berkas case-insensitive (bawaan Windows dan macOS) memperlakukan
  `A.TXT` dan `a.txt` sebagai satu tujuan, lalu memberi nama baru.
- Tidak ada watcher, daemon, installer, atau GUI. Ini perkakas baris perintah.
- Tidak ada permintaan jaringan saat dijalankan. Semua berjalan di mesinmu.

## Pengembangan

```bash
python -m pip install pytest
python -m pytest -q
```

Tes berjalan di Windows, macOS, dan Ubuntu pada CI. Kontribusi, termasuk
penambahan ekstensi dan kategori, sangat dipersilakan — lihat
[CONTRIBUTING.md](CONTRIBUTING.md).

## Terkait

[FileNexus](https://github.com/danielprtg18-glitch/FileNexus) adalah organizer
berbasis Rust dengan semangat serupa: deteksi duplikat lewat SHA-256 dan
perpindahan hard-link pada volume yang sama. OmniSort adalah versi Python tanpa
dependensi, dengan sumbu kepemilikan OS di atasnya.

## Lisensi

MIT — lihat [LICENSE](LICENSE).
