# Validasi Perhitungan Manual

## 1. Contoh perhitungan manual per sampel

Langkah: (a) hitung delta, (b) z-score `z=(x-mean)/std` dengan mean/std dari data latih, (c) telusuri pohon node demi node.

### Sampel Excellent (baris test #1619)

- Window RSSI (t-2,t-1,t0) = -79, -76, -75 dBm; SNR = 6, 9, 8 dB
- delta_rssi_1 = -76 - (-79) = 3; delta_rssi_2 = -75 - (-76) = 1; delta_snr_1 = 9 - (6) = 3; delta_snr_2 = 8 - (9) = -1
- Z-score: rssi_t2=(-79-(-85.00))/25.95=0.231; rssi_t1=(-76-(-84.94))/25.62=0.349; rssi_t0=(-75-(-84.94))/25.37=0.392; snr_t2=(6-(1.22))/7.31=0.654; snr_t1=(9-(1.22))/7.46=1.044; snr_t0=(8-(1.23))/7.62=0.888; delta_rssi_1=(3-(0.06))/3.58=0.822; delta_rssi_2=(1-(0.00))/3.52=0.283; delta_snr_1=(3-(-0.00))/1.93=1.553; delta_snr_2=(-1-(0.01))/1.93=-0.525
- Penelusuran pohon:
  - node 0: `rssi_t0` = 0.392 > -0.339 -> kanan
  - node 92: `snr_t0` = 0.888 > 0.764 -> kanan
  - node 150: `rssi_t0` = 0.392 <= 0.606 -> kiri
  - node 151: `rssi_t0` = 0.392 > 0.066 -> kanan
  - node 161: `snr_t0` = 0.888 <= 1.052 -> kiri
  - node 162: `delta_rssi_1` = 0.822 > 0.277 -> kanan
- Daun node 166, proporsi kelas = Excellent: 0.676, Fair: 0.000, Good: 0.324, Poor: 0.000, Weak: 0.000 -> prediksi manual **Excellent**; model.predict = **Excellent**; label sebenarnya **Excellent**; cocok: YA

### Sampel Good (baris test #1055)

- Window RSSI (t-2,t-1,t0) = -96, -94, -87 dBm; SNR = 3, 2, 3 dB
- delta_rssi_1 = -94 - (-96) = 2; delta_rssi_2 = -87 - (-94) = 7; delta_snr_1 = 2 - (3) = -1; delta_snr_2 = 3 - (2) = 1
- Z-score: rssi_t2=(-96-(-85.00))/25.95=-0.424; rssi_t1=(-94-(-84.94))/25.62=-0.354; rssi_t0=(-87-(-84.94))/25.37=-0.081; snr_t2=(3-(1.22))/7.31=0.244; snr_t1=(2-(1.22))/7.46=0.105; snr_t0=(3-(1.23))/7.62=0.232; delta_rssi_1=(2-(0.06))/3.58=0.543; delta_rssi_2=(7-(0.00))/3.52=1.987; delta_snr_1=(-1-(-0.00))/1.93=-0.514; delta_snr_2=(1-(0.01))/1.93=0.511
- Penelusuran pohon:
  - node 0: `rssi_t0` = -0.081 > -0.339 -> kanan
  - node 92: `snr_t0` = 0.232 <= 0.764 -> kiri
  - node 93: `rssi_t0` = -0.081 <= 0.090 -> kiri
  - node 94: `snr_t0` = 0.232 <= 0.252 -> kiri
  - node 95: `snr_t0` = 0.232 > -0.968 -> kanan
  - node 103: `rssi_t0` = -0.081 > -0.123 -> kanan
  - node 107: `delta_rssi_1` = 0.543 > 0.501 -> kanan
- Daun node 109, proporsi kelas = Excellent: 0.000, Fair: 0.394, Good: 0.560, Poor: 0.000, Weak: 0.046 -> prediksi manual **Good**; model.predict = **Good**; label sebenarnya **Good**; cocok: YA

### Sampel Fair (baris test #1057)

