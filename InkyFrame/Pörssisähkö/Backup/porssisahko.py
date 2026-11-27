import network
import time
import sdcard
import machine
import os
from urllib import urequest
import json
import ntptime
import gc
import pickle
import math
#import inky_frame

gc.collect()

# Setup screen
#screen = PicoGraphics(DISPLAY) # Not needed. Provided by launcher
SCREEN_WIDTH = 0
SCREEN_HEIGHT = 0

# How ofter app is updated
UPDATE_INTERVAL = 60

# Globals
screen = None

#Globals for database
dbCacheData = None
dbCacheGroup = None
        
        
#Time conversion #FIXME kesäaika
timeUTCtoFI = 2*60*60

from pimoroni_i2c import PimoroniI2C
from pcf85063a import PCF85063A

#from picographics import PicoGraphics, DISPLAY_INKY_FRAME as DISPLAY  # 4.0"

# setup inky frame leds and pins
HOLD_VSYS_EN_PIN = 2
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5

LED_WARN_PIN = 6
LED_NETWORK_PIN = 7
LED_BUTTON_A_PIN = 11
LED_BUTTON_B_PIN = 12
LED_BUTTON_C_PIN = 13
LED_BUTTON_D_PIN = 14
LED_BUTTON_E_PIN = 15

#TEST
RP2_GPIO24 = 24
pin24 = machine.Pin(RP2_GPIO24, machine.Pin.IN)

# Button A
button_a_led_pwm = machine.PWM(machine.Pin(LED_BUTTON_A_PIN))
button_b_led_pwm = machine.PWM(machine.Pin(LED_BUTTON_B_PIN))
button_c_led_pwm = machine.PWM(machine.Pin(LED_BUTTON_C_PIN))
button_d_led_pwm = machine.PWM(machine.Pin(LED_BUTTON_D_PIN))
button_e_led_pwm = machine.PWM(machine.Pin(LED_BUTTON_E_PIN))

button_a_led_pwm.freq(1000)
button_a_led_pwm.duty_u16(0)
button_a_led_timer = machine.Timer(-1)
button_a_led_pulse_speed_hz = 1


# Pin setup for VSYS_HOLD needed to sleep and wake.
hold_vsys_en_pin = machine.Pin(HOLD_VSYS_EN_PIN, machine.Pin.OUT)

# intialise the pcf85063a real time clock chip
i2c = PimoroniI2C(I2C_SDA_PIN, I2C_SCL_PIN, 100000)
rtc = PCF85063A(i2c)

# set up leds
led_warn = machine.Pin(LED_WARN_PIN, machine.Pin.OUT)
led_onboard = machine.Pin("LED", machine.Pin.OUT)

# set up for the network LED

network_led_pwm = machine.PWM(machine.Pin(LED_NETWORK_PIN))
network_led_pwm.freq(1000)
network_led_pwm.duty_u16(0)
network_led_timer = machine.Timer(-1)
network_led_pulse_speed_hz = 1



# Colors
# FIXME nämä ovat valmiinavakioina käytettävissä?
BLACK = 0
WHITE = 1
GREEN = 2
BLUE = 3
RED = 4
YELLOW = 5
ORANGE = 6
TAUPE = 7

########################################

# set the brightness of the network led
def button_a_led(brightness):
    brightness = max(0, min(100, brightness))  # clamp to range
    # gamma correct the brightness (gamma 2.8)
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    button_a_led_pwm.duty_u16(value)
    
def button_a_led_callback(t):
    # updates the network led brightness based on a sinusoid seeded by the current time
    brightness = (math.sin(time.ticks_ms() * math.pi * 2 / (1000 / button_a_led_pulse_speed_hz)) * 40) + 60
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    button_a_led_pwm.duty_u16(value)
    button_b_led_pwm.duty_u16(value)
    button_c_led_pwm.duty_u16(value)
    button_d_led_pwm.duty_u16(value)
    button_e_led_pwm.duty_u16(value)



# set the network led into pulsing mode
def button_a_led_pulse(speed_hz=1):
    global button_a_led_timer, button_a_led_pulse_speed_hz
    button_a_led_pulse_speed_hz = speed_hz
    button_a_led_timer.deinit()
    button_a_led_timer.init(period=50, mode=machine.Timer.PERIODIC, callback=button_a_led_callback)


