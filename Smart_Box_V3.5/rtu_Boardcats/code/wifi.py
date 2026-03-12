PASS = '0000'
import socket, network, time, webrepl
import _thread
#Configuration parameters:
# ssid = 'ARE'
# pwd = 'masi@nongjok
# address = ['192.178.2.2', '255.255.255.0', '192.178.2.1','8.8.8.8']
class hotspot(object):
    def __init__(self,ssid = 'ARE',pwd='masi@nongjok',address=['192.178.2.2', '255.255.255.0', '192.178.2.1', '8.8.8.8']):
        self.ssid = ssid
        self.pwd = pwd
        self.asp = network.WLAN(network.AP_IF)
        self.asp.ifconfig((address[0], address[1], address[2], address[3]))
        self.asp.active(False)
        #mac = self.asp.config('mac')
        #id = 0
        #for i in mac:
        #    id += i
        #self.ssid = self.ssid + str(id)
        self.asp.config(ssid = self.ssid, password = self.pwd)
    def turnOff(self):
        self.asp.active(False)

    def turnOn(self):
        self.asp.active(True)
        webrepl.start()


#Configuration parameters
#ssid = 'MUT-WNet2'
#pwd = 'FEDCBA9876543'
class station(object):
    def __init__(self, ssid='MUT-WNet2', pwd='FEDCBA9876543',address=['192.168.2.2', '255.255.255.0', '192.168.2.1', '8.8.8.8']):
        self.ap = network.WLAN(network.STA_IF)
        self.ap.ifconfig(tuple(address))  # Use the address passed as a parameter

        self.ssid=ssid
        self.pwd = pwd
        self.ap.active(False)
        try:
            self.ap.connect(self.ssid, self.pwd)
        except:
            pass
        time.sleep(1)
        count = 0

        self.keepConnectionFlag = False
        _thread.start_new_thread(self.keepConnection, ())

    def keepConnection(self):
        while True:
            if (self.keepConnectionFlag):
                if self.ap.isconnected():
                    pass
                    time.sleep(5)
                else:
                    print('reconnect to')
                    print(self.ssid)
                    try:
                        self.ap.connect(self.ssid, self.pwd)
                    except:
                        pass
                    time.sleep(5)

    def turnOff(self):
        self.ap.active(False)
        self.keepConnectionFlag = False

    def turnOn(self):
        self.ap.active(True)
        count = 0

        while not self.ap.isconnected():
            print('connecting to')
            try:
                self.ap.connect(self.ssid, self.pwd)
            except:
                pass
            time.sleep(1)
            count += 1
            if count > 10:
                break
        webrepl.start()

        print(self.ap.ifconfig())
        self.keepConnectionFlag = True
        self.keepConnection()
       

        