# print("BOOT START")  <-- REMOVED
from machine import Pin, UART, Timer, reset, WDT, freq
from time import sleep, ticks_ms, ticks_diff
import rtu
from hx711 import HX711
from neopixel import NeoPixel
import wifi
import _thread
import gc

# [OPTIMIZATION 1] เร่งความเร็ว CPU เป็น 240MHz สูงสุด
try:
    freq(240000000)
except:
    pass

# Global Variables
cnt_toggle_led = 0
timer_count = 0 
cnt_bud = 0
cnt_id = 0
red = 0
green = 0
blue = 0
timer_0 = 0
timer_1 = 0
sum_data_hx711 = 0
raw_hx = 0
cnt_zero = 0

# Camera Global Variables
camera_waiting = 0
current_camera_status = 0
camera_timer_start = 0      
camera_alive_timer = 0      

# Watchdog - 30 seconds
wdt = WDT(timeout=30000)

# --- Read BaudRate Config ---
nf = open("configLogger.txt", 'r')
while True:
    data = nf.readline()
    bd = data.find('BaudRate')
    if bd == 0:
        break
    else:
        cnt_bud += 1
        if cnt_bud >= 10:
            bd = 1  
            break

if bd == 0:
    d = data.split(',')
    baudrate = int(d[4])
else:
    baudrate = 9600  

nf.close()

# --- Read ID Offset Config ---
idf = open("configLogger.txt", 'r')
while True:
    data = idf.readline()
    id_offset = data.find('idoffset')
    if id_offset == 0:
        break
    else:
        cnt_id += 1
        if cnt_id >= 10:
            id_offset = 0  
            break

if id_offset == 0:
    offset = data.split(',')
    id_offset_soft = int(offset[4])
else:
    id_offset_soft = 0  

idf.close()