# turn off the network led and disable any pulsing animation that's running
def button_a_led_stop():
    global button_a_led_timer
    button_a_led_timer.deinit()
    button_a_led_pwm.duty_u16(0)







# set the brightness of the network led
def network_led(brightness):
    brightness = max(0, min(100, brightness))  # clamp to range
    # gamma correct the brightness (gamma 2.8)
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    network_led_pwm.duty_u16(value)
    
def network_led_callback(t):
    # updates the network led brightness based on a sinusoid seeded by the current time
    brightness = (math.sin(time.ticks_ms() * math.pi * 2 / (1000 / network_led_pulse_speed_hz)) * 40) + 60
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    network_led_pwm.duty_u16(value)


# set the network led into pulsing mode
def pulse_network_led(speed_hz=1):
    global network_led_timer, network_led_pulse_speed_hz
    network_led_pulse_speed_hz = speed_hz
    network_led_timer.deinit()
    network_led_timer.init(period=50, mode=machine.Timer.PERIODIC, callback=network_led_callback)


# turn off the network led and disable any pulsing animation that's running
def stop_network_led():
    global network_led_timer
    network_led_timer.deinit()
    network_led_pwm.duty_u16(0)
    
def deep_sleep(t):
    print("deep_sleep",t)
    # Time to have a little nap until the next update
    rtc.clear_timer_flag()
    rtc.set_timer(t, ttp=rtc.TIMER_TICK_1_OVER_60HZ)
    rtc.enable_timer_interrupt(True)

    # Set the HOLD VSYS pin to an input
    # this allows the device to go into sleep mode when on battery power.
    hold_vsys_en_pin.init(machine.Pin.IN)

    # Regular time.sleep for those powering from USB
    time.sleep(60 * t)



def clear_button_leds():
    inky_frame.button_a.led_off()
    inky_frame.button_b.led_off()
    inky_frame.button_c.led_off()
    inky_frame.button_d.led_off()
    inky_frame.button_e.led_off()
    

def network_connect(SSID, PSK):
    # Enable the Wireless
    print("Connecting to WIFI",SSID)
    pulse_network_led()
    
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    # Number of attempts to make before timeout
    max_wait = 10

    wlan.config(pm=0xa11140)  # Turn WiFi power saving off for some slow APs
    wlan.connect(SSID, PSK)

    while max_wait > 0:
        if wlan.status() < 0 or wlan.status() >= 3:
            break
        max_wait -= 1
        print('waiting for connection...')
        time.sleep(1)

    stop_network_led()
    #print("sleep")
    #time.sleep(60)
    network_led_pwm.duty_u16(30000)
    
    # Handle connection error. Switches the Warn LED on.
    if wlan.status() != 3:
        print("Connection error")
        stop_network_led()
        led_warn.on()
        
    print(wlan)
        
def get_time(zone):
    
    #FIXME: lisää kesäajan huomioiminen
    
    if zone == "FI":
        diff = timeUTCtoFI
    elif zone == "UTC":
        diff = 0
    else:
        raise AttributeError("zone != FI or UTC")
        
    return time.localtime(diff+time.mktime(time.localtime()))
   
   
def update_prices():

    print("Update prices")

    # Check if we need to fetch missing data
    updateDone= False
    
    timeToday = get_time("FI")
    timeTodaySec = time.mktime(timeToday)
    print("timeToday:", timeToday)
    #print("timeTodaySec:", timeTodaySec)

    # Current day group
    gd ="%04d-%02d-%02d" % (timeToday[0],timeToday[1],timeToday[2])
    calculate_group(gd)

    try:
        todayDataRows = int(db_read(gd,"data_rows"))
    except TypeError:
        todayDataRows = 0
        
    print("todayDataRows:",todayDataRows)

    # Next day group
    timeTomorrowSec = timeTodaySec + 24*60*60
    timeTomorrow = time.localtime(timeTomorrowSec)

    gd ="%04d-%02d-%02d" % (timeTomorrow[0],timeTomorrow[1],timeTomorrow[2])
    calculate_group(gd)
    try:
        tomorrowDataRows = db_read(gd,"data_rows")
    except TypeError:
        tomorrowDataRows = 0

    print("timeTomorrow:", timeTomorrow)
    print("tomorrowDataRows:", tomorrowDataRows)
    
    # Check if day is changed
    dayMemory = db_read("persistend_data","updated_yearday")
    if dayMemory != timeToday[7]:
        print("Day changed, update screen",dayMemory,timeToday[7])
        updateDone=True
        db_write("persistend_data","updated_yearday",timeToday[7])
    else:
        print("Waiting for next day",dayMemory,"==",timeToday[7]," time:",timeToday )
    
    if timeToday[3] >= 14 and ((todayDataRows==None or todayDataRows<20) or (tomorrowDataRows==None or tomorrowDataRows<20)):
        print("Not prices for today(",todayDataRows,timeToday,") or tomorrow (", tomorrowDataRows,timeTomorrow,")")
        get_prices()
        updateDone = True
    elif todayDataRows<20:
        print("Not prices to today",todayDataRows,timeToday)
        get_prices()
        updateDone=True
    else:
        print("We should have enought data")
        
    return updateDone
    
    
   
