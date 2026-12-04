"""Convert the revised Evaluasi docx (Bab 1-4 + daftar pustaka) into the LaTeX template.

Run (needs python-docx):  python books/scripts/docx_to_latex.py
Writes books/latex/chapters/bab{1..4}.tex, books/latex/pages/daftar_pustaka.tex and
extracts images to books/latex/assets/doc/. Bab 5 and the front matter are written by hand.

Where the docx still carried the early regression framing (Bab 2-3) the matching
paragraphs are replaced here by classification wording that agrees with Bab 4
(see OVERRIDES). Nothing in the measured data is touched.
"""
import csv
import os
import re
import shutil
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(BOOKS, ".."))
TEX = os.path.join(BOOKS, "latex")
DOCX = os.path.join(BOOKS, "2225640003_Kurniawan Try Yudha_Evaluasi 1 -Fix.docx")
REPORTS = os.path.join(ROOT, "reports")
A = "http://schemas.openxmlformats.org/drawingml/2006/main"

# ----------------------------------------------------------------------------
# outline: (chapter, normalized heading) -> level / replacement title
# ----------------------------------------------------------------------------
SUBSEC, SUBSUB = "subsection", "subsubsection"
OUTLINE = {
    2: {
        "long range access (lora)": SUBSEC, "komunikasi multihop": SUBSEC, "raspberry pi": SUBSEC,
        "rak3172 breakout board": SUBSEC, "message queuing telemetry transport (mqtt)": SUBSEC,
        "firebase": SUBSEC, "sensor bme280": SUBSEC, "sensor soil moisture": SUBSEC,
        "sensor npk": SUBSEC, "kualitas sinyal": SUBSEC, "decision tree": SUBSEC,
        "konsep struktur dan proses pemisahan": SUBSUB, "preprocessing data": SUBSUB,
        "evaluasi kinerja model": SUBSUB,
    },
    3: {
        "perancangan perangkat keras": SUBSEC, "lora node": SUBSUB, "lora relay": SUBSUB,
        "lora gateway": SUBSUB, "perancangan server": SUBSEC, "layanan mqtt broker": SUBSUB,
        "perancangan database": SUBSUB, "perancangan algoritma decision tree": SUBSEC,
        "definisi variabel input dan output": SUBSUB, "pra-pemrosesan data": SUBSUB,
        "pemodelan decision tree regressor": SUBSUB,
        "logika pengambilan keputusan aktivasi relay": SUBSUB,
        "variabel penelitian": SUBSEC, "variabel bebas (independent variables)": SUBSUB,
        "variabel terikat (dependent variables)": SUBSUB, "teknik pengumpulan data": SUBSEC,
        "skenario pengujian dan analisis": "section",
        "pengujian perangkat dan sistem": SUBSEC, "pengujian kinerja sensor": SUBSUB,
        "pengujian pengiriman data": SUBSUB, "pengujian integrasi sistem": SUBSUB,
        "pengujian performa komunikasi lora": SUBSEC, "pengujian direct dan multihop": SUBSUB,
        "pengujian line of sight (los) dan non-line of sight (nlos)": SUBSUB,
        "pengujian kinerja algoritma decision tree": SUBSEC,
    },
    4: {
        "nilai rssi & snr": SUBSEC, "konfigurasi hyperparameter model decision tree": SUBSEC,
        "akurasi klasifikasi kualitas link": SUBSEC, "batas kategori kualitas link": SUBSEC,
        "sumber dan komposisi data": SUBSEC, "rekayasa fitur dan label data": SUBSEC,
        "hasil pengukuran sensor dan komunikasi lora untuk dataset": SUBSEC,
        "konfigurasi dan pelatihan model decision tree": SUBSEC, "hasil evaluasi model": SUBSEC,
        "analisis confusion matrix": SUBSEC, "analisis feature importance": SUBSEC,
        "pengujian kinerja sensor": SUBSEC, "sensor bme280": SUBSUB,
        "sensor soil moisture": SUBSUB, "sensor ph": SUBSUB, "sensor npk": SUBSUB,
        "pengujian pengiriman data": SUBSEC, "pengujian performa secara direct dan multihop": SUBSEC,
        "hasil pengukuran rssi dan snr berdasarkan sesi pengujian": SUBSEC,
        "perbandingan hasil pengukuran dengan teori": SUBSEC, "pengujian integrasi sistem": SUBSEC,
        "validasi model dengan perhitungan manual": SUBSEC,
        "analisis hasil eksperimen": "section",
    },
}
RENAME = {"Pemodelan Decision Tree Regressor": "Pemodelan Decision Tree Classifier"}
ENUM_NUMIDS = {"16", "2"}
SKIP_TITLES = {"m"}          # stray one-letter list item in the docx

# ----------------------------------------------------------------------------
# text helpers
# ----------------------------------------------------------------------------
SUBCH = {"ₖ": "k", "ₙ": "n", "ₘ": "m", "ₐ": "a", "ₑ": "e", "ₒ": "o", "ᵢ": "i", "ⱼ": "j", "₀": "0", "₁": "1", "₂": "2", "₃": "3", "ₜ": "t", "ᵣ": "r", "ₓ": "x"}
MATH = {"≤": r"$\leq$", "≥": r"$\geq$", "Δ": r"$\Delta$", "μ": r"$\mu$", "σ": r"$\sigma$",
        "θ": r"$\theta$", "±": r"$\pm$", "≈": r"$\approx$", "×": r"$\times$",
        "→": r"$\rightarrow$", "−": r"$-$", "Σ": r"$\Sigma$", "ŷ": r"$\hat{y}$",
        "≠": r"$\neq$", "∑": r"$\sum$", "π": r"$\pi$"}
SPECIAL = {"&": r"\&", "%": r"\%", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "$": r"\$", "\\": r"\textbackslash{}",
           "\u00a0": "~", "\t": " ", "–": "--", "—": "---", "\u200a": "", "\u2009": " ", "º": r"\textdegree{}", "°": r"\textdegree{}", "“": "``", "”": "''", "‘": "`", "’": "'"}


def esc(text):
    out = []
    for ch in text:
        if ch in SUBCH:
            out.append(r"\textsubscript{%s}" % SUBCH[ch])
        elif ch in MATH:
            out.append(MATH[ch])
        elif ch in SPECIAL:
            out.append(SPECIAL[ch])
        else:
            out.append(ch)
    return "".join(out)


def norm(s):
    s = re.sub(r"\s+", " ", s.replace("*", "")).strip().lower()
    return s


def para_lines(p):
    lines = [[]]
    for r in p._p.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        italic = bold = False
        if rpr is not None:
            i = rpr.find(qn("w:i"))
            b = rpr.find(qn("w:b"))
            italic = i is not None and i.get(qn("w:val")) not in ("0", "false")
            bold = b is not None and b.get(qn("w:val")) not in ("0", "false")
        for ch in r:
            if ch.tag == qn("w:t"):
                lines[-1].append((ch.text or "", italic, bold))
            elif ch.tag == qn("w:tab"):
                lines[-1].append((" ", False, False))
            elif ch.tag == qn("w:br"):
                lines.append([])
    return lines