- Window RSSI (t-2,t-1,t0) = -86, -91, -88 dBm; SNR = 2, -3, -5 dB
- delta_rssi_1 = -91 - (-86) = -5; delta_rssi_2 = -88 - (-91) = 3; delta_snr_1 = -3 - (2) = -5; delta_snr_2 = -5 - (-3) = -2
- Z-score: rssi_t2=(-86-(-85.00))/25.95=-0.039; rssi_t1=(-91-(-84.94))/25.62=-0.237; rssi_t0=(-88-(-84.94))/25.37=-0.121; snr_t2=(2-(1.22))/7.31=0.107; snr_t1=(-3-(1.22))/7.46=-0.565; snr_t0=(-5-(1.23))/7.62=-0.817; delta_rssi_1=(-5-(0.06))/3.58=-1.414; delta_rssi_2=(3-(0.00))/3.52=0.851; delta_snr_1=(-5-(-0.00))/1.93=-2.582; delta_snr_2=(-2-(0.01))/1.93=-1.044
- Penelusuran pohon:
  - node 0: `rssi_t0` = -0.121 > -0.339 -> kanan
  - node 92: `snr_t0` = -0.817 <= 0.764 -> kiri
  - node 93: `rssi_t0` = -0.121 <= 0.090 -> kiri
  - node 94: `snr_t0` = -0.817 <= 0.252 -> kiri
  - node 95: `snr_t0` = -0.817 > -0.968 -> kanan
  - node 103: `rssi_t0` = -0.121 > -0.123 -> kanan
  - node 107: `delta_rssi_1` = -1.414 <= 0.501 -> kiri
- Daun node 108, proporsi kelas = Excellent: 0.000, Fair: 0.720, Good: 0.238, Poor: 0.000, Weak: 0.042 -> prediksi manual **Fair**; model.predict = **Fair**; label sebenarnya **Fair**; cocok: YA

### Sampel Weak (baris test #1499)

- Window RSSI (t-2,t-1,t0) = -107, -112, -108 dBm; SNR = -4, -4, -4 dB
- delta_rssi_1 = -112 - (-107) = -5; delta_rssi_2 = -108 - (-112) = 4; delta_snr_1 = -4 - (-4) = 0; delta_snr_2 = -4 - (-4) = 0
- Z-score: rssi_t2=(-107-(-85.00))/25.95=-0.848; rssi_t1=(-112-(-84.94))/25.62=-1.056; rssi_t0=(-108-(-84.94))/25.37=-0.909; snr_t2=(-4-(1.22))/7.31=-0.714; snr_t1=(-4-(1.22))/7.46=-0.699; snr_t0=(-4-(1.23))/7.62=-0.686; delta_rssi_1=(-5-(0.06))/3.58=-1.414; delta_rssi_2=(4-(0.00))/3.52=1.135; delta_snr_1=(0-(-0.00))/1.93=0.003; delta_snr_2=(0-(0.01))/1.93=-0.007
- Penelusuran pohon:
  - node 0: `rssi_t0` = -0.909 <= -0.339 -> kiri
  - node 1: `snr_t0` = -0.686 > -0.811 -> kanan
  - node 41: `rssi_t0` = -0.909 <= -0.682 -> kiri
  - node 42: `snr_t0` = -0.686 <= -0.588 -> kiri
  - node 43: `rssi_t0` = -0.909 <= -0.872 -> kiri
  - node 44: `delta_rssi_1` = -1.414 <= 0.696 -> kiri
  - node 45: `snr_t0` = -0.686 <= -0.666 -> kiri
- Daun node 46, proporsi kelas = Excellent: 0.000, Fair: 0.000, Good: 0.000, Poor: 0.684, Weak: 0.316 -> prediksi manual **Poor**; model.predict = **Weak**; label sebenarnya **Weak**; cocok: YA

### Sampel Poor (baris test #1024)

- Window RSSI (t-2,t-1,t0) = -134, -133, -134 dBm; SNR = -9, -9, -11 dB
- delta_rssi_1 = -133 - (-134) = 1; delta_rssi_2 = -134 - (-133) = -1; delta_snr_1 = -9 - (-9) = 0; delta_snr_2 = -11 - (-9) = -2
- Z-score: rssi_t2=(-134-(-85.00))/25.95=-1.888; rssi_t1=(-133-(-84.94))/25.62=-1.876; rssi_t0=(-134-(-84.94))/25.37=-1.934; snr_t2=(-9-(1.22))/7.31=-1.399; snr_t1=(-9-(1.22))/7.46=-1.370; snr_t0=(-11-(1.23))/7.62=-1.604; delta_rssi_1=(1-(0.06))/3.58=0.263; delta_rssi_2=(-1-(0.00))/3.52=-0.284; delta_snr_1=(0-(-0.00))/1.93=0.003; delta_snr_2=(-2-(0.01))/1.93=-1.044
- Penelusuran pohon:
  - node 0: `rssi_t0` = -1.934 <= -0.339 -> kiri
  - node 1: `snr_t0` = -1.604 <= -0.811 -> kiri
  - node 2: `rssi_t0` = -1.934 <= -0.799 -> kiri
  - node 3: `snr_t0` = -1.604 <= -1.204 -> kiri
  - node 4: `rssi_t0` = -1.934 <= -1.025 -> kiri
