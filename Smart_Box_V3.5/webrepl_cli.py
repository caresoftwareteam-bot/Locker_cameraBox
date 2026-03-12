#!/usr/bin/env python
from __future__ import print_function
import sys
import os
import struct
import socket
import time
import argparse

# กำหนดค่าคงที่ของ WebREPL
WEBREPL_REQ_S    = "<2sBBQLH64s"
WEBREPL_PUT_FILE = 1
WEBREPL_GET_FILE = 2
WEBREPL_GET_VER  = 3
WEBREPL_FRAME_TXT = 0x81
WEBREPL_FRAME_BIN = 0x82
SANDBOX = ""  # สามารถกำหนด path root สำหรับไฟล์ที่ส่งไปได้ หากต้องการ

class WebSocket:
    def __init__(self, sock):
        self.sock = sock
        self.buf = b""

    def write(self, data, frame=WEBREPL_FRAME_BIN):
        l = len(data)
        if l < 126:
            hdr = struct.pack(">BB", frame, l)
        else:
            hdr = struct.pack(">BBH", frame, 126, l)
        self.sock.sendall(hdr)
        self.sock.sendall(data)

    def _recv_exactly(self, n):
        """รับข้อมูลจาก socket ให้ครบ n ไบต์"""
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise OSError("Connection closed")
            data += chunk
        return data

    def read(self, size, text_ok=False):
        """อ่านข้อมูลออกจาก buffer ให้ครบตามขนาดที่ต้องการ"""
        while len(self.buf) < size:
            # อ่าน header ของ frame
            hdr = self._recv_exactly(2)
            fl, sz = struct.unpack(">BB", hdr)
            if sz == 126:
                hdr = self._recv_exactly(2)
                (sz,) = struct.unpack(">H", hdr)
            # หาก frame ไม่ใช่ที่ต้องการ (ไม่ใช่ binary หรือ text ตามที่ระบุ) ให้ข้าม
            if not (fl == WEBREPL_FRAME_BIN or (text_ok and fl == WEBREPL_FRAME_TXT)):
                _ = self._recv_exactly(sz)
                continue
            # อ่าน payload ของ frame ให้ครบถ้วน
            frame_data = self._recv_exactly(sz)
            self.buf += frame_data
        d = self.buf[:size]
        self.buf = self.buf[size:]
        return d

def client_handshake(sock, host):
    """ส่ง HTTP request เพื่ออัปเกรดการเชื่อมต่อเป็น WebSocket"""
    cl = sock.makefile("rwb", 0)
    req = (
        "GET / HTTP/1.1\r\n"
        "Host: {}\r\n"
        "Connection: Upgrade\r\n"
        "Upgrade: websocket\r\n"
        "Sec-WebSocket-Key: foo\r\n\r\n"
    ).format(host).encode("utf-8")
    cl.write(req)
    while cl.readline() != b"\r\n":
        pass

def login(ws, passwd):
    while ws.read(1, text_ok=True) != b":":
        pass
    ws.write(passwd.encode("utf-8") + b"\r")

def send_req(ws, op, sz=0, fname=b""):
    req = struct.pack(WEBREPL_REQ_S, b"WA", op, 0, 0, sz, len(fname), fname)
    ws.write(req)

def get_file_data(ws, remote_file):

    src_fname = (SANDBOX + remote_file).encode("utf-8")
    rec = struct.pack(WEBREPL_REQ_S, b"WA", WEBREPL_GET_FILE, 0, 0, 0, len(src_fname), src_fname)
    ws.buf = b""
    ws.write(rec)
    time.sleep(1)
    header = ws.read(4)
    print("DEBUG: header =", header)
    return header

def put_file(ws, local_file, remote_file):

    sz = os.stat(local_file).st_size
    dest_fname = (SANDBOX + remote_file).encode("utf-8")
    send_req(ws, WEBREPL_PUT_FILE, sz, dest_fname)

    with open(local_file, "rb") as f:
        cnt = 0
        while True:
            buf = f.read(1024)
            if not buf:
                break
            ws.write(buf)
            cnt += len(buf)
            print("ส่งไปแล้ว {}/{} ไบต์".format(cnt, sz), end="\r", flush=True)
    print("\nส่งไฟล์สำเร็จแล้ว. รอการตรวจสอบไฟล์...")

    time.sleep(1)
    received_data = get_file_data(ws, remote_file)
    print(received_data)

def sendfile(local_file="main.py", remote_file="/main.py", host="192.168.1.2", port=8266, passwd="0000"):

    try:
        print("กำลังเชื่อมต่อกับ {}:{}".format(host, port))
        s = socket.socket()
        s.connect((host, port))
        client_handshake(s, host)

        ws = WebSocket(s)
        login(ws, passwd)

        put_file(ws, local_file, remote_file)
        s.close()
        return 0
    except Exception as e:
        return str(e)