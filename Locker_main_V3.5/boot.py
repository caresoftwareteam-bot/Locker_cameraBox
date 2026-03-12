from machine import Pin, Timer, reset
import wifi
print("--------------VERSION2-----------------")
try:
    print("main")
    from main import MachineLogger
except :
    print("main1")
    from main1 import MachineLogger
if __name__ == "__main__":
    # สร้าง instance ของ MachineLogger
    data = MachineLogger()
    
    # ตั้งค่า timer สำหรับเรียก callback จาก MachineLogger
    timer_0 = Timer(0)  # (ESP32 มี timer 0-3)
    timer_0.init(mode=Timer.PERIODIC, period=1000, callback=data.interruption_handler)
    timer_2 = Timer(2)
    
    ru = data.ru

    # กำหนดค่าเบื้องต้นสำหรับตัวแปรที่ใช้คำนวณใน ru
    ru.raw_offset = ru.mylist_reg_section1[772]
    ru.raw_slop   = ru.mylist_reg_section1[776]
    ru.raw_zero   = ru.mylist_reg_section1[780]
    
    ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[778] = (ru.raw_slop & 0x0000FFFF)
    
    ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)
    
    ru.mylist_reg_section1[780] = (ru.raw_zero & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[782] = (ru.raw_zero & 0x0000FFFF)
    
    ru.mylist_reg_section1[788] = 0  # clear zero
    ru.mylist_reg_section1[20] = 0   # ปิด Door ไว้
    
    # ปรับค่า LED สี (อ่านค่า tmpcolor แล้วแยกส่วนสี)
    tmpcolor = ru.mylist_reg_section1[264]
    ru.mylist_reg_section1[264] = (tmpcolor & 0x00FF0000) >> 8
    ru.mylist_reg_section1[266] = (tmpcolor & 0x0000FFFF)
    
    ru.mylist_reg_section1[264] = (ru.tmp_rgb_p1 & 0x00FF0000) >> 16  # Red
    ru.mylist_reg_section1[266] = (ru.tmp_rgb_p1 & 0x0000FFFF)          # Green & Blue
    
    ru.mylist_reg_section1[48] = 0  # clear reset system

    # กำหนดค่า interrupt สำหรับ PIR โดยใช้อินสแตนซ์ของ data
    pir = Pin(data.pin_OUT, Pin.IN)
    pir.irq(trigger=Pin.IRQ_FALLING, handler=data.handle_interrupt)
    
    while True:
        data.wdt.feed()
        ru.QueryCommandSlave(ru.mylist_reg_section1[0])
        
        # ควบคุม LED Lamp โดยใช้ค่าใน ru.mylist_reg_section1
        if ru.mylist_reg_section1[22] == 1:  # เปิด Lamp
            red   = ru.mylist_reg_section1[264] & 0x00FF
            green = (ru.mylist_reg_section1[266] & 0xFF00) >> 8
            blue  = ru.mylist_reg_section1[266] & 0x00FF
            data.pixels.fill((red, green, blue))
            data.pixels.write()
            ru.mylist_reg_section1[22] = 255  # ปิดการสั่งงาน LED
        elif ru.mylist_reg_section1[22] == 0:  # ปิด Lamp
            data.pixels.fill((0, 0, 0))
            data.pixels.write()
            ru.mylist_reg_section1[22] = 255

        # รีเซ็ตระบบหากมีคำสั่ง
        if ru.mylist_reg_section1[48] == 1:
            reset()
        
        # ควบคุม Door โดยอ้างอิงผ่าน data
        if ru.mylist_reg_section1[20] == 1:
            data.pin_DOOR.on()
            data.pin_led_onboard.on()
            timer_1 = Timer(1)
            timer_1.init(mode=Timer.PERIODIC, period=1000, callback=data.interruption_handler_timer1)
            ru.mylist_reg_section1[20] = 0
        
        # ควบคุม Buzzer
        if ru.mylist_reg_section1[24] == 1:
            data.pin_Buzzer.on()
        elif ru.mylist_reg_section1[24] == 0:
            data.pin_Buzzer.off()
            
        # โหมด Hotspot
        if ru.mylist_reg_section1[100] == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback= feedwhatdog)
            msg = wifi.hotspot(ru.mylist_reg_section1[104]+str(ru.mylist_reg_section1[0]),ru.mylist_reg_section1[120],address=['192.168.2.'+str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8'])
            msg.turnOn()
            ru.mylist_reg_section1[100] = 3
 
        elif ru.mylist_reg_section1[100] == 0:
            timer_2.deinit()
            ru.mylist_reg_section1[100] = 3

        # โหมด Station
        if ru.mylist_reg_section1[102] == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=data.feed_watchdog)
            ssid = ru.mylist_reg_section1[136][0:len(ru.mylist_reg_section1[136])-1]
            password = ru.mylist_reg_section1[152][0:len(ru.mylist_reg_section1[152])-1]

            msg = wifi.station(
                ssid,
                password,
                address=['192.168.2.' + str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8']
            )
            msg.turnOn()
            
            ru.mylist_reg_section1[102] = 0



