import serial, time, struct

# --- CRC16 Modbus ---
def crc16_modbus(data: bytes) -> bytes:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return bytes([crc & 0xFF, (crc >> 8) & 0xFF])

# --- สร้างคำสั่ง Read Holding (quantity=2) ---
def build_read_frame(slave_id: int, reg_addr: int, count: int = 2) -> bytes:
    payload = bytearray([
        slave_id,
        0x03,                    # function 03
        (reg_addr >> 8) & 0xFF,  # addr high
        reg_addr & 0xFF,         # addr low
        (count >> 8) & 0xFF,     # qty high
        count & 0xFF             # qty low
    ])
    return bytes(payload) + crc16_modbus(payload)

# --- ตั้งพอร์ต ---
ser = serial.Serial(
    port='COM32', baudrate=9600,
    bytesize=8, parity='N', stopbits=1,
    timeout=1
)

slave_id = 1
address  = 3027  # ตามที่แอพแสดง

try:
    while True:
        frame = build_read_frame(slave_id, address, count=2)
        ser.write(frame)
        time.sleep(0.05)

        # คาดว่าจะได้ 9 ไบต์: [ID,Func,ByteCount(4), D0,D1,D2,D3, CRC_lo,CRC_hi]
        resp = ser.read(9)
        if len(resp) == 9 and resp[0] == slave_id and resp[1] == 0x03:
            # ตัดเอา 4 ไบต์ข้อมูล
            data_bytes = resp[3:7]
            # แปลงเป็น float32 BE
            value = struct.unpack('>f', data_bytes)[0]
            print(f"Voltage (32-bit BE) = {value:.3f}")
        else:
            print("Bad/no response:", resp)

        time.sleep(1)

except KeyboardInterrupt:
    ser.close()
    print("Stopped")
