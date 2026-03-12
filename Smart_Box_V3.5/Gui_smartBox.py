import concurrent.futures
import os
import subprocess
import sys
import time
import json
import numpy as np
import requests
import webrepl_cli

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QLabel, QGroupBox, QScrollArea, QFormLayout, QTextEdit,
    QComboBox, QFileDialog, QMessageBox, QDialog, QStyle, QDialogButtonBox,
    QListWidget, QProgressBar, QSplitter
)
from PyQt5.QtCore import QUrl, QJsonDocument, QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PyQt5.QtGui import QFont, QColor

# Dialog สำหรับเลือก IP หลายตัว
class MultiSelectDialog(QDialog):
    def __init__(self, items, parent=None):
        super().__init__(parent)
        self.setWindowTitle("เลือก IP ที่ต้องการส่ง (เลือกได้มากกว่า 1)")
        self.setMinimumSize(300, 300)
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget(self)
        self.list_widget.addItems(items)
        self.list_widget.setSelectionMode(QListWidget.ExtendedSelection)
        layout.addWidget(self.list_widget)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def selected_items(self):
        return [item.text() for item in self.list_widget.selectedItems()]

class ScanWorker(QThread):
    result_signal = pyqtSignal(list)

    def __init__(self, ping_function, parent=None):
        super().__init__(parent)
        self.ping_function = ping_function

    def run(self):
        reachable = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(self.ping_function, f"192.168.2.{i}"): i for i in range(1, 21)}
            for future in concurrent.futures.as_completed(futures):
                ip_index = futures[future]
                ip = f"192.168.2.{ip_index}"
                try:
                    if future.result():
                        reachable.append(ip)
                except Exception:
                    pass
        self.result_signal.emit(reachable)


class ScrollableMessageBox(QDialog):
    def __init__(self, title, message, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(400, 300)
        layout = QVBoxLayout(self)

        self.text_edit = QTextEdit(self)
        self.text_edit.setReadOnly(True)
        self.text_edit.setText(message)
        layout.addWidget(self.text_edit)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok)
        button_box.accepted.connect(self.accept)
        layout.addWidget(button_box)
