import time
from operator import index

import minimalmodbus
import serial
import struct
import json
class apibox():
    json_data = []
    iddataread = 0
    versionsf = 1.0
    versionhw= 1.0
    cabinetflax = 255
    dataconnect = 0
    dataread = {
        "cabinet_id": 0,
        "id": 0,
        "weight_mass": 0,
        "status_door_lock": 0,
        "status_charger": 0,
        "number_device": 0,
        "status": "0",
        "data":"",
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
        pass
    def connectbox(self,port):
        # while True:
            try:
                self.instrument = minimalmodbus.Instrument(port, 1)
                self.instrument.serial.baudrate = 9600
                self.instrument.serial.bytesize = 8
                self.instrument.serial.parity = serial.PARITY_NONE
                self.instrument.serial.stopbits = 1  #
                self.instrument.serial.timeout = 0.05
                self.instrument.mode = minimalmodbus.MODE_RTU
                # self.send_command_to_open_lights()
                print(f"Connection BOX Susess")
                self.dataconnect = 1
                # break
            except (minimalmodbus.NoResponseError, minimalmodbus.InvalidResponseError, IOError) as e:
                print(f"Connection BOX failed: {e}")
                self.dataconnect = 0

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


    def append_crc( self,data):
        crc = self.calculate_crc(data)
        data_with_crc = data + crc.to_bytes(2, byteorder='little')
        data_with_crc += b'\x0D\x0A'
        return data_with_crc


    def check_crc_recive(self,response, cmd_name=""):
        try:
            if response != b'':
                # print("DATA NOT EMPTY")
                self.dataread["id"] = response[0]

                if len(response) > 0:
                    self.dataread["status"] = "1"

                data_without_crc = response[:-4]
                lendata = int(data_without_crc[2])
                command_open_lights_with_crc = self.append_crc(data_without_crc)
                cmd = []
                for i in data_without_crc:
                    cmd.append(i)

                self.dataread["cabinet_id"] = (self.dataread["id"] - 1) // self.cabinetflax + 1
                print(f"command_open_lights_with_crc: {command_open_lights_with_crc} | response: {response}")

                if command_open_lights_with_crc == response:
                    print(lendata)
                    if lendata == 22:

                        rawloadcell = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (
                                    data_without_crc[5] << 8) | data_without_crc[6]
                        if rawloadcell & (1 << 31):  # ถ้า bit ที่ 31 เป็น 1
                            rawloadcell -= (1 << 32)
                        WeightScaling = (data_without_crc[7] << 24) | (data_without_crc[8] << 16) | (data_without_crc[9] << 8) | data_without_crc[10]
                        data = (data_without_crc[11] << 24) | (data_without_crc[12] << 16) | (data_without_crc[13] << 8) | data_without_crc[14]
                        if data & (1 << 31):  # ถ้า bit ที่ 31 เป็น 1
                            data -= (1 << 32)  # แปลงให้เป็นค่
                        iq2_offset_loadcell = data
                        iq4_slop_loadcell = (data_without_crc[15] << 24) | (data_without_crc[16] << 16) | (data_without_crc[17] << 8) | data_without_crc[18]
                        RawValueOffsetZero = (data_without_crc[19] << 24) | (data_without_crc[20] << 16) | (data_without_crc[21] << 8) | data_without_crc[22]
                        SetWeightperdevice = (data_without_crc[23] << 8) | data_without_crc[24]


                        self.registers[764]["value"] = rawloadcell
                        self.registers[768]["value"] = WeightScaling
                        self.registers[772]["value"] = iq2_offset_loadcell/10000
                        self.registers[776]["value"] = iq4_slop_loadcell/1000000
                        self.registers[780]["value"] = RawValueOffsetZero
                        self.registers[784]["value"] = SetWeightperdevice

                        if cmd_name == "getrawvalueloadcell":
                            self.registers[900]["value"] =  1

                    if lendata == 12:
                        self.dataread["weight_mass"] = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8]
                        self.dataread["status_door_lock"] = (data_without_crc[9] << 8) | data_without_crc[10]
                        self.dataread["status_charger"]  = (data_without_crc[11] << 8) | data_without_crc[12]
                        self.dataread["number_device"] = (data_without_crc[13] << 8) | data_without_crc[14]

                        if cmd_name == "loadcell":
                            self.registers[901]["value"] = 1
                        elif cmd_name == "status":
                            self.registers[902]["value"] = 1

                    elif lendata == 2:
                        data = (data_without_crc[3] << 8) | data_without_crc[4]
                        self.registers[self.iddataread]["value"] = data

                    elif lendata == 4:

                        data = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (data_without_crc[5] << 8) | data_without_crc[6]
                        self.registers[self.iddataread]["value"] = data
                    elif lendata == 0:
                        self.dataread["data"] = data_without_crc[7:].decode('utf-8')


        except Exception as e:
            pass

    def ReadRtupacket(self,cabinet_id,valueid,address=0,size=1, cmd_name=""):
        try:
            self.registers[900]["value"] = 0
            self.registers[901]["value"] = 0
            self.registers[902]["value"] = 0
            self.instrument.serial.flushInput()

            self.dataread["cabinet_id"] = (valueid - 1) // self.cabinetflax + 1
            # print(self.dataread["cabinet_id"])
            if (self.dataread["cabinet_id"]==cabinet_id):

                self.dataread["status"] = "0"
                self.iddataread = address
                id = int(valueid) & 0xFF

                # data = self.registers[address]["register"]
                high_byte_startadress = (address >> 8) & 0xFF
                low_byte_startadress = address & 0xFF

                high_byte_size = (size >> 8) & 0xFF
                low_byte_size = size & 0xFF


                command_open_lights = bytes([id, 0x04 ,high_byte_startadress ,low_byte_startadress ,high_byte_size ,low_byte_size])
                command_open_lights_with_crc = self.append_crc(command_open_lights)


                self.instrument.serial.write(command_open_lights_with_crc)
                self.instrument.serial.flushInput()

                # time.sleep(0.1)
                response = self.instrument.serial.read(30)  # อ่านข้อมูลที่ตอบกลับมาขนาดสูงสุด 100 ไบต์
                print(len(response))
                self.check_crc_recive(response, cmd_name)
            else:
                self.instrument.serial.flushInput()

                self.dataread["cabinet_id"] = 0
                self.dataread["id"] = 0
                self.dataread["status"] = "0"

                self.registers[900]["value"] = 0
                self.registers[901]["value"] = 0
                self.registers[902]["value"] = 0

        except Exception as e:
            print(e)
            pass
    def SendRtu(self,cabinet_id,valueid,register,data,bytecount):
        try:
            self.dataread["cabinet_id"] = (valueid - 1) // self.cabinetflax + 1
            if (self.dataread["cabinet_id"]==cabinet_id):

                self.dataread["status"] = "0"
                id = valueid & 0xFF
                high_byte_register = (register >> 8) & 0xFF
                low_byte_register = register & 0xFF


                if bytecount == 2:

                    high_byte_data = (data >> 8) & 0xFF
                    low_byte_data = data & 0xFF

                    command_open_lights = bytes([id, 0x06, high_byte_register, low_byte_register, high_byte_data, low_byte_data])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instrument.serial.write(command_open_lights_with_crc)

                elif bytecount == 4:
                    if data < 0:
                        four_bytes = struct.pack('>i', data)
                    else:
                        four_bytes = struct.pack('>I', data)

                    command_open_lights = bytes([id, 0x10, high_byte_register, low_byte_register, 0x00, 0x02,0x04,four_bytes[0],four_bytes[1],four_bytes[2],four_bytes[3]])

                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instrument.serial.write(command_open_lights_with_crc)

                elif bytecount == 16:
                    datalen = len(data)
                    command_open_lights = bytes([id, 0x10, high_byte_register, low_byte_register, 0x00, 0x01, datalen])
                    ascii_data = [ord(c) for c in data]  # Convert string to ASCII values
                    for i in ascii_data:
                        command_open_lights += bytes([i])  # Convert each integer to byte and concatenate

                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instrument.serial.write(command_open_lights_with_crc)
                if bytecount != 16:
                    time.sleep(0.3)
                    response = self.instrument.serial.read(30)
                    self.check_crc_recive(response)
            else:
                self.dataread["cabinet_id"] = 0
                self.dataread["id"] = 0
                self.dataread["status"] = "0"


        except Exception as e:
            pass


    def add_to_jsonload(self, cabinet_id, locker_id, status_door_lock, light_status, loadcell_value):

        new_item = {
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "status_door_lock": status_door_lock,
            "light_status": light_status,
            "loadcell_value": loadcell_value
        }
        self.json_data.append(new_item)  # เพิ่ม dict ใหม่ลงใน list
        # print(json.dumps(self.json_data, indent=4))  # แสดงข้อมูล JSON ที่อัปเดต



    def add_to_json(self,new_id, new_status):
        new_item = {
            "id": new_id,
            "status": new_status
        }
        self.json_data.append(new_item)  # เพิ่ม dict ใหม่ลงใน list
        # print(json.dumps(self.json_data, indent=4))


    def send_command_to_open_lights(self,cbn, id,r,g,b):
        dataR = r
        dataG = g
        dataB = b

        data = dataR
        data = (data << 8) | dataG
        data = (data << 8) | dataB

        # print("Data: ")
        # for x in data:
        #     print(x)

        self.SendRtu(cbn, id, 264, data, 4)


        # self.SendRtu(id, 104, "test", 16)
    def pingcabinet(self,id,mode):
        try:
            print(mode)
            self.json_data = []

            # print(id)
            if id == 1:
                index = 1
            elif id == 2:
                index = 32
            elif id == 3:
                index = 64
            elif id == 4:
                index = 96
            if mode == "ping":

                for i in range(index,index+32):
                    print(i)
                    command_open_lights = bytes([i, 0x04 ,0x00 ,0x00 ,0x00 ,0x01])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instrument.serial.write(command_open_lights_with_crc)
                    time.sleep(0.01)
                    response = self.instrument.serial.read(20)
                    if response != b'':
                        data_without_crc = response[:-4]
                        command_open_lights_with_crc = self.append_crc(data_without_crc)
                        if command_open_lights_with_crc  == response:
                            self.add_to_json(i,1)

                # print(self.json_data)
            if mode == "load":
                for i in range(index,index+32):
                    command_open_lights = bytes([i, 0x04 ,0x00 ,0x00 ,0x00 ,0x04])
                    command_open_lights_with_crc = self.append_crc(command_open_lights)
                    self.instrument.serial.write(command_open_lights_with_crc)
                    time.sleep(0.05)
                    response = self.instrument.serial.read(128)
                    if response != b'':
                        #print(response)
                        data_without_crc = response[:-4]
                        command_open_lights_with_crc = self.append_crc(data_without_crc)
                        if command_open_lights_with_crc  == response:

                            weight_mass = (data_without_crc[5] << 24) | (data_without_crc[6] << 16) | (data_without_crc[7] << 8) | data_without_crc[8]
                            status_door_lock = (data_without_crc[9] << 8) | data_without_crc[10]
                            # status_charger = (data_without_crc[11] << 8) | data_without_crc[12]
                            # number_device = (data_without_crc[13] << 8) | data_without_crc[14]

                            # print(weight_mass,status_door_lock,status_charger,number_device)
                            cabin = (i - 1) // 32 + 1

                            self.add_to_jsonload(cabin,i,status_door_lock,0,weight_mass)

                            command_open_lights = bytes([i, 0x04, 0x01, 0x08, 0x00, 0x02])
                            command_open_lights_with_crc = self.append_crc(command_open_lights)
                            self.instrument.serial.write(command_open_lights_with_crc)
                            time.sleep(0.05)
                            response = self.instrument.serial.read(64)

                            data_without_crc = response[:-4]
                            command_open_lights_with_crc = self.append_crc(data_without_crc)
                            if command_open_lights_with_crc == response:
                                data = (data_without_crc[3] << 24) | (data_without_crc[4] << 16) | (
                                            data_without_crc[5] << 8) | data_without_crc[6]

                                byte_array = data.to_bytes(4, byteorder='big')
                                # print(byte_array)
                                statusled = 0
                                if byte_array[0] > 0 or byte_array[1] > 0 or byte_array[2] > 0:
                                    statusled = 1
                                # print(self.json_data)
                                for locker in self.json_data:
                                    if locker['locker_id'] == i:
                                        locker['light_status'] = statusled
                                        break

        except Exception as e:
            print(f"pingall:{e}")


rtu = apibox()
rtu.connectbox("COM9")
rtu.ReadRtupacket(1, 2, 104, 16)
time.sleep(0.3)
ssid = rtu.dataread["data"]
print(ssid)
# rtu = apibox()
# rtu.connectbox("COM6")
# while 1:
#     rtu.ReadRtupacket(1, 1, 0, 6, 'status')
#
#     print(
#         "cabinet_id", rtu.dataread["cabinet_id"],
#         "locker_id", rtu.dataread["id"],
#         "status_door_lock", rtu.dataread["status_door_lock"],
#         "loadcell_value", rtu.dataread["weight_mass"],
#         "status", rtu.registers[902]["value"]
#     )
# print('1111')
# time.sleep(0.)