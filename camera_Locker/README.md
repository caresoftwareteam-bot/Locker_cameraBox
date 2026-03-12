# 📷 camera_Locker V.1.0
🎯 Object Presence Detection ด้วยเทคนิค Frame Difference + Adaptive Threshold

โปรเจกต์นี้พัฒนาด้วย MicroPython 3.13 และ บอร์ดไมโครคอนโทรลเลอร์ ESP32-S3-CAM (N16R8) + OV2640


## 🧠 ภาพรวม  (Overview)

camera_Locker V.1.0 เป็นระบบตรวจจับการมีอยู่ของวัตถุ (Object Presence Detection) ภายในตู้ Locker
โดยใช้การเปรียบเทียบภาพแบบ Grayscale ระหว่างภาพปัจจุบันกับภาพอ้างอิง (Reference Image)

# 📤 โครงสร้างการส่งข้อมูล UART Packet
ระบบ camera_Locker V.1.0 ส่งข้อมูลสถานะผ่าน UART ในรูปแบบ Fixed 3-Byte Packet



| Header     | Data    |   Footer  | รายละเอียด      |
| ---------  | -------------------| --------- | ---------     |
|  0xA5      |        0x50        |     0xFF      |      สถานะ CLEAR (ไม่พบวัตถุ)     |
|  0xA5      |       0x51         |     0xFF      |      สถานะ OBJECT (พบวัตถุ)     |

### ตัวอย่างการส่งข้อมูล 
โดยข้อมูลจะประกอบไปด้วย Header Data Footer ในรูปแบบ 3-Byte ตามตัวอย่างด้านล่างนี้

 ```bash
0xA5 0x50 0xFF 
   ```

สถานะที่ส่งไป คือ CLEAR หมายถึง (ไม่พบวัตถุ)

# 📥 โครงสร้างคำสั่งที่รับผ่าน UART (RX Command)
สามารถรับคำสั่งจากอุปกรณ์ภายนอกผ่าน UART เพื่อควบคุม Reference Image ได้
| Header     | Data    |   Footer  | ความหมาย      | การทำงานของระบบ|
| ---------  | -------------------| --------- | ---------     | ---------|
|  0xA5      |        0x60        |     0xFF      |     RESET_REF      | สร้าง Reference Image ใหม่จากภาพปัจจุบัน |
|  0xA5      |       0x61         |     0xFF      |       DELETE_REF     | ลบ Reference Image ออกจากหน่วยความจำ  |

 ```bash
0xA5 0x60 0xFF 
   ```
สถานะที่รับมา คือ สร้าง Reference Image ใหม่จากภาพปัจจุบัน

## 🔌 Wiring Diagram (การต่อวงจร)

<p align="center">
  <a href="images/cameraLocker.png">
    <img src="images/cameraLocker.png" width="650"/>
  </a>
</p>

<p align="center">
  <em>Click the image to view full resolution</em>
</p>