def get_prices():
    global dbCacheGroup, dbCacheData


    print("Fetching latest prices")
    
  
    
    VERO_SAHKOVERO = 2.7937
    VERO_ALV = 0.24
    

    #print("sähkövero:", VERO_SAHKOVERO)
    #print("alv:", VERO_ALV)
    
    url = "https://api.porssisahko.net/v1/latest-prices.json"
    socket = urequest.urlopen(url)
    jd = json.load(socket)
    
    #jd_test='{"prices":[{"price":11.286,"startDate":"2023-12-13T22:00:00.000Z","endDate":"2023-12-13T23:00:00.000Z"},{"price":12.922,"startDate":"2023-12-13T21:00:00.000Z","endDate":"2023-12-13T22:00:00.000Z"},{"price":12.487,"startDate":"2023-12-13T20:00:00.000Z","endDate":"2023-12-13T21:00:00.000Z"},{"price":13.971,"startDate":"2023-12-13T19:00:00.000Z","endDate":"2023-12-13T20:00:00.000Z"},{"price":16.109,"startDate":"2023-12-13T18:00:00.000Z","endDate":"2023-12-13T19:00:00.000Z"},{"price":18.599,"startDate":"2023-12-13T17:00:00.000Z","endDate":"2023-12-13T18:00:00.000Z"},{"price":18.4,"startDate":"2023-12-13T16:00:00.000Z","endDate":"2023-12-13T17:00:00.000Z"},{"price":18.705,"startDate":"2023-12-13T15:00:00.000Z","endDate":"2023-12-13T16:00:00.000Z"},{"price":18.066,"startDate":"2023-12-13T14:00:00.000Z","endDate":"2023-12-13T15:00:00.000Z"},{"price":18.482,"startDate":"2023-12-13T13:00:00.000Z","endDate":"2023-12-13T14:00:00.000Z"},{"price":18.493,"startDate":"2023-12-13T12:00:00.000Z","endDate":"2023-12-13T13:00:00.000Z"},{"price":18.6,"startDate":"2023-12-13T11:00:00.000Z","endDate":"2023-12-13T12:00:00.000Z"},{"price":18.6,"startDate":"2023-12-13T10:00:00.000Z","endDate":"2023-12-13T11:00:00.000Z"},{"price":18.311,"startDate":"2023-12-13T09:00:00.000Z","endDate":"2023-12-13T10:00:00.000Z"},{"price":18.599,"startDate":"2023-12-13T08:00:00.000Z","endDate":"2023-12-13T09:00:00.000Z"},{"price":18.6,"startDate":"2023-12-13T07:00:00.000Z","endDate":"2023-12-13T08:00:00.000Z"},{"price":18.6,"startDate":"2023-12-13T06:00:00.000Z","endDate":"2023-12-13T07:00:00.000Z"},{"price":18.599,"startDate":"2023-12-13T05:00:00.000Z","endDate":"2023-12-13T06:00:00.000Z"},{"price":11.564,"startDate":"2023-12-13T04:00:00.000Z","endDate":"2023-12-13T05:00:00.000Z"},{"price":11.764,"startDate":"2023-12-13T03:00:00.000Z","endDate":"2023-12-13T04:00:00.000Z"},{"price":9.609,"startDate":"2023-12-13T02:00:00.000Z","endDate":"2023-12-13T03:00:00.000Z"},{"price":9.609,"startDate":"2023-12-13T01:00:00.000Z","endDate":"2023-12-13T02:00:00.000Z"},{"price":10.547,"startDate":"2023-12-13T00:00:00.000Z","endDate":"2023-12-13T01:00:00.000Z"},{"price":10.891,"startDate":"2023-12-12T23:00:00.000Z","endDate":"2023-12-13T00:00:00.000Z"},{"price":12.125,"startDate":"2023-12-12T22:00:00.000Z","endDate":"2023-12-12T23:00:00.000Z"},{"price":13.757,"startDate":"2023-12-12T21:00:00.000Z","endDate":"2023-12-12T22:00:00.000Z"},{"price":15.865,"startDate":"2023-12-12T20:00:00.000Z","endDate":"2023-12-12T21:00:00.000Z"},{"price":18.23,"startDate":"2023-12-12T19:00:00.000Z","endDate":"2023-12-12T20:00:00.000Z"},{"price":18.808,"startDate":"2023-12-12T18:00:00.000Z","endDate":"2023-12-12T19:00:00.000Z"},{"price":19.22,"startDate":"2023-12-12T17:00:00.000Z","endDate":"2023-12-12T18:00:00.000Z"},{"price":21.335,"startDate":"2023-12-12T16:00:00.000Z","endDate":"2023-12-12T17:00:00.000Z"},{"price":22.423,"startDate":"2023-12-12T15:00:00.000Z","endDate":"2023-12-12T16:00:00.000Z"},{"price":24.22,"startDate":"2023-12-12T14:00:00.000Z","endDate":"2023-12-12T15:00:00.000Z"},{"price":21.229,"startDate":"2023-12-12T13:00:00.000Z","endDate":"2023-12-12T14:00:00.000Z"},{"price":18.6,"startDate":"2023-12-12T12:00:00.000Z","endDate":"2023-12-12T13:00:00.000Z"},{"price":19.219,"startDate":"2023-12-12T11:00:00.000Z","endDate":"2023-12-12T12:00:00.000Z"},{"price":22.815,"startDate":"2023-12-12T10:00:00.000Z","endDate":"2023-12-12T11:00:00.000Z"},{"price":22.816,"startDate":"2023-12-12T09:00:00.000Z","endDate":"2023-12-12T10:00:00.000Z"},{"price":24.801,"startDate":"2023-12-12T08:00:00.000Z","endDate":"2023-12-12T09:00:00.000Z"},{"price":24.804,"startDate":"2023-12-12T07:00:00.000Z","endDate":"2023-12-12T08:00:00.000Z"},{"price":24.804,"startDate":"2023-12-12T06:00:00.000Z","endDate":"2023-12-12T07:00:00.000Z"},{"price":22.815,"startDate":"2023-12-12T05:00:00.000Z","endDate":"2023-12-12T06:00:00.000Z"},{"price":18.599,"startDate":"2023-12-12T04:00:00.000Z","endDate":"2023-12-12T05:00:00.000Z"},{"price":11.791,"startDate":"2023-12-12T03:00:00.000Z","endDate":"2023-12-12T04:00:00.000Z"},{"price":11.618,"startDate":"2023-12-12T02:00:00.000Z","endDate":"2023-12-12T03:00:00.000Z"},{"price":11.78,"startDate":"2023-12-12T01:00:00.000Z","endDate":"2023-12-12T02:00:00.000Z"},{"price":11.789,"startDate":"2023-12-12T00:00:00.000Z","endDate":"2023-12-12T01:00:00.000Z"},{"price":13.293,"startDate":"2023-12-11T23:00:00.000Z","endDate":"2023-12-12T00:00:00.000Z"}]}'
    #jd = json.loads(jd_test)
    
    # Load json test data
    #with open("/sd/jd_test_data2.pickle", 'r') as f:
    #    jd = json.load(f)
    #    f.close()
    
    #print(jd)
    #with open("/sd/jd_test_data2.pickle","w") as f:
    #    json.dump(jd,f)
    #	f.close()

    
    #print ("--writing prices into db")
    for d in jd['prices']:
        hPrice=float(d['price'])
        hStart=d['startDate']
        hEnd=d['endDate']
              
        gName=hStart[:10]
        gKey=int(hStart[11:13])
        gValue=hPrice 
        
        #print("  RAW:",hPrice,hStart,hEnd)
        #print("  neat:", gName, gKey, gValue)
        #print("   ", hPrice, hPrice+VERO_SAHKOVERO, hPrice + hPrice * VERO_ALV, hPrice+VERO_SAHKOVERO + hPrice * VERO_ALV,"\n")
        db_write(gName, gKey, gValue)
        #print ("Read test:",db_read(gName, gKey))
 
