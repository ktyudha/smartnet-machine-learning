"""Ping-pong LoRa P2P mentah (tanpa header alamat) untuk RAK3172 via AT command.

Kompatibel dengan contoh RUI3 (LoRa_P2P.ino) dan perangkat P2P lain asalkan
parameter radio sama. Jalankan dari root repo:

    python scripts/p2p_pingpong.py ping            # kirim "PING n", tunggu balasan
    python scripts/p2p_pingpong.py pong            # dengar, balas "PONG ..."
    python scripts/p2p_pingpong.py listen          # dengar saja
    python scripts/p2p_pingpong.py send "halo"     # kirim sekali
    python scripts/p2p_pingpong.py chat            # terima terus + ketik untuk kirim
    python scripts/p2p_pingpong.py chat --every 5  # + kirim "AUTO n" tiap 5 detik
"""
import argparse
import os
import queue
import threading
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


class Chat:
    """Terima terus-menerus di thread latar, kirim kapan saja (stdin / periodik)."""

    def __init__(self, r):
        self.r, self.q, self.tx = r, queue.Queue(), threading.Lock()
        self.run = True

    def _reader(self):
        while self.run:
            line = self.r.ser.readline().decode(errors="ignore").strip()
            if line.startswith("+EVT:RXP2P:"):
                parts = line.split(":")
                if len(parts) >= 5:
                    txt = bytes.fromhex(parts[4]).decode(errors="replace")
                    print(f"\r<< rssi={parts[2]} snr={parts[3]} '{txt}'")
            elif line == "OK" or "ERROR" in line or line.startswith("+EVT:TXP2P"):
                self.q.put(line)

    def _cmd(self, cmd, until=("OK",), wait=5.0):
        while not self.q.empty():
            self.q.get_nowait()
        self.r.ser.write((cmd + "\r\n").encode())
        end = time.time() + wait
        while time.time() < end:
            try:
                line = self.q.get(timeout=0.2)
            except queue.Empty:
                continue
            if "ERROR" in line:
                print(f"!! {cmd}: {line}")
                return False
            if any(line.startswith(u) for u in until):
                return True
        print(f"!! {cmd}: timeout")
        return False

    def _wait_tx(self, wait=5.0):
        end = time.time() + wait
        while time.time() < end:
            try:
                if self.q.get(timeout=0.2).startswith("+EVT:TXP2P"):
                    return
            except queue.Empty:
                pass

    def send(self, text):
        with self.tx:  # stop RX -> TX -> RX lagi
            self._cmd("AT+PRECV=0")
            if self._cmd(f"AT+PSEND={text.encode().hex()}"):
                self._wait_tx()
                print(f">> '{text}'")
            # modul otomatis kembali RX setelah TX; "AT_BUSY_ERROR" = sudah RX
            self.r.ser.write(b"AT+PRECV=65534\r\n")

    def start(self, every=0):
        threading.Thread(target=self._reader, daemon=True).start()
        self._cmd("AT+PRECV=65534")
        print("Siap. Ketik pesan + Enter untuk kirim, Ctrl-C keluar.")
        if every:
            def auto():
                n = 0
                while self.run:
                    time.sleep(every)
                    n += 1
                    self.send(f"AUTO {n}")
            threading.Thread(target=auto, daemon=True).start()
        try:
            while True:
                msg = input()
                if msg.strip():
                    self.send(msg)
        except (KeyboardInterrupt, EOFError):
            self.run = False
            self.r.ser.write(b"AT+PRECV=0\r\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["ping", "pong", "listen", "send", "chat"])
    p.add_argument("text", nargs="?", default="halo")
    p.add_argument("--port", default=os.getenv("LORA_SERIAL_PORT"))
    e = lambda k, d: int(os.getenv(k, d))
    p.add_argument("--freq", type=int, default=e("LORA_FREQUENCY", 868000000))
    p.add_argument("--sf", type=int, default=e("LORA_SPREADING_FACTOR", 7))
    p.add_argument("--bw", type=int, default=e("LORA_BANDWIDTH", 125))
    p.add_argument("--cr", type=int, default=e("LORA_CODING_RATE", 0))  # 0=4/5
    p.add_argument("--pre", type=int, default=e("LORA_PREAMBLE", 8))
    p.add_argument("--pwr", type=int, default=e("LORA_TX_POWER", 20))
    p.add_argument("--every", type=float, default=0, help="chat: kirim otomatis tiap N detik")
    a = p.parse_args()

    r = RAK3172(a.port)
    r.setup(a.freq, a.sf, a.bw, a.cr, a.pre, a.pwr)

    if a.mode == "chat":
        Chat(r).start(a.every)
    elif a.mode == "send":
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
