from machine import Pin, UART, Timer, reset, WDT
from time import sleep
import rtu
from hx711 import HX711
from neopixel import NeoPixel
import wifi

class MachineLogger:
    def __init__(self):
        self.cnt_toggle_led = 0
        self.timer_count = 0
        self.cnt_bud = 0
        self.cnt_id = 0
        self.red = 0
        self.green = 0
        self.blue = 0
        self.timer_0 = 0
        self.timer_1 = 0
        self.sum_data_hx711 = 0
        self.raw_hx = 0
        self.cnt_zero=0
        self.wdt = WDT(timeout=3000000)
        self.baudrate = self._read_config_param("BaudRate", default=9600, index=4)
        self.id_offset_soft = self._read_config_param("idoffset", default=0, index=4)
        self.external_id = self._read_external_id()
        self.pin_OUT = Pin(7, Pin.IN, pull=Pin.PULL_DOWN)
        self.pin_SCK = Pin(15, Pin.OUT)
        self.Massa = HX711(self.pin_OUT, self.pin_SCK, 3)
        self.PIN_LED = Pin(8, Pin.OUT)
        self.pixels = NeoPixel(self.PIN_LED, 5)
        self.pixels.fill((0, 0, 0))
        self.pixels.write()
        self.pin_DOOR = Pin(5, Pin.OUT)
        self.pin_led_onboard = Pin(6, Pin.OUT)
        self.pin_DoorStatus = Pin(4, Pin.IN, pull=Pin.PULL_UP)
        self.pin_Buzzer = Pin(36, Pin.OUT)
        for i in range(3):
            self.pin_Buzzer.on()
            sleep(0.1)
            self.pin_Buzzer.off()
            sleep(0.1)
         
        self.ru = rtu.ModBusProtocol(1, self.baudrate, 17, 18, 16)
        self.ru.loadfile("configLogger.txt")
        self.ru.mylist_reg_section1[0] = (self.external_id + self.id_offset_soft)
        self.ru.tmp_baudrate = self.ru.mylist_reg_section1[12]
        self.ru.tmp_idoffset = self.ru.mylist_reg_section1[14]
        self.ru.tmp_rgb_p1   = self.ru.mylist_reg_section1[264]
        self.ru.tmp_slop     = self.ru.mylist_reg_section1[776]
        self.ru.tmp_offset   = self.ru.mylist_reg_section1[772]
        self.ru.tmp_zero     = self.ru.mylist_reg_section1[780]
        self.ru.tmp_unit_part= self.ru.mylist_reg_section1[784]
        self.ru.readfile("configLogger.txt")
        self.ru.mylist_reg_section1[0] = (self.external_id + self.id_offset_soft)
        self.ru.updatefile("configLogger.txt")
        self.pir = Pin(10, Pin.IN, pull=Pin.PULL_UP)
        self.pir.irq(trigger=Pin.IRQ_FALLING, handler=self.handle_interrupt)

    def _read_config_param(self, param_name, default, index):
        value = default
        cnt = 0
        try:
            with open("configLogger.txt", 'r') as f:
                while True:
                    data = f.readline()
                    if not data:
                        break
                    if data.startswith(param_name):
                        parts = data.split(',')
                        try:
                            value = int(parts[index])
                        except (IndexError, ValueError):
                            value = default
                        break
                    cnt += 1
                    if cnt >= 10:
                        break
        except Exception as e:
            value = default
        return value

    def _read_external_id(self):
        pin_dg5 = Pin(42, mode=Pin.IN, pull=Pin.PULL_UP)
        pin_dg4 = Pin(41, mode=Pin.IN, pull=Pin.PULL_UP)
        pin_dg3 = Pin(40, mode=Pin.IN, pull=Pin.PULL_UP)
        pin_dg2 = Pin(39, mode=Pin.IN, pull=Pin.PULL_UP)
        pin_dg1 = Pin(38, mode=Pin.IN, pull=Pin.PULL_UP)
        external_id = pin_dg5.value()
        external_id = (external_id << 1) | pin_dg4.value()
        external_id = (external_id << 1) | pin_dg3.value()
        external_id = (external_id << 1) | pin_dg2.value()
        external_id = (external_id << 1) | pin_dg1.value()
        return external_id

    def hx_read_raw(self):
        while self.Massa.is_ready():
            pass
        mesure = self.Massa.read(False)
        return mesure

    def hx_read_average(self, times=3):
        total = 0
        for i in range(times):
            total += self.hx_read_raw()
        return total / times

    def handle_interrupt(self, pin):
        self.pir.irq(handler=None)
        self.raw_hxA = self.Massa.Hx711read()
        beta = 0.9
        self.sum_data_hx711 = self.sum_data_hx711 * beta + (1 - beta) * self.raw_hxA
        self.pir.irq(trigger=Pin.IRQ_FALLING, handler=self.handle_interrupt)

    def interruption_handler_timer1(self, pin):
        self.ru.mylist_reg_section1[20] = 0
        self.pin_DOOR.off()
        self.pin_led_onboard.off()
        if self.timer_1:
            self.timer_1.deinit()

    def interruption_handler(self, pin):
        self.cnt_toggle_led += 1
        if self.cnt_toggle_led % 2 == 0:
            self.pin_led_onboard.on()
        else:
            self.pin_led_onboard.off()
        self.ru.mylist_reg_section1[0] = (self.external_id + self.ru.tmp_idoffset)
        self.ru.mylist_reg_section1[6] = self.pin_DoorStatus.value()
        if self.ru.mylist_reg_section1[788] == 1:
            self.cnt_zero +=1
            if self.cnt_zero >=5 :
                self.cnt_zero=0
                self.ru.mylist_reg_section1[780] = int(self.sum_data_hx711)
                self.ru.tmp_zero = self.ru.mylist_reg_section1[780]
                self.ru.mylist_reg_section1[788] = 0
                self.ru.mylist_reg_section1[776] = self.ru.raw_slop
                self.ru.mylist_reg_section1[772] = self.ru.raw_offset
                self.ru.updatefile("configLogger.txt")
                self.ru.raw_zero = self.ru.mylist_reg_section1[780]
                self.ru.mylist_reg_section1[780] = (self.ru.raw_zero & 0xFFFF0000) >> 16
                self.ru.mylist_reg_section1[782] = (self.ru.raw_zero & 0x0000FFFF)
                self.ru.mylist_reg_section1[776] = (self.ru.raw_slop & 0xFFFF0000) >> 16
                self.ru.mylist_reg_section1[778] = (self.ru.raw_slop & 0x0000FFFF)
                self.ru.mylist_reg_section1[772] = (self.ru.raw_offset & 0xFFFF0000) >> 16
                self.ru.mylist_reg_section1[774] = (self.ru.raw_offset & 0x0000FFFF)
        elif self.ru.mylist_reg_section1[788] == 0:
            self.raw_hx = int(self.sum_data_hx711)
            self.ru.mylist_reg_section1[764] = (self.raw_hx & 0xFFFF0000) >> 16
            self.ru.mylist_reg_section1[766] = (self.raw_hx & 0x0000FFFF)
            weight_raw = self.raw_hx
            weight_units = int(100 * ((self.ru.tmp_slop * 0.000001) * (weight_raw - self.ru.raw_zero)))
            if weight_raw < self.ru.raw_zero * 1.00001:
                weight_units = 0
            self.ru.mylist_reg_section1[2] = (weight_units & 0xFFFF0000) >> 16
            self.ru.mylist_reg_section1[4] = (weight_units & 0x0000FFFF)
            self.ru.mylist_reg_section1[768] = self.ru.mylist_reg_section1[2]
            self.ru.mylist_reg_section1[770] = self.ru.mylist_reg_section1[4]
            if self.ru.tmp_unit_part != 0:
                self.ru.mylist_reg_section1[10] = int(weight_units / self.ru.tmp_unit_part)
            else:
                self.ru.mylist_reg_section1[10] = 0  
            self.timer_count = 0

    def feed_watchdog(self):
        self.wdt.feed()