# ---------- Start Read Hardware ID Board --------------#
pin_dg1 = Pin(42, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg2 = Pin(41, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg3 = Pin(40, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg4 = Pin(39, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg5 = Pin(38, mode=Pin.IN, pull=Pin.PULL_UP)

external_id = pin_dg5.value()
external_id <<= 1
external_id |= pin_dg4.value()
external_id <<= 1
external_id |= pin_dg3.value()
external_id <<= 1
external_id |= pin_dg2.value()
external_id <<= 1
external_id = pin_dg1.value()
# ---------- End Read Hardware ID Board --------------#

# ========== Init Load cell hx711 =======================#
pin_OUT = Pin(7, Pin.IN, pull=Pin.PULL_DOWN)
pin_SCK = Pin(15, Pin.OUT)

Massa = HX711(pin_OUT, pin_SCK, 3)

PIN_LED = Pin(8, Pin.OUT)
pixels = NeoPixel(PIN_LED, 5)
pixels.fill((0, 0, 0))
pixels.write()

pin_DOOR = Pin(5, Pin.OUT)
pin_led_onboard = Pin(6, Pin.OUT)
pin_DoorStatus = Pin(4, mode=Pin.IN, pull=Pin.PULL_UP)
pin_Buzzer = Pin(36, Pin.OUT)

# Init Modbus RTU
ru = rtu.ModBusProtocol(1, baudrate, 17, 18, 16)
ru.loadfile("configLogger.txt")

ru.mylist_reg_section1[0] = (external_id + id_offset_soft)
ru.tmp_baudrate = ru.mylist_reg_section1[12]
ru.tmp_idoffset = ru.mylist_reg_section1[14]
ru.tmp_rgb_p1 = ru.mylist_reg_section1[264]
ru.tmp_slop = ru.mylist_reg_section1[776]
ru.tmp_offset = ru.mylist_reg_section1[772]
ru.tmp_zero = ru.mylist_reg_section1[780]
ru.tmp_unit_part = ru.mylist_reg_section1[784]

ru.readfile("configLogger.txt")
ru.mylist_reg_section1[0] = (external_id + id_offset_soft)
ru.updatefile("configLogger.txt")

# ================= CAMERA UART ADD =================
# Timeout 10ms
uart_cam = UART(2, baudrate=9600, tx=Pin(9), rx=Pin(10), timeout=100)

cam_buf = bytearray(3)
cam_idx = 0

# default camera registers initialization
ru.mylist_reg_section1[600] = 0  
ru.mylist_reg_section1[602] = 0  
ru.mylist_reg_section1[604] = 0  
ru.mylist_reg_section1[606] = 0  
ru.mylist_reg_section1[608] = 0  


def handle_camera_packet(pkt):
    global current_camera_status, camera_alive_timer, camera_waiting

    code = pkt[1]

    ru.mylist_reg_section1[602] = code
    ru.mylist_reg_section1[604] = 1
    camera_alive_timer = ticks_ms()

    if code == 0x51:
        current_camera_status = 1
        ru.mylist_reg_section1[600] = 1

    elif code == 0x50:
        current_camera_status = 0
        ru.mylist_reg_section1[600] = 0

    elif code == 0x60:  # RESET OK
        ru.mylist_reg_section1[608] = 1
        camera_waiting = 0  
        # [OPTIMIZATION 2] ปิด Print เพื่อลด latency
        # print("RESET SUCCESS") 

    elif code == 0x61:  # DELETE OK
        ru.mylist_reg_section1[608] = 2
        camera_waiting = 0  
        # print("DELETE SUCCESS")


def process_camera_byte(b):
    global cam_idx
    
    if b == 0xA5:
        cam_buf[0] = b
        cam_idx = 1
        return 

    if cam_idx == 1:
        cam_buf[1] = b
        cam_idx = 2

    elif cam_idx == 2:
        if b == 0xFF:
            cam_buf[2] = b
            handle_camera_packet(cam_buf)
        else:
            pass 
        cam_idx = 0 

# [OPTIMIZATION 3] เขียนใหม่: อ่านรวดเดียว (Bulk Read) เร็วกว่าอ่านทีละ Byte มาก
def camera_process():
    if uart_cam.any():
        try:
            # อ่านข้อมูลทั้งหมดที่มีใน Buffer ทันที
            data = uart_cam.read()
            if data:
                for b in data:
                    process_camera_byte(b)
        except Exception:
            pass

def camera_check_alive():
    global camera_alive_timer
    if ticks_diff(ticks_ms(), camera_alive_timer) > 5000:
        ru.mylist_reg_section1[604] = 0  

def camera_command_process():
    global camera_waiting, camera_timer_start, cam_idx
    cmd = ru.mylist_reg_section1[606]
    
    # -----------------------------
    # ส่งคำสั่ง RESET
    # ----------------------------
    if cmd == 1 and camera_waiting == 0:
        while uart_cam.any():
            uart_cam.read()
        cam_idx = 0
        ru.mylist_reg_section1[608] = 0
        # print("TX -> RESET_REF")
        uart_cam.write(b"RESET_REF\r\n")
        camera_waiting = 1
        camera_timer_start = ticks_ms()
        ru.mylist_reg_section1[606] = 0
        return
    # -----------------------------
    # ส่งคำสั่ง DELETE
    # -----------------------------
    elif cmd == 2 and camera_waiting == 0:
        while uart_cam.any():
            uart_cam.read()
        cam_idx = 0
        ru.mylist_reg_section1[608] = 0
        # print("TX -> DEL_REF")
        uart_cam.write(b"DEL_REF\r\n")
        camera_waiting = 1
        camera_timer_start = ticks_ms()
        ru.mylist_reg_section1[606] = 0
        return
    # -----------------------------
    # WAIT MODE
    # -----------------------------
    if camera_waiting == 1:
        if ru.mylist_reg_section1[608] >= 1:
            camera_waiting = 0
            # print("ACK RECEIVED")
            return
        
        if ticks_diff(ticks_ms(), camera_timer_start) > 5000:
            # print("FW TIMEOUT")
            ru.mylist_reg_section1[608] = 0
            camera_waiting = 0


def hx_read_raw(*arg):
    while (Massa.is_ready()):
        pass
    mesure = Massa.read(False)
    return mesure


def hx_read_average(times=3):
    global offsetvalue
    sum = 0
    for i in range(times):
        sum += hx_read_raw()
    return (sum / times)


def handle_interrupt(pin):
    global sum_data_hx711
    global raw_hxA
    pir.irq(handler=None)
    raw_hxA = Massa.Hx711read() 
    beta = 0.85
    sum_data_hx711 = sum_data_hx711 * beta + (1 - beta) * raw_hxA
    
    pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)
    pass


def interruption_handler_timer1(pin):
    global timer_1
    ru.mylist_reg_section1[20] = 0  
    pin_DOOR.off()
    pin_led_onboard.off()
    timer_1.deinit()
    pass


def interruption_handler(pin):
    global timer_count
    global cnt_toggle_led
    global sum_data_hx711
    global raw_hxA
    global cnt_zero

    cnt_toggle_led += 1
    if cnt_toggle_led % 2 == 0:
        pin_led_onboard.on()
    else:
        pin_led_onboard.off()

    ru.mylist_reg_section1[0] = (external_id + ru.tmp_idoffset)
    ru.mylist_reg_section1[6] = pin_DoorStatus.value()
    
    if (ru.mylist_reg_section1[788] == 1):  # Set Zero (offset) Active
        cnt_zero += 1
        if cnt_zero >= 5:
            cnt_zero = 0
            ru.raw_zero = int(sum_data_hx711)
            ru.mylist_reg_section1[780] = int(sum_data_hx711)
            ru.tmp_zero = ru.mylist_reg_section1[780]
            ru.mylist_reg_section1[788] = 0  
            ru.mylist_reg_section1[776] = ru.raw_slop
            ru.mylist_reg_section1[772] = ru.raw_offset
            # Note: การเขียนไฟล์จะทำให้ระบบค้างชั่วขณะ (Blocking I/O)
            ru.updatefile("configLogger.txt") 
            ru.raw_zero = ru.mylist_reg_section1[780]
            ru.mylist_reg_section1[780] = (ru.raw_zero & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[782] = (ru.raw_zero & 0x0000FFFF)
            ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[778] = (ru.raw_slop & 0x0000FFFF)
            ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)

    elif (ru.mylist_reg_section1[788] == 0):  
        raw_hx = int(sum_data_hx711)
        ru.mylist_reg_section1[764] = (raw_hx & 0xFFFF0000) >> 16
        ru.mylist_reg_section1[766] = (raw_hx & 0x0000FFFF)
        weigth_raw = raw_hx
        
        weigth_units = int(100 * ((ru.raw_slop * 0.000001) * (weigth_raw - ru.raw_zero)))
        
        if weigth_raw < ru.raw_zero * 1.00002:
            weigth_units = 0

        ru.mylist_reg_section1[2] = (weigth_units & 0xFFFF0000) >> 16
        ru.mylist_reg_section1[4] = (weigth_units & 0x0000FFFF)
        ru.mylist_reg_section1[768] = ru.mylist_reg_section1[2]
        ru.mylist_reg_section1[770] = ru.mylist_reg_section1[4]
        try:
            ru.mylist_reg_section1[10] = int(weigth_units / ru.tmp_unit_part)
        except ZeroDivisionError:
            ru.mylist_reg_section1[10] = 0

        timer_count = 0


def feedwhatdog(*arg):
    wdt.feed()


def connect_wifi():
    ssid = ru.mylist_reg_section1[136][0:len(ru.mylist_reg_section1[136]) - 1]
    password = ru.mylist_reg_section1[152][0:len(ru.mylist_reg_section1[152]) - 1]

    msg = wifi.station(
        ssid,
        password,
        address=['192.168.2.' + str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8']
    )
    msg.turnOn()


if __name__ == "__main__":
    
    # Garbage Collection ก่อนเริ่ม Main Loop
    gc.collect()

    timer_0 = Timer(0)  
    timer_0.init(mode=Timer.PERIODIC, period=1000, callback=interruption_handler)

    timer_2 = Timer(2)  

    ru.raw_offset = ru.mylist_reg_section1[772]
    ru.raw_slop = ru.mylist_reg_section1[776]
    ru.raw_zero = ru.mylist_reg_section1[780]

    ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[778] = (ru.raw_slop & 0x0000FFFF)

    ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)

    ru.mylist_reg_section1[780] = (ru.raw_zero & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[782] = (ru.raw_zero & 0x0000FFFF)

    ru.mylist_reg_section1[788] = 0  
    ru.mylist_reg_section1[20] = 0  
    tmpcolor = ru.mylist_reg_section1[264]
    ru.mylist_reg_section1[264] = (tmpcolor & 0x00FF0000) >> 8
    ru.mylist_reg_section1[266] = (tmpcolor & 0x0000FFFF)

    ru.mylist_reg_section1[264] = (ru.tmp_rgb_p1 & 0x00FF0000) >> 16  
    ru.mylist_reg_section1[266] = (ru.tmp_rgb_p1 & 0x0000FFFF)  

    ru.mylist_reg_section1[48] = 0  
    
    # Init Check Alive Timer
    camera_alive_timer = ticks_ms()

    # Buzzer Startup Sound
    for i in range(3):
        pin_Buzzer.on()
        sleep(0.1)
        pin_Buzzer.off()
        sleep(0.1)

    pir = Pin(pin_OUT, Pin.IN)
    pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)

    while True:

        wdt.feed()
        
        # Camera Process (Non-Blocking & Optimized)
        camera_process()            # อ่าน Buffer แบบ Bulk
        camera_command_process()    
        camera_check_alive()        
        
        # Modbus Process
        ru.mylist_reg_section1[600] = current_camera_status
        ru.QueryCommandSlave(ru.mylist_reg_section1[0])   

        # Logic เดิมคงไว้
        if ru.mylist_reg_section1[22] == 1:  
            red = (ru.mylist_reg_section1[264] & 0x00FF)
            green = (ru.mylist_reg_section1[266] & 0xFF00) >> 8
            blue = (ru.mylist_reg_section1[266] & 0x00FF)
            pixels.fill((red, green, blue))
            pixels.write()
            ru.mylist_reg_section1[22] = 255  
        elif ru.mylist_reg_section1[22] == 0:  
            pixels.fill((0, 0, 0))
            pixels.write()
            ru.mylist_reg_section1[22] = 255  

        if ru.mylist_reg_section1[48] == 1:  
            reset()

        if ru.mylist_reg_section1[20] == 1:  
            pin_DOOR.on()
            pin_led_onboard.on()
            timer_1 = Timer(1)  
            timer_1.init(mode=Timer.PERIODIC, period=1000, callback=interruption_handler_timer1)
            count = 0
            ru.mylist_reg_section1[20] = 0

        if ru.mylist_reg_section1[24] == 1:  
            pin_Buzzer.on()
        elif ru.mylist_reg_section1[24] == 0:  
            pin_Buzzer.off()

        if ru.mylist_reg_section1[100] == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            msg = wifi.hotspot(
                str(ru.mylist_reg_section1[104]) + str(ru.mylist_reg_section1[0]),
                ru.mylist_reg_section1[120],
                address=['192.168.2.' + str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8']
            )
            msg.turnOn()
            ru.mylist_reg_section1[100] = 3
        elif ru.mylist_reg_section1[100] == 0:
            timer_2.deinit()
            ru.mylist_reg_section1[100] = 3
        if ru.mylist_reg_section1[102] == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            _thread.start_new_thread(connect_wifi, ())

            ru.mylist_reg_section1[102] = 0
        pass