from utime import sleep_us, time
from machine import Pin
from micropython import const

class HX711Exception(Exception):
    pass

class InvalidMode(HX711Exception):
    pass

class DeviceIsNotReady(HX711Exception):
    pass

class HX711(object):
    """
    Micropython driver for Avia Semiconductor's HX711
    24-Bit Analog-to-Digital Converter
    """
    CHANNEL_A_128 = const(1)
    CHANNEL_A_64 = const(3)
    CHANNEL_B_32 = const(2)

    DATA_BITS = const(24)
    MAX_VALUE = const(0x7fffff)
    MIN_VALUE = const(0x800000)
    READY_TIMEOUT_SEC = const(5)
    SLEEP_DELAY_USEC = const(80)

    def __init__(self, d_out: int, pd_sck: int, channel: int = CHANNEL_A_128):
        self.d_out_pin = Pin(d_out, Pin.IN)
        self.pd_sck_pin = Pin(pd_sck, Pin.OUT, value=0)
        self.channel = channel

    def __repr__(self):
        # channel property returns a tuple (channel, gain)
        ch, gain = self.channel
        return "HX711 on channel %s, gain=%s" % (ch, gain)

    def _convert_from_twos_complement(self, value: int) -> int:
        """
        Converts a given integer from two's complement format.
        """
        if value & (1 << (self.DATA_BITS - 1)):
            value -= 1 << self.DATA_BITS
        return value

    def _set_channel(self):
        """
        Input and gain selection is controlled by the number of PD_SCK pulses:
          - 3 pulses for Channel A with gain 64
          - 2 pulses for Channel B with gain 32
          - 1 pulse for Channel A with gain 128
        """
        for i in range(self._channel):
            self.pd_sck_pin.value(1)
            self.pd_sck_pin.value(0)

    def _wait(self):
        """
        Wait until the HX711 is ready.
        If not ready within READY_TIMEOUT_SEC, raises DeviceIsNotReady.
        """
        t0 = time()
        while not self.is_ready():
            if time() - t0 > self.READY_TIMEOUT_SEC:
                raise DeviceIsNotReady()

    @property
    def channel(self) -> tuple:
        """
        Get current input channel as a tuple (Channel, Gain)
        """
        if self._channel == self.CHANNEL_A_128:
            return ('A', 128)
        if self._channel == self.CHANNEL_A_64:
            return ('A', 64)
        if self._channel == self.CHANNEL_B_32:
            return ('B', 32)
        return ('Unknown', None)

    @channel.setter
    def channel(self, value):
        """
        Set input channel.
          HX711.CHANNEL_A_128 - Channel A with gain 128
          HX711.CHANNEL_A_64 - Channel A with gain 64
          HX711.CHANNEL_B_32 - Channel B with gain 32
        """
        if value not in (self.CHANNEL_A_128, self.CHANNEL_A_64, self.CHANNEL_B_32):
            raise InvalidMode('Gain should be one of HX711.CHANNEL_A_128, HX711.CHANNEL_A_64, HX711.CHANNEL_B_32')
        self._channel = value

        # If the device is not ready, wait until it is.
        if not self.is_ready():
            self._wait()

        # Pulse SCK DATA_BITS times to clear the data register.
        for i in range(self.DATA_BITS):
            self.pd_sck_pin.value(1)
            self.pd_sck_pin.value(0)

        self._set_channel()

    def is_ready(self) -> bool:
        """
        Returns True if the device is ready to be read.
        (When not ready, DOUT is high.)
        """
        return self.d_out_pin.value() == 0

    def power_off(self):
        """
        Power down the HX711.
        When PD_SCK goes high for longer than 60 us, the device enters power down mode.
        """
        self.pd_sck_pin.value(0)
        self.pd_sck_pin.value(1)
        sleep_us(self.SLEEP_DELAY_USEC)

    def power_on(self):
        """
        Power on the HX711.
        When PD_SCK returns to low, the device resets and resumes normal operation.
        """
        self.pd_sck_pin.value(0)
        self.channel = self._channel

    def read(self, raw=False):
        """
        Read the current value for the selected channel.
        If raw is True, the output is not converted from two's complement format.
        """
        if not self.is_ready():
            self._wait()

        raw_data = 0
        for i in range(self.DATA_BITS):
            self.pd_sck_pin.value(1)
            self.pd_sck_pin.value(0)
            raw_data = (raw_data << 1) | self.d_out_pin.value()
        self._set_channel()

        if raw:
            return raw_data
        else:
            return self._convert_from_twos_complement(raw_data)

    def Hx711read(self, raw=False):
        """
        Alternative read method.
        Reads the current value with the same logic as read().
        """
        raw_data = 0
        for i in range(self.DATA_BITS):
            self.pd_sck_pin.value(1)
            self.pd_sck_pin.value(0)
            raw_data = (raw_data << 1) | self.d_out_pin.value()
        self._set_channel()

        if raw:
            return raw_data
        else:
            return self._convert_from_twos_complement(raw_data)