def plain(segs):
    return "".join(t for t, _, _ in segs)


def drop_prefix(segs, n):
    out, left = [], n
    for t, i, b in segs:
        if left >= len(t):
            left -= len(t)
            continue
        out.append((t[left:], i, b))
        left = 0
    return out


def fmt(segs, keep_italic=True, keep_bold=True):
    segs = [(t, i, b) for t, i, b in segs if t]
    merged = []
    for t, i, b in segs:
        if merged and merged[-1][1] == i and merged[-1][2] == b:
            merged[-1] = (merged[-1][0] + t, i, b)
        else:
            merged.append((t, i, b))
    out = []
    for t, i, b in merged:
        body = esc(t)
        lead = body[: len(body) - len(body.lstrip())]
        trail = body[len(body.rstrip()):]
        core = body.strip()
        if core and keep_italic and i:
            core = r"\textit{%s}" % core
        if core and b and keep_bold:
            core = r"\textbf{%s}" % core
        out.append(lead + core + trail)
    s = "".join(out)
    s = re.sub(r"[ ]{2,}", " ", s).strip()
    s = re.sub(r"\\textit\{\s*\}", "", s)
    s = re.sub(r"\}\s*\\textit\{", "} \\\\textit{", s) if False else s
    return s


def all_italic(segs):
    parts = [(t, i) for t, i, _ in segs if t.strip()]
    return bool(parts) and all(i for _, i in parts)


CITE = re.compile(r"(?:\[\d{1,2}\]\s*)+")


def cites(s):
    def rep(m):
        nums = re.findall(r"\[(\d{1,2})\]", m.group(0))
        return r"\cite{%s}" % ",".join("r" + n for n in nums)
    return CITE.sub(rep, s)


URL = re.compile(r"(https?://[^\s,]+)")


