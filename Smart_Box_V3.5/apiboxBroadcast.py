import time
import os
from traceback import print_tb

import serial
from flask import Flask, jsonify, request
from rtugui1 import apibox
# from Rfidclass import  reader_threads, tags_lock, shared_tags, init_readers,datastart
from Rfidclass import RFIDReader

if not (os.path.exists("status_led.txt")):
    with open("status_led.txt", "w", encoding="utf-8") as file:
        file.write("0")
        file.close()

    os.system(f"attrib +h status_led.txt")

app = Flask(__name__)
rtu = apibox()

@app.route('/api/v1/lockers/connect', methods=['POST'])
def get_connect():
    data = request.json
    # port = data.get('port')
    rtu.connectbox()
    response = {
        "status": rtu.dataconnect
    }
    return jsonify(response)


@app.route('/api/v1/lockers/status', methods=['POST'])
def get_locker_status():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    with open("status_led.txt", "r", encoding="utf-8") as file:
        content = file.read()
        status_led = content
        file.close()

    rtu.ReadRtupacket(cabinet_id, locker_id, 0, 6, 'status')

    # comment ส่วนนี้ที่ให้้แสดงใน readstatus
    # try:
    #     rtu.ReadRtupacket(cabinet_id, locker_id, 600, 1, 'status')
    #     rtu.dataread["status_camera"] = rtu.registers[600]["value"]
    #
    # except Exception as e:
    #     print(f"Error reading camera: {e}")
    #     rtu.dataread["status_camera"] = -1  # Error



    # if (rtu.dataread["status_door_lock"] == 0):
    #     rtu.dataread["status_door_lock"] = 1
    # else:
    #     rtu.dataread["status_door_lock"] = 0

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status_door_lock": rtu.dataread["status_door_lock"],
        "light_status": status_led,
        "loadcell_value": rtu.dataread["weight_mass"],
        "status": rtu.registers[902]["value"],
        # comment ส่วนนี้ที่ให้้แสดงใน readstatus
        # "status_camera": rtu.dataread["status_camera"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/loadcell', methods=['POST'])
def get_locker_loadcell():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.ReadRtupacket(cabinet_id, locker_id, 0, 6, "loadcell")

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "loadcell_value": rtu.dataread["weight_mass"],
        "number_device": rtu.dataread["number_device"],
        "status": rtu.registers[901]["value"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/lightcolor', methods=['POST'])
def get_locker_lightcolor():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.ReadRtupacket(1, locker_id,264, 2)
    value = rtu.registers[264]["value"]
    print(value)
    byte_array = value.to_bytes(4, byteorder='big')

    response = {
        "cabinet_id": locker_id,
        "locker_id":cabinet_id,
        "rgbcolor": [byte_array[1], byte_array[2], byte_array[3]]  # Example loadcell value
    }
    return jsonify(response)


@app.route('/api/v1/lockers/version', methods=['POST'])
def get_locker_version():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.ReadRtupacket(cabinet_id, locker_id, 0, 6)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "sw_verion": rtu.versionsf,
        "hw_verion": rtu.versionhw
    }

    return jsonify(response)

# api  แสดงภาพของกล้อง
@app.route('/api/v1/lockers/statuscam', methods=['POST'])
def get_locker_statuscam():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.ReadRtupacket(cabinet_id, locker_id, 0, 6)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status_charger"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/statuscamera', methods=['POST'])
def get_camera_status():

    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')

    try:
        # อ่าน register 600 (1 ตัว)
        rtu.ReadRtupacket(cabinet_id, locker_id, 600, 1, 'camera')

        status_camera = rtu.registers[600]["value"]

    except Exception as e:
        print("Camera read error:", e)
        status_camera = -1

    print("REGISTER 600 =", rtu.registers.get(600))
    return jsonify({
        "cabinet_id": cabinet_id,
        "locker_id": locker_id,
        "status_camera": status_camera
    })

@app.route('/api/v1/lockers/resetref', methods=['POST'])
def reset_camera_ref():

    try:
        data = request.json

        cabinet_id = int(data.get('cabinet_id'))
        locker_id = int(data.get('locker_id'))

        # เรียกฟังก์ชันหลัก
        result = rtu.send_camera_command(
            cabinet_id,
            locker_id,
            1  # RESET_REF
        )

        # บังคับให้เป็น 0 หรือ 1 เท่านั้น
        status_result = 1 if result == 1 else 0

        return jsonify({
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "command": "RESET_REF",
            "status": status_result
        })

    except Exception as e:
        print("ResetRef API error:", e)
        return jsonify({
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "command": "RESET_REF",
            "status": 0
        })

