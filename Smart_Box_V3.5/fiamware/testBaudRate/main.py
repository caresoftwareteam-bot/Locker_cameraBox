from machine import Pin, UART, Timer, reset, WDT
from time import sleep
import rtu2
from hx711 import HX711
from neopixel import NeoPixel
import wifi
import _thread


cnt_toggle_led=0
timer_count = 0 # global variable
cnt_bud =0
cnt_id = 0
red=0
green=0
blue=0
timer_0=0
timer_1=0
sum_data_hx711 =0
raw_hx=0
cnt_zero=0

wdt = WDT(timeout=30000)

nf = open("configLogger.txt",'r')
while True:
    data = nf.readline()
    bd = data.find('BaudRate')
    if bd == 0:
        break
    else:
       cnt_bud +=1
       if cnt_bud >=10:
          bd =1 # Not found Baud Rate
          break;
  
if  bd == 0:
    d = data.split(',')
    baudrate = int(d[4])
else:
    baudrate =9600 #default
    
nf.close()

idf = open("configLogger.txt",'r')
while True:
    data = idf.readline()
    id_offset = data.find('idoffset')
    if id_offset == 0:
        break
    else:
       cnt_id +=1
       if cnt_id >=10:
          id_offset =0 # Not found id
          break;
  
if  id_offset == 0:
     offset = data.split(',')
     id_offset_soft = int(offset[4])
else:
    id_offset_soft =0 #default
    
idf.close()

#print('id offset: = ', id_offset_soft)