class FlashWorker(QThread):
    new_output = pyqtSignal(str)
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)

    def __init__(self, erase_cmd, flash_cmd, erase_timeout=60, flash_timeout=300, parent=None):
        super().__init__(parent)
        self.erase_cmd = erase_cmd
        self.flash_cmd = flash_cmd
        self.erase_timeout = erase_timeout
        self.flash_timeout = flash_timeout

    def run(self):
        # ขั้นตอนที่ 1: ล้างแฟลชทั้งหมด
        try:
            self.new_output.emit("=== เริ่มการล้างแฟลช ===")
            erase_process = subprocess.Popen(
                self.erase_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            start_time = time.time()
            while True:
                line = erase_process.stdout.readline()
                if line:
                    self.new_output.emit(line.strip())
                if erase_process.poll() is not None:
                    # อ่านข้อมูลที่เหลือใน stdout/stderr
                    for l in erase_process.stdout:
                        self.new_output.emit(l.strip())
                    for l in erase_process.stderr:
                        self.new_output.emit(l.strip())
                    break
                if time.time() - start_time > self.erase_timeout:
                    erase_process.kill()
                    self.error_signal.emit("Timeout: การล้างแฟลชใช้เวลานานเกินไป")
                    return
            self.new_output.emit("=== ล้างแฟลชเสร็จสิ้น ===\n")
        except Exception as e:
            self.error_signal.emit(f"Error erasing flash: {e}")
            return

        # ขั้นตอนที่ 2: เขียน Firmware
        try:
            self.new_output.emit("=== เริ่มเขียน Firmware ===")
            flash_process = subprocess.Popen(
                self.flash_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            start_time = time.time()
            while True:
                line = flash_process.stdout.readline()
                if line:
                    self.new_output.emit(line.strip())
                if flash_process.poll() is not None:
                    for l in flash_process.stdout:
                        self.new_output.emit(l.strip())
                    for l in flash_process.stderr:
                        self.new_output.emit(l.strip())
                    break
                if time.time() - start_time > self.flash_timeout:
                    flash_process.kill()
                    self.error_signal.emit("Timeout: การเขียน Firmware ใช้เวลานานเกินไป")
                    return
            self.new_output.emit("=== เขียน Firmware เสร็จสิ้น ===")
            self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(f"Error flashing firmware: {e}")
            return

# คลาสสำหรับรันกระบวนการอัปโหลดไฟล์ใน background (ใช้ QThread)
class FileUploadWorker(QThread):
    progress_update = pyqtSignal(int, str)  # ส่ง progress value และข้อความ
    finished_signal = pyqtSignal(list)      # ส่งผลลัพธ์ (list ของ tuple (file, result))
    error_signal = pyqtSignal(str)          # ส่ง error message

    def __init__(self, port, files_to_upload, parent=None):
        super().__init__(parent)
        self.port = port
        self.files = files_to_upload

    def run(self):
        results = []
        try:
            # ส่งคำสั่ง reset ไปที่ ESP32
            reset_command = f"mpremote connect {self.port} reset"
            os.system(reset_command)
            time.sleep(3)  # รอให้บอร์ดรีเซตเสร็จ

            for i, file in enumerate(self.files):
                try:
                    self.progress_update.emit(i, f"กำลังอัปโหลด {file}...")
                    command = f"mpremote connect {self.port} fs cp {file} :/{file}"
                    result = os.system(command)
                    results.append((file, result))
                except Exception as e:
                    results.append((file, -1))
                    self.error_signal.emit(f"Error uploading {file}: {str(e)}")
                self.progress_update.emit(i + 1, f"อัปโหลด {file} เสร็จแล้ว")
        except Exception as e:
            self.error_signal.emit(f"Error in FileUploadWorker: {str(e)}")
        self.finished_signal.emit(results)

urls = [
    '/api/v1/lockers/connect',
    '/api/v1/lockers/status',
    '/api/v1/lockers/loadcell',
    '/api/v1/lockers/lightcolor',
    '/api/v1/lockers/version',
    '/api/v1/lockers/broadcast',
    '/api/v1/lockers/statuscam',
    '/api/v1/lockers/getrawvalueloadcell',
    '/api/v1/lockers/setzero',
    '/api/v1/lockers/calibrationloadcell',
    '/api/v1/lockers/setweightperdevice',
    '/api/v1/lockers/setbusser',
    '/api/v1/lockers/lockeroc',
    '/api/v1/lockers/lightoc',
    '/api/v1/lockers/reset',
    '/api/v1/lockers/setnamewifiap',
    '/api/v1/lockers/setnamewificlient',
    '/api/v1/lockers/lockerwifiap',
    '/api/v1/lockers/lockerwificlient',
    '/api/v1/lockers/changidlocker',
    '/api/v1/lockers/pingall',
    '/api/v1/lockers/Broadcastloadcelloc',
    '/api/v1/lockers/getmultiloadcell',
    '/api/v1/lockers/Broadcastled',
    '/api/v1/lockers/Broadcastoc',
    '/api/v1/lockers/Broadcastzero',
    '/api/v1/lockers/setnameepd',
    '/api/v1/lockers/updateepp',
    '/api/v1/lockers/statuscamera',
    '/api/v1/lockers/resetref',
    '/api/v1/lockers/deleteref',
    '/api/v1/lockers/scanrfid'

]

payloads = [
    '{"port":"COM14"}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1,"sloop":0,"offset":0}',
    '{"cabinet_id":1,"locker_id":1,"value": 0}',
    '{"cabinet_id":1,"locker_id":1,"value": 0}',
    '{"cabinet_id":1,"locker_id":1,"value": 0}',
    '{"cabinet_id":1,"locker_id":1,"value": 0,"color":[255,255,255]}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1,"ssid":"n","password":"n"}',
    '{"cabinet_id":1,"locker_id":1,"ssid":"n","password":"n"}',
    '{"cabinet_id":1,"locker_id":1,"value":1}',
    '{"cabinet_id":1,"locker_id":1,"value":1}',
    '{"cabinet_id":1,"locker_id":1,"id_chang":"n"}',
    '{"cabinet_id":1}',
    '{"cabinet_id":1 ,"Start":1,"End":128}',
    '{"cabinet_id":1 ,"ids": [1,4,7,8]}',

    '''{
      "cabinet_id": 1,
      "commands": [
        { "ids": [66,67],    "color": [200,200,200] },
        { "ids": [88,87],    "color": [0,0,200] }
      ]
    }''',
    '{"cabinet_id":1 ,"Start":1,"End":128}',
    '{"cabinet_id":1 ,"Start":1,"End":128}',
    '{"cabinet_id":1,"locker_id":1,"data":"n"}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{"cabinet_id":1,"locker_id":1}',
    '{}'

]
# b'\x02\x10\x01\x08'

base_url = 'http://localhost:5000'

class ProcessingDialog(QDialog):
    def __init__(self, counter, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Window | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
        self.setWindowTitle("Processing")
        self.setFixedSize(250, 120)
        self.layout = QVBoxLayout(self)
        icon = self.style().standardIcon(QStyle.SP_MessageBoxWarning)
        self.icon_label = QLabel(self)
        self.icon_label.setPixmap(icon.pixmap(32, 32))
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.icon_label)
        self.setLayout(self.layout)

class PostRequestApp(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_file = None
        self.selected_ips = []  # เก็บ IP ที่เลือกไว้
        self.scan_worker = None
        self.initUI()
        self.loadcell_atfer = 0
        self.manager = QNetworkAccessManager(self)
        self.manager.finished.connect(self.on_network_reply)

    def initUI(self):
        self.setWindowTitle("GUI SMART_BOX BY MD_DD V.3")

        # ใช้ QSplitter เพื่อให้สามคอลัมน์ปรับขนาดได้
        splitter = QSplitter(Qt.Horizontal, self)

        # ซ้าย: รายการ API
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        self.input_fields = []
        for i, url in enumerate(urls):
            group_box = QGroupBox(f'API Request: {url}')
            group_box_layout = QFormLayout()
            input_field = QLineEdit(self)
            input_field.setText(payloads[i])
            self.input_fields.append(input_field)
            send_btn = QPushButton('Send', self)
            send_btn.clicked.connect(lambda _, idx=i: self.send_post_request(idx))
            group_box_layout.addRow(QLabel('Payload:'), input_field)
            group_box_layout.addRow(send_btn)
            if '"value":' in payloads[i]:
                btn_open = QPushButton('Open', self)
                btn_close = QPushButton('Close', self)
                btn_open.clicked.connect(lambda _, idx=i: self.set_and_send_value(idx, 1))
                btn_close.clicked.connect(lambda _, idx=i: self.set_and_send_value(idx, 0))
                hbtn = QHBoxLayout()
                hbtn.addWidget(btn_open)
                hbtn.addWidget(btn_close)
                group_box_layout.addRow(hbtn)
            group_box.setLayout(group_box_layout)
            scroll_layout.addWidget(group_box)
        scroll_content.setMinimumWidth(300)
        scroll_area.setWidget(scroll_content)
        splitter.addWidget(scroll_area)

        # กลาง: control panel
        control_widget = QWidget()
        layout2 = QVBoxLayout(control_widget)
        # Locker ID
        h1 = QHBoxLayout()
        h1.addWidget(QLabel('Locker ID:'))
        self.lockid_input = QLineEdit("1")
        h1.addWidget(self.lockid_input)
        btn_upd = QPushButton("Update LockerId")
        btn_upd.clicked.connect(self.update_payloads)
        h1.addWidget(btn_upd)
        layout2.addLayout(h1)
        # Control panel
        layout2.addWidget(QLabel('Control panel:'))
        h2 = QHBoxLayout()
        for name, fn in [("Open Light", self.open_b_light),
                         ("Close Light", self.close_b_light),
                         ("Open Locker", self.open_b_locker),

                         ]:
            btn = QPushButton(name)
            btn.clicked.connect(fn)
            h2.addWidget(btn)
        layout2.addLayout(h2)
        # RawLoadcell
        h3 = QHBoxLayout()
        btn_raw = QPushButton('GetRawLoadcell')
        btn_raw.clicked.connect(lambda _, idx=7: self.send_post_request(idx))
        h3.addWidget(btn_raw)
        btn_clear = QPushButton("Clear RawData")
        btn_clear.clicked.connect(self.clear_rawdata)
        h3.addWidget(btn_clear)
        layout2.addLayout(h3)
        # Fit & calculate
        layout2.addWidget(QLabel('Enter rawdata (comma separated):'))
        self.rawdata_input = QLineEdit()
        layout2.addWidget(self.rawdata_input)
        layout2.addWidget(QLabel('Enter kg (comma separated):'))
        self.kg_input = QLineEdit("50,100,200,400,500,1000,2000")
        layout2.addWidget(self.kg_input)
        h4 = QHBoxLayout()
        for name, sig in [
            ("Update Calculate", self.calculate),
            ("Send Calibrationloadcell", lambda: self.send_post_request(9)),
            ("setZero", lambda: self.send_post_request(8)),
            ("Readstatus", lambda: self.send_post_request(1)),
        ]:
            btn = QPushButton(name)
            btn.clicked.connect(sig)
            h4.addWidget(btn)
        layout2.addLayout(h4)
        # ===== Row 2 : Reference Control (แถวล่าง) =====
        h5 = QHBoxLayout()
        for name, sig in [
            ("Delete reference", lambda: self.send_post_request(30)),
            ("Reset reference", lambda: self.send_post_request(29)),
        ]:
            btn = QPushButton(name)
            btn.clicked.connect(sig)
            h5.addWidget(btn)
        layout2.addLayout(h5)
        self.result_output = QTextEdit(readOnly=True)
        layout2.addWidget(self.result_output)
        splitter.addWidget(control_widget)

        # ขวา: IP / file / firmware
        ip_widget = QWidget()
        layout3 = QVBoxLayout(ip_widget)
        # WIFI & reset
        h5 = QHBoxLayout()
        for (label, idx) in [("OPENWIFI_AP", 17), ("OPENWIFI_client", 18), ("Reset_ESP", 14)]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, i=idx: self.send_post_request(i))
            h5.addWidget(btn)
        layout3.addLayout(h5)
        # IP combo & scan
        h6 = QHBoxLayout()
        h6.addWidget(QLabel("IP ที่ตรวจพบ:"))
        self.ip_combo = QComboBox()
        h6.addWidget(self.ip_combo)
        layout3.addLayout(h6)
        btn_scan = QPushButton('สแกนหา IP')
        btn_scan.clicked.connect(self.scan_ips_action)
        layout3.addWidget(btn_scan)
        # File select/upload
        btn_sel = QPushButton('เลือกไฟล์')
        btn_sel.clicked.connect(self.select_file)
        layout3.addWidget(btn_sel)
        self.file_label = QLabel("ไฟล์ที่เลือก: ไม่มี")
        layout3.addWidget(self.file_label)
        btn_up = QPushButton('ส่งไฟล์')
        btn_up.clicked.connect(self.send_file)
        layout3.addWidget(btn_up)
        # Firmware Manager
        btn_fw = QPushButton('Firmware Manager')
        btn_fw.clicked.connect(self.open_firmware_manager)
        layout3.addWidget(btn_fw)
        splitter.addWidget(ip_widget)

        # ตั้งขนาดเริ่มต้นให้คอลัมน์
        splitter.setSizes([300, 300, 200])

        # วาง splitter ลงใน layout หลัก
        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        self.setMinimumSize(800, 600)
        self.show()

    def curvfitting(self, kg, rawdata):
        try:
            A = np.vstack([rawdata, np.ones(len(rawdata))]).T
            result = np.linalg.lstsq(A, kg, rcond=None)
            m, c = result[0]
            SSres = result[1][0]
            fHat = m * rawdata + c
            SStot = sum((kg - np.mean(kg)) ** 2)
            R = 1 - SSres / SStot
            return m, c, R, fHat
        except Exception as e:
            return "ERROR: " + str(e)

    def calculate(self):
        lockid = self.lockid_input.text()
        try:
            lockid = int(lockid)
        except ValueError:
            QMessageBox.warning(self, 'Error', "Locker ID must be an integer.")
            return

        try:
            rawdata_text = self.rawdata_input.text()
            kg_text = self.kg_input.text()
            rawdata = np.array([float(x) for x in rawdata_text.split(',')])
            kg = np.array([float(x) for x in kg_text.split(',')])
            m, c, R, fHat = self.curvfitting(kg, rawdata)
            result_text = f"Slope (m): {round(m,6)}\nIntercept (c): {round(c,4)}\nR: {round(R,4)}"
            self.result_output.setText(result_text)
            # lockid = int(self.lockid_input.text())
            data = json.loads(payloads[9])
            data["locker_id"] = lockid
            data["sloop"] = round(m,6)
            data["offset"] = round(c,4)
            updated_payload = json.dumps(data)
            self.input_fields[9].setText(updated_payload)

        except Exception as e:
            self.result_output.setText(f"Error: {str(e)}")

    def set_and_send_value(self, idx, value):
        payload_str = self.input_fields[idx].text()
        try:
            payload = json.loads(payload_str)
            payload["value"] = value
            self.input_fields[idx].setText(json.dumps(payload))
            self.send_post_request(idx)
        except json.JSONDecodeError:
            QMessageBox.warning(self, 'Error', "Invalid JSON format for the payload.")

    def send_post_request(self, idx):
        url = f"{base_url}{urls[idx]}"
        payload_str = self.input_fields[idx].text()
        try:
            payload = json.loads(payload_str)
            json_payload = QJsonDocument.fromJson(json.dumps(payload).encode('utf-8'))
            request = QNetworkRequest(QUrl(url))
            request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
            self.manager.post(request, json_payload.toJson())
        except json.JSONDecodeError:
            QMessageBox.warning(self, 'Error', "Invalid JSON format for the payload.")
        except Exception as e:
            QMessageBox.warning(self, 'Error', f"Failed to send POST request to {url}:\nError: {str(e)}")

    def on_network_reply(self, reply: QNetworkReply):
        request_url = reply.request().url().toString()
        de_url = request_url.split('/')
        if reply.error() == QNetworkReply.NoError:
            response = reply.readAll().data().decode('utf-8')
            try:
                response_data = json.loads(response)
                if "rawloadcell" in response_data:
                    rawloadcell = response_data['rawloadcell']
                    dialog = ScrollableMessageBox("RawLoadCell Response", f"RawLoadCell: {rawloadcell}", self)
                    dialog.exec_()
                    self.rawdata_input.setText(self.rawdata_input.text() + str(rawloadcell) + ",")
                else:
                    if de_url[-1] not in ["lightoc", "lockeroc"]:
                        dialog = ScrollableMessageBox("Response", f"Response:\n{response}", self)
                        dialog.exec_()
            except json.JSONDecodeError:
                dialog = ScrollableMessageBox("Error", f"Failed to parse response as JSON.\nFull Response: {response}",
                                              self)
                dialog.exec_()
        else:
            dialog = ScrollableMessageBox("Error", f"Request failed: {reply.errorString()}", self)
            dialog.exec_()

    def clear_rawdata(self):
        self.input_rawloadcell.clear()
        self.rawdata_input.setText('')

    def open_b_light(self):
        url = f"{base_url}{urls[13]}"
        payload = {
            "cabinet_id": 1,
            "locker_id": int(self.lockid_input.text()),
            "value": 1,
            "color": [255, 255, 255]
        }
        try:
            json_payload = QJsonDocument.fromJson(json.dumps(payload).encode('utf-8'))
            request = QNetworkRequest(QUrl(url))
            request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
            self.manager.post(request, json_payload.toJson())
        except Exception as e:
            QMessageBox.warning(self, 'Error', f"Failed to send POST request to {url}:\nError: {str(e)}")

    def close_b_light(self):
        url = f"{base_url}{urls[13]}"
        payload = {
            "cabinet_id": 1,
            "locker_id": int(self.lockid_input.text()),
            "value": 0,
            "color": [255, 255, 255]
        }
        try:
            json_payload = QJsonDocument.fromJson(json.dumps(payload).encode('utf-8'))
            request = QNetworkRequest(QUrl(url))
            request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
            self.manager.post(request, json_payload.toJson())
        except Exception as e:
            QMessageBox.warning(self, 'Error', f"Failed to send POST request to {url}:\nError: {str(e)}")

    def open_b_locker(self):
        url = f"{base_url}{urls[12]}"
        payload = {
            "cabinet_id": 1,
            "locker_id": int(self.lockid_input.text()),
            "value": 1
        }
        try:
            json_payload = QJsonDocument.fromJson(json.dumps(payload).encode('utf-8'))
            request = QNetworkRequest(QUrl(url))
            request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
            self.manager.post(request, json_payload.toJson())
        except Exception as e:
            QMessageBox.warning(self, 'Error', f"Failed to send POST request to {url}:\nError: {str(e)}")

    def update_payloads(self):
        lockid = self.lockid_input.text()
        try:
            lockid = int(lockid)
        except ValueError:
            QMessageBox.warning(self, 'Error', "Locker ID must be an integer.")
            return
        for i, payload_str in enumerate(payloads):
            try:
                data = json.loads(payload_str)
                if "locker_id" in data:
                    data["locker_id"] = lockid
                    updated_payload = json.dumps(data)
                    self.input_fields[i].setText(updated_payload)
            except json.JSONDecodeError:
                QMessageBox.warning(self, 'Error', f"Invalid JSON format in payload index {i}.")


    def ping_ip(self, ip):
        try:
            if os.name == "nt":
                result = subprocess.run(["ping", "-n", "1", "-w", "1000", ip],
                                        stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
            else:
                result = subprocess.run(["ping", "-c", "1", "-W", "1", ip],
                                        stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
            return result.returncode == 0
        except Exception:
            return False

    def scan_ips_action(self):
        self.ip_combo.clear()
        self.scan_btn.setEnabled(False)
        self.scan_btn.setText("กำลังสแกน...")
        self.scan_worker = ScanWorker(self.ping_ip)
        self.scan_worker.result_signal.connect(self.update_ip_list)
        self.scan_worker.start()

    def update_ip_list(self, available_ips):
        self.scan_btn.setEnabled(True)
        self.scan_btn.setText("สแกนหา IP")
        if not available_ips:
            QMessageBox.warning(self, "ไม่พบ IP", "ไม่พบอุปกรณ์ใดๆ ที่ตอบสนองในช่วง IP ที่กำหนด")
        else:
            dialog = MultiSelectDialog(available_ips, parent=self)
            if dialog.exec_() == QDialog.Accepted:
                selected = dialog.selected_items()
                if selected:
                    self.selected_ips = selected
                    self.ip_combo.clear()
                    self.ip_combo.addItems(selected)
                    QMessageBox.information(self, "IP ที่เลือก", f"คุณเลือก IP: {', '.join(selected)}")
                else:
                    self.selected_ips = available_ips
                    self.ip_combo.clear()
                    self.ip_combo.addItems(available_ips)
                    QMessageBox.information(self, "IP ที่พบ", f"คุณไม่ได้เลือก IPใด เลือกทั้งหมด: {', '.join(available_ips)}")
            else:
                self.selected_ips = available_ips
                self.ip_combo.clear()
                self.ip_combo.addItems(available_ips)
                QMessageBox.information(self, "IP ที่พบ", f"คุณยกเลิกการเลือก IP เลือกทั้งหมด: {', '.join(available_ips)}")

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "เลือกไฟล์ที่ต้องการส่ง", "", "All Files (*)")
        if file_path:
            self.selected_file = file_path
            self.file_label.setText(f"ไฟล์ที่เลือก: {os.path.basename(file_path)}")
        else:
            self.selected_file = None
            self.file_label.setText("ไฟล์ที่เลือก: ไม่มี")

    def send_file(self):
        if not self.selected_ips:
            QMessageBox.warning(self, "ไม่มี IP", "กรุณาสแกนหา IP และเลือก IP ที่ต้องการ")
            return
        if not self.selected_file:
            QMessageBox.warning(self, "ไม่มีไฟล์", "กรุณาเลือกไฟล์ที่ต้องการส่ง")
            return

        successes = []
        errors = []
        for ip_address in self.selected_ips:
            try:
                result = webrepl_cli.sendfile(local_file=self.selected_file, host=ip_address)
                if result == 0:
                    successes.append(ip_address)
                else:
                    errors.append(ip_address)
            except Exception as e:
                errors.append(ip_address)
        msg = ""
        if successes:
            msg += f"ส่งไฟล์ไปยัง IP: {', '.join(successes)} สำเร็จ\n"
        if errors:
            msg += f"ไม่สามารถส่งไฟล์ไปยัง IP: {', '.join(errors)}"
        QMessageBox.information(self, "Upload Results", msg)

    # เปิดหน้า Firmware Manager
    def open_firmware_manager(self):
        dialog = FirmwareManagerDialog(parent=self)
        dialog.exec_()

# หน้าใหม่สำหรับจัดการ ESP32 Firmware
class FirmwareManagerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ESP32 Firmware Manager")
        self.setMinimumSize(400, 300)
        self.config_file = "configLogger.txt"

        layout = QVBoxLayout()

        # ช่องกรอก Port, Baud Rate และ Firmware File
        form_layout = QFormLayout()
        self.port_input = QLineEdit("COM6")
        form_layout.addRow("Port:", self.port_input)
        self.baud_input = QLineEdit("460800")
        form_layout.addRow("Baud Rate:", self.baud_input)
        self.firmware_input = QLineEdit()
        self.firmware_input.setReadOnly(True)
        firmware_browse_btn = QPushButton("Browse")
        firmware_browse_btn.clicked.connect(self.browse_firmware)
        firmware_layout = QHBoxLayout()
        firmware_layout.addWidget(self.firmware_input)
        firmware_layout.addWidget(firmware_browse_btn)
        form_layout.addRow("Firmware File:", firmware_layout)
        layout.addLayout(form_layout)

        # ช่องกรอกค่าใหม่สำหรับ config (เช่น idoffset)
        self.new_id_input = QLineEdit()
        form_layout2 = QFormLayout()
        form_layout2.addRow("New ID:", self.new_id_input)
        layout.addLayout(form_layout2)

        # ปุ่มต่างๆ สำหรับกระบวนการ
        self.flash_btn = QPushButton("Flash Firmware")
        self.flash_btn.clicked.connect(self.flash_firmware)
        self.update_config_btn = QPushButton("Update Config")
        self.update_config_btn.clicked.connect(self.update_config)
        self.upload_btn = QPushButton("Upload Files")
        self.upload_btn.clicked.connect(self.upload_files)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.flash_btn)
        btn_layout.addWidget(self.update_config_btn)
        btn_layout.addWidget(self.upload_btn)
        layout.addLayout(btn_layout)

        # ข้อความแจ้งเตือนขั้นตอน
        self.instruction_label = QLabel("หลังจาก Flash Firmware แล้ว กรุณากด RESET ESP32 แล้วคลิก Upload Files")
        layout.addWidget(self.instruction_label)

        self.setLayout(layout)

    def browse_firmware(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "เลือกไฟล์ Firmware", "", "BIN Files (*.bin);;All Files (*)")
        if file_path:
            self.firmware_input.setText(file_path)

    def flash_firmware(self):
        port = self.port_input.text()
        baud_rate = self.baud_input.text()
        firmware_file = self.firmware_input.text()
        if not firmware_file:
            QMessageBox.warning(self, "Error", "กรุณาเลือกไฟล์ Firmware")
            return

        # คำสั่งสำหรับล้างแฟลชทั้งหมด
        erase_cmd = [
            sys.executable, "-m", "esptool",
            "--chip", "esp32s3",
            "-p", port,
            "-b", baud_rate,
            "erase_flash"
        ]
        # คำสั่งสำหรับเขียน Firmware
        flash_cmd = [
            sys.executable, "-m", "esptool",
            "--chip", "esp32s3",
            "-p", port,
            "-b", baud_rate,
            "--before=default_reset",
            "--after=hard_reset",  # รีเซตหลังแฟลชเสร็จ
            "--no-stub",
            "write_flash",
            "--flash_mode", "dio",
            "--flash_freq", "80m",
            "--flash_size", "4MB",
            "0x0", "bootloader.bin",
            "0x10000", firmware_file,
            "0x8000", "partition-table.bin"
        ]

        # สร้าง popup dialog สำหรับแสดง log แบบเรียลไทม์
        log_dialog = QDialog(self)
        log_dialog.setWindowTitle("กำลังแฟลช Firmware...")
        log_dialog.resize(600, 400)
        dlg_layout = QVBoxLayout(log_dialog)
        log_text = QTextEdit(log_dialog)
        log_text.setReadOnly(True)
        dlg_layout.addWidget(log_text)
        button_box = QDialogButtonBox(QDialogButtonBox.Close)
        button_box.button(QDialogButtonBox.Close).setEnabled(False)
        dlg_layout.addWidget(button_box)

        # สร้าง FlashWorker เพื่อรันคำสั่งแบบ background
        self.flash_worker = FlashWorker(erase_cmd, flash_cmd)
        self.flash_worker.new_output.connect(lambda text: log_text.append(text))
        self.flash_worker.error_signal.connect(lambda err: log_text.append("ERROR: " + err))
        self.flash_worker.finished_signal.connect(lambda: button_box.button(QDialogButtonBox.Close).setEnabled(True))
        self.flash_worker.start()

        # เมื่อกด Close ให้ปิด dialog
        button_box.accepted.connect(log_dialog.accept)
        log_dialog.exec_()

    def update_config(self):
        new_value = self.new_id_input.text().strip()
        if not new_value:
            QMessageBox.warning(self, "Error", "กรุณากรอก New ID")
            return
        try:
            with open(self.config_file, 'r') as file:
                config_data = file.read()
            lines = config_data.splitlines()
            for i, line in enumerate(lines):
                if 'idoffset' in line:
                    parts = line.split(',')
                    if len(parts) > 4:
                        parts[4] = new_value
                        lines[i] = ','.join(parts)
            updated_config_data = "\n".join(lines)
            with open(self.config_file, 'w') as file:
                file.write(updated_config_data)
            QMessageBox.information(self, "Success", "แก้ไขไฟล์ config เรียบร้อยแล้ว!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Error updating config file: {e}")

    def upload_files(self):
        port = self.port_input.text()
        files_to_upload = ["main.py", self.config_file]
        total_files = len(files_to_upload)

        # สร้าง dialog แสดง progress
        progress_dialog = QDialog(self)
        progress_dialog.setWindowTitle("Uploading Files")
        progress_layout = QVBoxLayout(progress_dialog)
        progress_label = QLabel("เริ่มการอัปโหลดไฟล์...", progress_dialog)
        progress_bar = QProgressBar(progress_dialog)
        progress_bar.setMaximum(total_files)
        progress_bar.setValue(0)
        progress_layout.addWidget(progress_label)
        progress_layout.addWidget(progress_bar)
        progress_dialog.setModal(True)

        # สร้าง FileUploadWorker เพื่อรันการอัปโหลดไฟล์ใน background
        self.upload_worker = FileUploadWorker(port, files_to_upload)
        self.upload_worker.progress_update.connect(lambda val, msg: (
            progress_bar.setValue(val),
            progress_label.setText(msg),
            QApplication.processEvents()
        ))
        self.upload_worker.error_signal.connect(lambda err: progress_label.setText(f"ERROR: {err}"))
        def finish_upload(results):
            progress_dialog.accept()  # ปิด dialog เมื่ออัปโหลดเสร็จสิ้น
            success_files = [f for f, r in results if r == 0]
            failed_files = [f for f, r in results if r != 0]
            msg = ""
            if success_files:
                msg += f"ไฟล์ที่อัปโหลดสำเร็จ: {', '.join(success_files)}\n"
            if failed_files:
                msg += f"ไฟล์ที่อัปโหลดล้มเหลว: {', '.join(failed_files)}"
            QMessageBox.information(self, "Upload Results", msg)
        self.upload_worker.finished_signal.connect(finish_upload)

        self.upload_worker.start()
        progress_dialog.exec_()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet("""
        QWidget {
            font-size: 14px;
        }
        QGroupBox {
            border: 1px solid gray;
            border-radius: 5px;
            margin-top: 10px;
            padding: 10px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 3px;
        }
        QPushButton {
            padding: 5px 10px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                        stop:0 #1e90ff, stop:1 #3742fa);
            color: white;
            border: none;
            border-radius: 3px;
        }
        QPushButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                        stop:0 #3742fa, stop:1 #1e90ff);
        }
        QLabel {
            font-weight: bold;
        }
    """)
    ex = PostRequestApp()
    sys.exit(app.exec_())