@app.route('/api/v1/lockers/deleteref', methods=['POST'])
def delete_camera_ref():

    try:
        data = request.json

        cabinet_id = int(data.get('cabinet_id'))
        locker_id = int(data.get('locker_id'))

        result = rtu.send_camera_command(
            cabinet_id,
            locker_id,
            2  # DELETE_REF
        )

        status_result = 1 if result == 1 else 0

        return jsonify({
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "command": "DELETE_REF",
            "status": status_result
        })

    except Exception as e:
        print("DeleteRef API error:", e)
        return jsonify({
            "cabinet_id": cabinet_id,
            "locker_id": locker_id,
            "command": "DELETE_REF",
            "status": 0
        })

@app.route('/api/v1/lockers/getrawvalueloadcell', methods=['POST'])
def set_locker_getrawvalueloadcell():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.ReadRtupacket(cabinet_id, locker_id, 764, 11, "getrawvalueloadcell")

    retry_count = 0
    max_retry = 10

    while rtu.registers[900]["value"] == 0 and retry_count <= max_retry:
        rtu.ReadRtupacket(cabinet_id, locker_id, 764, 11, "getrawvalueloadcell")
        retry_count += 1

    if rtu.registers[900]["value"] == 1:
        response = {
            "cabinet_id": rtu.dataread["cabinet_id"],
            "locker_id": rtu.dataread["id"],
            "rawloadcell": rtu.registers[764]["value"],
            "WeightScaling": rtu.registers[768]["value"],
            "slop_loadcell": rtu.registers[776]["value"],
            "offset": rtu.registers[772]["value"],

            "RawValueOffsetZero": rtu.registers[780]["value"],
            "SetWeightperdevice": rtu.registers[784]["value"],
            "status": rtu.registers[900]["value"]
        }

        return jsonify(response)
    else:
        response = {
            "cabinet_id": rtu.dataread["cabinet_id"],
            "locker_id": rtu.dataread["id"],
            "rawloadcell": rtu.registers[764]["value"],
            "WeightScaling": rtu.registers[768]["value"],
            "slop_loadcell": rtu.registers[776]["value"],
            "offset": rtu.registers[772]["value"],

            "RawValueOffsetZero": rtu.registers[780]["value"],
            "SetWeightperdevice": rtu.registers[784]["value"],
            "status": rtu.registers[900]["value"]
        }

        return jsonify(response)


@app.route('/api/v1/lockers/setzero', methods=['POST'])
def set_locker_setzero():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 788, 1, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/setweightperdevice', methods=['POST'])
def set_locker_setweightperdevice():
    data = request.json
    locker_id = data.get('locker_id')
    value = data.get('value')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    # rtu.ReadRtupacket(cabinet_id, locker_id, 0, 6)
    rtu.SendRtu(cabinet_id, locker_id, 784, value, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/calibrationloadcell', methods=['POST'])
def set_locker_calibrationloadcell():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id
    sloop = data.get('sloop')
    offset = data.get('offset')
    s = int(sloop * 1000000)
    off = int(offset * 10000)
    print(s, off)

    rtu.SendRtu(cabinet_id, locker_id, 776, s, 4)
    time.sleep(0.3)
    rtu.SendRtu(cabinet_id, locker_id, 772, off, 4)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/lockeroc', methods=['POST'])
def set_locker_lockeroc():

    data = request.json
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id
    locker_id = data.get('locker_id')
    value = data.get('value')



    rtu.SendRtu(cabinet_id, locker_id, 20, value, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/lightoc', methods=['POST'])
def set_locker_lightoc():
    global status_led
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id
    value = data.get('value')
    color = data.get('color')
    if value == 1:
        os.system(f"attrib -h status_led.txt")
        with open("status_led.txt", "w", encoding="utf-8") as file:
            file.write("1")
            file.close()
        os.system(f"attrib +h status_led.txt")

        rtu.send_command_to_open_lights_sigle(cabinet_id, locker_id, color[0], color[1], color[2])
    else:
        os.system(f"attrib -h status_led.txt")
        with open("status_led.txt", "w", encoding="utf-8") as file:
            file.write("0")
            file.close()
        os.system(f"attrib +h status_led.txt")

        rtu.send_command_to_open_lights_sigle(cabinet_id, locker_id, 0, 0, 0)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]

    }
    # print(response)
    return jsonify(response)


