import sys
import serial.tools.list_ports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton,
    QTextEdit, QComboBox, QMessageBox
)
from PyQt5.QtCore import QThread, pyqtSignal

# RFIDReader คลาสสำหรับสื่อสารกับโมดูล RFID ผ่าน Serial
class RFIDReader:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1):
        self.ser = serial.Serial(port, baudrate, timeout=timeout)

    def send_command(self, cmd: bytes):
        self.ser.write(cmd)

    def read_response(self) -> bytes:
        response = bytearray()
        while True:
            b = self.ser.read(1)
            if not b:
                break
            response += b
            if b == b'\x7E':
                break
        return bytes(response)

    def read_single_tag(self) -> bytes:
        cmd = bytes.fromhex("BB 00 22 00 00 22 7E")
        self.send_command(cmd)
        return self.read_response()

    def close(self):
        self.ser.close()

# Thread สำหรับสแกนครั้งเดียว
class ScanThread(QThread):
    tag_found = pyqtSignal(str, int)  # เพิ่ม RSSI
    scan_failed = pyqtSignal(str)

    def __init__(self, reader: RFIDReader, timeout: float):
        super().__init__()
        self.reader = reader
        self.timeout = timeout

    def run(self):
        import time
        start = time.time()
        while time.time() - start < self.timeout:
            resp = self.reader.read_single_tag()
            if len(resp) >= 21 and resp[0:3] == bytes.fromhex("BB 02 22"):
                tag = resp[8:20].hex().upper()
                rssi = resp[20]
                self.tag_found.emit(tag, rssi)
                return
        self.scan_failed.emit("⚠️ หมดเวลา: ไม่พบแท็ก")

class ContinuousScanThread(QThread):
    tag_found = pyqtSignal(str, int)
    scan_failed = pyqtSignal(str)

    def __init__(self, reader: RFIDReader, interval: float = 1.0):
        super().__init__()
        self.reader = reader
        self.interval = interval
        self._running = True

    def run(self):
        import time
        while self._running:
            try:
                resp = self.reader.read_single_tag()
                if len(resp) >= 21 and resp[0:3] == bytes.fromhex("BB 02 22"):
                    tag = resp[8:20].hex().upper()
                    rssi = resp[20]
                    self.tag_found.emit(tag, rssi)
                time.sleep(self.interval)
            except Exception as e:
                self.scan_failed.emit(f"❌ เกิดข้อผิดพลาด: {e}")
                break

    def stop(self):
        self._running = False

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RFID Scanner GUI (ภาษาไทย)")
        self.reader = None
        self.scan_thread = None
        self.cont_thread = None
        self._build_ui()

    def _build_ui(self):
        port_label = QLabel("พอร์ต:")
        self.port_combo = QComboBox()
        self._refresh_ports()

        baud_label = QLabel("Baudrate:")
        self.baud_edit = QLineEdit("115200")
        self.baud_edit.setFixedWidth(100)

        refresh_btn = QPushButton("รีเฟรชพอร์ต")
        refresh_btn.clicked.connect(self._refresh_ports)
        conn_btn = QPushButton("เชื่อมต่อ/ตัดการเชื่อมต่อ")
        conn_btn.clicked.connect(self._on_connect)

        # ปุ่มสแกนและปุ่มเคลียร์
        scan_btn = QPushButton("สแกนครั้งเดียว")
        scan_btn.clicked.connect(self._on_scan)
        self.cont_btn = QPushButton("เริ่มสแกนต่อเนื่อง")
        self.cont_btn.clicked.connect(self._on_continuous)
        clear_btn = QPushButton("ล้าง")
        clear_btn.clicked.connect(self._on_clear)

        self.log = QTextEdit()
        self.log.setReadOnly(True)

        top_layout = QHBoxLayout()
        top_layout.addWidget(port_label)
        top_layout.addWidget(self.port_combo)
        top_layout.addWidget(refresh_btn)
        top_layout.addSpacing(20)
        top_layout.addWidget(baud_label)
        top_layout.addWidget(self.baud_edit)
        top_layout.addSpacing(20)
        top_layout.addWidget(conn_btn)

        scan_layout = QHBoxLayout()
        scan_layout.addWidget(scan_btn)
        scan_layout.addWidget(self.cont_btn)
        scan_layout.addWidget(clear_btn)

        vbox = QVBoxLayout()
        vbox.addLayout(top_layout)
        vbox.addLayout(scan_layout)
        vbox.addWidget(self.log)

        container = QWidget()
        container.setLayout(vbox)
        self.setCentralWidget(container)

    def _refresh_ports(self):
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        for p in ports:
            self.port_combo.addItem(p.device)

    def _on_connect(self):
        if self.reader is None:
            port = self.port_combo.currentText().strip()
            try:
                baud = int(self.baud_edit.text())
                self.reader = RFIDReader(port, baudrate=baud, timeout=2.0)
                self.log.append(f"✅ เชื่อมต่อ: {port}@{baud}")
            except Exception as e:
                QMessageBox.critical(self, "ข้อผิดพลาด", str(e))
        else:
            if self.cont_thread and self.cont_thread.isRunning():
                self._stop_continuous()
            self.reader.close()
            self.reader = None
            self.log.append("🔴 ตัดการเชื่อมต่อ")

    def _on_scan(self):
        if not self.reader:
            QMessageBox.warning(self, "ยังไม่ได้เชื่อมต่อ", "กรุณาเชื่อมต่อก่อน")
            return
        sender = self.sender()
        sender.setEnabled(False)
        self.scan_thread = ScanThread(self.reader, timeout=5)
        self.scan_thread.tag_found.connect(self._on_tag_found)
        self.scan_thread.scan_failed.connect(self._on_scan_failed)
        self.scan_thread.finished.connect(lambda: sender.setEnabled(True))
        self.scan_thread.start()

    def _on_continuous(self):
        if not self.reader:
            QMessageBox.warning(self, "ยังไม่ได้เชื่อมต่อ", "กรุณาเชื่อมต่อก่อน")
            return
        if self.cont_thread and self.cont_thread.isRunning():
            self._stop_continuous()
        else:
            self._start_continuous()

    def _start_continuous(self):
        self.cont_thread = ContinuousScanThread(self.reader, interval=0.1)
        self.cont_thread.tag_found.connect(self._on_tag_found)
        self.cont_thread.scan_failed.connect(self._on_scan_failed)
        self.cont_thread.start()
        self.cont_btn.setText("หยุดสแกนต่อเนื่อง")
        self.log.append("🔄 เริ่มสแกนต่อเนื่อง...")

    def _stop_continuous(self):
        if self.cont_thread:
            self.cont_thread.stop()
            self.cont_thread.wait()
        self.cont_btn.setText("เริ่มสแกนต่อเนื่อง")
        self.log.append("⏹️ หยุดสแกนต่อเนื่อง")

    def _on_clear(self):
        self.log.clear()

    def _on_tag_found(self, tag_hex: str, rssi: int):
        self.log.append(f"🏷️ พบแท็ก: {tag_hex}")

    def _on_scan_failed(self, msg: str):
        self.log.append(msg)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.resize(600, 400)
    win.show()
    sys.exit(app.exec_())
