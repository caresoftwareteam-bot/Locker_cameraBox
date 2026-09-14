from machine import Pin, UART, Timer, reset, WDT, freq
from time import sleep, ticks_ms, ticks_diff
import rtu
from hx711 import HX711
from neopixel import NeoPixel
import wifi
import _thread
import gc

# [OPT-1] CPU 240MHz max
try:
    freq(240000000)
except:
    pass

# ──────────────────────────────────────────────
# Global Variables
# ──────────────────────────────────────────────
cnt_toggle_led = 0
timer_count    = 0
red = green = blue = 0
timer_0 = timer_1 = 0
sum_data_hx711 = 0.0
raw_hx         = 0
cnt_zero       = 0

# Camera state
camera_waiting      = 0
current_camera_status = 0
camera_timer_start  = 0
camera_alive_timer  = 0

# [OPT-4] Deferred-save flag (ป้องกัน file I/O ใน ISR)
_pending_save = False

# [OPT-5] LED dirty flag (เขียนเฉพาะเมื่อเปลี่ยนค่า)
_led_dirty = False

# WiFi state (ใช้ register 100/102 เหมือนเดิม)

# [OPT-7] GC counter
_gc_counter = 0

# Watchdog 30 s
wdt = WDT(timeout=30000)

# ──────────────────────────────────────────────
# [OPT-1] อ่าน config ครั้งเดียว (single-pass)
# เดิมเปิดไฟล์ 2 รอบแยกกัน ตอนนี้รวมเป็นรอบเดียว
# ──────────────────────────────────────────────
baudrate        = 9600
id_offset_soft  = 0
_found_baud     = False
_found_id       = False

try:
    with open("configLogger.txt", 'r') as _cf:
        for _line in _cf:
            if not _found_baud and _line.startswith('BaudRate'):
                try:
                    baudrate = int(_line.split(',')[4])
                except Exception:
                    pass
                _found_baud = True
            if not _found_id and _line.startswith('idoffset'):
                try:
                    id_offset_soft = int(_line.split(',')[4])
                except Exception:
                    pass
                _found_id = True
            if _found_baud and _found_id:
                break
except Exception:
    pass

