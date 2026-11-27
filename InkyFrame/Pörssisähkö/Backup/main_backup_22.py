import gc
import time
#from machine import reset
import inky_helper as ih
#import inky_frame
import ujson as json
#import network
#import time
#import os
from urllib import urequest
#import json
#import ntptime
#import math


gc.collect()

# Uncomment the line for your Inky Frame display size
# from picographics import PicoGraphics, DISPLAY_INKY_FRAME_4 as DISPLAY  # 4.0"
from picographics import PicoGraphics, DISPLAY_INKY_FRAME as DISPLAY      # 5.7"
#from picographics import PicoGraphics, DISPLAY_INKY_FRAME_7 as DISPLAY  # 7.3"

# Create a secrets.py with your Wifi details to be able to get the time
#
# secrets.py should contain:
# WIFI_SSID = "Your WiFi SSID"
# WIFI_PASSWORD = "Your WiFi password"

# A short delay to give USB chance to initialise
time.sleep(0.5)

# Setup for the display.
screen = PicoGraphics(DISPLAY)
ih.screen = screen

SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()


# How ofter app is updated
UPDATE_INTERVAL = 60


#Globals for database
dbCacheData = None
dbCacheGroup = None

AppStatus = []
       
# Allowed keys for configuration files
CONFIG_ALLOWED_KEYS = ["run_counter","start_time_utc","stop_time_utc"]
        
#Time conversion #FIXME kesäaika
timeUTCtoFI = 2*60*60

########################################
        
def get_time(zone):
    
    #FIXME: lisää kesäajan huomioiminen
    
    if zone == "FI":
        diff = timeUTCtoFI
    elif zone == "UTC":
        diff = 0
    else:
        ih.report_status("Timezone not FI or UTC")
        
    return time.localtime(diff+time.mktime(time.localtime()))
   
   
def update_prices(updateForced):
    global AppStatus

    ih.report_status(ih.DEBUG, "Update prices")

    # Check if we need to fetch missing data
    updateDone= False
    
    timeToday = get_time("FI")
    timeTodaySec = time.mktime(timeToday)

    # Current day group
    gd ="%04d-%02d-%02d" % (timeToday[0],timeToday[1],timeToday[2])
    calculate_group(gd)

    try:
        todayDataRows = int(db_read(gd,"data_rows"))
    except TypeError:
        todayDataRows = 0

    # Next day group
    timeTomorrowSec = timeTodaySec + 24*60*60
    timeTomorrow = time.localtime(timeTomorrowSec)

    gd ="%04d-%02d-%02d" % (timeTomorrow[0],timeTomorrow[1],timeTomorrow[2])
    calculate_group(gd)
    try:
        tomorrowDataRows = db_read(gd,"data_rows")
    except TypeError:
        tomorrowDataRows = 0
    

    # Check if day is changed
    dayMemory = db_read("persistend_data","updated_yearday")
    if dayMemory != timeToday[7]:
        ih.report_status("Vuorokausi vaihtui %s %s"  % (dayMemory,timeToday[7]))
        updateDone=True
        db_write("persistend_data","updated_yearday",timeToday[7])
    else:
        ih.report_status(ih.INFO, "Odotellaan huomista %s == %s time: %s" % (dayMemory, timeToday[7], timeToday))
    
    if  timeToday[3] >= 14 and ((todayDataRows==None or todayDataRows<20) or (tomorrowDataRows==None or tomorrowDataRows<20)):
        get_prices()
        updateDone = True
        ih.report_status(ih.INFO, "Tietoja puuttu tältä päivältä (%s, %s) tai huomiselta (%s, %s)" % (todayDataRows,timeToday,tomorrowDataRows,timeTomorrow ))
    elif todayDataRows<20:
        get_prices()
        updateDone=True
        ih.report_status(ih.INFO, "Tältä päivältä puuttuu tietoja %s, %s" % (todayDataRows, timeToday))
    else:
        ih.report_status(ih.INFO, "We should have enought data")

    if updateForced == True:
        get_prices()
        ih.report_status(ih.INFO,"Pakotettu hintojen haku") 
        updateDone=True
        
    return updateDone
    
    
   