# ----------------------------------------------------------------------------
# overrides for paragraphs that still carried the regression framing (Bab 2-3)
# key = (chapter, plain-text prefix) -> LaTeX text ("" drops the paragraph)
# ----------------------------------------------------------------------------
OVERRIDES = {
    (2, "Decision Tree bekerja dengan serangkaian keputusan biner"):
        r"\textit{Decision Tree} bekerja dengan serangkaian keputusan biner. Data dimulai dari "
        r"\textit{root node} dan dibagi (\textit{split}) secara rekursif menjadi subset yang lebih "
        r"kecil melalui \textit{internal node}, hingga mencapai \textit{leaf node}. Pada klasifikasi, "
        r"pemisahan optimal dicari dengan meminimalkan \textit{Gini impurity} pada setiap node, "
        r"yaitu $G = 1 - \sum_{k} p_k^2$ dengan $p_k$ adalah proporsi kelas $k$ pada node tersebut. "
        r"Selisih \textit{Gini} node induk dan rata-rata tertimbang node anak disebut "
        r"\textit{information gain}. Prediksi pada \textit{leaf node} adalah kelas dengan proporsi "
        r"terbesar pada node tersebut.",
    (2, "Meskipun Decision Tree kurang sensitif"):
        r"Meskipun \textit{Decision Tree} kurang sensitif terhadap skala data, fitur masukan tetap "
        r"distandarisasi dengan \textit{StandardScaler} agar seluruh fitur berada pada skala yang "
        r"sebanding. Standarisasi dilakukan dengan persamaan berikut, dengan $\mu$ dan $\sigma$ "
        r"dihitung hanya dari data latih dan kemudian diterapkan apa adanya pada data uji.",
    (2, "Untuk mengukur tingkat keberhasilan model dalam memprediksi nilai numerik"):
        r"Karena keluaran model berupa kelas kualitas link (\textit{Excellent}, \textit{Good}, "
        r"\textit{Fair}, \textit{Weak}, dan \textit{Poor}), kinerja diukur dengan metrik klasifikasi "
        r"yang dihitung dari \textit{confusion matrix}, yaitu akurasi, \textit{precision}, "
        r"\textit{recall}, dan \textit{F1-score}. \textit{Precision}, \textit{recall}, dan "
        r"\textit{F1-score} dihitung untuk setiap kelas, kemudian dirata-ratakan secara makro.",
    (2, "Dimana yi adalah nilai aktual"):
        r"Dengan $TP$ adalah jumlah sampel kelas tersebut yang diprediksi benar, $FP$ adalah sampel "
        r"kelas lain yang diprediksi sebagai kelas tersebut, dan $FN$ adalah sampel kelas tersebut "
        r"yang diprediksi sebagai kelas lain.",
    (3, "Solusi yang ditawarkan adalah Sistem Keputusan Cerdas"):
        r"Solusi yang ditawarkan adalah sistem keputusan \textit{real-time} untuk jaringan LoRa "
        r"\textit{multihop} yang dibangun di atas model \textit{Decision Tree Classifier}. Inti "
        r"solusi ini adalah memanfaatkan \textit{Decision Tree}, yang memiliki waktu inferensi sangat "
        r"cepat, untuk memprediksi kategori kualitas link pada pembacaan berikutnya "
        r"(\textit{Excellent}, \textit{Good}, \textit{Fair}, \textit{Weak}, atau \textit{Poor}) dari "
        r"tren tiga pembacaan RSSI dan SNR terakhir. Hasil prediksi ini kemudian digunakan oleh "
        r"algoritma keputusan aktivasi relay yang dilengkapi \textit{hysteresis} untuk menentukan "
        r"kapan relay diaktifkan atau dinonaktifkan, sehingga relay tidak berpindah status hanya "
        r"karena satu prediksi yang berfluktuasi. Dengan skema ini, sistem diharapkan menjaga "
        r"keandalan transmisi data sekaligus mengendalikan relay yang tidak dibutuhkan dalam mode "
        r"hemat daya.",
    (3, "Pada LoRa gateway dilakukan perangkaian alat"):
        r"Pada LoRa \textit{gateway} dilakukan perangkaian alat yang terdiri dari modul LoRa "
        r"RAK3172 \textit{Breakout Board} yang dioperasikan melalui Raspberry Pi. LoRa ini "
        r"dikonfigurasi pada frekuensi 868 MHz dengan \textit{spreading factor} 7 dan "
        r"\textit{bandwidth} 125 kHz, sehingga dapat menerima data yang dikirimkan secara "
        r"\textit{broadcast} oleh LoRa \textit{node} maupun oleh LoRa \textit{relay} ketika dalam "
        r"kondisi ``aktivasi relay''.",
    (3, "RSSI(t): Nilai Received Signal Strength Indicator"):
        r"RSSI$(t_2)$, RSSI$(t_1)$, RSSI$(t_0)$: tiga nilai \textit{Received Signal Strength "
        r"Indicator} terakhir dalam satuan dBm, dengan $t_2$ pembacaan terlama dan $t_0$ pembacaan "
        r"terbaru.",
    (3, "SNR(t): Nilai Signal to Noise Ratio"):
        r"SNR$(t_2)$, SNR$(t_1)$, SNR$(t_0)$: tiga nilai \textit{Signal to Noise Ratio} terakhir "
        r"dalam satuan dB.",
    (3, "Timestamp(t): Informasi waktu pengambilan data"):
        r"Fitur selisih ($\Delta$RSSI dan $\Delta$SNR antarpembacaan, masing-masing dua nilai) yang "
        r"merepresentasikan tren perubahan kualitas link, sehingga total fitur berjumlah sepuluh.",
    (3, "Sementara itu, variabel output"):
        r"Sementara itu, variabel keluaran (\textit{target}) adalah kategori kualitas link pada "
        r"pembacaan berikutnya ($t+1$), yaitu \textit{Excellent}, \textit{Good}, \textit{Fair}, "
        r"\textit{Weak}, atau \textit{Poor}. Model tidak mengendalikan relay secara langsung; "
        r"kategori ini diteruskan ke algoritma keputusan aktivasi relay.",
    (3, "Penyusunan Data Time-Series yaitu"):
        r"Penyusunan data \textit{time-series}, yaitu data RSSI dan SNR disusun berurutan "
        r"berdasarkan \textit{timestamp} untuk membentuk jendela tiga pembacaan ($t_2$, $t_1$, "
        r"$t_0$) yang diberi label kategori kualitas link pada pembacaan berikutnya ($t+1$).",
    (3, "Pada penelitian ini digunakan algoritma Decision Tree Regressor"):
        r"Pada penelitian ini digunakan algoritma \textit{Decision Tree Classifier}, karena model "
        r"ini mampu menangkap pola non-linear antar variabel tanpa memerlukan asumsi distribusi data "
        r"tertentu dan hasil keputusannya dapat ditelusuri. \textit{Decision Tree} membagi ruang "
        r"data secara rekursif berdasarkan nilai ambang fitur masukan. Setiap \textit{internal node} "
        r"merepresentasikan kondisi logika pada satu fitur, sedangkan \textit{leaf node} menghasilkan "
        r"kelas kualitas link yang diprediksi pada $t+1$.",
    (3, "Hasil prediksi RSSI dan SNR dari model Decision Tree"):
        r"Hasil prediksi kategori kualitas link dari model \textit{Decision Tree} digunakan sebagai "
        r"dasar keputusan relay. Kategori \textit{Weak} dan \textit{Poor} menghendaki relay "
        r"``ON'' (aktivasi relay), sedangkan kategori \textit{Excellent}, \textit{Good}, dan "
        r"\textit{Fair} menghendaki relay ``OFF'' (non-aktivasi relay). Agar satu prediksi yang "
        r"berfluktuasi tidak langsung mengubah status relay, digunakan \textit{hysteresis} dengan "
        r"nilai $H = 2$: status relay hanya berganti setelah dua prediksi berturut-turut "
        r"menghendaki arah yang sama. Dengan demikian status relay mengikuti kecenderungan kualitas "
        r"link, bukan satu pembacaan tunggal.",
    (3, "Merupakan data masukan yang mempengaruhi hasil prediksi"):
        r"Merupakan data masukan yang mempengaruhi hasil prediksi kualitas link komunikasi. Variabel "
        r"ini meliputi nilai RSSI dan SNR pada tiga pembacaan terakhir beserta selisih antar "
        r"pembacaan tersebut.",
    (3, "Variabel terikat merupakan luaran sistem"):
        r"Variabel terikat merupakan luaran sistem yang menjadi dasar pengambilan keputusan, yaitu "
        r"kategori kualitas link pada pembacaan berikutnya ($t+1$) dan status aktivasi relay "
        r"(kelas 0: non-aktivasi relay; kelas 1: aktivasi relay) yang diturunkan dari kategori "
        r"tersebut.",
    (3, "Parameter RSSI dan SNR direkam secara periodik setiap 1 detik"):
        r"Parameter RSSI dan SNR direkam secara periodik dan dikirimkan oleh \textit{gateway} ke "
        r"server melalui protokol MQTT. Seluruh data yang diterima disimpan ke dalam "
        r"\textit{database} sebagai riwayat kualitas link. Data pengukuran ini dipakai untuk "
        r"menganalisis kualitas link dan perilaku relay serta sebagai acuan kalibrasi batas "
        r"kategori, sedangkan dataset pelatihan model dibangkitkan dengan simulator yang dijelaskan "
        r"pada Subbab 4.2.",
    (3, "Tahap terakhir dari perancangan sistem adalah perencanaan"):
        r"Tahap terakhir dari perancangan sistem adalah perencanaan pengujian untuk memvalidasi "
        r"kinerja solusi yang dibangun. Pengujian difokuskan pada keandalan algoritma "
        r"\textit{Decision Tree} dalam mengklasifikasikan kualitas link komunikasi LoRa serta "
        r"kestabilan keputusan aktivasi relay.",
    (3, "Hasil perhitungan ini nantinya akan dianalisis"):
        r"Hasil perhitungan ini dianalisis untuk menentukan apakah model yang dibangun layak "
        r"digunakan sebagai dasar keputusan relay pada jaringan LoRa.",
}
# stale in-text table numbers in the docx (no table with that number exists / number is duplicated)
STALE_TEXT = {
    "disajikan pada Tabel 4.3.": "disajikan pada Gambar~\\ref{fig:4.4}.",
    "disajikan pada Tabel 4.5 berikut": "disajikan pada Tabel~\\ref{tab:4.5-1} berikut",
}