- Daun node 5, proporsi kelas = Excellent: 0.000, Fair: 0.000, Good: 0.000, Poor: 1.000, Weak: 0.000 -> prediksi manual **Poor**; model.predict = **Poor**; label sebenarnya **Poor**; cocok: YA

## 2. Kecocokan penelusuran manual vs model.predict (seluruh data uji)

Cocok **1710/1710** sampel (100.00%).

## 3. Gini impurity & information gain pada root

- Root: split `rssi_t0` <= -0.3395 (z-score), N=6840
- Gini root = 1 - sum(p^2) = 0.7887 (sklearn: 0.7887)
- Anak kiri N=2517: Gini = 0.6530; anak kanan N=4323: Gini = 0.6606
- Gini tertimbang = (2517x0.6530 + 4323x0.6606) / 6840 = 0.6578
- Information gain = 0.7887 - 0.6578 = **0.1309**

## 4. Metrik dari confusion matrix (baris=aktual, kolom=prediksi)

| aktual \ prediksi | Excellent | Good | Fair | Weak | Poor |
|---|---|---|---|---|---|
| Excellent | 315 | 51 | 0 | 0 | 0 |
| Good | 26 | 397 | 57 | 1 | 0 |
| Fair | 0 | 65 | 233 | 34 | 0 |
| Weak | 0 | 3 | 46 | 205 | 36 |
| Poor | 0 | 0 | 1 | 31 | 209 |

- Akurasi = sum diagonal / N = 1359 / 1710 = **0.7947**

- Excellent: TP=315, FP=26, FN=51; Precision=315/341=0.924; Recall=315/366=0.861; F1=2PR/(P+R)=0.891
- Good: TP=397, FP=119, FN=84; Precision=397/516=0.769; Recall=397/481=0.825; F1=2PR/(P+R)=0.796
- Fair: TP=233, FP=104, FN=99; Precision=233/337=0.691; Recall=233/332=0.702; F1=2PR/(P+R)=0.697
- Weak: TP=205, FP=66, FN=85; Precision=205/271=0.756; Recall=205/290=0.707; F1=2PR/(P+R)=0.731
- Poor: TP=209, FP=36, FN=32; Precision=209/245=0.853; Recall=209/241=0.867; F1=2PR/(P+R)=0.860
- Rata-rata makro: P=0.799, R=0.792, F1=0.795

Pembanding sklearn: akurasi=0.7947, F1 makro=0.7950

## 5. Hysteresis (H=2): jejak manual vs RelayActivation

Aturan: relay berganti status hanya setelah **2 prediksi berturut-turut dengan label yang sama** pada arah baru (Weak/Poor = ON).

| t | prediksi | arah | streak | relay manual | relay kode | cocok |
|---|---|---|---|---|---|---|
| 1 | Fair | OFF | 0 | OFF | OFF | YA |
| 2 | Weak | ON | 1 | OFF | OFF | YA |
| 3 | Poor | ON | 1 | OFF | OFF | YA |
| 4 | Weak | ON | 1 | OFF | OFF | YA |
| 5 | Weak | ON | 0 | ON | ON | YA |
| 6 | Good | OFF | 1 | ON | ON | YA |
| 7 | Weak | ON | 0 | ON | ON | YA |
| 8 | Weak | ON | 0 | ON | ON | YA |
| 9 | Poor | ON | 0 | ON | ON | YA |
| 10 | Poor | ON | 0 | ON | ON | YA |
| 11 | Good | OFF | 1 | ON | ON | YA |
| 12 | Fair | OFF | 1 | ON | ON | YA |
| 13 | Good | OFF | 1 | ON | ON | YA |
