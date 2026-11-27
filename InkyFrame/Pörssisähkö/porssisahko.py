import network
import time
#import sdcard
#import machine
import os
from urllib import urequest
import json
import ntptime
import gc
import math
import inky_helper as ih
import inky_frame

gc.collect()

# Setup screen
#screen = PicoGraphics(DISPLAY) # Not needed. Provided by launcher
SCREEN_WIDTH = 0
SCREEN_HEIGHT = 0

# How ofter app is updated
UPDATE_INTERVAL = 1 

# Globals
screen = None

#Globals for database
dbCacheData = None
dbCacheGroup = None
        
        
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
        ih.system_error(screen, "Timezone not FI or UTC")
        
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
        
    url = "https://api.porssisahko.net/v1/latest-prices.json"
    socket = urequest.urlopen(url)
    jd = json.load(socket)
    
    for d in jd['prices']:
        hPrice=float(d['price'])
        hStart=d['startDate']
        hEnd=d['endDate']
              
        gName=hStart[:10]
        gKey=int(hStart[11:13])
        gValue=hPrice 
        
        db_write(gName, gKey, gValue)
 
def db_cache_update(group):
    
    global dbCacheGroup, dbCacheData
    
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
                ih.system_error(screen, str(err))
        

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
        #print("--Group",groupUTC)
    
        #if db_read(group,"updated") == None:
        #    print("---No data to draw")
        #    return
    
        calculate_group(groupUTC)
             
        hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
        
        #print("diagram:",groupUTC,hourFI, hourUTC,hPrice,pMin,pMax)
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
    


#############################################################################
def draw():
    pass
        
        
def update():
    print("porssisahko/update")

    if update_prices() == True or ih.app_refresh_check() == True:

        print('Cleaning screen')
        screen.set_pen(inky_frame.WHITE)
        screen.clear()
        draw_diagram()
        draw_time_and_date()
        # Update screen
        screen.update()
    
    gc.collect()
    #time.sleep(10)
    print("DONE")
    #ih.deep_sleep(UPDATE_INTERVAL)


def get_prices_TEST():
    global dbCacheGroup, dbCacheData
    print("Fetching latest prices") 
    
    VERO_SAHKOVERO = 2.7937
    VERO_ALV = 0.24
        
    url = "https://api.porssisahko.net/v1/latest-prices.json"
    socket = urequest.urlopen(url)
    jd = json.load(socket)
    
    for d in jd['prices']:
        hPrice=float(d['price'])
        hStart=d['startDate']
        hEnd=d['endDate']
              
        gName=hStart[:10]
        gKey=int(hStart[11:13])
        gValue=hPrice 
        
        print(gName, gKey, gValue)
        
        
        

if __name__ == "__main__":
    get_prices_TEST()


    