OVERRIDES.update({
    (4, "Penelitian ini memakai dua jenis data"):
        r"Penelitian ini memakai dua jenis data. Pertama, data pengukuran lapangan berupa "
        r"\textit{RSSI} dan \textit{SNR} yang dicatat oleh \textit{gateway} pada link langsung "
        r"\textit{node}$\rightarrow$\textit{gateway} pada jarak 50, 100, 150, dan 200 m dengan "
        r"kondisi \textit{LOS} dan \textit{NLOS}. Data ini dipakai untuk menganalisis kualitas "
        r"link dan perilaku relay. Kedua, dataset pelatihan sebanyak 8.550 baris yang "
        r"dibangkitkan oleh simulator deret waktu \textit{RSSI/SNR} (data sintetis) dengan enam "
        r"tipe sesi, yaitu \textit{stable good}, \textit{stable medium}, \textit{stable poor}, "
        r"\textit{degrading}, \textit{improving}, dan \textit{noisy borderline}. Simulator "
        r"dikalibrasi dari rata-rata \textit{RSSI} dan \textit{SNR} setiap kategori pada dataset "
        r"lapangan awal, dan seluruh baris dataset pelatihan ditandai sebagai data sintetis.",
    (4, "Setiap baris dataset memuat jendela tiga pembacaan terakhir"):
        r"Setiap baris dataset memuat jendela tiga pembacaan terakhir ($t_2$, $t_1$, $t_0$) "
        r"\textit{RSSI} dan \textit{SNR} beserta empat fitur selisih, sehingga totalnya sepuluh "
        r"fitur. Label setiap baris adalah kategori kualitas link pada pembacaan berikutnya "
        r"($t+1$), ditentukan dengan batas pada Tabel~\ref{tab:4.9}. Dataset terdiri atas 8.550 "
        r"baris dari 950 sesi (12 pembacaan per sesi). Data dibagi menjadi 80\% data latih "
        r"(6.840 baris) dan 20\% data uji (1.710 baris) secara terstratifikasi per kelas dengan "
        r"\textit{random\_state} 42. Pembagian dilakukan per baris, bukan per sesi, sehingga baris "
        r"dari sesi yang sama dapat berada pada kedua himpunan. Nilai \textit{RSSI} pada dataset "
        r"berkisar antara $-145$ dBm dan $-20$ dBm. Nilai di bawah $-120$ dBm merupakan artefak "
        r"simulator karena berada di bawah batas sensitivitas modul. Sebaran dataset ditunjukkan "
        r"pada Gambar~\ref{fig:4.4}.",
    (4, "Ujicoba penelitian ini dilakukan secara bertahap"):
        r"Ujicoba penelitian ini dilakukan secara bertahap mulai bulan Maret 2026 hingga "
        r"November 2026. Tahapan yang dilalui meliputi pengumpulan data lapangan melalui "
        r"pengukuran komunikasi LoRa pada berbagai variasi jarak, dilanjutkan dengan proses "
        r"pengolahan dataset, pembangkitan dataset sintetis, pelatihan model \textit{Decision "
        r"Tree}, hingga evaluasi dan pengujian kinerja sistem secara keseluruhan.",
    (4, "Pertama, dataset pelatihan terdiri atas 8.550 baris"):
        r"Pertama, dataset pelatihan terdiri atas 8.550 baris sintetis yang mencakup seluruh "
        r"kategori kualitas link, yaitu \textit{Excellent} (21,4\%), \textit{Good} (28,1\%), "
        r"\textit{Fair} (19,4\%), \textit{Weak} (17,0\%), dan \textit{Poor} (14,1\%). Komposisi "
        r"yang cukup merata membuat model tidak condong ke kategori tertentu.",
    (4, "Keterangan: SNR Direct adalah rata-rata sesi"):
        r"Keterangan: \textit{SNR Direct} adalah rata-rata sesi dari log \textit{gateway} "
        r"(Tabel~\ref{tab:4.10}), sedangkan \textit{RSSI Direct} adalah nilai representatif hasil "
        r"pembacaan langsung. \textit{SNR Multihop} (nilai bertanda bintang) tidak tercatat pada "
        r"log sehingga bukan hasil pengukuran. Nilainya diestimasi dari \textit{RSSI Multihop} "
        r"dengan $\text{SNR} = \text{RSSI} - N$, di mana $N = -117$ dBm adalah lantai derau "
        r"penerima (\textit{bandwidth} 125 kHz, NF 6 dB), dan dibatasi sekitar 12 dB sesuai batas "
        r"pelaporan \textit{SNR} modul yang teramati pada log (maksimum 13 dB). Tanda -- berarti "
        r"tidak ada pembacaan.",
    (4, "Tabel 4.6 menyajikan nilai RSSI representatif pada setiap jarak"):
        r"Tabel~\ref{tab:4.6-1} dan \ref{tab:4.6-2} menyajikan nilai \textit{RSSI} representatif "
        r"pada setiap jarak. Untuk melihat pengukuran secara lebih rinci, bagian ini menyajikan "
        r"statistik seluruh paket yang diterima \textit{gateway} selama sesi pengujian. Setiap "
        r"baris log adalah satu paket yang diterima dari \textit{node}. Data 200 m merupakan "
        r"segmen akhir pada log sesi 150 m, yaitu setelah \textit{node} dipindahkan ke jarak "
        r"200 m. Segmen \textit{NLOS} 200 m hanya berisi 10 paket (68 detik), sehingga "
        r"statistiknya belum kuat.",
    (4, "Hasil pengukuran dibandingkan dengan perhitungan teori"):
        r"Hasil pengukuran dibandingkan dengan perhitungan teori untuk melihat seberapa jauh "
        r"propagasi di lokasi pengujian menyimpang dari kondisi ideal. Rugi lintasan ruang bebas "
        r"(\textit{free-space path loss}) dihitung dengan $\text{FSPL} = 20\log_{10}(d_{km}) + "
        r"20\log_{10}(f_{MHz}) + 32{,}44$, dan RSSI teori $= P_{tx} + G_t + G_r - \text{FSPL}$. "
        r"Dengan $P_{tx} = 7$ dBm (daya pancar \textit{node} pada \textit{firmware} pengujian), "
        r"$f = 868$ MHz, dan penguatan antena diasumsikan 0 dBi, RSSI teori adalah $-58{,}2$; "
        r"$-64{,}2$; $-67{,}7$; dan $-70{,}2$ dBm pada 50, 100, 150, dan 200 m. Lantai derau "
        r"penerima $N = -174 + 10\log_{10}(B) + NF = -117{,}0$ dBm ($B = 125$ kHz, $NF = 6$ dB) "
        r"dan batas demodulasi \textit{SF7} sebesar $-7{,}5$ dB memberi sensitivitas "
        r"$-124{,}5$ dBm. SNR teori dihitung sebagai RSSI dikurangi $N$.",
    (4, "RSSI terukur lebih rendah daripada teori ruang bebas"):
        r"RSSI terukur lebih rendah daripada teori ruang bebas, yaitu 17 sampai 27 dB pada "
        r"\textit{LOS} dan 42 sampai 52 dB pada \textit{NLOS} (Tabel~\ref{tab:4.12}). Pada "
        r"jarak yang sama, RSSI \textit{NLOS} lebih rendah 17,5 sampai 30,5 dB daripada "
        r"\textit{LOS}, dan selisih inilah yang menggambarkan redaman tambahan akibat halangan. "
        r"Selisih pada \textit{LOS} wajar karena teori ruang bebas mengabaikan antena yang "
        r"rendah dan dekat tanah, vegetasi padi, rugi kabel dan konektor, serta "
        r"ketidaksesuaian polarisasi. Pada \textit{NLOS}, dinding beton menambah redaman puluhan "
        r"dB sehingga RSSI hanya 12,7 sampai 15,8 dB di atas sensitivitas dan hampir tidak "
        r"berubah terhadap jarak. SNR teori (47 sampai 59 dB) jauh melebihi SNR terukur pada "
        r"\textit{LOS} (sekitar 12 dB) karena nilai SNR yang dilaporkan modul terbatas pada "
        r"kisaran 12 sampai 13 dB. Dengan demikian SNR \textit{LOS} yang datar tidak berarti "
        r"kualitas link pada setiap jarak sama.",
    (4, "Ketiga, fitur RSSI(t"):
        r"Ketiga, fitur RSSI$(t_0)$ dan SNR$(t_0)$ menyumbang 96,9\% kepentingan fitur, "
        r"sedangkan seluruh fitur selisih hanya sekitar 2,6\%. Artinya prediksi model sangat "
        r"bergantung pada pembacaan terkini. Pengujian pada 300 sesi simulasi yang memburuk "
        r"bertahap menunjukkan selisih waktu aktivasi relay antara sistem berbasis model dan "
        r"sistem reaktif yang memakai aturan kategori pada pembacaan saat ini rata-rata sekitar "
        r"0 paket (model lebih awal pada sekitar 27\% sesi, sama pada 46\%, dan lebih lambat "
        r"pada 27\%). Karena itu keunggulan waktu aktivasi (proaktif) belum terbukti pada "
        r"penelitian ini. Kontribusi yang dapat dibuktikan adalah klasifikasi kualitas link yang "
        r"konsisten dan keputusan relay yang stabil: \textit{hysteresis} $H = 2$ menurunkan "
        r"pergantian relay sebesar 53\% pada sinyal yang berfluktuasi di sekitar batas "
        r"kategori.""\n\n"
        r"Keterbatasan penelitian ini adalah sebagai berikut. Pertama, dataset pelatihan bersifat "
        r"sintetis dan labelnya dibentuk dari aturan pada Tabel~\ref{tab:4.9}, sehingga akurasi "
        r"79,47\% mengukur kemampuan model menirukan aturan tersebut, bukan akurasi pada kondisi "
        r"lapangan. Kedua, data latih dan data uji dibagi per baris sehingga baris dari sesi yang "
        r"sama dapat berada pada kedua himpunan dan akurasi cenderung optimistis. Ketiga, "
        r"pengukuran lapangan baru mencakup satu sesi pada setiap jarak, dan segmen \textit{NLOS} "
        r"200 m hanya berisi 10 paket. Sebagai langkah lanjutan, diperlukan pengukuran berulang "
        r"pada berbagai jarak dan kondisi, pembagian data per sesi, serta pengukuran "
        r"\textit{packet delivery ratio} dengan nomor urut paket.",
})

