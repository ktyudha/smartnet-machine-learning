"""Ping-pong LoRa P2P mentah (tanpa header alamat) untuk RAK3172 via AT command.

Kompatibel dengan contoh RUI3 (LoRa_P2P.ino) dan perangkat P2P lain asalkan
parameter radio sama. Jalankan dari root repo:

    python scripts/p2p_pingpong.py ping            # kirim "PING n", tunggu balasan
    python scripts/p2p_pingpong.py pong            # dengar, balas "PONG ..."
    python scripts/p2p_pingpong.py listen          # dengar saja
    python scripts/p2p_pingpong.py send "halo"     # kirim sekali
"""
import argparse
import os
import time

import serial

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


class RAK3172:
    def __init__(self, port, baud=115200):
        self.ser = serial.Serial(port, baud, timeout=0.2)

    def at(self, cmd, wait=1.0):
        self.ser.reset_input_buffer()
        self.ser.write((cmd + "\r\n").encode())
        end, lines = time.time() + wait, []
        while time.time() < end:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line:
                lines.append(line)
                if line == "OK" or "ERROR" in line:
                    break
        print(f"> {cmd}  ->  {lines}")
        if any("ERROR" in l for l in lines):
            raise RuntimeError(f"{cmd} gagal: {lines}")
        return lines

    def setup(self, freq, sf, bw, cr, pre, pwr):
        self.at("AT")
        self.at("AT+PRECV=0")  # hentikan RX sisa sesi sebelumnya
        if "AT+NWM=0" not in self.at("AT+NWM=?"):
            self.at("AT+NWM=0")  # 0 = LoRa P2P (modul reboot)
            time.sleep(2)
            self.at("AT")
        self.at(f"AT+P2P={freq}:{sf}:{bw}:{cr}:{pre}:{pwr}")

    def send(self, text):
        self.at(f"AT+PSEND={text.encode().hex()}", wait=3.0)

    def rx_start(self):
        self.at("AT+PRECV=65534")  # RX kontinu

    def recv(self, timeout=None):
        """Return (rssi, snr, text) atau None. Format: +EVT:RXP2P:rssi:snr:hex"""
        end = time.time() + timeout if timeout else None
        while end is None or time.time() < end:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line.startswith("+EVT:RXP2P:"):
                parts = line.split(":")
                if len(parts) >= 5:
                    payload = bytes.fromhex(parts[4]).decode(errors="replace")
                    return int(parts[2]), int(parts[3]), payload
        return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["ping", "pong", "listen", "send"])
    p.add_argument("text", nargs="?", default="halo")
    p.add_argument("--port", default=os.getenv("LORA_SERIAL_PORT"))
    e = lambda k, d: int(os.getenv(k, d))
    p.add_argument("--freq", type=int, default=e("LORA_FREQUENCY", 868000000))
    p.add_argument("--sf", type=int, default=e("LORA_SPREADING_FACTOR", 7))
    p.add_argument("--bw", type=int, default=e("LORA_BANDWIDTH", 125))
    p.add_argument("--cr", type=int, default=e("LORA_CODING_RATE", 0))  # 0=4/5
    p.add_argument("--pre", type=int, default=e("LORA_PREAMBLE", 8))
    p.add_argument("--pwr", type=int, default=e("LORA_TX_POWER", 20))
    a = p.parse_args()

    r = RAK3172(a.port)
    r.setup(a.freq, a.sf, a.bw, a.cr, a.pre, a.pwr)

    if a.mode == "send":
        r.send(a.text)
    elif a.mode == "ping":
        n = 0
        while True:
            n += 1
            r.send(f"PING {n}")
            r.rx_start()
            got = r.recv(timeout=5)
            print(f"[{n}] balasan: {got}" if got else f"[{n}] timeout")
            time.sleep(2)
    else:  # pong / listen
        r.rx_start()
        while True:
            got = r.recv()
            if not got:
                continue
            rssi, snr, text = got
            print(f"RX rssi={rssi} snr={snr} '{text}'")
            if a.mode == "pong":
                r.send(f"PONG {text} rssi={rssi}")
                r.rx_start()


if __name__ == "__main__":
    main()
