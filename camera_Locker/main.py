import time, os, _thread, sys, uselect
from camera import Camera, GrabMode, PixelFormat, FrameSize
from machine import reset, Pin, UART
from array import array

# ==================================================
# CONFIG - ปรับค่าให้เหมาะสม (Asymmetric Hysteresis)
# ==================================================
SEN = 60
PIXEL_DEADZONE = 15

CONSECUTIVE_DETECT = 2
CONSECUTIVE_CLEAR = 4
REF_AVG_FRAMES = 5
NOISE_SAMPLE_FRAMES = 5

DIFF_HISTORY_SIZE = 3

REF_FILE = "ref.pgm"

WIDTH_VGA, HEIGHT_VGA = 640, 480
WIDTH_QVGA, HEIGHT_QVGA = 160, 120
PIXELS_QVGA = WIDTH_QVGA * HEIGHT_QVGA
DS_FACTOR = WIDTH_VGA // WIDTH_QVGA

# ==================================================
# LED STATUS
# ==================================================
led_io2 = Pin(2, Pin.OUT)
led_io2.value(1)
camera_error = False

# ==================================================
# HELPER
# ==================================================
def blink_io2_and_reset():
    global camera_error
    camera_error = True
    print("CRITICAL ERROR -> RESET")
    for _ in range(10):
        led_io2.value(1)
        time.sleep(0.2)
        led_io2.value(0)
        time.sleep(0.2)
    reset()

def io2_thread():
    while True:
        led_io2.value(1)
        time.sleep(1 if not camera_error else 0.1)
        led_io2.value(0)
        time.sleep(1 if not camera_error else 0.1)

