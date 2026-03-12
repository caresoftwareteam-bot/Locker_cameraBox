
import os
import sys
from machine import Pin, UART, Timer, reset
from time import sleep
import array as ar


class ModBusProtocol :
    
    #-------file system-------#
    fileHandle=0
    BUFFER_REGISTER =800
    mylist_reg_section1=[BUFFER_REGISTER]
    for i in range( BUFFER_REGISTER):
            mylist_reg_section1.append(0)
            
    mylist_size_section1=[BUFFER_REGISTER]
    for i in range( BUFFER_REGISTER):
            mylist_size_section1.append(0)
            
    filebuffer=[BUFFER_REGISTER]
    for i in range( BUFFER_REGISTER):
            filebuffer.append(0)
            
    title_txt=0;
    header_txt=0;
    exfile=0
    
    
    #--------------------------#
    
    pin_dg1=0
    pin_dg2=0
    pin_dg3=0
    pin_dg4=0
    pin_dg5=0
    
    raw_slop=0
    raw_offset=0
    raw_zero=0
    
    tmp_slop =0
    tmp_offset=0
    tmp_zero=0
    tmp_unit_part =0
    tmp_idoffset=0
    tmp_baudrate=0
    tmp_rgb_p1=0
    
    count_in=0
    count_out=0
   
    MAX_BUFFER =256
    buffer_data=[256]
    strMsg ='0'
    res=0
    save_res =0
    isOK=0
    
   
    
    for i in range(MAX_BUFFER):
        buffer_data.append(0)
        

      
    def __init__(self, uart_port,  mybaudrate, pin_tx=17,pin_rx=18,  pin_enable=16):
        global time_per_bit
        global Delay
        global DelayT1_5s
        global DelayT3_5s
        global Delaystopbit

       
 
        #self.uart = UART(uart_port, mybaudrate)
        #self.uart = UART(uart_port, baudrate=mybaudrate, tx=17, rx=13)
        self.uart=UART(uart_port, baudrate=mybaudrate, tx=pin_tx, rx=pin_rx)#tx pin 17, rx pin 18
        print(mybaudrate)
        Delaystopbit = 12/mybaudrate
        
        if(mybaudrate > 19200):
            #DelayT1_5s = 750/1000000.0
            #DelayT3_5s = 1750/1000000.0
            DelayT1_5s = (15000000/mybaudrate)/1000000.0
            DelayT3_5s = (35000000/mybaudrate)/1000000.0
        else:
            DelayT1_5s = (15000000/mybaudrate)/1000000.0
            DelayT3_5s = (35000000/mybaudrate)/1000000.0
        
       
        #print( DelayT1_5s, DelayT3_5s)
       
        self.pin_enable = Pin(pin_enable, mode = Pin.OUT)
        self.pin_enable.off();
        
     
        #Set pin dif switch
      
       
    #methods
    
    def GetID(self):
        external_id=0
        """
        external_id   =  self.pin_dg5.value() 
        external_id   <<= 1 
        external_id   |= self.pin_dg4.value()
        external_id   <<=1
        external_id   |= self.pin_dg3.value()
        external_id   <<=1
        external_id   |= self.pin_dg2.value()
        external_id   <<=1
        """
        external_id   = self.pin_dg1.value()
        
        return external_id
    
    

    def ModBusCRC(self,data): 
        crc =0xFFFF
        length=len(data)-2;
        #print(length)
        for pos in range(0,length):
            crc ^=data[pos]
            #print(data[pos])
            for i in range(8):
                if( (crc & 0x0001) != False):
                    crc >>= 1
                    crc ^= 0xA001
                    
                else:
                    crc >>= 1
        #print('cal crc', crc)
        return crc
    
    def WriteSig(self, id, start_addr_reg, data ):
        global time_per_bit
        global Delay
        global DelayT1_5s
        global DelayT3_5s
 
        block_data=ar.array('B',[0, 0,0, 0, 0, 0,0,0])
        
     
        func_code = 0x06 #Write Sigle (Object type: Holding register)
        reg_hi= ((start_addr_reg &0xFF00)>>8)
        reg_lo= (start_addr_reg &0x00FF)
        data_hi = ((data&0xFF00)>>8)
        data_lo = (data & 0x00FF)
        
        block_data = ar.array('B',[id, func_code,reg_hi, reg_lo, data_hi, data_lo,0,0])
        
        data_len = 8; #8byte = 8*8 = 64bit
        crc = self.ModBusCRC(block_data)
        crc_hi = ((crc&0xFF00)>>8)
        crc_lo = (crc & 0x00FF)
        
        block_data[6] =  crc_lo
        block_data[7] =  crc_hi
     
        
        
        #byte_array = bytearray([0x41, 0x42, 0x43, 0x44])
        char_one = bytearray([0])
        #print('WS+++', block_data)
       
       
        self.pin_enable.on()
        self.uart.flush()
        for i in range (data_len):
            char_one[0] =block_data[i]
            self.uart.write(char_one)
            sleep(DelayT1_5s)
      
        sleep(DelayT3_5s)
        
        self.pin_enable.off()
        self.uart.flush()
        
        
    def WriteMultiple(self, myId, start_addr_reg, quantity_reg, buffer_byte_data):# Master
        global time_per_bit
        global Delay
        global DelayT1_5s
        global DelayT3_5s
 
        
    
        count_byte = len(buffer_byte_data)
        
        mylist_buffer=[]
        for i in range((count_byte)+9): # Create index list write (id(1) + function_code(1) + start_addr(2) + Quantity reg(2) + byte count(1)+  Data(2*quantity_reg)+crc(2))
                mylist_buffer.append(0)
        
        mylist_buffer[0] = myId
        mylist_buffer[1] = 0x10 # function code Write Multiple Register
        reg_hi= ((start_addr_reg &0xFF00)>>8)
        reg_lo= (start_addr_reg &0x00FF)
        mylist_buffer[2] = reg_hi
        mylist_buffer[3] = reg_lo
        quantity_reg_hi= ((quantity_reg &0xFF00)>>8)
        quantity_reg_lo= (quantity_reg &0x00FF)
        mylist_buffer[4] = quantity_reg_hi
        mylist_buffer[5] = quantity_reg_lo
        
        if(count_byte <= 255):
            mylist_buffer[6] = count_byte
        else:
            return 0
        
        
        encoded_bytes =  buffer_byte_data.encode("UTF-8")
        #print( encoded_bytes)
        
        #print('count byte', count_byte)
        for i in range(count_byte):
           mylist_buffer[7+i] =  encoded_bytes[i]# Hi byte, Lo byte
           #print(i, mylist_buffer[7+i], encoded_bytes[i])
        
       
             
            
        
         
        crc = self.ModBusCRC(mylist_buffer)
        #print('crc',crc)
        crc_hi = ((crc&0xFF00)>>8)
        crc_lo = (crc & 0x00FF)
        byte_count = (count_byte)+9
        mylist_buffer[byte_count-2] = crc_lo
        mylist_buffer[byte_count-1] = crc_hi
        block_data=ar.array('B',mylist_buffer)
        char_one = bytearray([0])
        
        #print('MuL', block_data)
        #print("data len:")
        #print(byte_count)
        
      
        
        
        self.pin_enable.on()
        self.uart.flush()
        for i in range (byte_count):
            char_one[0] =block_data[i]
            self.uart.write(char_one)
            sleep(DelayT1_5s)
            
        self.uart.write("\r")
        sleep(DelayT1_5s)
        self.uart.write("\n")
        sleep(DelayT1_5s)
      
        sleep(DelayT3_5s)
        
        self.pin_enable.off()
        self.uart.flush()
        
        
        
               
        
    def ReadRegister(self, id, function_code,start_reg, number_reg): #Master
        global time_per_bit
        global Delay
        global DelayT1_5s
        global DelayT3_5s
        
        if  number_reg <=32 :
             #------Step Write for Read Input Register------------------#
            block_data=ar.array('B',[0,0,0, 0, 0, 0,0,0])
            func_code = function_code #Read-only (Object type: Input registers ) =0x04
            reg_hi= ((start_reg &0xFF00)>>8)
            reg_lo= (start_reg &0x00FF)
            
            
            
            number_reg_hi = ((number_reg&0xFF00)>>8)
            number_reg_lo = (number_reg & 0x00FF)
           
           
            
            data_len = 8; #8byte = 8*8 = 64bit
            block_data = ar.array('B',[id, func_code, reg_hi, reg_lo,  number_reg_hi, number_reg_lo, 0, 0])
            crc = self.ModBusCRC(block_data)
            
            crc_hi = ((crc&0xFF00)>>8)
            crc_lo = (crc&0x00FF)
            block_data[6] = crc_lo
            block_data[7] = crc_hi
           
            char_one = bytearray([0])
            
            #print('W', block_data)
            
           # mylist_buffer=[]
           #for i in range((number_reg*2)+5): # Create index list from return packet read command (id(1) + function_code(1) + byte count(1)+ Data(2*number_reg)+crc(2))
           #   mylist_buffer.append(0)
            
          
            self.pin_enable.on()
            self.uart.flush()
            for i in range (data_len):
                char_one[0] =block_data[i]
                self.uart.write(char_one)   
                sleep(DelayT1_5s)
      
            self.uart.write('\r')   
            sleep(DelayT1_5s)
            self.uart.write('\n')   
            sleep(DelayT1_5s)
            
            sleep(DelayT3_5s)
          
            self.pin_enable.off()
            
            #self.uart.flush()
            #------Step Read Input Register-----------------------------#
           
            #self.QueryCommandMaster(id,  number_reg)
            
        else:
            return False
        
    def ReadResponse(self,id,function_code,number_reg,buffer_data): #Slave
         global time_per_bit
         global Delay
         
         global DelayT1_5s
         global DelayT3_5s
         global Delaystopbit
         mylist_buffer=[]
         for i in range((number_reg*2)+5): # Create index list from return packet read command (id(1) + function_code(1) + byte count(1)+ Data(2*number_reg)+crc(2))
                mylist_buffer.append(0)
                
         mylist_buffer[0] =  id 
         func_code = function_code #Read-only (Object type: Input registers ) =0x04
         mylist_buffer[1] =  func_code
         byte_count = number_reg*2
         mylist_buffer[2] = byte_count
         #print(len(mylist_buffer))
         j=0
         
         for i in range(number_reg):
           mylist_buffer[3+j] = ((buffer_data[i] &0xFF00)>>8) # Hi byte
           j= j+1
           mylist_buffer[3+j] = (buffer_data[i]&0x00FF) # Lo byte
           j= j+1
             
            
            
         
         
         crc = self.ModBusCRC(mylist_buffer)
         crc_hi = ((crc&0xFF00)>>8)
         crc_lo = (crc & 0x00FF)
         
         mylist_buffer[byte_count+3] = crc_lo
         mylist_buffer[byte_count+4] = crc_hi
         block_data=ar.array('B',mylist_buffer)
         #print('R',mylist_buffer)
         
         char_one = bytearray([0])
         data_len = (number_reg*2)+5
         self.pin_enable.on()
         self.uart.flush()
         #print(block_data)
         #print(type(block_data))
         #self.uart.write(b'\x01\x02\x03\x04\x05')
         self.uart.write(block_data)
         #self.uart.write(block_data) 
         #for i in range (data_len):
         #       char_one[0] =block_data[i]
         #       self.uart.write(char_one)   
                #sleep(DelayT1_5s)
               
         self.uart.write('\r\n')   
         #sleep(DelayT1_5s)
         #sleep(DelayT1_5s)
      
         #sleep(DelayT3_5s)
         n=len(block_data)+5
         
         sleep(n*Delaystopbit)
         self.pin_enable.off()
         self.uart.flush()
         
    def WriteResponse(self,myId,function_code, address, Qty): #Slave
         global time_per_bit
         global Delay
         
         global DelayT1_5s
         global DelayT3_5s
         data_len = 8
         mylist_buffer=[]
         for i in range(data_len): #  (id(1) + function_code(1) + register(2)+ Quantity(2)+ crc(2))
                mylist_buffer.append(0)
                
         mylist_buffer[0] =  myId
         func_code = function_code #Read-only (Object type: Input registers ) =0x04
         mylist_buffer[1] =  func_code
         mylist_buffer[2] = (address &0xFF00)>>8
         mylist_buffer[3] = (address &0x00FF)
         mylist_buffer[4] = (Qty&0xFF00)>>8
         mylist_buffer[5] = (Qty&0x00FF)
       
         #print(Qty)   
         crc = self.ModBusCRC(mylist_buffer)
         crc_hi = ((crc&0xFF00)>>8)
         crc_lo = (crc & 0x00FF)
         
         mylist_buffer[6] = crc_lo
         mylist_buffer[7] = crc_hi
         block_data=ar.array('B',mylist_buffer)
         #print('R',mylist_buffer)
         
         char_one = bytearray([0])
      
         self.pin_enable.on()
         self.uart.flush()
         for i in range (data_len):
                char_one[0] =block_data[i]
                self.uart.write(char_one)   
                sleep(DelayT1_5s)
                
         self.uart.write('\r')   
         sleep(DelayT1_5s)
         self.uart.write('\n')   
         sleep(DelayT1_5s)
      
         sleep(DelayT3_5s)
            
         self.pin_enable.off()
         self.uart.flush()
         
         
     
        
         
         
     
        
    def read_buffer(self,buffer_data):
         #buffer_data=ar.array('B',[0, 0,0, 0, 0, 0,0,0])
         #self.uart.readinto(buffer_data,8)
         #self.uart.readinto(buffer_data,8) ## double read bufer
            
          return buffer_data
         #print('R',buffer_data)
        
    def QueryCommandSlave(self, myId): #Slave
            
            end_marker_r = 13 # Change to the marker you are expecting
            end_marker_n = 10  # Change to the marker you are expecting
            global DelayT1_5s
            global DelayT3_5s
          
            try : 
                mylist_query=[0,0,0,0] # Slave ID, Function code, Start Address, Quantity Register(byte)/ Data Write
                block_data=ar.array('B',self.buffer_data)
                #print(block_data[0],myId)
           
                #block_data = self.read_buffer(block_data)
              
                if self.uart.any() > 0 :
                    
                    
                    buffer=  self.uart.read(1)
                    #print(buffer)
                    self.buffer_data[self.res] = (int.from_bytes(buffer,"big"))
                   # qu.put((int.from_bytes(buffer,"big")))
                 
                    #print(qu.get())
                    self.res +=1
                    #print( self.buffer_data[self.res-1], self.buffer_data[self.res-2])
            
                    if(( self.buffer_data[self.res-2] == end_marker_r) and (self.buffer_data[self.res-1] == end_marker_n)):
                           #print('q', self.buffer_data[0: self.res])
                           self.save_res = self.res
                           self.isOK=1
                else:
                    
                     self.res =0
                     
                
                #sleep(DelayT1_5s)
                
                if(self.isOK==1):
                        self.isOK=0
                      
                          
                        if (self.save_res >= 8):
                            #print('q', self.buffer_data[0: self.save_res])
                            if block_data[0] == 254:
                                block_data[0] = myId
                                  
                            max_len_packet =0;
                            if self.buffer_data[1] ==0x04 : # Read input register only
                                max_len_packet=8; # 8 byte
                            elif self.buffer_data[1] == 0x06 : # Write single register
                                max_len_packet=8; 
                            elif self.buffer_data[1] ==0x10 : # Write Multuple  register
                                byte_count = self.buffer_data[6] # Byte count (data byte)
                                max_len_packet = byte_count+9; # Create index  (id(1) + function_code(1) + start_addr(2) + Quantity reg(2) + byte count(1)+  Data(2*quantity_reg)+crc(2))
                            #print('len',  byte_count ,max_len_packet )
                            #print(block_data[0])
                            
                            
                            if not block_data[0]==myId:
                                #self.pin_enable.off() # active RX 
                                return False
                            crc = self.ModBusCRC(self.buffer_data[0:max_len_packet] )
                            crc_bus = ( self.buffer_data[max_len_packet-1]  << 8) #hi Byte 8
                            crc_bus |=  self.buffer_data[max_len_packet-2] #hi byte orlo byte
                            #print(crc_bus,crc)
                            if(crc==crc_bus):
                               if(block_data[0]==myId and block_data[1]==0x04):  # Read input register only
                                   mylist_query[0]= block_data[0]# Slave Id
                                   mylist_query[1]= block_data[1]# Function code
                                   mylist_query[2]= (block_data[2] <<8 )| block_data[3] # Start Address
                                   mylist_query[3]= (block_data[4] << 8) | block_data[5] # Quantity Register(byte)
                                   self.SlaveCommandTable(myId,mylist_query)
                                   return mylist_query
                               elif (block_data[0]==myId and block_data[1]==0x06): # Write single register
                                   mylist_query[0]= block_data[0]# Slave Id
                                   mylist_query[1]= block_data[1]# Function code
                                   mylist_query[2]= (block_data[2] <<8 )| block_data[3] # Start Address
                                   mylist_query[3]= (block_data[4] << 8) | block_data[5] # Data write Register(byte)
                                   self.SlaveCommandTable(myId,mylist_query)
                                   return mylist_query
                               elif (block_data[0]==myId and block_data[1]==0x10): # Write Multuple  register
                                   mylist_query_multiple=[]
                                   quantity_reg = (block_data[4]<<8) | block_data[5]
                                   count_byte = block_data[6] # count byte data max 255 char
                                   for i in range(count_byte+5): # Slave ID(1), Function code(1), Start Address(1), Quantity Register(1), count_byte(1),Data(N),crc(2)
                                       mylist_query_multiple.append(0)
                                       
                                   mylist_query_multiple[0] =  block_data[0] #ID
                                   mylist_query_multiple[1] =  block_data[1] # function code
                                   mylist_query_multiple[2] =  (block_data[2] << 8)| block_data[3] # Start address
                                   mylist_query_multiple[3] =  quantity_reg # Quantity Register
                                   mylist_query_multiple[4] =  count_byte; 
                                   #print(block_data[7],block_data[8],block_data[9],block_data[10])
                                   
                                   if mylist_query_multiple[2] == 18 : # Write_Register_file
                                       strmsg =[]
                                       for i in range(count_byte):
                                           strmsg.append(0)
                                           
                                       for i in range(count_byte):
                                            mylist_query_multiple[5+i] = block_data[7+i] #  Data  register Hi,Lo byte
                                            strmsg[i] =  chr( mylist_query_multiple[5+i])
                                            #print('M',str(mylist_query_multiple[5+i]),strmsg[i])
                                    
                                       #print((strmsg[2]))
                                       new = ""       
                                       # traverse in the string
                                       data_sp_addr =new.join(strmsg).split(",")
                                       #print(data_sp_addr, data_sp_addr[2])
                                       new2 = ""
                                       #print(new2.join(strmsg), data_sp_addr)
                                       self.filebuffer[int(data_sp_addr[2])]= new2.join(strmsg).split(",")
                                       #print(self.filebuffer[int(data_sp_addr[2])])
                                       self.WriteResponse(myId,mylist_query_multiple[1], mylist_query_multiple[2], count_byte) #Slave
                                       #print(strmsg[0]+strmsg[1]+strmsg[2],len(strmsg))
                                   else:
                                          
                                          if(mylist_query_multiple[2] >= 104  and  mylist_query_multiple[2] <= 152):
                                              
                                                  strmsg =[]
                                                  for i in range(count_byte):
                                                       strmsg.append(0)
                                                  for i in range(count_byte):
                                                    strmsg[i] =  chr(block_data[7+i])
                                                    
                                                  #print(strmsg)
                                                  new = ""       
                                                  # traverse in the string
                                                  str_connect =new.join(strmsg).split(",")
                                                  my_string = ' '.join(str_connect)
                                                  #print(str_connect)
                                              
                                                  #print(mylist_query_multiple[2])
                                                  #print(my_string)
                                                  
                                                  self.mylist_reg_section1[776] =  self.tmp_slop
                                                  self.mylist_reg_section1[772] =  self.tmp_offset
                                                  self.mylist_reg_section1[780] =  self.tmp_zero
                                                  self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                                                  if mylist_query_multiple[2] == 104 : #SSID ACC.
                                                      self.mylist_reg_section1[104] =  my_string
                                                  
                                                  elif mylist_query_multiple[2] == 120 : # Pass Acc.
                                                      self.mylist_reg_section1[120] =  my_string
                                                      
                                                  elif mylist_query_multiple[2] == 136 : #SSID Client.
                                                      self.mylist_reg_section1[136] =  my_string
                                                      
                                                  elif mylist_query_multiple[2] == 152 : #Pass Client.
                                                      self.mylist_reg_section1[152] =  my_string
                                                      
                                                  self.updatefile("configLogger.txt")
                                                  self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                                                  self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                  self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                  self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                  self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                  self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                  self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                     
                                                       
                                          else:
                                              
                                                  j=0
                                                  for i in range(quantity_reg):
                                                      self.mylist_reg_section1[mylist_query_multiple[2]+j] = block_data[7+j]<<8 | block_data[8+j] #  Data  register
                                                      j= j+2
                                                  if(mylist_query_multiple[2] == 776): # set  slop loadcell to write file
                                                      #print(block_data[7],block_data[8],block_data[9], block_data[10])
                                                      data_ar=ar.array('B',[block_data[7],block_data[8],block_data[9], block_data[10]])
                                                      self.raw_slop=self.convertByteToIn32(data_ar)
                                                      self.mylist_reg_section1[776] =  self.raw_slop
                                                      self.tmp_slop =  self.raw_slop
                                                      self.mylist_reg_section1[772] =  self.tmp_offset
                                                      self.mylist_reg_section1[780] =  self.tmp_zero
                                                      self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                                                      #self.tmp_slop = self.mylist_reg_section1[776]
                                                      #print('raw slop ' ,self.mylist_reg_section1[776])
                                                      #print('addr ',mylist_query_multiple[2] , ' :'   ,  self.raw_slop)
                                                      self.updatefile("configLogger.txt")
                                                      self.mylist_reg_section1[776] =block_data[7] << 8 |  block_data[8]
                                                      self.mylist_reg_section1[778] =block_data[9] << 8 |  block_data[10]
                                                      self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                                                    
                                                      #print('file :',  self.mylist_reg_section1[776], self.mylist_reg_section1[778])
                                                      
                                                  elif(mylist_query_multiple[2] == 772): # set  offset loadcell to write file
                                                      #print(block_data[7],block_data[8],block_data[9], block_data[10])
                                                      data_ar=ar.array('B',[block_data[7],block_data[8],block_data[9], block_data[10]])
                                                      self.raw_offset=self.convertByteToIn32(data_ar)
                                                      self.mylist_reg_section1[772] =  self.raw_offset
                                                      self.tmp_offset =  self.raw_offset
                                                      self.mylist_reg_section1[776] =  self.tmp_slop
                                                      self.mylist_reg_section1[780] =  self.tmp_zero 
                                                      self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                                                      #print('raw offset ' ,self.mylist_reg_section1[772])
                                                      #print( 'addr ',mylist_query_multiple[2] , ' :'   ,  self.raw_offset)
                                                      self.updatefile("configLogger.txt")
                                                      self.mylist_reg_section1[772] =block_data[7] << 8 |  block_data[8]
                                                      self.mylist_reg_section1[774] =block_data[9] << 8 |  block_data[10]
                                                      self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                      self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                                                      
                                                  elif(mylist_query_multiple[2] == 264): # Pattern 1 Color RGB
                                                      
                                                      self.mylist_reg_section1[22]  =1 # Enable turn LED
                                                      
                                                      if (block_data[7]& 0x01) == 1: #Eenable write file
                                                            data_ar=ar.array('B',[(block_data[7]&0x00),block_data[8],block_data[9], block_data[10]])
                                                            self.tmp_rgb_p1=self.convertByteToIn32(data_ar)
                                                            tmp_byte_hi = self.mylist_reg_section1[264]
                                                            self.mylist_reg_section1[264] = self.tmp_rgb_p1
                                                            self.mylist_reg_section1[776] =  self.tmp_slop
                                                            self.mylist_reg_section1[772] =  self.tmp_offset
                                                            self.mylist_reg_section1[780] =  self.tmp_zero 
                                                            self.updatefile("configLogger.txt")
                                                            
                                                            self.mylist_reg_section1[264] =  tmp_byte_hi
                                                            self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                            self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                            self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                            self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                            self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                                            self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                                            
                                                            
                                                      
                                                      #print('addr RGB',mylist_query_multiple[2])
                                                      #print(block_data[7],block_data[8],block_data[9], block_data[10])
                                                      #print('RGB BLOC :',  self.mylist_reg_section1[264], self.mylist_reg_section1[266])
                                 
                                                  self.WriteResponse(myId,mylist_query_multiple[1] , mylist_query_multiple[2], quantity_reg) #Slave
                                              
                                   
                                   return mylist_query_multiple
                                
                            else:
                                    self.pin_enable.off() # active RX 
                                    return False
                                    
                                      
                                   
                        else:
                                 self.pin_enable.off() # active RX 
                                 return False
                            
            except Exception as e:
                pass
        
    
    def QueryCommandMaster(self,myId, number_reg):
         
          mylist_buffer=[]
          for i in range((number_reg*2)+5): # Create index list from return packet read command (id(1) + function_code(1) + byte count(1)+ Data(2*number_reg)+crc(2))
                mylist_buffer.append(0)
                
          block_data=ar.array('B', mylist_buffer)
          block_data =self.read_buffer(block_data)
          #print('R',block_data)
          
          crc  = self.ModBusCRC(block_data)
          packet_byte_count =  (number_reg*2)+5;
          crc_bus = ( block_data[packet_byte_count-1]) << 8  ## Hi byte CRC
          crc_bus |=  block_data[packet_byte_count-2]  # Lo byte
          mylist_data=[]
          for i in range(number_reg+3):
            mylist_data.append(0)
          j=0
        
          if(crc ==crc_bus):
              if(block_data[0]==myId):
                 mylist_data[0] = block_data[0] # Slave ID
                 mylist_data[1] = block_data[1] # Function Code
                 mylist_data[2] = number_reg # Number register
                 for i in range(number_reg):
                     mylist_data[3+i] = (block_data[3+j] << 8)| block_data[4+j]
                     j =j+2
                 self.count_out = self.count_out +1
                 return mylist_data
          else:
               self.count_in = self.count_in +1
               return False
          
    
          
    def SlaveCommandTable(self,myId,mylist_query):
        if mylist_query != False :
         
                 
             if mylist_query[1]==4: #function code Read input Register
                   
                index=0
                cnt=0
                n=0
                offset=0
                mylist_data=[]
                for i in range(mylist_query[3]):# Create list index from Quantity Register
                     mylist_data.append(0)
                #print("ok1")         
                if mylist_query[2] !=16:  # Get Register address file
                      #ndex = int(mylist_query[2]/2) #get index Register
                      #print("ok2  " ,  mylist_query[2])  
                      if index < 0: index=0
                      if (mylist_query[2] >= 104 ) and   (mylist_query[2] <=  152):
                          #xr =0
                          n= mylist_query[2]
                          #xr = self.filebuffer[n]
                          
                          #print('xr[4] '+ xr[4])
                          text_nopasce=""
                          for i in self.mylist_reg_section1[n] :
                              if(not i.isspace()):
                                 text_nopasce+=i
                                 
                          self.WriteMultiple( myId, n, 1, text_nopasce)# Master
                          
                      else:
                           
                          for i in range(mylist_query[3]):
                              mylist_data[i] =self.mylist_reg_section1[mylist_query[2]+cnt]
                              cnt +=2
                          self.ReadResponse(myId, 4, mylist_query[3], mylist_data) #Slave
                          pass 
                          
                          
                else:
                      pass
                      #print("file ok")
                      #self.loadfile("configLogger.txt")
                      #print("file ok2")
                      #self.readfile("configLogger.txt")
                      xr =0
                      new = "" 
                      #for i in range(self.BUFFER_REGISTER):
                      n= mylist_query[3]
                      offset=int(self.mylist_size_section1[n])
                      #print(offset)
                      if offset !=0:
                                    xr = self.filebuffer[n]
                                    
                                    #new = ""       
                                       # traverse in the string
                                    #xf =new.join(xr).split(",")
                                    #print("len" + len(xr))
                                    
                                    joinstr = xr[0] + ','+ xr[1] + ',' + xr[2] + ',' + xr[3] + ',' + xr[4]
                                    #print(joinstr)
                                    self.WriteMultiple( myId, n, 1, joinstr)# Master
                                    #sleep(0.2)
                                    #print("read file complete: ",n)
                      """                        
                      if  offset ==0:
                           n =n+2
                      else :
                           n = n+offset
                      """
                                 
                     
                 
                               
                   
             elif mylist_query[1]==6: #function code write one Register
                  if mylist_query[2] >=0 and mylist_query[2] <= 1024:  # Start Address Section 1
                     if mylist_query[2] ==44 : #Write file to flash
                         self.mylist_reg_section1[mylist_query[2]] = mylist_query[3]
                         self.writefile("configLogger.txt")
                         self.WriteResponse( mylist_query[0],mylist_query[1], mylist_query[2], 1) #Slave
                     else:
                          #print('Write single register')
                          #self.mylist_reg_section1[mylist_query[2]] = mylist_query[3]
                          self.mylist_reg_section1[mylist_query[2]] = mylist_query[3]
                          
                          if(mylist_query[2] == 784 ):   # Address of set Set Weight  per device, 
                             self.tmp_unit_part = self.mylist_reg_section1[mylist_query[2]]
                             self.mylist_reg_section1[776] =  self.tmp_slop
                             self.mylist_reg_section1[772] =  self.tmp_offset
                             self.mylist_reg_section1[780] =  self.tmp_zero
                             self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                             
                             self.updatefile("configLogger.txt")
                             self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                          elif  (mylist_query[2] == 14):# ID and id offset
                             self.tmp_id_offset = self.mylist_reg_section1[mylist_query[2]]
                             self.mylist_reg_section1[776] =  self.tmp_slop
                             self.mylist_reg_section1[772] =  self.tmp_offset
                             self.mylist_reg_section1[780] =  self.tmp_zero
                             self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                             self.updatefile("configLogger.txt")
                             self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                             self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                             self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                             reset()
                          elif  (mylist_query[2] == 12):# Change baudrate
                                 #print('write adress 12')
                                 
                                 self.tmp_baudrate = self.mylist_reg_section1[mylist_query[2]]
                                 #print('baudrate ' ,self.tmp_baudrate  )
                                 self.mylist_reg_section1[776] =  self.tmp_slop
                                 self.mylist_reg_section1[772] =  self.tmp_offset
                                 self.mylist_reg_section1[780] =  self.tmp_zero
                                 self.mylist_reg_section1[264] =  self.tmp_rgb_p1
                                 self.updatefile("configLogger.txt")
                                 self.mylist_reg_section1[776] = (self.tmp_slop & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[778] = (self.tmp_slop  & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[780] = (self.tmp_zero & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[782] = (self.tmp_zero & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[772] = (self.tmp_offset & 0xFFFF0000)>> 16 #303894 MSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[774] = (self.tmp_offset & 0x0000FFFF)#303894 LSB Byte [Hi, Lo]
                                 self.mylist_reg_section1[264] = (self.tmp_rgb_p1 & 0x00FF0000)>>16
                                 reset()
                                 
                              
                          
                          self.WriteResponse( mylist_query[0],mylist_query[1], mylist_query[2], 1) #Slave
                 
                      
                        
        else:
            #print(mylist_query )
            return False
     
    
        
    
        
        
    def loadfile(self, filename):
             self.fileHandle = open(filename,"rt")
             #print( self.fileHandle)
             
             self.title_txt=self.fileHandle.readline().rstrip("\n")
             #print(self.title_txt)
             self.header_txt=self.fileHandle.readline().rstrip("\n")
             #a=self.fileHandle.readline().rstrip("\n")
             #print(self.header_txt)
             #print(a)
             
             
             while True:
                   try:
                       xf = self.fileHandle.readline().rstrip("\n")
                      
                       xr =  xf.split(",")
                       
                       self.filebuffer[int(xr[2])] = xr
                  
                       if xr[0] != '':
                         
                           if int(xr[2]) >=104 and  int(xr[2]) <=152 :
                                #print(xr[2],xr[4])
                                self.mylist_reg_section1[int(xr[2])] = xr[4] # record value in file
                                self.mylist_size_section1[int(xr[2])] =  int(xr[3]) # record size of data in file
                                #print( int(xr[2]),  self.mylist_size_section1[int(xr[2])], self.mylist_reg_section1[int(xr[2])] )
                           else : 
                                self.mylist_reg_section1[int(xr[2])] = int(xr[4]) # record value in file
                                self.mylist_size_section1[int(xr[2])] =  int(xr[3]) # record size of data in file
                                #print( int(xr[2]),  self.mylist_size_section1[int(xr[2])], self.mylist_reg_section1[int(xr[2])] )
                                
                       else:
                            break
                       
                     
                             
                       pass
                   except Exception as e:
                       break
                       pass
                
             
             
             self.fileHandle.close()
             pass
    
    def readfile(self,filename) :
        
             self.fileHandle = open(filename,"r")
             #print( self.fileHandle)
             
             self.title_txt=self.fileHandle.readline().rstrip("\n")
             self.header_txt=self.fileHandle.readline().rstrip("\n")
             #print(self.title_txt)
             #print(self.header_txt)
             while True:
                   try:
                       self.exfile = self.fileHandle.readline().rstrip("\n")
                       xr =  self.exfile.split(",")
                       self.filebuffer[int(xr[2])] = xr;
                       
                       #print(self.filebuffer[int(xr[2])])
                       if self.exfile == '':
                          break
                    
                   except Exception as e:
                       break
                       pass
                    
             self.fileHandle.close()
             #print('exit read file')
             
             
    def updatefile(self, filename):
            self.fileHandle = open(filename,"w")
            #self.title_txt=self.fileHandle.readline().rstrip("\n")
            #self.header_txt=self.fileHandle.readline().rstrip("\n")
           # print(self.title_txt + '@')
            #print(self.header_txt)
            self.fileHandle.write(self.title_txt+'\n')
            self.fileHandle.write(self.header_txt+'\n')
           
            n=0
            offset=0
            
            while True:
                        try:
                               
                              
                               offset=int(self.mylist_size_section1[n])
                               xw =  self.filebuffer[n]
                               
                               if offset !=0:
                                 
                                  xw[3] = str(self.mylist_size_section1[n])
                                  xw[4] = str(self.mylist_reg_section1[n])
                                  msg =   xw[0] +','+ xw[1] +','+ xw[2] +','+ xw[3] +','+ xw[4] + '\n'
                                  self.fileHandle.write(msg)
                                  #sleep(0.01)
                                   
                             
                               if  offset ==0:
                                    n =n+2
                               else :
                                    n = n+offset
                                
                             
                              
                               if(n >= self.BUFFER_REGISTER):
                                   break
                              
                      
                        except Exception as e:
                               print(e)
                               break
                             
                    
                 
            
            self.fileHandle.close()
            #print('exit update file')
        
             
    def writefile(self, filename):
        
            self.fileHandle = open(filename,"w")
            #self.title_txt=self.fileHandle.readline().rstrip("\n")
            #self.header_txt=self.fileHandle.readline().rstrip("\n")
           # print(self.title_txt + '@')
            #print(self.header_txt)
            self.fileHandle.write(self.title_txt+'\n')
            self.fileHandle.write(self.header_txt+'\n')
           
            n=0
            offset=0
            
            while True:
                        try:
                               
                              
                               offset=int(self.mylist_size_section1[n])
                               xw =  self.filebuffer[n]
                               
                               if offset !=0:
                                  msg =   xw[0] +','+ xw[1] +','+ xw[2] +','+ xw[3] +','+ xw[4] + '\n'
                                  self.fileHandle.write(msg)
                                  #sleep(0.01)
                                   
                             
                               if  offset ==0:
                                    n =n+2
                               else :
                                    n = n+offset
                                
                             
                              
                               if(n >= self.BUFFER_REGISTER):
                                   break
                              
                      
                        except Exception as e:
                               print(e)
                               break
                             
                    
                 
            
            self.fileHandle.close()
            #print('exit write file')
          
        
    def projectFunction(self, myID, function_code, address, Qty , data)   :
        
        pass
    def convertByteToIn32(self, data ):
         
         data32 =(data[0] << 8)
         data32 |= data[1]
         data32 <<= 8
         data32 |= data[2]
         data32 <<= 8
         data32 |= data[3]
         num= data32
         num = num & 0xFFFFFFFF
        # If the number is greater than 0x7FFFFFFF, it's a negative number in 32-bit signed integer
         if num >= 0x80000000:
            num -= 0x100000000
         
         #print('num ', num)
       
       
         return (num)