def db_cache_update(group):
    
    global dbCacheGroup, dbCacheData
    
    #print("Requested groupfile:",group)
    
    if dbCacheGroup != group:
            
        gFile = "/sd/json/"+group+".json"
    
        #print("--Updating cache from",gFile)
        dbCacheGroup = group
              
        try:
            with open(gFile, 'r') as f:
                dbCacheData = json.load(f)
            #print("--Cache updated. Updated:", dbCacheData['updated'])
                f.close()
        except OSError as err:
            if err.errno == 2:
                #print("--Empty cache")
                dbCacheData={}
            else:
                raise err
        

def db_cache_store():
    global dbCacheGroup, dbCacheData
    
    gFile = "/sd/json/"+dbCacheGroup+".json"
    #print("Writing cached groupfile to",gFile)
    #print("--dbCacheData:",dbCacheData)
    with open(gFile, 'w') as f:
        json.dump(dbCacheData,f)
        f.close()

def db_write(group, key, data):
    global dbCacheGroup, dbCacheData
    
    #print("db_write",group,key,data)
    #print("--1:",dbCacheGroup, dbCacheData)
    
    # Check if we have group in cache
    db_cache_update(group)
    #print("--2:",dbCacheGroup, dbCacheData)
   
    # Update contents
    dbCacheData['updated']=time.mktime(time.localtime())
    dbCacheData[key]=data 
    
    #print(dbCacheData)
    #print("--3:",dbCacheGroup, dbCacheData)
    db_cache_store()
    #print("--4:",dbCacheGroup, dbCacheData)

