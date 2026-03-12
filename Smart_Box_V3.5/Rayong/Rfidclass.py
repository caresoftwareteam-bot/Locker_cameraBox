# Rfidclass.py
from __future__ import annotations

import threading
import time
import serial
import serial.tools.list_ports

readers: list[RFIDReader] = []
reader_threads: list[ReaderThread] = []
shared_tags: set[str] = set()
tags_lock = threading.Lock()


class RFIDReader:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1):
        self.ser = serial.Serial(port, baudrate=baudrate, timeout=timeout)

    def send_command(self, cmd: bytes):
        self.ser.write(cmd)

    def reset_buffers(self):
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()

    def read_single_tag(self) -> str | None:
            cmd = bytes.fromhex("BB 00 22 00 00 22 7E")
            self.send_command(cmd)
            resp = bytearray()
            start = time.time()
            while time.time() - start < 0.05:
                b = self.ser.read(1)
                if not b:
                    continue
                resp += b
                if b == b'\x7E':
                    break
            if len(resp) < 20 or resp[0:3] != bytes.fromhex("BB 02 22"):
                return None
            return resp[8:20].hex().upper()

    def close(self):
        self.ser.close()


class ReaderThread(threading.Thread):
    def __init__(self, reader: RFIDReader):
        super().__init__(daemon=True)
        self.reader = reader
        
        self.running = True

    def run(self):
        self.reader.reset_buffers()
        while self.running:
            try:
                tag = self.reader.read_single_tag()
                if tag:
                    with tags_lock:
                        shared_tags.add(tag)
                        # print("RFID tags:", shared_tags)
            except (serial.SerialException, OSError):
                break

    def stop(self):
        self.running = False


def init_readers():
    ports = serial.tools.list_ports.comports()
    if not ports:
        raise RuntimeError("❌ ไม่พบพอร์ต Serial เลย")
    target_desc = "Silicon Labs CP210x USB to UART Bridge"
    for p in ports:
        if target_desc.lower() in p.description.lower():
            reader = RFIDReader(p.device)
            readers.append(reader)
            thread = ReaderThread(reader)
            reader_threads.append(thread)
            thread.start()