#----------Start Read Hardware ID  Board --------------# 
pin_dg1 = Pin(42,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg2 = Pin(41,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg3 = Pin(40,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg4 = Pin(39,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_dg5 = Pin(38,  mode=Pin.IN, pull=Pin.PULL_UP)

external_id   =  pin_dg5.value() 
external_id   <<= 1 
external_id   |= pin_dg4.value()
external_id   <<=1
external_id   |= pin_dg3.value()
external_id   <<=1
external_id   |= pin_dg2.value()
external_id   <<=1
external_id   =  pin_dg1.value()



#----------End Read Hardware ID  Board --------------# 

#==========Init Load cell hx711=======================#
pin_OUT = Pin(7, Pin.IN, pull=Pin.PULL_DOWN)
pin_SCK = Pin(15, Pin.OUT)

Massa = HX711 (pin_OUT,pin_SCK,3)

PIN_LED =Pin(8, Pin.OUT)
# Setup the Neopixel strip on pin0 with a length of 10 pixels
pixels = NeoPixel(PIN_LED, 5)
pixels.fill((0,0,0))
pixels.write()

pin_DOOR = Pin(5, Pin.OUT)
pin_led_onboard = Pin(6, Pin.OUT)
pin_DoorStatus = Pin(4,  mode=Pin.IN, pull=Pin.PULL_UP)
pin_Buzzer = Pin(36, Pin.OUT)

ru= rtu2.ModBusProtocol(1, baudrate, 17, 18, 16)

ru.loadfile("configLogger.txt")

ru.mylist_reg_section1[0] = (external_id+id_offset_soft)

ru.tmp_baudrate = ru.mylist_reg_section1[12]
ru.tmp_idoffset =ru.mylist_reg_section1[14]
ru.tmp_rgb_p1   = ru.mylist_reg_section1[264]
ru.tmp_slop = ru.mylist_reg_section1[776]
ru.tmp_offset = ru.mylist_reg_section1[772]
ru.tmp_zero = ru.mylist_reg_section1[780]
ru.tmp_unit_part = ru.mylist_reg_section1[784]

#print(' SSID ACC '+ ru.mylist_reg_section1[104])
#print(' PASS ACC '+ ru.mylist_reg_section1[120])
#print(' SSID CLIENT '+ ru.mylist_reg_section1[136])
#print(' PASS CLIENT '+ ru.mylist_reg_section1[152])

ru.readfile("configLogger.txt")
    
ru.mylist_reg_section1[0] = (external_id+id_offset_soft) # Save ID to Address 0

ru.updatefile("configLogger.txt")




def hx_read_raw(*arg):
     while (Massa.is_ready()) :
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
    #print("HX711 INTERRUPT")
    
     global  sum_data_hx711
     global raw_hxA
     pir.irq(handler=None)
     raw_hxA= Massa.Hx711read()#int(hx_read_average(1))
     beta =0.85
     sum_data_hx711 = sum_data_hx711*beta +(1-beta)*raw_hxA
     #print(sum_data_hx711)
   
     pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)               
     pass
    
def interruption_handler_timer1(pin):
    ru.mylist_reg_section1[20] = 0 #Close Door
    pin_DOOR.off()
    pin_led_onboard.off()
    #print('Timer 1 off ')
    timer_1.deinit()
    pass


def interruption_handler(pin):
    global timer_count
    global cnt_toggle_led
    global  sum_data_hx711
    global raw_hxA
    global cnt_zero
   
    cnt_toggle_led +=1
    if cnt_toggle_led%2 == 0:
        pin_led_onboard.on()
    else:
        pin_led_onboard.off()
    
        
    ru.mylist_reg_section1[0] = (external_id+ru.tmp_idoffset)
    ru.mylist_reg_section1[6] = pin_DoorStatus.value()
    #print('door ',  ru.mylist_reg_section1[6] )
    #print('Timer 0 ')
    if(ru.mylist_reg_section1[788]==1) : # Set Zero (offset) Active
    
       cnt_zero +=1
       if cnt_zero >=5 :
           cnt_zero=0

           ru.raw_zero = int(sum_data_hx711)
           

           ru.mylist_reg_section1[780]=int(sum_data_hx711) 
           ru.tmp_zero =  ru.mylist_reg_section1[780]
           ru.mylist_reg_section1[788]=0 # clear Zero
           ru.mylist_reg_section1[776] = ru.raw_slop
           ru.mylist_reg_section1[772] = ru.raw_offset 
           ru.updatefile("configLogger.txt")
           ru.raw_zero = ru.mylist_reg_section1[780]  
           ru.mylist_reg_section1[780] = (ru.raw_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
           ru.mylist_reg_section1[782] = (ru.raw_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
           ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
           ru.mylist_reg_section1[778] = (ru.raw_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
           ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
           ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
           

       #print(ru.raw_offset, ru.raw_slop)
       
    elif(ru.mylist_reg_section1[788]==0): #Set Zero (offset)None Active
          raw_hx= int(sum_data_hx711) #Save to Raw value as point caribrate loadcell, modify by YA 20/2/2025
          #print(raw_hx)
          ru.mylist_reg_section1[764] = ( raw_hx& 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
          ru.mylist_reg_section1[766] = (raw_hx & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
          weigth_raw=   raw_hx # -  ru.raw_zero
          #print(weigth_raw,ru.raw_zero,ru.raw_slop,ru.raw_slop*0.000001,weigth_raw-ru.raw_zero,ru.raw_offset*0.0001)
          weigth_units=  int(100*((ru.raw_slop*0.000001)*(weigth_raw-ru.raw_zero)))
          #weigth_units= int(0.0092*weigth_raw - 2929.37)
          if weigth_raw < ru.raw_zero*1.00002:
              weigth_units =0
              
          #print(f"weigth_units:{weigth_units}")
          
          #weigth_units= int(0.0092*weigth_raw - 2929.37)
          ru.mylist_reg_section1[2] = (weigth_units & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
          ru.mylist_reg_section1[4] = (weigth_units & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
          ru.mylist_reg_section1[768] = ru.mylist_reg_section1[2] # Save Tmp weight Unit Hi Byte [Hi, Lo]
          ru.mylist_reg_section1[770] = ru.mylist_reg_section1[4] # Save Tmp weight Unit Lo Byte [Hi, Lo]
          ru.mylist_reg_section1[10] =  int(weigth_units/ru.tmp_unit_part ) # NumberPart in Box
          
          #ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
          #ru.mylist_reg_section1[778] = (ru.raw_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
          #ru.mylist_reg_section1[772] = (ru.raw_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
          #ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
          timer_count=0
          #print('Unit ',    weigth_units,ru.raw_zero, weigth_raw)
          
   
def feedwhatdog(*arg):
    
    wdt.feed()
                
               
def connect_wifi():
    ssid = ru.mylist_reg_section1[136][0:len(ru.mylist_reg_section1[136])-1]
    password = ru.mylist_reg_section1[152][0:len(ru.mylist_reg_section1[152])-1]

    msg = wifi.station(
        ssid,
        password,
        address=['192.168.2.' + str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8']
    )
    msg.turnOn()
    

if __name__ == "__main__":
    
   # global red
   # global green
   # global blue
    
    timer_0 = Timer(0) # Between 0-3 for ESP32
    timer_0.init(mode=Timer.PERIODIC, period=1000, callback= interruption_handler)
    
    timer_2 = Timer(2) # Between 0-3 for ESP32
    
    
    #ru.mylist_reg_section1[788]=1
    ru.raw_offset =   ru.mylist_reg_section1[772]
    ru.raw_slop   =   ru.mylist_reg_section1[776]
    ru.raw_zero   =   ru.mylist_reg_section1[780]
    
    ru.mylist_reg_section1[776] = (ru.raw_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
    ru.mylist_reg_section1[778] = (ru.raw_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
    
    ru.mylist_reg_section1[772] = ( ru.raw_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
    ru.mylist_reg_section1[774] = (ru.raw_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
    
    ru.mylist_reg_section1[780] = ( ru.raw_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
    ru.mylist_reg_section1[782] = (ru.raw_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
    
    ru.mylist_reg_section1[788]=0 # clear Zero
    ru.mylist_reg_section1[20] =0 # Turn off door
    tmpcolor=    ru.mylist_reg_section1[264]
    ru.mylist_reg_section1[264] = (tmpcolor & 0x00FF0000)>>8
    ru.mylist_reg_section1[266] = (tmpcolor & 0x0000FFFF)
    
    ru.mylist_reg_section1[264] =  (ru.tmp_rgb_p1  &0x00FF0000)>> 16 # Red LED Byte pettern 1
    ru.mylist_reg_section1[266] =  (ru.tmp_rgb_p1 &0x0000FFFF) #Green and blue color pettern 1
   
    ru.mylist_reg_section1[48] =0 # Clear reset system
    #('color ', red, green ,blue)
    #print(ru.raw_offset, ru.raw_slop, ru.raw_zero)
    #print('id' , ru.mylist_reg_section1[0], external_id)
    for i in range(3):
      pin_Buzzer.on()
      sleep(0.1)
      pin_Buzzer.off()
      sleep(0.1)
      
      
    pir = Pin(pin_OUT, Pin.IN)
    pir.irq(trigger=Pin.IRQ_FALLING, handler=handle_interrupt)


   
    while True:
        
        wdt.feed()
        ru.QueryCommandSlave(ru.mylist_reg_section1[0])
       
       
        if ru.mylist_reg_section1[22] == 1 : # turn on Lamp
           red = (ru.mylist_reg_section1[264] & 0x00FF) 
           green = (ru.mylist_reg_section1[266] & 0xFF00)>>8
           blue  = (ru.mylist_reg_section1[266] & 0x00FF)
           pixels.fill((red,green,blue))
           pixels.write()
           ru.mylist_reg_section1[22] = 255 # Disable turn LED
        elif ru.mylist_reg_section1[22] == 0 : #turn off Lamp
           pixels.fill((0,0,0))
           pixels.write()
           ru.mylist_reg_section1[22] = 255 # Disable turn LED
           
        if ru.mylist_reg_section1[48] == 1 :# Reset system
           reset()
           #timer_0.deinit()
           
        if ru.mylist_reg_section1[20] == 1 :# Enbale Door
            #print('Timer 1 Start')
            pin_DOOR.on()
            pin_led_onboard.on()
            timer_1 = Timer(1) # Between 0-3 for ESP32
            timer_1.init(mode=Timer.PERIODIC, period=1000, callback= interruption_handler_timer1)
            count = 0
            ru.mylist_reg_section1[20] =0
            
            
        if ru.mylist_reg_section1[24] ==1 : #Enable buzzer
            pin_Buzzer.on()
        elif ru.mylist_reg_section1[24] ==0 : #Enable buzzer
            pin_Buzzer.off()
            
        if ru.mylist_reg_section1[100] ==1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            msg = wifi.hotspot(
                str(ru.mylist_reg_section1[104]) + str(ru.mylist_reg_section1[0]),
                ru.mylist_reg_section1[120],
                address=['192.168.2.' + str(ru.mylist_reg_section1[0]), '255.255.255.0', '192.168.2.1', '8.8.8.8']
            )
            msg.turnOn()
            ru.mylist_reg_section1[100] = 3
        elif  ru.mylist_reg_section1[100] ==0:
            timer_2.deinit()
            ru.mylist_reg_section1[100] = 3
        if ru.mylist_reg_section1[102] ==1:
            timer_2.init(mode=Timer.PERIODIC, period=1000, callback=feedwhatdog)
            _thread.start_new_thread(connect_wifi, ())

            
            ru.mylist_reg_section1[102] = 0
        pass


