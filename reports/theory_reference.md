# Acuan teori vs pengukuran

Asumsi: Ptx=7 dBm, f=868 MHz, SF7, BW=125 kHz, antena 0/0 dBi, NF=6 dB.

- FSPL = 20log10(d_km) + 20log10(f_MHz) + 32,44
- RSSI teori = Ptx + Gt + Gr - FSPL
- Noise floor = -174 + 10log10(BW) + NF = -117.0 dBm
- Sensitivitas SF7 = noise floor + (-7.5) = -124.5 dBm
- SNR teori = RSSI - noise floor

| Kondisi | d (m) | RSSI ukur | RSSI teori (FS) | Selisih (dB) | SNR ukur | SNR teori | di atas sensitivitas (dB) |
|---|---|---|---|---|---|---|---|
| LOS | 50 | -79.4 | -58.2 | -21.2 | 12.4 | 58.8 | 45.1 |
| LOS | 100 | -91.2 | -64.2 | -27.0 | 11.6 | 52.8 | 33.3 |
| LOS | 150 | -87.2 | -67.7 | -19.5 | 12.0 | 49.3 | 37.3 |
| LOS | 200 | -87.3 | -70.2 | -17.1 | 12.0 | 46.8 | 37.2 |
| NLOS | 50 | -109.9 | -58.2 | -51.7 | -1.1 | 58.8 | 14.6 |
| NLOS | 100 | -108.7 | -64.2 | -44.5 | -0.6 | 52.8 | 15.8 |
| NLOS | 150 | -110.5 | -67.7 | -42.8 | -0.9 | 49.3 | 14.0 |
| NLOS | 200 | -111.8 | -70.2 | -41.6 | -8.7 | 46.8 | 12.7 |

## Eksponen path loss hasil fit data ukur (log-distance)

- LOS: n = 1.24 (hanya 4 titik; indikatif saja)
- NLOS: n = 0.30 (hanya 4 titik; indikatif saja)

## Cara membaca selisih
- Ukur jauh di bawah teori ruang bebas (selisih negatif) itu wajar: antena rendah dan dekat tanah (pantulan/two-ray), vegetasi padi, rugi kabel/konektor, gain antena sebenarnya, dan polarisasi. Selisih ini yang dibahas, bukan disamakan.
- NLOS dengan dinding beton menambah redaman puluhan dB; RSSI mendekati batas sensitivitas sehingga hampir tidak turun lagi terhadap jarak.
- SNR pada chip dilaporkan terbatas (kira-kira maks. 12-13 dB), jadi SNR teori yang lebih besar dari itu tidak akan pernah terbaca.
- Hanya satu sesi per jarak: ketidaksesuaian monoton (mis. LOS 150 m > 100 m) adalah variasi sesi, bukan hukum propagasi.