# stale in-text figure numbers inside Bab 2 (docx pointed at a different numbering)
STALE_REFS = {(2, "Gambar 7"): "fig:bme280", (2, "Gambar 8"): "fig:soil"}

EQUATIONS = {
    9: r"\begin{equation}" "\n" r"  z = \frac{x - \mu}{\sigma}" "\n" r"  \label{eq:standar}" "\n"
       r"\end{equation}",
    10: r"\begin{equation}" "\n"
        r"  \text{Precision}_k = \frac{TP_k}{TP_k + FP_k}, \quad "
        r"\text{Recall}_k = \frac{TP_k}{TP_k + FN_k}, \quad "
        r"F1_k = \frac{2\,\text{Precision}_k\,\text{Recall}_k}{\text{Precision}_k + \text{Recall}_k}"
        "\n" r"  \label{eq:metrik}" "\n" r"\end{equation}",
    11: "",
    15: r"\begin{equation}" "\n"
        r"  \text{Akurasi} = \frac{\sum_k TP_k}{N} \times 100\%" "\n"
        r"  \label{eq:akurasi}" "\n" r"\end{equation}",
}

BATASAN = r"""
\ifbukupa
\section{BATASAN MASALAH}

Batasan masalah pada penelitian proyek akhir ini adalah sebagai berikut.

\begin{enumerate}[label=\arabic*., leftmargin=*]
  \item Komunikasi LoRa menggunakan mode \textit{point-to-point} (P2P) pada frekuensi 868 MHz
    dengan \textit{spreading factor} 7 dan \textit{bandwidth} 125 kHz.
  \item Kualitas link dinyatakan oleh RSSI dan SNR yang dicatat oleh \textit{gateway}, dan
    diklasifikasikan ke dalam lima kategori, yaitu \textit{Excellent}, \textit{Good},
    \textit{Fair}, \textit{Weak}, dan \textit{Poor}.
  \item Algoritma pembelajaran mesin yang digunakan adalah \textit{Decision Tree}
    (\textit{classifier}) dengan masukan tiga pembacaan RSSI dan SNR terakhir.
  \item Dataset pelatihan dibangkitkan dengan simulator deret waktu yang dikalibrasi dari data
    lapangan awal; data pengukuran lapangan dipakai untuk analisis dan pengujian.
  \item Pengukuran lapangan dilakukan pada jarak 50, 100, 150, dan 200 m pada kondisi
    \textit{line of sight} (LOS) dan \textit{non-line of sight} (NLOS), masing-masing satu sesi.
  \item Keputusan aktivasi relay dilakukan di sisi \textit{gateway} dan dilengkapi
    \textit{hysteresis}; pengukuran \textit{packet delivery ratio}, konsumsi energi, dan
    \textit{latency} tidak termasuk dalam pengujian.
\end{enumerate}
"""
INSERT_BEFORE = {(1, "tujuan"): BATASAN}
INSERT_BEFORE_LATE = {(4, "analisis hasil eksperimen"): "HYST"}



def _csv(name):
    with open(os.path.join(REPORTS, name), newline="") as f:
        return list(csv.DictReader(f))


def _fn(x, d=1):
    s = f"{float(x):.{d}f}".replace(".", ",")
    return s.replace("-", "$-$")


def _tbl(caption, label, header, body, weights, font=r"\footnotesize"):
    spec = " ".join("X[%d,c,m]" % w for w in weights)
    lines = [r"\begin{table}[H]", r"  \centering", r"  \caption{%s}" % caption,
             r"  \label{%s}" % label, "  " + font, r"  \setlength{\tabcolsep}{3pt}",
             r"  \begin{tblr}{width=\linewidth, colspec={%s}, hlines, vlines}" % spec,
             "    " + " & ".join(r"\textbf{%s}" % h for h in header) + r" \\"]
    lines += ["    " + " & ".join(r) + r" \\" for r in body]
    lines += [r"  \end{tblr}", r"\end{table}", ""]
    return "\n".join(lines)


