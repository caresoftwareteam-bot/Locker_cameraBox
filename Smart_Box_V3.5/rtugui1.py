import random
import time
from operator import index

import minimalmodbus
import serial
import struct
import json
from serial.tools import list_ports
import csv

# โหลดไฟล์ CSV อย่างปลอดภัย (กัน Error กรณีหาไฟล์ไม่เจอ)
ranges = []
try:
    with open('databroading.csv', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        ranges = list(reader)
except FileNotFoundError:
    print("Warning: 'databroading.csv' not found. Some functionality might fail.")
except Exception as e:
    print(f"Error reading CSV: {e}")


class apibox():
    json_data = []
    iddataread = 0
    versionsf = 1.0
    versionhw = 1.0
    cabinetflax = 255
    dataconnect = 0
    datastLED = []
    dataallloadcell = []
    datamultiloadcell = []
    dataalloczero = []
    instruments = []  # เก็บอ็อบเจกต์ Instrument
    datastartint = 0
    dataread = {
        "cabinet_id": 0,
        "id": 0,
        "weight_mass": 0,
        "status_door_lock": 0,
        "status_camera": 0,
        "status_charger": 0,
        "number_device": 0,
        "status": "0",
        "data": "",
    }
    registers = {
        0: {"name": "ID_Board", "function_code": 0x04, "bytevalue": 2, "value": 0},
        2: {"name": "Weight_Mass", "function_code": 0x04, "bytevalue": 4, "value": 0},
        6: {"name": "Status_door_lock", "function_code": 0x04, "bytevalue": 2, "value": 0},
        8: {"name": "Status_Charger", "function_code": 0x04, "bytevalue": 2, "value": 0},
        10: {"name": "Number_of_device_in_Block", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        12: {"name": "BaudRate", "function_code": 0x04, "bytevalue": 2, "value": 0},
        14: {"name": "idoffset", "function_code": 0x04, "bytevalue": 2, "value": 0},
        16: {"name": "Get_Register_file", "function_code": 0x04, "bytevalue": 2, "value": 0},
        18: {"name": "Write_Register_file", "function_code": 0x10, "bytevalue": 2, "value": 0},
        20: {"name": "door_lock_EN", "function_code": 0x06, "bytevalue": 2, "value": 0},
        22: {"name": "Lamp_EN", "function_code": 0x06, "bytevalue": 2, "value": 0},
        24: {"name": "Buzzer_EN", "function_code": 0x06, "bytevalue": 2, "value": 0},
        26: {"name": "LED_OnBoard_test", "function_code": 0x06, "bytevalue": 2, "value": 0},
        28: {"name": "GPIO_Output_1", "function_code": 0x06, "bytevalue": 2, "value": 0},
        30: {"name": "GPIO_Output_2", "function_code": 0x06, "bytevalue": 2, "value": 0},
        32: {"name": "GPIO_Output_3", "function_code": 0x06, "bytevalue": 2, "value": 0},
        34: {"name": "GPIO_Output_4", "function_code": 0x06, "bytevalue": 2, "value": 0},
        36: {"name": "GPIO_Input_1", "function_code": 0x06, "bytevalue": 2, "value": 0},
        38: {"name": "GPIO_Input_2", "function_code": 0x06, "bytevalue": 2, "value": 0},
        40: {"name": "GPIO_Input_3", "function_code": 0x06, "bytevalue": 2, "value": 0},
        42: {"name": "GPIO_Input_4", "function_code": 0x06, "bytevalue": 2, "value": 0},
        44: {"name": "EnableWriteFile", "function_code": 0x06, "bytevalue": 2, "value": 0},
        46: {"name": "EnableReadFile", "function_code": 0x06, "bytevalue": 2, "value": 0},
        48: {"name": "ResetSystem", "function_code": 0x06, "bytevalue": 2, "value": 0},
        104: {"name": "SSID_Slave_Acc", "function_code": [0x04, 0x06], "bytevalue": 32, "value": 0},
        120: {"name": "Password Slave_Acc", "function_code": [0x04, 0x06], "bytevalue": 32, "value": 0},
        136: {"name": "SSID_Client", "function_code": [0x04, 0x06], "bytevalue": 32, "value": 0},
        152: {"name": "PasswordClient", "function_code": [0x04, 0x06], "bytevalue": 32, "value": 0},
        250: {"name": "Type_pattern_Drive_LED", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        252: {"name": "Animation_time_pattern1", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        254: {"name": "Animation_time_pattern2", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        256: {"name": "Animation_time_pattern3", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        258: {"name": "Animation_time_pattern4", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        260: {"name": "Animation_time_pattern5", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        262: {"name": "FrequencyDrive", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        264: {"name": "Pattern_1_Color", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        268: {"name": "Pattern_1_Delay", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        270: {"name": "Pattern_2_Color_step1", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        274: {"name": "Pattern_2_Delay_step1", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        276: {"name": "Pattern_2_Color_step2", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        280: {"name": "Pattern_2_Delay_step2", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        500: {"name": "Type_pattern_Drive_buzzer", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        502: {"name": "sound_time_pattern1", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        504: {"name": "sound_time_pattern2", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        506: {"name": "sound_time_pattern3", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        508: {"name": "sound_time_pattern4", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        510: {"name": "sound_time_pattern5", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        600: {"name": "status_camera", "function_code": 0x04, "bytevalue": 2, "value": 0},
        602: {"name": "Camera_LastCode", "function_code": 0x04, "bytevalue": 2, "value": 0},
        604: {"name": "Camera_Alive", "function_code": 0x04, "bytevalue": 2, "value": 0},
        606: {"name": "Camera_Command", "function_code": 0x06, "bytevalue": 2, "value": 0},
        608: {"name": "Camera_Event", "function_code": 0x04, "bytevalue": 2, "value": 0},
        764: {"name": "Rawloadcell", "function_code": 0x04, "bytevalue": 8, "value": 0},
        768: {"name": "Weight_Scaling", "function_code": 0x04, "bytevalue": 8, "value": 0},
        772: {"name": "iq2_offset_loadcell", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        776: {"name": "iq3_slope_loadcell", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        780: {"name": "RawValueOffsetZero", "function_code": 0x06, "bytevalue": 2, "value": 0},
        784: {"name": "SetWeightperdevice", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        788: {"name": "Set_Zero", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        900: {"name": "StatusReadRawLoadcell", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0},
        901: {"name": "StatusReadLoadcell", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0},
        902: {"name": "StatusReadStatus", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0},
        903: {"name": "StatusReadCamera", "function_code": [0x04], "bytevalue": 1, "value": 0}

    }

    def __init__(self):
        self.connect_status = {}
        pass

    def read_camera_all(self, cabinet_id, slave_id):
        """
        อ่าน Camera registers 600-608
        """
        # --- แก้ไขจุดที่ 1: เปลี่ยน size เป็น 5 (10 bytes) เพื่อให้อ่านครบทั้งชุด ---
        self.ReadRtupacket(
            cabinet_id=cabinet_id,
            valueid=slave_id,
            address=600,
            size=5,  # 600,602,604,606,608
            cmd_name="camera"
        )

        # ถ้าอ่านสำเร็จ (ตรวจสอบ flag ที่ตั้งใน check_crc_recive)
        if self.registers[903]["value"] == 1:
            return {
                "status_camera": self.registers[600]["value"],
                "last_code": self.registers[602]["value"],
                "alive": self.registers[604]["value"],
                "event": self.registers[608]["value"],
            }
        else:
            print(f"Read Camera Failed: ID {slave_id}")

        return None

    def find_usb_devices(self, keywords):
        results = {kw: [] for kw in keywords}
        for port in list_ports.comports():
            desc = port.description
            for kw in keywords:
                if kw in desc:
                    results[kw].append(port.device)
        return results

    def connectbox(self):
        usb_keywords = [
            "USB-Enhanced-SERIAL-A CH344",
            "USB-Enhanced-SERIAL-B CH344",
            "USB-Enhanced-SERIAL-C CH344",
            "USB-Enhanced-SERIAL-D CH344",
            "USB Serial Port",
            "USB-SERIAL CH340",
        ]
        devices = self.find_usb_devices(usb_keywords)
        all_ports = [port for ports in devices.values() for port in ports]
        self.instruments.clear()

        for port in all_ports:
            try:
                print(f"Trying to connect {port} ...")
                inst = minimalmodbus.Instrument(port, 1)
                inst.serial.baudrate = 56000
                inst.serial.bytesize = 8
                inst.serial.parity = serial.PARITY_NONE
                inst.serial.stopbits = 1
                inst.serial.timeout = 0.016
                inst.mode = minimalmodbus.MODE_RTU

                self.instruments.append(inst)
                self.connect_status[port] = True
                print(f"[SUCCESS] Connected to {port}")
                self.dataconnect = 1

            except (minimalmodbus.NoResponseError,
                    minimalmodbus.InvalidResponseError,
                    IOError) as e:
                self.connect_status[port] = False
                print(f"[FAILED ] Port {port}: {e}")
                self.dataconnect = 0

        print("=== Connection summary ===")
        for port, ok in self.connect_status.items():
            status = "OK" if ok else "FAIL"
            print(f"{port}: {status}")

    def calculate_crc(self, data):
        crc = 0xFFFF
        for pos in data:
            crc ^= pos
            for _ in range(8):
                if (crc & 1) != 0:
                    crc >>= 1
                    crc ^= 0xA001
                else:
                    crc >>= 1
        return crc

    def append_crc(self, data):
        crc = self.calculate_crc(data)
        data_with_crc = data + crc.to_bytes(2, byteorder='little')
        data_with_crc += b'\x0D\x0A'
        return data_with_crc

    def create_data_multiloadcell(self, data, mode=""):
        if mode == "loadcell":
            return [
                {'id': i, 'weight_mass': 0, 'status': 0}
                for i in data
            ]

    def create_data(self, s, n, mode=""):
        self.datastartint = s
        print(f"self.datastartint: {self.datastartint}")
        if mode == "loadcell":
            return [
                {'id': i, 'weight_mass': 0, 'status': 0}
                for i in range(s, n + 1)
            ]
        elif mode == "oc":
            return [
                {'id': i, 'status': 0}
                for i in range(s, n + 1)
            ]
        elif mode == "zero":
            return [
                {'id': i, 'status': 0}
                for i in range(s, n + 1)
            ]

    def check_crc_recive(self, response, cmd_name=""):
        try:
            # === 1. ป้องกัน Error: Index out of range ===
            # ถ้าข้อมูลว่าง หรือสั้นเกินกว่าจะมี Header ให้จบการทำงานทันที
            if response == b'' or len(response) < 4:
                return

            self.dataread["id"] = response[0]
            if len(response) > 0:
                self.dataread["status"] = "1"

            # ตัด CRC และ \r\n ออกเพื่อเช็คความถูกต้อง
            data_without_crc = response[:-4]

            # เช็คความยาวอีกครั้งก่อนเข้าถึง index [2]
            if len(data_without_crc) < 3:
                return

            lendata = int(data_without_crc[2])
            command_open_lights_with_crc = self.append_crc(data_without_crc)

            self.dataread["cabinet_id"] = (self.dataread["id"] - 1) // self.cabinetflax + 1

            # ตรวจสอบว่า CRC ถูกต้องหรือไม่
            if command_open_lights_with_crc == response:
                self.dataread["id"] = data_without_crc[0]

                # --- กรณีข้อมูลยาว 22 bytes (Loadcell ชุดใหญ่) ---
                if lendata == 22:
                    rawloadcell = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (
                            data_without_crc[5] << 8) | data_without_crc[6]
                    if rawloadcell & (1 << 31):
                        rawloadcell -= (1 << 32)
                    WeightScaling = (data_without_crc[7] << 24) | (data_without_crc[8] << 16) | (
                            data_without_crc[9] << 8) | data_without_crc[10]
                    data = (data_without_crc[11] << 24) | (data_without_crc[12] << 16) | (
                            data_without_crc[13] << 8) | data_without_crc[14]
                    if data & (1 << 31):
                        data -= (1 << 32)
                    iq2_offset_loadcell = data
                    iq4_slop_loadcell = (data_without_crc[15] << 24) | (data_without_crc[16] << 16) | (
                            data_without_crc[17] << 8) | data_without_crc[18]
                    RawValueOffsetZero = (data_without_crc[19] << 24) | (data_without_crc[20] << 16) | (
                            data_without_crc[21] << 8) | data_without_crc[22]
                    SetWeightperdevice = (data_without_crc[23] << 8) | data_without_crc[24]

                    self.registers[764]["value"] = rawloadcell
                    self.registers[768]["value"] = WeightScaling
                    self.registers[772]["value"] = iq2_offset_loadcell / 10000
                    self.registers[776]["value"] = iq4_slop_loadcell / 1000000
                    self.registers[780]["value"] = RawValueOffsetZero
                    self.registers[784]["value"] = SetWeightperdevice

                    if cmd_name == "getrawvalueloadcell":
                        self.registers[900]["value"] = 1

                # --- กรณีข้อมูลยาว 8 bytes ---
                elif lendata == 8:
                    idx = data_without_crc[0] - self.datastartint
                    # เพิ่ม Check Bounds เพื่อความปลอดภัย
                    if 0 <= idx < len(self.dataallloadcell):
                        self.dataallloadcell[idx]['weight_mass'] = (data_without_crc[5] << 24) | \
                                                                   (data_without_crc[6] << 16) | \
                                                                   (data_without_crc[7] << 8) | \
                                                                   data_without_crc[8]
                        self.dataallloadcell[idx]['status'] = 1

                    if data_without_crc[0] < len(self.datamultiloadcell):
                        self.datamultiloadcell[data_without_crc[0]]['weight_mass'] = (data_without_crc[5] << 24) | \
                                                                                     (data_without_crc[6] << 16) | \
                                                                                     (data_without_crc[7] << 8) | \
                                                                                     data_without_crc[8]
                        self.datamultiloadcell[data_without_crc[0]]['status'] = 1

                # --- กรณีข้อมูลยาว 12 bytes (Status รวม) ---
                elif lendata == 12:
                    self.dataread["weight_mass"] = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (
                            data_without_crc[7] << 8) | data_without_crc[8]
                    self.dataread["status_door_lock"] = (data_without_crc[9] << 8) | data_without_crc[10]
                    self.dataread["status_charger"] = (data_without_crc[11] << 8) | data_without_crc[12]
                    self.dataread["number_device"] = (data_without_crc[13] << 8) | data_without_crc[14]

                    if cmd_name == "loadcell":
                        self.registers[901]["value"] = 1
                    elif cmd_name == "status":
                        self.registers[902]["value"] = 1

                # --- กรณีข้อมูลยาว 10 bytes (Camera All 600-608) ---
                elif lendata == 10:
                    reg600 = (data_without_crc[3] << 8) | data_without_crc[4]
                    reg602 = (data_without_crc[5] << 8) | data_without_crc[6]
                    reg604 = (data_without_crc[7] << 8) | data_without_crc[8]
                    reg606 = (data_without_crc[9] << 8) | data_without_crc[10]
                    reg608 = (data_without_crc[11] << 8) | data_without_crc[12]

                    print(f"DEBUG CAM UPDATE: 600={reg600}, 602={reg602}, 604={reg604}, 606={reg606}, 608={reg608}")

                    self.registers[600]["value"] = reg600
                    self.registers[602]["value"] = reg602
                    self.registers[604]["value"] = reg604
                    self.registers[606]["value"] = reg606
                    self.registers[608]["value"] = reg608

                    self.dataread["status_camera"] = reg600
                    self.registers[903]["value"] = 1

                # --- กรณีข้อมูลยาว 2 bytes (อ่าน Register เดี่ยว) ---
                elif lendata == 2:
                    data = (data_without_crc[3] << 8) | data_without_crc[4]

                    # อัปเดตค่าลงใน registers ตาม iddataread ที่จำไว้ตอนส่ง
                    if self.iddataread in self.registers:
                        self.registers[self.iddataread]["value"] = data

                    self.dataread["data"] = data

                    # ==== DEBUG CAMERA EVENT (608) ====
                    if self.iddataread == 608:
                        print(f"!!! DEBUG: Received Reg 608 Value = {data} !!!")

                    # ==== CAMERA SINGLE READ LOGIC ====
                    # เพิ่ม 606 ใน list เพื่อความครบถ้วน
                    if self.iddataread in [600, 602, 604, 606, 608]:
                        if self.iddataread == 600:
                            self.dataread["status_camera"] = data

                        # แจ้งเตือนว่ามีข้อมูลกล้องอัปเดต (Status 903)
                        self.registers[903]["value"] = 1

                # --- กรณีข้อมูลยาว 4 bytes (Write Response หรือข้อมูล 32 bit) ---
                elif lendata == 4:
                    data = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (data_without_crc[5] << 8) | \
                           data_without_crc[6]
                    if self.iddataread in self.registers:
                        self.registers[self.iddataread]["value"] = data

                    # === 2. เพิ่มการอัปเดต Status สำหรับ Camera กรณีข้อมูลมาเป็น 4 bytes ===
                    if self.iddataread in [600, 602, 604, 606, 608]:
                        self.registers[903]["value"] = 1

                # --- กรณีไม่มี Data (String หรืออื่นๆ) ---
                elif lendata == 0:
                    self.dataread["data"] = data_without_crc[7:].decode('utf-8')

        except Exception as e:
            print(f"CRC Check Error: {e}")
            pass

    def checkboxnumber(self, num):
        for r in ranges:
            start = int(r['startid'])
            end = int(r['endid'])
            if start <= num <= end:
                return int(r['id'])
        return None

    def ReadRtupacket(self, cabinet_id, valueid, address=0, size=1, cmd_name=""):
        try:
            self.registers[900]["value"] = 0
            self.registers[901]["value"] = 0
            self.registers[902]["value"] = 0
            self.registers[903]["value"] = 0
            self.dataread["status"] = "0"

            indexdata = self.checkboxnumber(valueid)
            if indexdata is None:
                print(f"Error: Slave ID {valueid} not found in range CSV")
                return

            self.instruments[indexdata].serial.flushInput()
            self.dataread["cabinet_id"] = (valueid - 1) // self.cabinetflax + 1

            if (self.dataread["cabinet_id"] == cabinet_id):

                self.iddataread = address
                id = int(valueid) & 0xFF

                high_byte_startadress = (address >> 8) & 0xFF
                low_byte_startadress = address & 0xFF

                high_byte_size = (size >> 8) & 0xFF
                low_byte_size = size & 0xFF

                command_open_lights = bytes(
                    [id, 0x04, high_byte_startadress, low_byte_startadress, high_byte_size, low_byte_size])
                command_open_lights_with_crc = self.append_crc(command_open_lights)

                self.instruments[indexdata].serial.write(command_open_lights_with_crc)
                self.instruments[indexdata].serial.flushInput()

                # ================== จุดที่แก้ไข ==================
                if cmd_name == "camera":
                    # ถ้าเป็นกล้อง คำนวณขนาดเป๊ะๆ (Header 3 + ByteCount 1 + Data(size*2) + CRC 2 = 5 + size*2)
                    # กรณี size=5 (อ่าน 5 register) จะได้ 15 bytes พอดี
                    expected_len = 5 + (size * 2) + 2
                    response = self.instruments[indexdata].serial.read(expected_len)
                else:
                    # ถ้าไม่ใช่กล้อง ใช้ 30 เหมือนเดิม (ตามที่ต้องการ)
                    response = self.instruments[indexdata].serial.read(30)
                # ===============================================

                self.check_crc_recive(response, cmd_name)
            else:
                self.instruments[indexdata].serial.flushInput()
                self.dataread["cabinet_id"] = 0
                self.dataread["id"] = 0
                self.dataread["status"] = "0"

        except Exception as e:
            print(f"ReadRtupacket Error: {e}")
            # === [ส่วนที่เพิ่มใหม่] ถ้าอ่านไม่ได้ ให้เคลียร์ค่าทิ้งทันที ===
            # ถ้าเป็นการอ่านค่ากล้อง (600-608) แล้ว Error ให้ปรับเป็น 0
            if address in [600, 602, 604, 606, 608] or cmd_name == "camera":
                print("Read Failed -> Resetting Camera Registers to 0")
                if 600 in self.registers: self.registers[600]["value"] = 0
                if 602 in self.registers: self.registers[602]["value"] = 0
                if 604 in self.registers: self.registers[604]["value"] = 0
                if 606 in self.registers: self.registers[606]["value"] = 0
                if 608 in self.registers: self.registers[608]["value"] = 0
                self.dataread["status_camera"] = 0

            # ถ้าเป็นการอ่านค่า Status อื่นๆ ก็ควรเคลียร์ด้วย (Optional)
            self.dataread["status"] = "0"
            pass

    def SendRtu(self, cabinet_id, valueid, register, data, bytecount, mode=""):
        try:
            # --- แก้ไขจุดที่ 2: อัปเดต self.iddataread ให้ตรงกับ Register ที่เรากำลังเขียน ---
            # ป้องกันไม่ให้ Response ของการ Write ไปทับข้อมูลผิดช่อง (เช่น เขียน 606 แต่ไปอัปเดต 600)
            self.iddataread = register
            # ---------------------------------------------------------------

            self.dataread["cabinet_id"] = 0
            self.dataread["id"] = 0
            self.dataread["status"] = "0"
            self.dataread["cabinet_id"] = (valueid - 1) // self.cabinetflax + 1

            indexdata = 0
            if valueid != 254:
                indexdata = self.checkboxnumber(int(valueid))

            if (self.dataread["cabinet_id"] == cabinet_id):
                id = valueid & 0xFF
                high_byte_register = (register >> 8) & 0xFF
                low_byte_register = register & 0xFF

                if bytecount == 2:
                    high_byte_data = (data >> 8) & 0xFF
                    low_byte_data = data & 0xFF
                    command_open_lights = bytes(
                        [id, 0x06, high_byte_register, low_byte_register, high_byte_data, low_byte_data])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)

                    if valueid == 254:
                        for i in range(0, 4):
                            self.instruments[i].serial.write(command_open_lights_with_crc)
                    else:
                        self.instruments[indexdata].serial.write(command_open_lights_with_crc)

                elif bytecount == 4:
                    if data < 0:
                        four_bytes = struct.pack('>i', data)
                    else:
                        four_bytes = struct.pack('>I', data)

                    command_open_lights = bytes(
                        [id, 0x10, high_byte_register, low_byte_register, 0x00, 0x02, 0x04, four_bytes[0],
                         four_bytes[1], four_bytes[2], four_bytes[3]])

                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    if valueid == 254:
                        for i in range(0, 4):
                            self.instruments[i].serial.write(command_open_lights_with_crc)
                    else:
                        self.instruments[indexdata].serial.write(command_open_lights_with_crc)

                elif bytecount == 16:
                    datalen = len(data)
                    command_open_lights = bytes([id, 0x10, high_byte_register, low_byte_register, 0x00, 0x01, datalen])
                    ascii_data = [ord(c) for c in data]
                    for i in ascii_data:
                        command_open_lights += bytes([i])

                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    if valueid == 254:
                        for i in range(0, 4):
                            self.instruments[i].serial.write(command_open_lights_with_crc)
                    else:
                        self.instruments[indexdata].serial.write(command_open_lights_with_crc)

                if bytecount != 16 and valueid != 254:
                    response = self.instruments[indexdata].serial.read(30)

                    if mode == "OC" or mode == "zero":
                        target_id = response[0]
                        for item in self.dataalloczero:
                            if item["id"] == target_id:
                                item["status"] = 1
                                break

                    elif mode == "LED":
                        target_id = response[0]
                        for item in self.datastLED:
                            if item["id"] == target_id:
                                item["status"] = 1
                                break

                    self.check_crc_recive(response)
        except Exception as e:
            print(f"error SendRtu: {e}")

    def add_to_jsonload(self, cabinet_id, locker_id, status_door_lock, light_status, loadcell_value, status_camera):
        new_item = {
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "status_door_lock": status_door_lock,
            "light_status": light_status,
            "loadcell_value": loadcell_value,
            "status_camera": status_camera
        }
        self.json_data.append(new_item)

    def add_to_json(self, new_id, new_status):
        new_item = {
            "id": new_id,
            "status": new_status
        }
        self.json_data.append(new_item)

    def send_command_to_open_lights(self, cbn, id, r, g, b):
        dataR = r
        dataG = g
        dataB = b
        data = dataR
        data = (data << 8) | dataG
        data = (data << 8) | dataB
        self.SendRtu(cbn, id, 264, data, 4, "LED")

    def send_command_to_open_lights_sigle(self, cbn, id, r, g, b):
        dataR = r
        dataG = g
        dataB = b
        data = dataR
        data = (data << 8) | dataG
        data = (data << 8) | dataB
        self.SendRtu(cbn, id, 264, data, 4, )


    def send_camera_command(self, cabinet_id, locker_id, command):
        """
        ส่งคำสั่ง Reset (1) หรือ Delete (2) ไปที่ Register 606
        และรอตรวจสอบผลลัพธ์ที่ Register 608
        """
        try:
            print(f"=== SEND CAMERA COMMAND: {command} ===")

            # 1. เคลียร์ค่าผลลัพธ์เก่าใน Memory (Register 608)
            if 608 in self.registers:
                self.registers[608]["value"] = 0

            # 2. ส่งคำสั่งไปที่ Register 606
            print(f"Sending Command {command} to Reg 606...")
            self.SendRtu(cabinet_id, locker_id, 606, command, 2)

            # === จุดแก้ไข: ตั้งค่าเวลาการรอตามประเภทคำสั่ง ===
            if command == 1:
                timeout_limit = 5.0
            else:
                timeout_limit = 3.0

            start_time = time.time()

            while time.time() - start_time < timeout_limit:

                self.ReadRtupacket(
                    cabinet_id=cabinet_id,
                    valueid=locker_id,
                    address=608,
                    size=1,
                    cmd_name="camera_event"
                )

                current_value = self.registers[608]["value"]

                if current_value in (1, 2):
                    #print(f"SUCCESS: Camera responded {current_value} (Command {command})")
                    return 1

                time.sleep(0.1)

            print(f"TIMEOUT: Camera did not respond with 1 within {timeout_limit}s")
            return 0

        except Exception as e:
            print(f"Camera command error: {e}")
            return 0

    def read_camera_status(self, cabinet_id, locker_id):
        self.ReadRtupacket(
            cabinet_id=cabinet_id,
            valueid=locker_id,
            address=600,
            size=5,
            cmd_name="camera"
        )
        if self.registers[903]["value"] == 1:
            return self.registers[600]["value"]
        return -1

    def pingcabinet(self, id, mode):
        try:
            print(mode)
            self.json_data = []

            if mode == "ping":
                for i in range(1, 101):
                    indexdata = self.checkboxnumber(i)
                    if indexdata == None:
                        indexdata = 0

                    command_open_lights = bytes([i, 0x04, 0x00, 0x00, 0x00, 0x01])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instruments[indexdata].serial.write(command_open_lights_with_crc)
                    response = self.instruments[indexdata].serial.read(20)
                    if response != b'':
                        data_without_crc = response[:-4]
                        command_open_lights_with_crc = self.append_crc(data_without_crc)
                        if command_open_lights_with_crc == response:
                            self.add_to_json(i, 1)
        except Exception as e:
            print(f"pingall:{e}")