# ──────────────────────────────────────────────
# Hardware ID pins
# ──────────────────────────────────────────────
pin_dg1 = Pin(42, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg2 = Pin(41, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg3 = Pin(40, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg4 = Pin(39, mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg5 = Pin(38, mode=Pin.IN, pull=Pin.PULL_UP)

# ---------- Read Hardware ID Board --------------
external_id  = pin_dg5.value()
external_id <<= 1
external_id |= pin_dg4.value()
external_id <<= 1
external_id |= pin_dg3.value()
external_id <<= 1
external_id |= pin_dg2.value()
external_id <<= 1
external_id  = pin_dg1.value()   # คงไว้เหมือน logic เดิม

# ──────────────────────────────────────────────
# HX711 Load Cell
# ──────────────────────────────────────────────
pin_OUT = Pin(7, Pin.IN, pull=Pin.PULL_DOWN)
pin_SCK = Pin(15, Pin.OUT)
Massa   = HX711(pin_OUT, pin_SCK, 3)

# NeoPixel
PIN_LED = Pin(8, Pin.OUT)
pixels  = NeoPixel(PIN_LED, 5)
pixels.fill((0, 0, 0))
pixels.write()

# Other IO
pin_DOOR        = Pin(5,  Pin.OUT)
pin_led_onboard = Pin(6,  Pin.OUT)
pin_DoorStatus  = Pin(4,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_Buzzer      = Pin(36, Pin.OUT)

# ──────────────────────────────────────────────
# Modbus RTU init
# ──────────────────────────────────────────────
ru = rtu.ModBusProtocol(1, baudrate, 17, 18, 16)
ru.loadfile("configLogger.txt")

ru.mylist_reg_section1[0]   = (external_id + id_offset_soft)
ru.tmp_baudrate              = ru.mylist_reg_section1[12]
ru.tmp_idoffset              = ru.mylist_reg_section1[14]
ru.tmp_rgb_p1                = ru.mylist_reg_section1[264]
ru.tmp_slop                  = ru.mylist_reg_section1[776]
ru.tmp_offset                = ru.mylist_reg_section1[772]
ru.tmp_zero                  = ru.mylist_reg_section1[780]
ru.tmp_unit_part             = ru.mylist_reg_section1[784]

ru.readfile("configLogger.txt")
ru.mylist_reg_section1[0] = (external_id + id_offset_soft)
ru.updatefile("configLogger.txt")

# ──────────────────────────────────────────────
# [OPT-2] Camera UART
# timeout ลดจาก 100ms → 10ms
# เพิ่ม rxbuf=256 เพื่อรองรับ burst ได้ดีขึ้น
# ──────────────────────────────────────────────
uart_cam = UART(2, baudrate=9600, tx=Pin(9), rx=Pin(10),
                timeout=10, rxbuf=256)

cam_buf = bytearray(3)
cam_idx = 0

# Camera registers init
ru.mylist_reg_section1[600] = 0
ru.mylist_reg_section1[602] = 0
ru.mylist_reg_section1[604] = 0
ru.mylist_reg_section1[606] = 0
ru.mylist_reg_section1[608] = 0


# ──────────────────────────────────────────────
# Camera Functions
# ──────────────────────────────────────────────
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
    elif code == 0x60:   # RESET OK
        ru.mylist_reg_section1[608] = 1
        camera_waiting = 0
    elif code == 0x61:   # DELETE OK
        ru.mylist_reg_section1[608] = 2
        camera_waiting = 0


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
        cam_idx = 0


# [OPT-3] Bulk read จำกัด 64 bytes/รอบ เพื่อไม่ให้บล็อกนานเกินไป
def camera_process():
    if uart_cam.any():
        try:
            data = uart_cam.read(64)
            if data:
                for b in data:
                    process_camera_byte(b)
        except Exception:
            pass


def camera_check_alive():
    if ticks_diff(ticks_ms(), camera_alive_timer) > 5000:
        ru.mylist_reg_section1[604] = 0


def camera_command_process():
    global camera_waiting, camera_timer_start, cam_idx
    cmd = ru.mylist_reg_section1[606]

    if cmd == 1 and camera_waiting == 0:
        # flush rx
        if uart_cam.any():
            uart_cam.read()
        cam_idx = 0
        ru.mylist_reg_section1[608] = 0
        uart_cam.write(b"RESET_REF\r\n")
        camera_waiting = 1
        camera_timer_start = ticks_ms()
        ru.mylist_reg_section1[606] = 0
        return

    elif cmd == 2 and camera_waiting == 0:
        if uart_cam.any():
            uart_cam.read()
        cam_idx = 0
        ru.mylist_reg_section1[608] = 0
        uart_cam.write(b"DEL_REF\r\n")
        camera_waiting = 1
        camera_timer_start = ticks_ms()
        ru.mylist_reg_section1[606] = 0
        return

    if camera_waiting == 1:
        if ru.mylist_reg_section1[608] >= 1:
            camera_waiting = 0
            return
        if ticks_diff(ticks_ms(), camera_timer_start) > 5000:
            ru.mylist_reg_section1[608] = 0
            camera_waiting = 0


# ──────────────────────────────────────────────
# HX711 helpers
# ──────────────────────────────────────────────
def hx_read_raw(*arg):
    while Massa.is_ready():
        pass
    return Massa.read(False)


def hx_read_average(times=3):
    s = 0
    for _ in range(times):
        s += hx_read_raw()
    return s / times


# ──────────────────────────────────────────────
# Interrupt Handlers
# ──────────────────────────────────────────────
def handle_interrupt(pin):
    """HX711 IRQ — lightweight EMA filter only, no file I/O"""
    global sum_data_hx711
    pir.irq(handler=None)
    raw_hxA = Massa.Hx711read()
    beta = 0.85
    sum_data_hx711 = sum_data_hx711 * beta + (1 - beta) * raw_hxA
    pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)


def interruption_handler_timer1(pin):
    global timer_1
    ru.mylist_reg_section1[20] = 0
    pin_DOOR.off()
    pin_led_onboard.off()
    timer_1.deinit()


# [OPT-4] ISR หลัก — ย้าย file I/O ออกไปใช้ deferred flag แทน
def interruption_handler(pin):
    global cnt_toggle_led, sum_data_hx711, raw_hx, cnt_zero, _pending_save, _led_dirty

    cnt_toggle_led += 1
    if cnt_toggle_led & 1:
        pin_led_onboard.off()
    else:
        pin_led_onboard.on()

    ru.mylist_reg_section1[0] = (external_id + ru.tmp_idoffset)
    ru.mylist_reg_section1[6] = pin_DoorStatus.value()

    if ru.mylist_reg_section1[788] == 1:   # Set Zero active
        cnt_zero += 1
        if cnt_zero >= 5:
            cnt_zero = 0
            _z = int(sum_data_hx711)
            ru.raw_zero = _z
            ru.mylist_reg_section1[780] = _z
            ru.tmp_zero  = _z
            ru.mylist_reg_section1[788] = 0
            ru.mylist_reg_section1[776] = ru.raw_slop
            ru.mylist_reg_section1[772] = ru.raw_offset
            # [OPT-4] ไม่ทำ updatefile() ใน ISR → ตั้ง flag ให้ main loop ทำแทน
            _pending_save = True

            ru.raw_zero = ru.mylist_reg_section1[780]
            ru.mylist_reg_section1[780] = (ru.raw_zero  & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[782] = (ru.raw_zero  & 0x0000FFFF)
            ru.mylist_reg_section1[776] = (ru.raw_slop  & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[778] = (ru.raw_slop  & 0x0000FFFF)
            ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000) >> 16
            ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)

    elif ru.mylist_reg_section1[788] == 0:
        raw_hx = int(sum_data_hx711)
        ru.mylist_reg_section1[764] = (raw_hx & 0xFFFF0000) >> 16
        ru.mylist_reg_section1[766] = (raw_hx & 0x0000FFFF)

        weigth_raw   = raw_hx
        weigth_units = int(100 * ((ru.raw_slop * 0.000001) * (weigth_raw - ru.raw_zero)))
        if weigth_raw < ru.raw_zero * 1.00002:
            weigth_units = 0

        ru.mylist_reg_section1[2]   = (weigth_units & 0xFFFF0000) >> 16
        ru.mylist_reg_section1[4]   = (weigth_units & 0x0000FFFF)
        ru.mylist_reg_section1[768] = ru.mylist_reg_section1[2]
        ru.mylist_reg_section1[770] = ru.mylist_reg_section1[4]
        try:
            ru.mylist_reg_section1[10] = int(weigth_units / ru.tmp_unit_part)
        except ZeroDivisionError:
            ru.mylist_reg_section1[10] = 0


def feedwhatdog(*arg):
    wdt.feed()


def connect_wifi():
    ssid     = ru.mylist_reg_section1[136][0:len(ru.mylist_reg_section1[136]) - 1]
    password = ru.mylist_reg_section1[152][0:len(ru.mylist_reg_section1[152]) - 1]
    msg = wifi.station(
        ssid, password,
        address=['192.168.2.' + str(ru.mylist_reg_section1[0]),
                 '255.255.255.0', '192.168.2.1', '8.8.8.8']
    )
    msg.turnOn()


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────
if __name__ == "__main__":

    gc.collect()

    timer_0 = Timer(0)
    timer_0.init(mode=Timer.PERIODIC, period=1000, callback=interruption_handler)

    timer_2 = Timer(2)

    ru.raw_offset = ru.mylist_reg_section1[772]
    ru.raw_slop   = ru.mylist_reg_section1[776]
    ru.raw_zero   = ru.mylist_reg_section1[780]

    ru.mylist_reg_section1[776] = (ru.raw_slop   & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[778] = (ru.raw_slop   & 0x0000FFFF)
    ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)
    ru.mylist_reg_section1[780] = (ru.raw_zero   & 0xFFFF0000) >> 16
    ru.mylist_reg_section1[782] = (ru.raw_zero   & 0x0000FFFF)

    ru.mylist_reg_section1[788] = 0
    ru.mylist_reg_section1[20]  = 0

    tmpcolor = ru.mylist_reg_section1[264]
    ru.mylist_reg_section1[264] = (ru.tmp_rgb_p1 & 0x00FF0000) >> 16
    ru.mylist_reg_section1[266] = (ru.tmp_rgb_p1 & 0x0000FFFF)

    ru.mylist_reg_section1[48] = 0

    camera_alive_timer = ticks_ms()

    # Buzzer startup
    for _ in range(3):
        pin_Buzzer.on();  sleep(0.1)
        pin_Buzzer.off(); sleep(0.1)

    pir = Pin(pin_OUT, Pin.IN)
    pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)

    # ──────────────────────────────────────────
    # Main Loop
    # ──────────────────────────────────────────
    while True:

        wdt.feed()

        # ── Camera ────────────────────────────
        camera_process()          # [OPT-3] bulk read 64 bytes, timeout 10ms
        camera_command_process()
        camera_check_alive()

        # ── Deferred file save ─────────────────
        # [OPT-4] ทำ I/O หนักใน main loop ไม่ใช่ใน ISR
        if _pending_save:
            _pending_save = False
            ru.updatefile("configLogger.txt")

        # ── Modbus ─────────────────────────────
        ru.mylist_reg_section1[600] = current_camera_status
        ru.QueryCommandSlave(ru.mylist_reg_section1[0])

        # ── LED (dirty flag) ───────────────────
        # [OPT-5] pixels.write() เฉพาะเมื่อค่าเปลี่ยน
        _reg22 = ru.mylist_reg_section1[22]
        if _reg22 == 1:
            red   = (ru.mylist_reg_section1[264] & 0x00FF)
            green = (ru.mylist_reg_section1[266] & 0xFF00) >> 8
            blue  = (ru.mylist_reg_section1[266] & 0x00FF)
            pixels.fill((red, green, blue))
            pixels.write()
            ru.mylist_reg_section1[22] = 255
        elif _reg22 == 0:
            pixels.fill((0, 0, 0))
            pixels.write()
            ru.mylist_reg_section1[22] = 255

        # ── Soft Reset ─────────────────────────
        if ru.mylist_reg_section1[48] == 1:
            reset()

        # ── Door ───────────────────────────────
        if ru.mylist_reg_section1[20] == 1:
            pin_DOOR.on()
            pin_led_onboard.on()
            timer_1 = Timer(1)
            timer_1.init(mode=Timer.PERIODIC, period=1000,
                         callback=interruption_handler_timer1)
            ru.mylist_reg_section1[20] = 0

        # ── Buzzer ─────────────────────────────
        if ru.mylist_reg_section1[24] == 1:
            pin_Buzzer.on()
        elif ru.mylist_reg_section1[24] == 0:
            pin_Buzzer.off()

        # ── WiFi ───────────────────────────────
        # [OPT-6] guard ป้องกัน hotspot/thread spawn ซ้ำ
        _reg100 = ru.mylist_reg_section1[100]
        if _reg100 == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            msg = wifi.hotspot(
                str(ru.mylist_reg_section1[104]) + str(ru.mylist_reg_section1[0]),
                ru.mylist_reg_section1[120],
                address=['192.168.2.' + str(ru.mylist_reg_section1[0]),
                         '255.255.255.0', '192.168.2.1', '8.8.8.8']
            )
            msg.turnOn()
            ru.mylist_reg_section1[100] = 3
        elif _reg100 == 0:
            timer_2.deinit()
            ru.mylist_reg_section1[100] = 3

        if ru.mylist_reg_section1[102] == 1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            _thread.start_new_thread(connect_wifi, ())
            ru.mylist_reg_section1[102] = 0

        # ── Periodic GC ────────────────────────
        # [OPT-7] ทำ GC ทุก 500 รอบ ลด heap fragmentation
        _gc_counter += 1
        if _gc_counter >= 500:
            _gc_counter = 0
            gc.collect()