@app.route('/api/v1/lockers/reset', methods=['POST'])
def set_locker_reset():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    # print(rtu.dataread["id"])
    rtu.SendRtu(cabinet_id, locker_id, 48, 1, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/setnamewifiap', methods=['POST'])
def set_locker_setnamewifiap():
    data = request.json
    locker_id = data.get('locker_id')
    ssid = data.get('ssid')
    password = data.get('password')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 104, ssid, 16)
    time.sleep(0.3)
    rtu.ReadRtupacket(cabinet_id, locker_id, 104, 16)
    time.sleep(0.3)
    ssid = rtu.dataread["data"]

    rtu.SendRtu(cabinet_id, locker_id, 120, password, 16)
    time.sleep(0.3)
    rtu.ReadRtupacket(cabinet_id, locker_id, 120, 16)
    time.sleep(0.3)
    pw = rtu.dataread["data"]

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"],
        "ssid": ssid,
        "password": pw
    }
    return jsonify(response)


@app.route('/api/v1/lockers/setnamewificlient', methods=['POST'])
def set_locker_setnamewifiClient():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id
    ssid = data.get('ssid')
    password = data.get('password')

    # rtu.ReadRtupacket(cabinet_id, locker_id, "ID_Board", 6)
    # time.sleep(0.3)

    rtu.SendRtu(cabinet_id, locker_id, 136, ssid, 16)
    time.sleep(0.3)
    rtu.ReadRtupacket(cabinet_id, locker_id, 136, 16)
    time.sleep(0.3)
    ssid = rtu.dataread["data"]

    rtu.SendRtu(cabinet_id, locker_id, 152, password, 16)
    time.sleep(0.3)
    rtu.ReadRtupacket(cabinet_id, locker_id, 152, 16)
    time.sleep(0.3)
    pw = rtu.dataread["data"]

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"],
        "ssid": ssid,
        "password": pw
    }
    return jsonify(response)


@app.route('/api/v1/lockers/lockerwifiap', methods=['POST'])
def set_locker_lockerwifiap():
    data = request.json
    locker_id = data.get('locker_id')
    value = data.get('value')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 100, value, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/lockerwificlient', methods=['POST'])
def set_locker_lockerwificlient():
    data = request.json
    locker_id = data.get('locker_id')
    value = data.get('value')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 102, value, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/changidlocker', methods=['POST'])
def set_locker_changidlocker():
    data = request.json
    locker_id = data.get('locker_id')
    id_chang = data.get('id_chang')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 14, id_chang, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/setbusser', methods=['POST'])
def set_locker_setbusser():
    data = request.json
    locker_id = data.get('locker_id')
    value = data.get('value')
    cabinet_id = data.get('cabinet_id')
    rtu.dataread["cabinet_id"] = cabinet_id

    rtu.SendRtu(cabinet_id, locker_id, 24, value, 2)

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": rtu.dataread["id"],
        "status": rtu.dataread["status"]
    }
    return jsonify(response)


@app.route('/api/v1/lockers/broadcast', methods=['POST'])
def set_locker_broadcast():
    data = request.json
    cabinet_id = data.get('cabinet_id')

    rtu.pingcabinet(cabinet_id, "load")

    response = {
        "Status_active": rtu.json_data
    }
    return jsonify(response)


@app.route('/api/v1/lockers/pingall', methods=['POST'])
def set_locker_pingall():
    data = request.json
    cabinet_id = data.get('cabinet_id')

    time.sleep(0.1)
    rtu.pingcabinet(cabinet_id, "ping")

    response = {
        "Status_active": rtu.json_data
    }
    return jsonify(response)

@app.route('/api/v1/lockers/Broadcastloadcelloc', methods=['POST'])
def set_locker_Broadcastloadcell():
    data = request.json
    cabinet_id = data.get('cabinet_id')
    s = data.get('Start')
    e = data.get('End')
    rtu.dataallloadcell = []
    rtu.dataallloadcell  = rtu.create_data(s,e,"loadcell")
    print(rtu.dataallloadcell)



    print(s,e)

    for i in range(s,e+1):
        rtu.ReadRtupacket(cabinet_id, i, 0, 4, "loadcell")



    response = {
        "cabinet_id": cabinet_id,
        "dataloadcell": rtu.dataallloadcell
    }
    return jsonify(response)

