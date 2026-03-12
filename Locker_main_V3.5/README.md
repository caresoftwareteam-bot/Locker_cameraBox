# Locker_main_V3.5

**Hardware:** Logger Board V1.5 

**พัฒนาโดย:** Micropython 3.13


## 🧠 ภาพรวมระบบ (System Overview)

Firmware นี้ทำงานเป็น Main Controller ของระบบ Smart Locker โดยมีหน้าที่ควบคุม:

📷 รับสถานะจากโมดูลกล้อง (Object Detection)

⚖️ อ่านค่าน้ำหนักจาก Load Cell (HX711)

🚪 ควบคุม Door Lock

🔔 ควบคุม Buzzer

🌈 ควบคุม RGB LED (NeoPixel)

🌐 เชื่อมต่อ WiFi / Hotspot

📡 สื่อสาร Modbus RTU

🐶 Watchdog Protection

## 📷 Camera Communication (UART2)

UART2 Baudrate: 9600 TX: GPIO9 RX: GPIO10 Timeout: 10ms

## 📤 ข้อมูลที่รับจาก Camera

| Code    | ความหมาย    | ผลกระทบต่อระบบ |
| --------- | -------------------- | ----------|
| 0x50      | CLEAR |            ru[600] = 0   |
| 0x51 | OBJECT   |                ru[600] = 1 |
| 0x60 | RESET OK  |     ru[608] = 1           |
| 0x61 | DELETE OK  |       ru[608] = 2        |

ตัวอย่างการรับข้อมูล

```bash
 0x50
```
รับสถานะ CLEAR(ไม่พบวัตถุ) จัดเก็บ ModBus RTU ที่ Register 600


## 📥 คำสั่งที่ส่งไป Camera

| คำสั่ง    | ข้อมูลที่ส่ง    | 
| --------- | --------- | 
| Reset Reference | RESET_REF\r\n| 
| Delete Reference | DEL_REF\r\n | 

ตัวอย่างการส่งข้อมูล

```bash
 RESET_REF\r\n
```
รับคำสั่ง Reset Reference จาก GUI ส่งคำสั่ง ไปหา Camera เพื่อทำคำสั่ง

## ⏱ Camera Alive Monitoring

ถ้าไม่มี Packet ภายใน 5 วินาที ru[604] = 0 ถือว่า Camera ไม่ตอบสนอง

## 📡 Modbus Register Mapping 

| Register  |หน้าที่                         | 
|-----------|------------------------     |
|  0        |      Device ID              |
|  2-4      |   Weight (32-bit)           |
|  10       |   Weight (Unit Converted)   | 
|  20       |   Door Control              |
|  22       |   LED Control               |
|  24       |    Buzzer                   |
|  48       |  Software Reset             | 
|  600      |  Camera Status              |
|  602      |   Camera Last Code          |
| 604       |    Camera Alive             |
| 606       |      Camera Command         |
|  608      | Camera Command Result       |
|  764-766  |   Raw HX711                 |           
|  780      |   Zero                      |
|  776      |  Slope                      |
|  772      |      Offset                 |