def db_read(group, key):
    global dbCacheGroup, dbCacheData
    
    db_cache_update(group)
  
    #print(dbCacheData)

    # Return data or None
    try:
        #print("db_read",group,key,dbCacheData[key])
        return dbCacheData[key]
    except KeyError:
        #print("db_read",group,key,None)
        return None



def db_test():
    

    db_write ("test1","data1","test test")
    print( db_read ("test1","data1"))
    print( db_read ("test1","data2"))
    print( db_read ("test2","xxx"))
    
def calculate_group(group):
    
    #print("Calculate group:", group)
    
    if db_read(group,"updated") == db_read(group,"calculated"):
       #print("--not needed to update")
        return
    
    min=9999.0
    max=-9999.0
    average=0.0
    data_rows=0
    for h in range(0,24):
        value=db_read(group,str(h))
        if value != None:
            data_rows=data_rows+1
            if value > max:
                max=value
            if value < min:
                min = value
            average+=value
    
    
    average=average/data_rows
    
    db_write(group,"maximum",max)
    db_write(group,"minimum",min)
    db_write(group,"average",average)
    db_write(group,"data_rows",data_rows)
    db_write(group,"calculated",time.mktime(time.localtime()))
            
    #print("--Min:",min,"Max:",max,"Average:",average,"Data_Rows:", data_rows)


def scale_to_range(value,value_min,value_max,range_min,range_max):
    return (range_max-range_min) * (value - value_min) / (value_max - value_min) + range_min