def get_prices():
    global dbCacheGroup, dbCacheData
    ih.report_status(ih.DEBUG, "Fetching latest prices") 
    
    VERO_SAHKOVERO = 2.7937
    VERO_ALV = 0.24
        
    api_url = "https://api.porssisahko.net/v1/latest-prices.json"
    #api_url="http://maps.googleapis.com/maps/api/geocode/json?address=google"
    #socket = None
    #with urequest.urlopen(api_url) as url:
    #    print(ureguest.usocket)
    #    jd = json.load(url)   
     
    gc.collect()
    url = "https://api.porssisahko.net/v1/latest-prices.json"
    socket = urequest.urlopen(url)
    jd = json.load(socket)
    socket.close()
    
    
    #print("socket:",socket)
    
    
    ih.report_status(ih.DEBUG, "jd: %s " % jd)
    
    for d in jd['prices']:
        hPrice=float(d['price'])
        hStart=d['startDate']
        hEnd=d['endDate']
              
        gName=hStart[:10]
        gKey=int(hStart[11:13])
        gValue=hPrice 
        
        db_write(gName, gKey, gValue)
 
def db_cache_update(group):
    
    #FIXME keskiarvoja ei voi laskea UTC ajassa, koska kaavio piirretään FI ajassa
    
    global dbCacheGroup, dbCacheData
    
    if dbCacheGroup != group:
            
        gFile = "/sd/json/"+group+".json"
        dbCacheGroup = group
              
        try:
            with open(gFile, 'r') as f:
                dbCacheData = json.load(f)
                f.close()
        except OSError as err:
            if err.errno == 2:
                dbCacheData={}
            else:
                ih.report_status(ih.ERROR, "DB error: %s " % str(err))
        

def db_cache_store():
    global dbCacheGroup, dbCacheData
    
    gFile = "/sd/json/"+dbCacheGroup+".json"
    with open(gFile, 'w') as f:
        json.dump(dbCacheData,f)
        f.close()

def db_write(group, key, data):
    global dbCacheGroup, dbCacheData
    
    # Check if we have group in cache
    db_cache_update(group)
   
    # Update contents
    dbCacheData['updated']=time.mktime(time.gmtime())
    dbCacheData[key]=data 
   
    db_cache_store()
   

def db_read(group, key):
    global dbCacheGroup, dbCacheData
    
    db_cache_update(group)
  
    # Return data or None
    try:
        return dbCacheData[key]
    except KeyError:
        return None
    
def calculate_group(group):
    
    if db_read(group,"updated") == db_read(group,"calculated"):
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

def scale_to_range(value,value_min,value_max,range_min,range_max):
    return (range_max-range_min) * (value - value_min) / (value_max - value_min) + range_min

def draw_diagram():
    
    timeFI = get_time("FI")
    
    ih.report_status(ih.DEBUG, "Drawing diagram %s" % str(timeFI))
    
    # Calculate first and last hour of day in secods
    timeStartFI = time.mktime((timeFI[0],timeFI[1],timeFI[2],0,0,0,timeFI[6],timeFI[7]))
    timeEndFI = timeStartFI + 48 * 3600 # Two days

    dx = 20
    dy = 40

    dBarGap=4
    dBarWidth=8

    dBarMaxHeight=100
    
    pMin= 0  #db_read(group,"minimum")
    pMax= 15 #db_read(group,"maximum")
    #pAverage= db_read(group,"average")
    
    hourlyBarCounter = 0
    
    # Draw background lines    
    screen.set_font("bitmap8")
    for p in range(0,pMax+1,1):
        lineY = int(scale_to_range(p, pMin, pMax, dy+dBarMaxHeight,dy))
        
        if p % 5 == 0:
            lw=1
            screen.set_pen(inky_frame.BLACK)
        else:
            lw=1
            screen.set_pen(inky_frame.YELLOW)
        
        screen.line(dx,lineY,dx+48*(dBarGap+dBarWidth),lineY,lw)
        
        if p % 5 == 0:
            screen.text(str(p),dx-10,lineY-3,640,scale=1)
    
    
    for ts in range(timeStartFI,timeEndFI, 3600):

        hourFI = time.localtime(ts)[3]
        #FIXME: kesäaikä 
        
        timeUTC = time.localtime(ts-timeUTCtoFI)
        hourUTC = timeUTC[3]
        
        groupUTC="%04d-%02d-%02d" % (timeUTC[0],timeUTC[1],timeUTC[2])
    
        calculate_group(groupUTC)
             
        hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
        
        db2_write(ts,"price_utc",hPrice)
        db2_write(ts,"price_modified_utc",time.gmtime())
        db2_write(ts,"day_prices_modified_utc",time.gmtime())
        
        if hPrice != None:
            dby = int(scale_to_range(hPrice, pMin, pMax, 0,dBarMaxHeight))
                
            if hourlyBarCounter > 23:
                screen.set_pen(inky_frame.BLUE)
            else:
                screen.set_pen(inky_frame.GREEN)
                
            screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight-dby,dBarWidth,dby)
            
            screen.set_pen(inky_frame.BLACK)
            screen.set_font("bitmap6")
            screen.text(str(round(hPrice,2)),dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight+45,640,scale=1,angle=270)
              
        # Hourly numbers
        if hourlyBarCounter % 2 == 0:
            screen.set_pen(inky_frame.BLACK)
            screen.set_font("bitmap8")
            screen.text(str(hourFI),dx+hourlyBarCounter*(dBarWidth+dBarGap)+1,dy+dBarMaxHeight+8,640,scale=1)
        
        hourlyBarCounter+=1
        
