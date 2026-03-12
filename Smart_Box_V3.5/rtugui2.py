import random
import time
from operator import index

import minimalmodbus
import serial
import struct
import json
from serial.tools import list_ports
import csv

with open('databroading.csv', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    # print("Fields:", reader.fieldnames)
    ranges = list(reader)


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
        764: {"name": "Rawloadcell", "function_code": 0x04, "bytevalue": 8, "value": 0},
        768: {"name": "Weight_Scaling", "function_code": 0x04, "bytevalue": 8, "value": 0},
        772: {"name": "iq2_offset_loadcell", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        776: {"name": "iq3_slope_loadcell", "function_code": [0x04, 0x06], "bytevalue": 8, "value": 0},
        780: {"name": "RawValueOffsetZero", "function_code": 0x06, "bytevalue": 2, "value": 0},
        784: {"name": "SetWeightperdevice", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        788: {"name": "Set_Zero", "function_code": [0x04, 0x06], "bytevalue": 2, "value": 0},
        900: {"name": "StatusReadRawLoadcell", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0},
        901: {"name": "StatusReadLoadcell", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0},
        902: {"name": "StatusReadStatus", "function_code": [0x04, 0x06], "bytevalue": 1, "value": 0}
    }

    def __init__(self):

        self.connect_status = {}
        pass

    def find_usb_devices(self, keywords):
        results = {kw: [] for kw in keywords}
        for port in list_ports.comports():
            desc = port.description  # เช่น "USB-Enhanced-SERIAL-A CH344 (COM32)"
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
        # หา ports ตามคำที่ระบุ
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

                # เก็บ inst ลงลิสต์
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

        # สรุปผล
        print("=== Connection summary ===")
        for port, ok in self.connect_status.items():
            status = "OK" if ok else "FAIL"
            print(f"{port}: {status}")

        # print(num)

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
        if mode == "loadcellmulti":
            return [
                {'id': i, 'weight_mass': 0, 'status': 0}
                for i in sorted(data)
            ]

    def create_data(self, s, n, mode=""):
        self.datastartint = s
        # print(f"self.datastartint: {self.datastartint}")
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
            # ถ้า response เป็น empty หรือสั้นเกินไป → status = 0
            if not response or len(response) < 5:
                self.dataread["status"] = "0"
                return

            data_without_crc = response[:-4]
            command_with_crc = self.append_crc(data_without_crc)

            # ✅ ตรวจ CRC ก่อน
            if command_with_crc != response:
                print(f"CRC mismatch! Expected: {command_with_crc}, Got: {response}")
                self.dataread["status"] = "0"
                return

            # ✅ ถึงตรงนี้ frame ถูกต้อง → ตั้ง status = 1
            self.dataread["status"] = "1"
            self.dataread["id"] = response[0]
            self.dataread["cabinet_id"] = (self.dataread["id"] - 1) // self.cabinetflax + 1
            lendata = int(data_without_crc[2])

            # --- Parsing payload เหมือนเดิม ---
            if lendata == 22:
                rawloadcell = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (data_without_crc[5] << 8) | \
                              data_without_crc[6]
                if rawloadcell & (1 << 31):
                    rawloadcell -= (1 << 32)
                WeightScaling = (data_without_crc[7] << 24) | (data_without_crc[8] << 16) | (data_without_crc[9] << 8) | \
                                data_without_crc[10]
                data = (data_without_crc[11] << 24) | (data_without_crc[12] << 16) | (data_without_crc[13] << 8) | \
                       data_without_crc[14]
                if data & (1 << 31):
                    data -= (1 << 32)
                iq2_offset_loadcell = data
                iq4_slop_loadcell = (data_without_crc[15] << 24) | (data_without_crc[16] << 16) | (data_without_crc[17] << 8) | data_without_crc[18]
                RawValueOffsetZero = (data_without_crc[19] << 24) | (data_without_crc[20] << 16) | (data_without_crc[21] << 8) | data_without_crc[22]
                SetWeightperdevice = (data_without_crc[23] << 8) | data_without_crc[24]

                self.registers[764]["value"] = rawloadcell
                self.registers[768]["value"] = WeightScaling
                self.registers[772]["value"] = iq2_offset_loadcell / 10000
                self.registers[776]["value"] = iq4_slop_loadcell / 1000000
                self.registers[780]["value"] = RawValueOffsetZero
                self.registers[784]["value"] = SetWeightperdevice

                if cmd_name == "getrawvalueloadcell":
                    self.registers[900]["value"] = 1

            elif lendata == 8:
                if(cmd_name == "loadcellmulti"):

                    # print("Received data_without_crc:")
                    # print("  raw int :", list(data_without_crc))
                    # print("  raw hex :", " ".join(f"{b:02X}" for b in data_without_crc))

                    loadcell_id = data_without_crc[0]
                    weight_value = ((data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8])

                    for idx, cell in enumerate(self.datamultiloadcell):
                        if cell['id'] == loadcell_id:
                            self.datamultiloadcell[idx]['weight_mass'] = weight_value
                            self.datamultiloadcell[idx]['status'] = 1
                            break
                else:
                    self.dataallloadcell[data_without_crc[0] - self.datastartint]['weight_mass'] = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8]
                    self.dataallloadcell[data_without_crc[0] - self.datastartint]['status'] = 1

            elif lendata == 12:
                self.dataread["weight_mass"] = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8]
                self.dataread["status_door_lock"] = (data_without_crc[9] << 8) | data_without_crc[10]
                self.dataread["status_charger"] = (data_without_crc[11] << 8) | data_without_crc[12]
                self.dataread["number_device"] = (data_without_crc[13] << 8) | data_without_crc[14]

                if cmd_name == "loadcell":
                    self.registers[901]["value"] = 1
                elif cmd_name == "status":
                    self.registers[902]["value"] = 1

            elif lendata == 2:
                data = (data_without_crc[3] << 8) | data_without_crc[4]
                self.registers[self.iddataread]["value"] = data
                self.dataread["data"] = data

            elif lendata == 4:
                data = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (data_without_crc[5] << 8) | data_without_crc[6]
                self.registers[self.iddataread]["value"] = data

            elif lendata == 0:
                self.dataread["data"] = data_without_crc[7:].decode('utf-8')

        except Exception as e:
            pass

    def checkboxnumber(self, num):
        for r in ranges:
            # Now these keys must exist
            start = int(r['startid'])
            end = int(r['endid'])
            if start <= num <= end:
                return int(r['id'])
        return None

    def ReadRtupacket(self, cabinet_id, valueid, address=0, size=1, cmd_name=""):
        """
        อ่าน RTU register แบบเสถียร
        รองรับ valueid แบบเดิม แต่ปรับให้ loop dynamic ถ้าเรียกหลายตัว
        """
        try:
            # Reset registers & status
            for reg in [900, 901, 902]:
                self.registers[reg]["value"] = 0
            self.dataread["status"] = "0"

            # ถ้า valueid เป็น int, แปลงเป็น list 1 ตัว
            if isinstance(valueid, int):
                valueid_list = [valueid]
            else:
                valueid_list = list(valueid)  # ถ้าเป็น list หรือ range

            # Flush input แค่ครั้งเดียวก่อน batch
            indexdata = self.checkboxnumber(valueid_list[0])
            instrument = self.instruments[indexdata]
            instrument.serial.flushInput()

            for vid in valueid_list:
                self.dataread["cabinet_id"] = (vid - 1) // self.cabinetflax + 1
                if self.dataread["cabinet_id"] != cabinet_id:
                    self.dataread.update({"cabinet_id": 0, "id": 0, "status": "0"})
                    continue

                self.iddataread = address
                id_byte = int(vid) & 0xFF

                # แยก high/low byte ของ address และ size
                high_byte_start = (address >> 8) & 0xFF
                low_byte_start = address & 0xFF
                high_byte_size = (size >> 8) & 0xFF
                low_byte_size = size & 0xFF

                # สร้างคำสั่ง Modbus RTU
                command = bytes([id_byte, 0x04, high_byte_start, low_byte_start, high_byte_size, low_byte_size])
                command_crc = self.append_crc(command)

                print(f"[Send] ValueID {vid}: {command_crc.hex().upper()}")

                # ส่งคำสั่ง
                instrument.serial.write(command_crc)

                # รอ RTU ตอบ (35-40ms สำหรับ baudrate 56000)
                time.sleep(0.045)

                # อ่านข้อมูลพร้อม retry 2 รอบ
                response = b''
                for attempt in range(2):
                    waiting = instrument.serial.in_waiting
                    if waiting > 0:
                        response += instrument.serial.read(waiting)
                    if len(response) >= size * 2 + 5:  # ตรวจความยาวขั้นต่ำ
                        break

                # Debug print
                if response:
                    print(f"[Recv] ValueID {vid} ({len(response)} bytes): {response.hex().upper()}")
                else:
                    print(f"[Recv] ValueID {vid}: No response")

                if response == b'' or len(response) < 5:
                    self.dataread["status"] = "0"
                    continue

                # ตรวจ CRC และเก็บค่า
                self.check_crc_recive(response, cmd_name)

        except Exception as e:
            pass

    def SendRtu(self, cabinet_id, valueid, register, data, bytecount, mode=""):
        try:

            self.dataread["cabinet_id"] = 0
            self.dataread["id"] = 0
            self.dataread["status"] = "0"
            self.dataread["cabinet_id"] = (valueid - 1) // self.cabinetflax + 1
            # print(valueid)

            if valueid != 254:
                indexdata = self.checkboxnumber(int(valueid))

            if (self.dataread["cabinet_id"] == cabinet_id):
                id = valueid & 0xFF
                high_byte_register = (register >> 8) & 0xFF
                low_byte_register = register & 0xFF
                # print(f"bytecount:{bytecount}")

                if bytecount == 2:

                    high_byte_data = (data >> 8) & 0xFF
                    low_byte_data = data & 0xFF
                    command_open_lights = bytes(
                        [id, 0x06, high_byte_register, low_byte_register, high_byte_data, low_byte_data])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    # print(command_open_lights_with_crc)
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
                    ascii_data = [ord(c) for c in data]  # Convert string to ASCII values
                    for i in ascii_data:
                        command_open_lights += bytes([i])  # Convert each integer to byte and concatenate

                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    if valueid == 254:
                        for i in range(0, 4):
                            self.instruments[i].serial.write(command_open_lights_with_crc)
                    else:
                        self.instruments[indexdata].serial.write(command_open_lights_with_crc)

                if bytecount != 16 and valueid != 254:

                    # time.sleep(0.017)
                    response = self.instruments[indexdata].serial.read(30)
                    # print(f"data : {response}")
                    # print(mode)

                    if mode == "OC" or mode == "zero":
                        target_id = response[0]
                        for item in self.dataalloczero:
                            if item["id"] == target_id:
                                item["status"] = 1
                                break

                        # self.dataalloczero[response[0]-1]["status"] = 1
                    elif mode == "LED":
                        target_id = response[0]
                        for item in self.datastLED:
                            if item["id"] == target_id:
                                item["status"] = 1
                                break

                    self.check_crc_recive(response)
        #
        except Exception as e:
            print(f"eror SendRtu: {e}")
        #     pass

    def add_to_jsonload(self, cabinet_id, locker_id, status_door_lock, light_status, loadcell_value):

        new_item = {
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "status_door_lock": status_door_lock,
            "light_status": light_status,
            "loadcell_value": loadcell_value
        }
        self.json_data.append(new_item)  # เพิ่ม dict ใหม่ลงใน list

    def add_to_json(self, new_id, new_status):
        new_item = {
            "id": new_id,
            "status": new_status
        }
        self.json_data.append(new_item)  # เพิ่ม dict ใหม่ลงใน list
        # print(json.dumps(self.json_data, indent=4))

    def send_command_to_open_lights(self, cbn, id, r, g, b):
        dataR = r
        dataG = g
        dataB = b

        data = dataR
        data = (data << 8) | dataG
        data = (data << 8) | dataB

        # print("Data: ")
        # for x in data:
        #     print(x)

        self.SendRtu(cbn, id, 264, data, 4, "LED")

    def send_command_to_open_lights_sigle(self, cbn, id, r, g, b):
        dataR = r
        dataG = g
        dataB = b

        data = dataR
        data = (data << 8) | dataG
        data = (data << 8) | dataB

        self.SendRtu(cbn, id, 264, data, 4, )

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

                # print(self.json_data)
            # if mode == "load":
            #     for i in range(index,index+32):
            #         command_open_lights = bytes([i, 0x04 ,0x00 ,0x00 ,0x00 ,0x04])
            #         command_open_lights_with_crc = self.append_crc(command_open_lights)
            #         self.instrument.serial.write(command_open_lights_with_crc)
            #         time.sleep(0.05)
            #         response = self.instrument.serial.read(128)
            #         if response != b'':
            #             #print(response)
            #             data_without_crc = response[:-4]
            #             command_open_lights_with_crc = self.append_crc(data_without_crc)
            #             if command_open_lights_with_crc  == response:
            #
            #                 weight_mass = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8]
            #                 status_door_lock = (data_without_crc[9] << 8) | data_without_crc[10]
            #                 # status_charger = (data_without_crc[11] << 8) | data_without_crc[12]
            #                 # number_device = (data_without_crc[13] << 8) | data_without_crc[14]
            #
            #                 # print(weight_mass,status_door_lock,status_charger,number_device)
            #                 cabin = (i - 1) // 32 + 1
            #
            #                 self.add_to_jsonload(cabin,i,status_door_lock,0,weight_mass)
            #
            #                 command_open_lights = bytes([i, 0x04, 0x01, 0x08, 0x00, 0x02])
            #                 command_open_lights_with_crc = self.append_crc(command_open_lights)
            #                 self.instrument.serial.write(command_open_lights_with_crc)
            #                 time.sleep(0.05)
            #                 response = self.instrument.serial.read(64)
            #
            #                 data_without_crc = response[:-4]
            #                 command_open_lights_with_crc = self.append_crc(data_without_crc)
            #                 if command_open_lights_with_crc == response:
            #                     data = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (
            #                                 data_without_crc[5] << 8) | data_without_crc[6]
            #
            #                     byte_array = data.to_bytes(4, byteorder='big')
            #                     # print(byte_array)
            #                     statusled = 0
            #                     if byte_array[0] > 0 or byte_array[1] > 0 or byte_array[2] > 0:
            #                         statusled = 1
            #                     # print(self.json_data)
            #                     for locker in self.json_data:
            #                         if locker['locker_id'] == i:
            #                             locker['light_status'] = statusled
            #                             break
        #
        except Exception as e:
            print(f"pingall:{e}")

# rtu = apibox()
# rtu.connectbox()


# rtu.send_command_to_open_lights_sigle(1, 254, 255, 0, 0)


# data = 1

# rtu.SendRtu(1, 254, 24, 0, 2)
# rtu.send_command_to_open_lights_sigle(1, 254, 255, 0, 0)
# rtu.SendRtu(1, 254, 24, 0, 2)
# rtu.SendRtu(1, 254, 24, 0, 2)

# rtu.SendRtu(1, 254, 24, 0, 2)


# rtu.SendRtu(1, 254, 24, 0, 2)
# for i in range(14,66):
#     rtu.SendRtu(1, i, 24, 1, 2)
#     time.sleep(0.1)
#     rtu.SendRtu(1, i, 24, 0, 2)
#     print(i)

# rtu.SendRtu(1, 254, 24, 0, 2)


# while 1:
#     rtu.SendRtu(1, 254, 24, data, 2)
# if data == 1:
#     data = 0
# else:
#     data = 1
# time.sleep(0.1)
#
# r1 = random.randint(0, 255)
# r2 = random.randint(0, 255)
# r3 = random.randint(0, 255)
# #
# rtu.send_command_to_open_lights_sigle(1, 254, r1, r2, r3)
# time.sleep(0.1)