@app.route('/api/v1/lockers/Broadcastled', methods=['POST'])
def set_locker_Broadcastled():
    data = request.get_json(force=True)
    cabinet_id = data.get('cabinet_id')
    mode = data.get('mode')
    value = data.get('mode')
    rtu.datastLED.clear()
    commands = data.get('commands')
    for cmd in commands:
        r, g, b = cmd['color']
        for light_id in cmd['ids']:
            # print( light_id, r, g, b)
            if light_id == 0:
                for i in range(1,128):
                    rtu.datastLED.append({'id': i, 'status': 0})
                    rtu.send_command_to_open_lights(cabinet_id, i, r, g, b)
            else:
                rtu.datastLED.append({'id': light_id, 'status': 0})

                rtu.send_command_to_open_lights(cabinet_id, light_id, r, g, b)


    response = {
        "cabinet_id": 1,
        "status": rtu.datastLED
    }
    return jsonify(response)

@app.route('/api/v1/lockers/Broadcastoc', methods=['POST'])
def set_locker_Broadcastoc():
    data = request.json
    # print(data)
    cabinet_id = data.get('cabinet_id')
    s = data.get('Start')
    e = data.get('End')

    rtu.dataalloczero =[]
    rtu.dataalloczero  = rtu.create_data(s,e,"oc")
    for i in range(s,e+1):
        rtu.SendRtu(cabinet_id, i, 20, 1, 2,"OC")

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "status": rtu.dataalloczero
    }
    return jsonify(response)


@app.route('/api/v1/lockers/Broadcastzero', methods=['POST'])
def set_locker_Broadcastzero():
    data = request.json
    # print(data)
    cabinet_id = data.get('cabinet_id')
    s = data.get('Start')
    e = data.get('End')


    rtu.dataalloczero =[]
    rtu.dataalloczero  = rtu.create_data(s,e,"oc")
    for i in range(s,e+1):
        rtu.SendRtu(cabinet_id, i, 788, 1, 2,"zero")

    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "status":  rtu.dataalloczero
    }
    return jsonify(response)



@app.route('/api/v1/lockers/setnameepd', methods=['POST'])
def set_locker_setnameepd():
    data = request.json

    locker_id = data.get('locker_id')
    value = data.get('data')
    cabinet_id = data.get('cabinet_id')
    print(value)

    rtu.SendRtu(cabinet_id, locker_id, 792, value, 16)
    print("22222")
    response = {
        "cabinet_id": cabinet_id,
        "status": 1
    }
    return jsonify(response)




@app.route('/api/v1/lockers/updateepp', methods=['POST'])
def set_locker_updateepp():
    data = request.json
    locker_id = data.get('locker_id')
    cabinet_id = data.get('cabinet_id')

    rtu.SendRtu(cabinet_id, locker_id, 790, 1, 2)
    response = {
        "cabinet_id": rtu.dataread["cabinet_id"],
        "locker_id": locker_id,
    }
    return jsonify(response)


# @app.route('/api/v1/lockers/scanrfid', methods=['POST'])
# def scan_once():
#     if not reader_threads:
#         try:
#             init_readers()
#         except Exception as e:
#             return jsonify({"error": str(e)})
#
#     with tags_lock:
#         tags = list(shared_tags)
#         shared_tags.clear()
#
#     if tags:
#         return jsonify({"tags": tags})
#     else:
#         return jsonify({"error": "No tags"})


TARGET_DESC = "Silicon Labs CP210x USB to UART Bridge"


def find_readers() -> list[RFIDReader]:
    readers: list[RFIDReader] = []
    for p in serial.tools.list_ports.comports():
        if TARGET_DESC.lower() in p.description.lower():
            readers.append(RFIDReader(p.device))
    return readers


@app.route('/api/v1/lockers/scanrfid', methods=['POST'])
def scan_five_times():
    readers = find_readers()
    if not readers:
        return jsonify({"error": "❌ ไม่พบพอร์ต Serial เลย"})

    tags: list[str] = []
    for r in readers:
        r.reset_buffers()
        # อ่าน 5 ครั้ง
        for _ in range(5):
            tag = r.read_single_tag()
            if tag:
                tags.append(tag)
            time.sleep(0.01)
        r.close()

    if tags:
        unique_tags = list(dict.fromkeys(tags))
        return jsonify({"tags": unique_tags})
    else:
        return jsonify({"error": "No tags detected in 5 reads"})
if __name__ == '__main__':
    app.run(debug=True)