def custom_table(title, label):
    """Tables rebuilt from reports/*.csv so sample sizes / corrected theory stay visible."""
    title_plain = re.sub(r"\\textit\{|\}", "", title)
    if title_plain.startswith("Ringkasan Hasil Pengukuran"):
        body = []
        for r in _csv("measurement_summary.csv"):
            if r["condition"] == "SIM":
                continue
            body.append([r["condition"], r["distance_m"], r["n"], r["duration_s"],
                         f"{_fn(r['rssi_mean'])} $\\pm$ {_fn(r['rssi_std'])}",
                         f"{_fn(r['rssi_min'], 0)} / {_fn(r['rssi_max'], 0)}",
                         f"{_fn(r['snr_mean'])} $\\pm$ {_fn(r['snr_std'])}",
                         f"{_fn(r['snr_min'], 0)} / {_fn(r['snr_max'], 0)}"])
        return _tbl(title, label, ["Kondisi", "Jarak (m)", "N paket", "Durasi (s)",
                                   "RSSI rerata $\\pm$ std (dBm)", "RSSI min / maks",
                                   "SNR rerata $\\pm$ std (dB)", "SNR min / maks"],
                    body, [8, 8, 8, 9, 16, 12, 14, 12])
    if title_plain.startswith("Perbandingan RSSI dan SNR"):
        body = []
        for r in _csv("theory_reference.csv"):
            body.append([r["condition"], r["distance_m"].split(".")[0], _fn(r["rssi_mean"]),
                         _fn(r["rssi_theory_fs"]), _fn(r["rssi_gap_db"]), _fn(r["snr_mean"]),
                         _fn(r["snr_theory_fs"]), _fn(r["above_sensitivity_db"])])
        return _tbl(title, label, ["Kondisi", "Jarak (m)", "RSSI ukur (dBm)", "RSSI teori (dBm)",
                                   "Selisih (dB)", "SNR ukur (dB)", "SNR teori (dB)",
                                   "Margin di atas sensitivitas (dB)"],
                    body, [8, 8, 10, 10, 9, 9, 9, 14])
    return None


def hysteresis_block():
    rows = _csv("hysteresis_stability.csv")
    base = float(rows[0]["avg_flaps_per_session"])
    body = [[r["hysteresis"], _fn(r["avg_flaps_per_session"], 2), _fn(r["std_flaps_per_session"], 2),
             _fn(100 * (1 - float(r["avg_flaps_per_session"]) / base), 0)] for r in rows]
    dest = os.path.join(TEX, "assets", "doc")
    os.makedirs(dest, exist_ok=True)
    shutil.copy(os.path.join(REPORTS, "figures", "hysteresis_stability.png"),
                os.path.join(dest, "hysteresis_stability.png"))
    tbl = _tbl(r"Pergantian Relay per Sesi pada Skenario Sinyal \textit{Borderline} "
               r"($H = 1$ Berarti Tanpa \textit{Hysteresis})", "tab:hyst-stab",
               ["\\textit{Hysteresis} $H$", "Rata-rata pergantian per sesi", "Simpangan baku",
                "Penurunan (\\%)"], body, [10, 14, 12, 10], r"\small")
    return "\n".join([
        r"Pengaruh \textit{hysteresis} terhadap stabilitas relay diuji dengan simulasi 300 sesi "
        r"bertipe \textit{noisy borderline}, yaitu sinyal yang berada tepat di sekitar batas "
        r"kategori dengan derau tinggi. Hasilnya pada Tabel~\ref{tab:hyst-stab} dan "
        r"Gambar~\ref{fig:hyst-stab}: \textit{hysteresis} $H = 2$ menurunkan pergantian relay "
        r"dari 2,69 menjadi 1,27 kali per sesi (turun 53\%), dan $H = 3$ menjadi 0,83 kali per "
        r"sesi.", "", tbl,
        r"\begin{figure}[H]", r"  \centering",
        r"  \includegraphics[width=12.5cm]{assets/doc/hysteresis_stability.png}",
        r"  \caption{Pengaruh Nilai \textit{Hysteresis} terhadap Jumlah Pergantian Relay per "
        r"Sesi}", r"  \label{fig:hyst-stab}", r"\end{figure}", ""])