def draw_diagram():
    
    timeFI = get_time("FI")
    
    print("Drawing diagram", timeFI)
    
    # Calculate first and last hour of day in secods
    timeStartFI = time.mktime((timeFI[0],timeFI[1],timeFI[2],0,0,0,timeFI[6],timeFI[7]))
    timeEndFI = timeStartFI + 48 * 3600

    #print ("timeStartFI",timeStartFI)
    #print ("timeEndFI",timeEndFI)
    
    #for h in range(timeStartFI,timeEndFI+3600, 3600):
    #    print(h,time.localtime(h))
    
    
    dx = 20
    dy = 40

    dBarGap=4
    dBarWidth=8

    dBarMaxHeight=300
    
    pMin= 0  #db_read(group,"minimum")
    pMax= 40 #db_read(group,"maximum")
    #pAverage= db_read(group,"average")
    
    

    
    hourlyBarCounter = 0
    
    # Draw background lines
    
    screen.set_font("bitmap8")
    
    for p in range(0,pMax+1,1):
        lineY = int(scale_to_range(p, pMin, pMax, dy+dBarMaxHeight,dy))
        
        if p % 5 == 0:
            lw=1
            screen.set_pen(BLACK)
        else:
            lw=1
            screen.set_pen(YELLOW)
        
        screen.line(dx,lineY,dx+48*(dBarGap+dBarWidth),lineY,lw)
        
        if p % 5 == 0:
            screen.text(str(p),dx-10,lineY-3,640,scale=1)
    
    
    for ts in range(timeStartFI,timeEndFI, 3600):

        hourFI = time.localtime(ts)[3]
        #FIXME: kesäaikä 
        
        timeUTC = time.localtime(ts-timeUTCtoFI)
        hourUTC = timeUTC[3]
        
        groupUTC="%04d-%02d-%02d" % (timeUTC[0],timeUTC[1],timeUTC[2])
        #print("--Group",groupUTC)
    
        #if db_read(group,"updated") == None:
        #    print("---No data to draw")
        #    return
    
        calculate_group(groupUTC)
        
        # Background color of bar
        #screen.set_pen(YELLOW)
        #screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy,dBarWidth,dBarMaxHeight)
    
        
        hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
        
        #print("diagram:",groupUTC,hourFI, hourUTC,hPrice,pMin,pMax)
        
        
        if hPrice != None:
            dby = int(scale_to_range(hPrice, pMin, pMax, 0,dBarMaxHeight))
                
            if hourlyBarCounter > 23:
                screen.set_pen(BLUE)
            else:
                screen.set_pen(GREEN)
                
            screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight-dby,dBarWidth,dby)
            
            screen.set_pen(BLACK)
            screen.set_font("bitmap6")
            screen.text(str(round(hPrice,2)),dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight+45,640,scale=1,angle=270)
            
        
        # Hourly numbers
        if hourlyBarCounter % 2 == 0:
            screen.set_pen(BLACK)
            screen.set_font("bitmap8")
            screen.text(str(hourFI),dx+hourlyBarCounter*(dBarWidth+dBarGap)+1,dy+dBarMaxHeight+8,640,scale=1)
        
        hourlyBarCounter+=1
        
        
def draw_time_and_date():
    
    wd=["MA","TI","KE","TO","PE","LA","SU"]
    lt = get_time("FI")
    #print ("lt:",lt)
    timeFI="FI: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    lt = get_time("UTC")
    timeUTC=" UTC: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    
    tpHeight = 20
    tpY = 10
    
    # Top bar
    screen.set_pen(RED)
    screen.rectangle(0,tpY,SCREEN_WIDTH,tpHeight)
    screen.set_font("bitmap8")
    screen.set_pen(WHITE)
    screen.text(timeFI+timeUTC,2,tpY+3,SCREEN_WIDTH,scale=2)
    
def initialize_sdcard():
    
    network_connect("Koivikko","minnajasanttu")

    # Set up the SD card
    sd_spi = machine.SPI(0, sck=machine.Pin(18, machine.Pin.OUT), mosi=machine.Pin(19, machine.Pin.OUT), miso=machine.Pin(16, machine.Pin.OUT))
    sd = sdcard.SDCard(sd_spi, machine.Pin(22))
    os.mount(sd, "/sd")

def initialize_network_and_ntp():
    
    # Setup RTC
    rtc = machine.RTC()
    # grab the current time from the ntp server and update the Pico RTC
    try:
        ntptime.settime()
    except OSError:
        print("Unable to contact NTP server")


#############################################################################
def update():
    print("porssisahko/update")
    initialize_sdcard()

    #print ("rtc:",rtc.datetime())
    #print ("time:", time.localtime())
    #print ("get_time:", get_time("FI"))

    # print ("===========")
    # with open("/sd/json/2023-12-14.json","r") as f:
    #     d=f.read()
    #     print (d)
    # print ("===========")
  
    print("Looping forever")
    while True:
        # Draw data to screen
        #network_connect("Koivikko","minnajasanttu")
        initialize_network_and_ntp()
        if update_prices() == True:
            led_warn.on()

            # Connect to WI-FI

            #network_connect("Koivikko","minnajasanttu")
            
            print('Cleaning screen')
            screen.set_pen(WHITE)
            screen.clear()
            draw_diagram()
            draw_time_and_date()
            # Update screen
            screen.update()
        
        gc.collect()
        #time.sleep(10)
        deep_sleep(1)










    

