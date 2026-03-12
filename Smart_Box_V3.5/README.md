# Smart_Box_V3.5



## 📦 Smart Box Management System - Camera Update

โปรเจกต์นี้เป็นระบบควบคุมและจัดการตู้ล็อกเกอร์ผ่านโปรโตคอล Modbus RTU โดยในการอัปเดตล่าสุดได้มีการ เพิ่มระบบการอ่านและสั่งการกล้อง (Camera) เข้าไปในระบบ เพื่อตรวจสอบสถานะการทำงาน รีเซ็ต และจัดการข้อมูลที่ส่งมาจากกล้องผ่าน GUI

## 🚀 รายละเอียดการอัปเดต (Changelog)

### 1. rtugui1.py (ไฟล์จัดการ Modbus RTU)

เพิ่มชุดข้อมูล Register ที่เกี่ยวข้องกับกล้องลงใน Dictionary ของระบบเพื่อให้สามารถอ่านและเขียนข้อมูลผ่าน Modbus ได้

|     Registers      |    การทำงาน       |
|----------|-----------------------------|
|    600   |   status_camera (สถานะของกล้อง)        |
|    602   |   Camera_LastCode (รหัสล่าสุดจากกล้อง)    |
|    604   |   Camera_Alive (เช็คการเชื่อมต่อของกล้อง)   |
|    606   |   Camera_Command (ส่งคำสั่งควบคุมกล้อง)    |
|    608   |   Camera_Event (เหตุการณ์ที่เกิดขึ้นจากกล้อง)    |
|    903   |   StatusReadCamera (สถานะการอ่านค่ากล้อง)          |



### 2. apiboxBroadcast.py (ไฟล์ API Server - Flask)
สร้าง API Endpoints ใหม่ เพื่อทำหน้าที่เป็นตัวกลางในการรับ-ส่งข้อมูลระหว่าง GUI และฮาร์ดแวร์ รวมถึงเช็คว่ามีข้อมูลของกล้องส่งเข้ามาหรือไม่


|   Method        |  API Endpoints       | อธิบายการทำงาน   |
|----------|-----------------------------|--------------   |
|  POST           | /api/v1/lockers/statuscamera                      | ใช้สำหรับดึงข้อมูลสถานะปัจจุบันของกล้อง (อ่าน Register 600)
|  POST           | /api/v1/lockers/resetref                      | ส่งคำสั่งรีเซ็ตค่าอ้างอิงของกล้อง (RESET_REF)
|  POST           | /api/v1/lockers/deleteref                      | ส่งคำสั่งลบค่าอ้างอิงของกล้อง (DELETE_REF)


### 3. Gui_smartBox.py (ไฟล์หน้าต่างผู้ใช้งาน - PyQt5)

อัปเดตหน้า GUI เพื่อให้ผู้ใช้งานสามารถกดทดสอบและดูข้อมูลที่รับมาจากกล้องได้ทันที

|   Payloads URL        |  API Endpoints       |  
|----------|-----------------------------------|
| '{"cabinet_id":1,"locker_id":1}'         | /api/v1/lockers/statuscamera                                  |
| '{"cabinet_id":1,"locker_id":1}'         | /api/v1/lockers/resetref                                  |
| '{"cabinet_id":1,"locker_id":1}'         | /api/v1/lockers/deleteref                                  |

ตัวอย่างการทำงาน
```bash
'{"cabinet_id":1,"locker_id":1}'
   ```
```bash
/api/v1/lockers/statuscamera
   ```


เพิ่มตัวแปร Payloads และ URLs จะได้แถบด้านซ้ายมือภายใน GUI สำหรับการทดสอบและมองหา API ที่ได้เพิ่มเติมเข้าไปสำหรับการทดสอบ 