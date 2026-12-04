"""LoRa P2P dua arah (terima terus + kirim) memakai library vendored proyek ini.

Frame: [from_addr:1][to_addr:1][payload] (lihat rak3172-at-lib/protocols/lorap2p.py).
Jalankan dari root repo:

    python -m src.lora.chat --to 2                # ketik pesan + Enter untuk kirim
    python -m src.lora.chat --to 2 --every 5      # + kirim "PING n" tiap 5 detik
    python -m src.lora.chat --to 2 --echo         # balas otomatis tiap paket masuk

Alamat node sendiri dari LORA_ADDRESS di .env.
"""
import argparse
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "rak3172-at-lib", "protocols"))
from lorap2p import LoRaP2P  # noqa: E402

from src.config import (  # noqa: E402
    LORA_ADDRESS, LORA_BANDWIDTH, LORA_CODING_RATE, LORA_FREQUENCY,
    LORA_PREAMBLE, LORA_SERIAL_PORT, LORA_SPREADING_FACTOR, LORA_TX_POWER,
    LORA_VERBOSE, get_logger, setup_logger,
)

logger = get_logger(__name__)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--to", type=int, required=True, help="alamat node tujuan")
    p.add_argument("--every", type=float, default=0, help="kirim otomatis tiap N detik")
    p.add_argument("--echo", action="store_true", help="balas tiap paket yang masuk")
    a = p.parse_args()
    setup_logger()

    # on_receive jalan di thread RX: JANGAN kirim langsung dari sini
    # (send_command butuh thread RX yang sama -> deadlock). Pakai thread terpisah.
    def on_receive(frm, to, payload, rssi, snr):
        text = payload.decode("utf-8", errors="replace")
        print(f"<< [{frm}->{to}] rssi={rssi} snr={snr} '{text}'")
        if a.echo and to in (LORA_ADDRESS, 255):
            threading.Thread(
                target=dev.send, args=(frm, f"ECHO {text}"), daemon=True
            ).start()

    dev = LoRaP2P(
        serial_port=LORA_SERIAL_PORT, address=LORA_ADDRESS,
        frequency=LORA_FREQUENCY, spreading_factor=LORA_SPREADING_FACTOR,
        bandwidth=LORA_BANDWIDTH, coding_rate=LORA_CODING_RATE,
        preamble=LORA_PREAMBLE, tx_power=LORA_TX_POWER,
        on_receive=on_receive, verbose=LORA_VERBOSE,
    )
    lock = threading.Lock()

    def send(text):
        with lock:
            ok = dev.send(a.to, text)
        print(f">> [{LORA_ADDRESS}->{a.to}] '{text}' {'OK' if ok else 'GAGAL'}")

    if a.every:
        def auto():
            n = 0
            while True:
                time.sleep(a.every)
                n += 1
                send(f"PING {n}")
        threading.Thread(target=auto, daemon=True).start()

    print(f"Siap (addr={LORA_ADDRESS}, tujuan={a.to}). Ketik pesan + Enter, Ctrl-C keluar.")
    try:
        while True:
            msg = input()
            if msg.strip():
                send(msg)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        dev.close()


if __name__ == "__main__":
    main()