def draw_diagram2():
    
    timeFI = get_time("FI")
    
    ih.report_status(ih.DEBUG, "Drawing diagram v2 %s" % str(timeFI))
    
    # Calculate first and last hour of day in secods
    timeStartFI = time.mktime((timeFI[0],timeFI[1],timeFI[2],0,0,0,timeFI[6],timeFI[7]))
    timeEndFI = timeStartFI + 48 * 3600 # Two days

    dx = 20
    dy = 220

    dBarGap=4
    dBarWidth=8

    dBarMaxHeight=100
    
    pMin= 0  #db_read(group,"minimum")
    pMax= 15 #db_read(group,"maximum")
    #pAverage= db_read(group,"average")
    
    hourlyBarCounter = 0
    
    # Draw background lines    
    screen.set_font("bitmap8")
    for p in range(0,pMax+1,1):
        lineY = int(scale_to_range(p, pMin, pMax, dy+dBarMaxHeight,dy))
        
        if p % 5 == 0:
            lw=1
            screen.set_pen(inky_frame.BLACK)
        else:
            lw=1
            screen.set_pen(inky_frame.YELLOW)
        
        screen.line(dx,lineY,dx+48*(dBarGap+dBarWidth),lineY,lw)
        
        if p % 5 == 0:
            screen.text(str(p),dx-10,lineY-3,640,scale=1)
    
    
    for ts in range(timeStartFI,timeEndFI, 3600):

        hourFI = time.localtime(ts)[3]
        #FIXME: kesäaikä 
        
        timeUTC = time.localtime(ts-timeUTCtoFI)
        hourUTC = timeUTC[3]
        
        #groupUTC="%04d-%02d-%02d" % (timeUTC[0],timeUTC[1],timeUTC[2])
    
        #calculate_group(groupUTC)
             
        #hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
        
        hPrice = db2_read(ts,"price_utc")
        
        if hPrice != None:
            dby = int(scale_to_range(hPrice, pMin, pMax, 0,dBarMaxHeight))
                
            if hourlyBarCounter > 23:
                screen.set_pen(inky_frame.BLUE)
            else:
                screen.set_pen(inky_frame.GREEN)
                
            screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight-dby,dBarWidth,dby)
            
            screen.set_pen(inky_frame.BLACK)
            screen.set_font("bitmap6")
            screen.text(str(round(hPrice,2)),dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight+45,640,scale=1,angle=270)
              
        # Hourly numbers
        if hourlyBarCounter % 2 == 0:
            screen.set_pen(inky_frame.BLACK)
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
    screen.set_pen(inky_frame.RED)
    screen.rectangle(0,tpY,SCREEN_WIDTH,tpHeight)
    screen.set_font("bitmap8")
    screen.set_pen(inky_frame.WHITE)
    screen.text(timeFI+timeUTC,2,tpY+3,SCREEN_WIDTH,scale=2)

def draw_menu_bar():
    screen.set_pen(inky_frame.BLACK)
    screen.rectangle(0,SCREEN_HEIGHT-19,SCREEN_WIDTH,18)
 
def draw_status_bar():
    global AppStatus
    screen.set_pen(inky_frame.BLACK)

        
    screen.rectangle(0,0,SCREEN_WIDTH,22)
    screen.set_font("bitmap8")

    screen.set_pen(inky_frame.WHITE)

    st=["",""]
    for t in AppStatus:
        if screen.measure_text(st[0] + t +" | ",1) <= SCREEN_WIDTH - 50:
            st[0]=st[0]+t + " | "
        else:
            st[1]=st[1]+t + " | "
    
    
    screen.text(st[0][:-3],2,4,640,scale=1)
    screen.text(st[1][:-3],2,13,640,scale=1)

    wd=["MA","TI","KE","TO","PE","LA","SU"]
    lt = get_time("FI")
    #print ("lt:",lt)
    timeFI="FI: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    lt = get_time("UTC")
    timeUTC=" UTC: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    

    mFI = screen.measure_text(timeFI, 1)
    mUTC = screen.measure_text(timeUTC, 1)
    screen.text(timeFI,SCREEN_WIDTH - mFI-4,4,640,scale=1)
    screen.text(timeUTC,SCREEN_WIDTH - mUTC-4,13,640,scale=1)
    #print("AppStatus:", AppStatus)
    
    AppStatus = []
    