# ==================================================
# MAIN CLASS
# ==================================================
class sensorCam:
    def __init__(self, loop_delay=0.02):
        self.loop_delay = loop_delay

        self.usb_poll = uselect.poll()
        self.usb_poll.register(sys.stdin, uselect.POLLIN)

        self.uart = UART(1, baudrate=9600, tx=Pin(43), rx=Pin(44))
        time.sleep_ms(200)

        try:
            self.cam = Camera(
                pixel_format=PixelFormat.GRAYSCALE,
                frame_size=FrameSize.VGA,
                fb_count=2,
                grab_mode=GrabMode.LATEST
            )
        except:
            blink_io2_and_reset()

        print("Camera warming up...")
        for _ in range(20):
            try:
                pic = self.cam.capture()
                if pic:
                    time.sleep_ms(150)
            except:
                pass
        print("Camera ready")

        self.qvga_buf = bytearray(PIXELS_QVGA)

        self.ref_qvga = None
        self.noise_floor = 0
        self.THRESHOLD = 0
        self.CLEAR_THRESHOLD = 0

        self.detect_count = 0
        self.clear_count = 0
        self.state = False
        self.state_lock = _thread.allocate_lock()

        self.uart_command = None
        self.print_counter = 0
        self.diff_history = []

        self.roi_mask = bytearray(PIXELS_QVGA)
        for y in range(40, 80):
            for x in range(50, 110):
                self.roi_mask[y * WIDTH_QVGA + x] = 1

        _thread.start_new_thread(io2_thread, ())
        _thread.start_new_thread(self.uart_listener_thread, ())

    # ==================================================
    # CAMERA
    # ==================================================
    def take_pic(self):
        try:
            self.cam.capture()
        except:
            pass

        t0 = time.ticks_ms()
        while not self.cam.frame_available():
            if time.ticks_diff(time.ticks_ms(), t0) > 1000:
                blink_io2_and_reset()
                return None
            time.sleep_ms(10)

        try:
            return memoryview(self.cam.capture())
        except:
            blink_io2_and_reset()
            return None

    def downsample_to_qvga(self, img):
        src = memoryview(img)
        buf = self.qvga_buf
        idx = 0
        for y in range(0, HEIGHT_VGA, DS_FACTOR):
            row_offset = y * WIDTH_VGA
            for x in range(0, WIDTH_VGA, DS_FACTOR):
                buf[idx] = src[row_offset + x]
                idx += 1
        return buf

    # ==================================================
    # IMAGE COMPARE
    # ==================================================
    def compare(self, ref, cur):
        cnt = 0
        roi = self.roi_mask
        deadzone = PIXEL_DEADZONE
        sen = SEN

        for i in range(PIXELS_QVGA):
            if roi[i]:
                continue

            diff = cur[i] - ref[i]
            if diff < 0:
                diff = -diff

            if diff < deadzone:
                continue

            if diff > sen:
                cnt += 1
        return cnt

    # ==================================================
    # UART
    # ==================================================
    def send_packet(self, state):
        try:
            self.uart.write(bytearray([0xA5, 0x51 if state else 0x50, 0xFF]))
        except:
            pass

    def uart_listener_thread(self):
        while True:
            try:
                cmd = None
                if self.uart.any():
                    cmd = self.uart.readline().decode().strip()
                elif self.usb_poll.poll(0):
                    cmd = sys.stdin.readline().strip()

                if cmd == "RESET_REF":
                    self.uart_command = "reset_ref"
                elif cmd == "DEL_REF":
                    self.uart_command = "delete_ref"
            except:
                pass
            time.sleep(0.05)

    # ==================================================
    # REFERENCE + NOISE
    # ==================================================
    def build_ref_qvga(self):
        acc = [0] * PIXELS_QVGA
        for _ in range(REF_AVG_FRAMES):
            pic = self.take_pic()
            if not pic:
                continue
            cur = self.downsample_to_qvga(pic)
            for i in range(PIXELS_QVGA):
                acc[i] += cur[i]
            time.sleep_ms(30)

        ref = bytearray(PIXELS_QVGA)
        for i in range(PIXELS_QVGA):
            ref[i] = acc[i] // REF_AVG_FRAMES
        return ref

    def median(self, values):
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        if n % 2 == 0:
            return (sorted_vals[n//2-1] + sorted_vals[n//2]) // 2
        return sorted_vals[n//2]

    def measure_noise(self):
        samples = []
        print("Measuring noise...")
        for i in range(10):
            pic = self.take_pic()
            if not pic:
                continue
            cur = self.downsample_to_qvga(pic)
            diff = self.compare(self.ref_qvga, cur)
            samples.append(diff)
            if i < 5:
                print(f"  Sample {i+1}: {diff}")
            time.sleep_ms(150)

        if not samples or len(samples) < 5:
            print("WARNING: Not enough noise samples!")
            return 50, 150

        median_val = self.median(samples)
        peak = max(samples)
        avg = sum(samples) // len(samples)

        print(f"  Median: {median_val}, Avg: {avg}, Peak: {peak}")
        return median_val, peak

    def create_reference(self, img):
        with open(REF_FILE, "wb") as f:
            f.write(f"P5\n{WIDTH_VGA} {HEIGHT_VGA}\n255\n".encode())
            f.write(bytes(img))

        print("Building reference...")
        self.ref_qvga = self.build_ref_qvga()

        median_noise, peak_noise = self.measure_noise()

        if median_noise < 10:
            print(f"WARNING: Noise too low ({median_noise}), using minimum")
            median_noise = 30
            peak_noise = 80

        self.noise_floor = median_noise

        base_threshold = max(self.noise_floor * 3, 120)
        self.THRESHOLD = base_threshold + 80
        self.CLEAR_THRESHOLD = max(self.noise_floor * 2, 60)

        print("Reference ready")
        print("Noise (median):", self.noise_floor)
        print("Noise (peak)  :", peak_noise)
        print("Threshold     :", self.THRESHOLD)
        print("Clear Th      :", self.CLEAR_THRESHOLD)
        print("Gap           :", self.THRESHOLD - self.CLEAR_THRESHOLD)

    # ==================================================
    # DETECT LOOP
    # ==================================================
    def detect_loop(self):
        print("System Ready (Optimized Mode)")

        time.sleep(0.5)
        self.send_packet(self.state)
        print(f"Sent initial status: {self.state}")

        while True:
            pic = self.take_pic()
            if not pic:
                continue

            if self.uart_command == "reset_ref":
                self.uart.write(bytearray([0xA5, 0x60, 0xFF]))  
                self.create_reference(pic)
                self.uart_command = None
                self.diff_history = []
                continue

            if self.uart_command == "delete_ref":
                self.uart.write(bytearray([0xA5, 0x61, 0xFF]))  
                if REF_FILE in os.listdir():
                    os.remove(REF_FILE)
                self.ref_qvga = None
                self.uart_command = None
                self.diff_history = []
                continue

            if self.ref_qvga is None:
                self.create_reference(pic)
                continue

            cur = self.downsample_to_qvga(pic)
            diff = self.compare(self.ref_qvga, cur)

            self.diff_history.append(diff)
            if len(self.diff_history) > DIFF_HISTORY_SIZE:
                self.diff_history.pop(0)

            if len(self.diff_history) >= 2:
                avg_diff = self.median(self.diff_history)
            else:
                avg_diff = diff

            with self.state_lock:
                if avg_diff >= self.THRESHOLD:
                    self.detect_count += 1
                    self.clear_count = 0
                    if self.detect_count >= CONSECUTIVE_DETECT:
                        self.state = True

                elif avg_diff <= self.CLEAR_THRESHOLD:
                    self.clear_count += 1
                    self.detect_count = 0
                    if self.clear_count >= CONSECUTIVE_CLEAR:
                        self.state = False

                else:
                    if self.detect_count > 0:
                        self.detect_count -= 1
                    if self.clear_count > 0:
                        self.clear_count -= 1

            self.send_packet(self.state)

            self.print_counter += 1
            if self.print_counter >= 30:
                status = "OBJ" if self.state else "CLR"
                print(f"[avg:{avg_diff} raw:{diff} d:{self.detect_count} c:{self.clear_count}] {status}")
                self.print_counter = 0

            time.sleep(self.loop_delay)

# ==================================================
# START
# ==================================================
def main():
    print("Booting...")
    time.sleep(1)
    cam = sensorCam(loop_delay=0.02)
    cam.detect_loop()

if __name__ == "__main__":
    main()