# ----------------------------------------------------------------------------
# converter state
# ----------------------------------------------------------------------------
class Conv:
    def __init__(self):
        self.doc = Document(DOCX)
        self.chapter = 0
        self.out = {1: [], 2: [], 3: [], 4: []}
        self.refs = []
        self.pending_imgs = []
        self.pending_tab_caption = None
        self.list_env = None
        self.list_numid = None
        self.img_no = 0
        self.table_no = 0
        self.captions = {"Tabel": {}, "Gambar": {}}
        self.in_refs = False
        self.skip = False

    # -- output helpers -----------------------------------------------------
    def emit(self, s):
        if self.chapter in self.out and not self.skip:
            self.out[self.chapter].append(s)

    def close_list(self):
        if self.list_env:
            self.emit(r"\end{%s}" % self.list_env)
            self.list_env = None
            self.list_numid = None

    # -- label bookkeeping (first pass) ---------------------------------------
    def first_pass(self):
        chap = 0
        for el in self.doc.element.body.iterchildren():
            if el.tag != qn("w:p"):
                continue
            p = Paragraph(el, self.doc)
            if p.style is not None and p.style.name == "Heading 1":
                m = re.search(r"BAB\s*(\d)", p.text)
                chap = int(m.group(1)) if m else chap
            for ln in para_lines(p):
                m = CAP.match(plain(ln).strip())
                if m:
                    kind, num = m.group(1), m.group(2)
                    self.captions[kind].setdefault(num, []).append(chap)

    def label_for(self, kind, num, nth=None):
        lst = self.captions[kind].get(num, [])
        base = ("tab:" if kind == "Tabel" else "fig:") + num
        if kind == "Gambar" and num in ("2.5", "2.6"):
            return {"2.5": "fig:bme280", "2.6": "fig:soil"}[num]
        if len(lst) <= 1:
            return base
        return f"{base}-{nth}"

    def refs_in_text(self, s, chapter):
        """Replace 'Tabel 4.9' / 'Gambar 3.1' mentions by \\ref (unique numbers only)."""
        def rep(m):
            kind, num = m.group(1), m.group(2)
            if (chapter, f"{kind} {num}") in STALE_REFS:
                return f"{kind}~\\ref{{{STALE_REFS[(chapter, f'{kind} {num}')]}}}"
            lst = self.captions[kind].get(num, [])
            if len(lst) == 1:
                return f"{kind}~\\ref{{{self.label_for(kind, num)}}}"
            if len(lst) > 1 and num == "4.6":
                return (f"{kind}~\\ref{{{self.label_for(kind, num, 1)}}} dan "
                        f"\\ref{{{self.label_for(kind, num, 2)}}}")
            return m.group(0)
        return re.sub(r"\b(Tabel|Gambar)\s+(\d+(?:\.\d+)?)\b(?!\s*\\)", rep, s)

    # -- paragraphs -----------------------------------------------------------
    def handle_paragraph(self, p):
        el = p._p
        style = p.style.name if p.style is not None else ""
        numpr = el.find(".//" + qn("w:numPr"))
        numid = numpr.find(qn("w:numId")).get(qn("w:val")) if numpr is not None else None
        lines = para_lines(p)
        blips = [bl for bl in el.iter("{%s}blip" % A)]
        nums = []
        for _ in blips:
            self.img_no += 1
            nums.append(self.img_no)

        if style == "Heading 1":
            self.close_list()
            m = re.search(r"BAB\s*(\d)", p.text)
            if m:
                self.chapter = int(m.group(1))
                title = plain(lines[-1]).strip() if len(lines) > 1 else p.text.strip()
                self.skip = self.chapter == 5
                if self.chapter in self.out:
                    self.emit(r"\chapter{%s}" % esc(title.upper()))
                return
            if "DAFTAR PUSTAKA" in p.text.upper():
                self.in_refs = True
                self.chapter = 0
            return
        if self.in_refs:
            if numid is not None:
                self.add_ref(lines)
            return
        if self.chapter not in self.out:
            return

        # images
        for bl, n in zip(blips, nums):
            if n in EQUATIONS:
                self.close_list()
                if EQUATIONS[n]:
                    self.emit(EQUATIONS[n])
                continue
            if n == 1:
                continue
            ext = bl.get(qn("r:embed"))
            part = self.doc.part.related_parts[ext]
            width = 12.0
            extent = el.xpath(".//wp:extent")
            if extent:
                width = int(extent[0].get("cx")) / 360000
            self.pending_imgs.append((n, os.path.splitext(part.partname)[1], part.blob, width))

        first_text = plain(lines[0]).strip() if lines else ""
        if not first_text and len(lines) == 1:
            return
        # table-of-contents-like leftovers
        if "Halaman ini sengaja dikosongkan" in p.text:
            return

        # heading?
        level = None
        key = norm(first_text)
        title_segs = lines[0]
        if style == "Heading 2" and numpr is not None:
            level = "section"
        elif key in OUTLINE.get(self.chapter, {}):
            level = OUTLINE[self.chapter][key]
        if key in SKIP_TITLES and level is None and numpr is not None:
            return
        if level:
            self.close_list()
            if (self.chapter, key) in INSERT_BEFORE:
                self.emit(INSERT_BEFORE[(self.chapter, key)])
            if (self.chapter, key) in INSERT_BEFORE_LATE:
                self.emit(hysteresis_block())
            t = fmt(title_segs, keep_italic=True, keep_bold=False)
            t = RENAME.get(re.sub(r"\\textit\{|\}", "", t), t)
            if level == "section":
                t = esc(re.sub(r"\s+", " ", first_text.upper()))
                self.emit(r"\section{%s}" % t)
            elif level == SUBSEC:
                self.emit(r"\subsection{%s}" % t)
            else:
                self.emit(r"\subsubsection{%s}" % t)
            body_lines = lines[1:]
        else:
            body_lines = lines
        for ln in body_lines:
            self.handle_line(ln, numid if not level else None, style)

    def handle_line(self, ln, numid, style):
        txt = plain(ln).strip()
        if not txt:
            return
        m = CAP.match(txt)
        if m and len(txt) < 220:
            kind, num = m.group(1), m.group(2)
            segs = drop_prefix(ln, len(plain(ln)) - len(plain(ln).lstrip()) + len(m.group(0)))
            cap = fmt(segs, keep_italic=not all_italic(segs)).strip()
            if cap.startswith("Distribusi kelas dan sebaran") and "sintetis" not in cap:
                cap += " (sintetis)"
            cap = cap.rstrip()
            if kind == "Gambar" and self.pending_imgs:
                self.close_list()
                self.place_figure(num, cap)
                return
            if kind == "Tabel":
                self.close_list()
                self.pending_tab_caption = (num, cap)
                return
        # override?
        ov = None
        for (ch, prefix), new in OVERRIDES.items():
            if ch == self.chapter and txt.startswith(prefix):
                ov = new
                break
        if ov is not None:
            body = ov
        else:
            body = fmt(ln)
            body = cites(body)
            for old, new in STALE_TEXT.items():
                body = body.replace(old, new)
            body = self.refs_in_text(body, self.chapter)
        if not body:
            return
        if numid is not None and numid != "15":
            env = "enumerate" if numid in ENUM_NUMIDS else "itemize"
            if self.list_env != env or self.list_numid != numid:
                self.close_list()
                opt = "[label=\\arabic*., leftmargin=*]" if env == "enumerate" else "[leftmargin=*]"
                self.emit(r"\begin{%s}%s" % (env, opt))
                self.list_env, self.list_numid = env, numid
            self.emit(r"  \item " + body)
        else:
            self.close_list()
            self.emit(body + "\n")

    # -- figures / tables -------------------------------------------------------
    def place_figure(self, num, cap):
        n, ext, blob, width = self.pending_imgs.pop(0)
        name = f"img{n:02d}{ext}"
        dest = os.path.join(TEX, "assets", "doc")
        os.makedirs(dest, exist_ok=True)
        FIGMAP = {16: "meas_dataset_distribution.png", 17: "decision_tree.png",
                  18: "confusion_matrix.png", 19: "feature_importance.png",
                  20: "meas_rssi_vs_distance.png", 21: "meas_snr_vs_distance.png",
                  22: "meas_boxplot.png", 23: "meas_timeseries.png",
                  24: "meas_label_distribution.png", 25: "theory_vs_measured.png",
                  26: "hysteresis_stability.png"}
        if n in FIGMAP:
            shutil.copy(os.path.join(REPORTS, "figures", FIGMAP[n]), os.path.join(dest, FIGMAP[n]))
            rel = "assets/doc/" + FIGMAP[n]
        else:
            with open(os.path.join(dest, name), "wb") as f:
                f.write(blob)
            rel = "assets/doc/" + name
        nth = len([1 for k in self.fig_seen if k == num]) + 1
        self.fig_seen.append(num)
        label = self.label_for("Gambar", num, nth)
        if num == "2.5":
            label = "fig:bme280"
        if num == "2.6":
            label = "fig:soil"
        w = min(max(width, 11.0) if n in FIGMAP else width, 14.0)
        self.emit("\n".join([
            r"\begin{figure}[H]", r"  \centering",
            r"  \includegraphics[width=%.1fcm]{%s}" % (w, rel),
            r"  \caption{%s}" % cap, r"  \label{%s}" % label, r"\end{figure}", ""]))

    def handle_table(self, tb):
        self.close_list()
        self.table_no += 1
        if self.chapter == 1:
            self.emit(r"\input{\SistematikaFile}" + "\n")
            return
        if self.chapter not in self.out:
            return
        cap = self.pending_tab_caption
        self.pending_tab_caption = None
        num, title = cap if cap else (None, "")
        nth = None
        if num:
            nth = len([1 for k in self.tab_seen if k == num]) + 1
            self.tab_seen.append(num)
        label = self.label_for("Tabel", num, nth) if num else f"tab:x{self.table_no}"

        custom = custom_table(title, label)
        if custom:
            self.emit(custom)
            return
        grid = self.table_grid(tb)
        if re.sub(r"\\textit\{|\}", "", title).startswith("Pengukuran RSSI berdasarkan Jarak"):
            # SNR Multihop is an estimate (RSSI - N, capped near 12 dB), never a measurement
            for row in grid:
                last = row[-1]
                if last and re.match(r"^\$\\approx\$ ?\d+$", last[0]):
                    row[-1] = (r"$\approx$ 12*", last[1], last[2])
        ncols = max(len(r) for r in grid)
        # header bold
        rows_tex = []
        for ri, row in enumerate(grid):
            cells = []
            for cell in row:
                if cell is None:
                    cells.append("")
                    continue
                txt, span_c, span_r = cell
                t = txt
                if ri == 0 and t:
                    t = r"\textbf{%s}" % t
                pre = ""
                if span_c > 1 or span_r > 1:
                    pre = r"\SetCell[r=%d,c=%d]{c} " % (span_r, span_c)
                cells.append(pre + t)
            rows_tex.append("    " + " & ".join(cells) + r" \\")
        # column widths from content length
        lens = [1] * ncols
        for row in grid:
            for ci, cell in enumerate(row):
                if cell and cell[0]:
                    txt = re.sub(r"\\[a-zA-Z]+\{?|\}|\$", "", cell[0])
                    longest_word = max((len(w) for w in txt.split()), default=1)
                    lens[ci] = max(lens[ci], min(len(txt), 40), int(longest_word * 1.8) + 1)
        weights = [max(7, min(l, 40)) for l in lens]
        spec = " ".join("X[%d,c,m]" % w for w in weights)
        if num in ("4.13", "4.14", "4.16", "4.17"):
            spec = " ".join("X[%d,c,m]" % w for w in weights)
        font = r"\small" if ncols <= 4 else (r"\footnotesize" if ncols <= 6 else r"\scriptsize")
        long_table = len(grid) > 16
        cap_tex = title
        if "data" in title and "temperature" in title and len(grid[0]) > 2 and grid[0][2]:
            kw = re.sub(r"\\textbf\{|\}", "", grid[0][2][0])
            kw = re.sub(r"\s*\(.*$", "", kw).strip().lower()
            kw = {"phosphorus": "phosphorus", "ph": "pH"}.get(kw, kw)
            cap_tex = r"Perbandingan data \textit{%s}" % kw
        if long_table:
            out = [r"{" + font, r"\setlength{\tabcolsep}{3pt}",
                   r"\begin{longtblr}[caption={%s}, label={%s}]{width=\linewidth, colspec={%s}, "
                   r"hlines, vlines, rowhead=1}" % (cap_tex, label, spec)]
            out += rows_tex
            out += [r"\end{longtblr}", r"}", ""]
        else:
            out = [r"\begin{table}[H]", r"  \centering", r"  \caption{%s}" % cap_tex,
                   r"  \label{%s}" % label, "  " + font, r"  \setlength{\tabcolsep}{3pt}",
                   r"  \begin{tblr}{width=\linewidth, colspec={%s}, hlines, vlines}" % spec]
            out += rows_tex
            out += [r"  \end{tblr}", r"\end{table}", ""]
        self.emit("\n".join(out))

    def table_grid(self, tb):
        trs = tb._tbl.findall(qn("w:tr"))
        grid = []
        vm = {}
        for ri, tr in enumerate(trs):
            row = []
            col = 0
            for tc in tr.findall(qn("w:tc")):
                pr = tc.find(qn("w:tcPr"))
                span = 1
                vmerge = None
                if pr is not None:
                    gs = pr.find(qn("w:gridSpan"))
                    if gs is not None:
                        span = int(gs.get(qn("w:val")))
                    v = pr.find(qn("w:vMerge"))
                    if v is not None:
                        vmerge = v.get(qn("w:val")) or "continue"
                from docx.text.paragraph import Paragraph as P
                parts = []
                for pe in tc.findall(qn("w:p")):
                    pp = P(pe, self.doc)
                    for ln in para_lines(pp):
                        s = fmt(ln)
                        if s:
                            parts.append(s)
                txt = " ".join(parts)
                txt = cites(txt)
                if vmerge == "continue":
                    row.append(None)
                    start = vm.get(col)
                    if start:
                        start[2] += 1
                else:
                    cellobj = [txt, span, 1]
                    row.append(cellobj)
                    if vmerge == "restart":
                        vm[col] = cellobj
                    else:
                        vm.pop(col, None)
                for _ in range(span - 1):
                    row.append(None)
                col += span
            grid.append(row)
        # convert lists to tuples (txt, span_c, span_r)
        out = []
        for row in grid:
            out.append([None if c is None else (c[0], c[1], c[2]) for c in row])
        return out

    # -- references -------------------------------------------------------------
    def add_ref(self, lines):
        segs = [s for ln in lines for s in ln]
        s = fmt(segs)
        s = re.sub(r",?\s*doi:\s*\\?\.?\s*$", "", s)
        s = URL.sub(lambda m: r"\url{%s}" % m.group(1).replace("\\_", "_").replace("\\%", "%"), s)
        self.refs.append(s)

    # -- main -------------------------------------------------------------------
    def run(self):
        self.fig_seen, self.tab_seen = [], []
        self.first_pass()
        for el in self.doc.element.body.iterchildren():
            if el.tag == qn("w:p"):
                self.handle_paragraph(Paragraph(el, self.doc))
            elif el.tag == qn("w:tbl"):
                self.handle_table(Table(el, self.doc))
        self.close_list()
        for ch, parts in self.out.items():
            head = f"%% BAB {ch} - dihasilkan oleh books/scripts/docx_to_latex.py dari docx revisi\n"
            with open(os.path.join(TEX, "chapters", f"bab{ch}.tex"), "w") as f:
                f.write(head + "\n".join(parts) + "\n")
        with open(os.path.join(TEX, "pages", "daftar_pustaka.tex"), "w") as f:
            f.write("% dihasilkan oleh books/scripts/docx_to_latex.py\n")
            f.write("\\begin{thebibliography}{99}\n")
            for i, r in enumerate(self.refs, 1):
                f.write("\\bibitem{r%d} %s\n" % (i, r))
            f.write("\\end{thebibliography}\n")
        print("refs:", len(self.refs), "images:", self.img_no, "tables:", self.table_no)


CAP = re.compile(r"^(Tabel|Gambar)\s+(\d+\.\d+)\s+(?=[A-Z*“\"])")

if __name__ == "__main__":
    Conv().run()