def db2_write(dbTimeUTC, dbKey, dbValue):
    
    #ih.report_status(ih.DEBUG, "db2_write: %s %s %s" %(dbTimeUTC, dbKey, dbValue))

    timeUTC = time.gmtime(dbTimeUTC)
    
    dbYear = timeUTC[0]
    dbMonth = timeUTC[1]
    dbDay = timeUTC[2]
    dbHour = timeUTC[3]
    dbMinute = timeUTC[4]
    dbSecond = timeUTC[5]
    dbWeekday = timeUTC[6]
    dbYearDay = timeUTC[7]
      
    #ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % (dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))
      
    dbFolder = "/sd/db"
    
    if not ih.dir_exists(dbFolder):
        os.mkdir(dbFolder)
        
    dbFile = dbFolder + "/%04d-%02d-%02d.json" % (dbYear, dbMonth, dbDay)
          
    try:
        with open(dbFile, 'r') as f:
            dbData = json.load(f)
            f.close()
    except OSError as err:
        if err.errno == 2:
            dbData={}
        else:
            ih.report_status(ih.ERROR, "DB2 error: %s " % str(err))
    except ValueError:
        ih.report_status(ih.ERROR, "DB2: value error: %s %s" % (dbFile, dbKey))

    # Add missing root keys
    # hour_data_utc - All hourly based data in UTC time, like hourly price
    # day_data_utc - All daily bases data in UTC time, like daily average, min and max
    # day_data_local - All daily bases data in local time, like daily average, min and max
    #
    # All keys must end to "_utc", or "_local" to keep data in correct time zone

    if dbKey[-4:] != "_utc" and dbKey[-6:] != "_local":
        ih.report_status(ih.ERROR, "DB2: incorrect timezone: %s" % dbKey)
    
    
    for k in ["hour_data_utc","day_data_utc","day_data_local"]:
        if not k in dbData:
            dbData[k]={}

    if dbKey in ["price_utc","price_modified_utc"]: # All keys stored as hourly based
        dtime = "%s:%s:%s" % (dbHour,dbMinute,dbSecond)
        if not dtime in dbData['hour_data_utc']:
            dbData['hour_data_utc'][dtime] = {}

        dbData['hour_data_utc'][dtime][dbKey]=dbValue
   
    elif dbKey in ["day_prices_modified_utc"]: # Keys stored as daily based
        dbData["day_data_utc"][dbKey]=dbValue          
    else:    
        ih.report_status(ih.ERROR,"DB2 unknown key: %s" % dbKey)
                        
    with open(dbFile, 'w') as f:
        json.dump(dbData,f)   
        f.close()  

def db2_read(dbTimeUTC, dbKey):
    
    ih.report_status(ih.DEBUG, "db2_read: %s %s" % (dbTimeUTC, dbKey))

    timeUTC = time.gmtime(dbTimeUTC)
    
    dbYear = timeUTC[0]
    dbMonth = timeUTC[1]
    dbDay = timeUTC[2]
    dbHour = timeUTC[3]
    dbMinute = timeUTC[4]
    dbSecond = timeUTC[5]
    dbWeekday = timeUTC[6]
    dbYearDay = timeUTC[7]
      
    ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % ( dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))
      
    dbFolder = "/sd/db"
    
    if not ih.dir_exists(dbFolder):
        os.mkdir(dbFolder)
        
    dbFile = dbFolder + "/%04d-%02d-%02d.json" % (dbYear, dbMonth, dbDay)
    ih.report_status(ih.DEBUG, "dbFile: %s" %dbFile)
          
    try:
        with open(dbFile, 'r') as f:
            dbData = json.load(f)
            f.close()
    except OSError as err:
        if err.errno == 2:
            dbData={}
        else:
            ih.report_status(ih.ERROR, "DB2 error: %s" % str(err))
    except ValueError:
        ih.report_status(ih.ERROR, "DB2: value error: %s %s" % (dbFile, dbKey))

    # Add missing root keys
    # hour_data_utc - All hourly based data in UTC time, like hourly price
    # day_data_utc - All daily bases data in UTC time, like daily average, min and max
    # day_data_local - All daily bases data in local time, like daily average, min and max
    #
    # All keys must end to "_utc", or "_local" to keep data in correct time zone

    if dbKey[-4:] != "_utc" and dbKey[-6:] != "_local":
        ih.report_status(ih.ERROR, "DB2: incorrect timezone: %s" % dbKey)

    for k in ["hour_data_utc","day_data_utc","day_data_local"]:
        if not k in dbData:
            dbData[k]={}

    # All keys stored as hourly based
    if dbKey in ["price_utc","price_modified_utc"]: 
        dtime = "%s:%s:%s" % (dbHour,dbMinute,dbSecond)
        if not dtime in dbData['hour_data_utc']:
            dbData['hour_data_utc'][dtime] = {}

        dbValue = dbData['hour_data_utc'][dtime][dbKey]
   
    # Keys stored as daily based
    elif dbKey in ["day_prices_modified_utc"]: 
        dbValue = dbData["day_data_utc"][dbKey]          
    else:    
        ih.report_status(ih.ERROR, "DB2 unknown key: %s" % dbKey)
         
    return dbValue
        

def config_write(configKey, configValue):
           
    configFolder = "/sd"

    if not configKey in CONFIG_ALLOWED_KEYS:
        ih.report_status(ih.ERROR,"Can't write to non allowed config key: %s", configKey)
    
    
    if not ih.dir_exists(configFolder):
        ih.report_status(ih.ERROR,"Can't access config file")
        
    configFile = configFolder + "/config.json"
          
    try:
        with open(configFile, 'r') as f:
            configData = json.load(f)
            f.close()
    except OSError as err:
        if err.errno == 2:
            configData={}
        else:
            ih.report_status(ih.ERROR, "Config write error: %s " % str(err))
    except ValueError:
        ih.report_status(ih.ERROR, "Config write value error: %s %s" % (configKey, configValue))

    
    configData[configKey]=configValue
                        
    with open(configFile, 'w') as f:
        json.dump(configData,f)   
        f.close()  

def config_read(configKey, configDefault):
        
    configFolder = "/sd"
    
    if not configKey in CONFIG_ALLOWED_KEYS:
        ih.report_status(ih.ERROR,"Can't read from non allowed config key: %s", configKey)
    
    if not ih.dir_exists(configFolder):
        ih.report_status(ih.ERROR,"Can't access config file")
        
    configFile = configFolder + "/config.json"
          
    try:
        with open(configFile, 'r') as f:
            configData = json.load(f)
            f.close()
    except OSError as err:
        if err.errno == 2:
            configData = {}
        else:
            ih.report_status(ih.ERROR, "Config read error: %s " % str(err))
 
    try:
        return configData[configKey]
    except KeyError:
        return configDefault
    
#############################################################################
        
        
def update():
    global AppStatus
    ih.report_status(ih.DEBUG, "START")
    config_write("start_time_utc", str(time.gmtime()))
    
    run_counter = int(config_read("run_counter", 0)) + 1
    config_write("run_counter", run_counter)
    
    ih.report_status(ih.INFO, "RUN_COUNTER: %s" % run_counter)

    ih.network_connect(screen,"Koivikko", "minnajasanttu")

    updated = update_prices(False)
    
    if updated == True:
        ih.report_status(ih.INFO, "Haettu uusia hintoja")
        
    if ih.app_refresh_check() == True:
        ih.report_status(ih.INFO, "Pyydetty näytön päivitystä")
        updated = True
    
    if ih.inky_frame.button_e.read():
        ih.report_status(ih.INFO, "E-nappi: päivitä näyttö")
        updated = True

    if ih.inky_frame.button_d.read():
        ih.report_status(ih.INFO, "D-nappi: pakotettu tietojen päivitys")
        updated = update_prices(True)


    if updated == True:
        screen.set_pen(inky_frame.WHITE)
        screen.clear()
        draw_diagram()
        draw_diagram2()
        #draw_time_and_date()
        draw_status_bar() # Tämä nollaa AppStatus muuttujan
        draw_menu_bar() 
        # Update screen
        screen.update()
    

    config_write("stop_time_utc", str(time.gmtime()))
    ih.report_status(ih.DEBUG, "DONE")
    gc.collect()
    print("start_time_utc:", config_read("start_time_utc",None))
    print("stop_time_utc:", config_read("stop_time_utc",None))
          

ih.network_connect(screen,"Koivikko", "minnajasanttu")
ih.mount_sdcard()

gc.collect()
url = "https://api.porssisahko.net/v1/latest-prices.json"
socket = urequest.urlopen(url)
jd = json.load(socket)
socket.close()

while True:
    ih.warn_led_pwm.duty_u16(30000)
    ih.led_warn.on()
    update()
    ih.led_warn.off()
    ih.warn_led_pwm.duty_u16(0)
    ih.deep_sleep(UPDATE_INTERVAL)
