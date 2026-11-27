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
#import sys
import random

#############################################################################
#print("Start:",ih.free_memory())
gc.threshold(9000)
ih.free_memory()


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

# How ofter app is updated
UPDATE_INTERVAL = 60
# 
# 
# #Globals for database
db2CacheFileData = None
db2CacheFileName = None
db2CacheDataModified = False

AppStatus = []
       
# Allowed keys for configuration files
CONFIG_ALLOWED_KEYS = ["run_counter","start_time_utc","stop_time_utc"]
        
#Time conversion #FIXME kesäaika
timeUTCtoFI = 2*60*60

#############################################################################        
def get_time(zone):
    
    #FIXME: lisää kesäajan huomioiminen
    
    if zone == "FI":
        diff = timeUTCtoFI
    elif zone == "UTC":
        diff = 0
    else:
        ih.report_status("Timezone not FI or UTC")
        
    return time.localtime(diff+time.mktime(time.gmtime()))
   
#############################################################################  
def update_prices(updateForced):

    #ih.report_status(ih.DEBUG, "update_prices(%s)" % updateForced)
    
    updateDone = False 

#     # Check if we need to fetch missing data
#     updateDone= False
#     
#     timeToday = get_time("FI")
#     timeTodaySec = time.mktime(timeToday)
# 
#     # Current day group
#     gd ="%04d-%02d-%02d" % (timeToday[0],timeToday[1],timeToday[2])
#     #calculate_group(gd)
# 
#     try:
#         pass
#         #todayDataRows = int(db_read(gd,"data_rows"))
#     except TypeError:
#         todayDataRows = 0
# 
#     # Next day group
#     timeTomorrowSec = timeTodaySec + 24*60*60
#     timeTomorrow = time.localtime(timeTomorrowSec)
# 
#     gd ="%04d-%02d-%02d" % (timeTomorrow[0],timeTomorrow[1],timeTomorrow[2])
#     #calculate_group(gd)
#     try:
#         pass
#         #tomorrowDataRows = db_read(gd,"data_rows")
#     except TypeError:
#         tomorrowDataRows = 0
#     
# 
#     # Check if day is changed
#     dayMemory = 0 #db_read("persistend_data","updated_yearday")
#     if dayMemory != timeToday[7]:
#         ih.report_status(ih.INFO, "Vuorokausi vaihtui %s %s"  % (dayMemory,timeToday[7]))
#         updateDone=True
#         #db_write("persistend_data","updated_yearday",timeToday[7])
#     else:
#         ih.report_status(ih.INFO, "Odotellaan huomista %s == %s time: %s" % (dayMemory, timeToday[7], timeToday))
#     
#     if  timeToday[3] >= 14 and ((todayDataRows==None or todayDataRows<20) or (tomorrowDataRows==None or tomorrowDataRows<20)):
#         get_prices()
#         updateDone = True
#         ih.report_status(ih.INFO, "Tietoja puuttu tältä päivältä (%s, %s) tai huomiselta (%s, %s)" % (todayDataRows,timeToday,tomorrowDataRows,timeTomorrow ))
#     elif todayDataRows<20:
#         get_prices()
#         updateDone=True
#         ih.report_status(ih.INFO, "Tältä päivältä puuttuu tietoja %s, %s" % (todayDataRows, timeToday))
#     else:
#         ih.report_status(ih.INFO, "We should have enought data")

    if updateForced == True:
        ih.report_status(ih.INFO,"updateForced == True") 
        download_prices2()

        updateDone=True
        
    return updateDone
    
    
   
# def get_prices():
#     global dbCacheGroup, dbCacheData
#     ih.report_status(ih.DEBUG, "Fetching latest prices") 
#     
#     VERO_SAHKOVERO = 2.7937
#     VERO_ALV = 0.24
#         
#     api_url = "https://api.porssisahko.net/v1/latest-prices.json"
#     #api_url="http://maps.googleapis.com/maps/api/geocode/json?address=google"
#     #socket = None
#     #with urequest.urlopen(api_url) as url:
#     #    print(ureguest.usocket)
#     #    jd = json.load(url)   
#      
#     gc.collect()
#     url = "https://api.porssisahko.net/v1/latest-prices.json"
#     socket = urequest.urlopen(url)
#     jd = json.load(socket)
#     socket.close()
#     
#     
#     #print("socket:",socket)
#     
#     
#     ih.report_status(ih.DEBUG, "jd: %s " % jd)
#     
#     for d in jd['prices']:
#         hPrice=float(d['price'])
#         hStart=d['startDate']
#         hEnd=d['endDate']
#               
#         gName=hStart[:10]
#         gKey=int(hStart[11:13])
#         gValue=hPrice 
#         
#         db_write(gName, gKey, gValue)
 
# def db_cache_update(group):
#     
#     #FIXME keskiarvoja ei voi laskea UTC ajassa, koska kaavio piirretään FI ajassa
#     
#     global dbCacheGroup, dbCacheData
#     
#     if dbCacheGroup != group:
#             
#         gFile = "/sd/json/"+group+".json"
#         dbCacheGroup = group
#               
#         try:
#             with open(gFile, 'r') as f:
#                 dbCacheData = json.load(f)
#                 f.close()
#         except OSError as err:
#             if err.errno == 2:
#                 dbCacheData={}
#             else:
#                 ih.report_status(ih.ERROR, "DB error: %s " % str(err))
        

# def db_cache_store():
#     global dbCacheGroup, dbCacheData
#     
#     gFile = "/sd/json/"+dbCacheGroup+".json"
#     with open(gFile, 'w') as f:
#         json.dump(dbCacheData,f)
#         f.close()
# 
# def db_write(group, key, data):
#     global dbCacheGroup, dbCacheData
#     
#     # Check if we have group in cache
#     db_cache_update(group)
#    
#     # Update contents
#     dbCacheData['updated']=time.mktime(time.gmtime())
#     dbCacheData[key]=data 
#    
#     db_cache_store()
#    
# 
# def db_read(group, key):
#     global dbCacheGroup, dbCacheData
#     
#     db_cache_update(group)
#   
#     # Return data or None
#     try:
#         return dbCacheData[key]
#     except KeyError:
#         return None
#     
# def calculate_group(group):
#     
#     if db_read(group,"updated") == db_read(group,"calculated"):
#         return
#     
#     min=9999.0
#     max=-9999.0
#     average=0.0
#     data_rows=0
#     for h in range(0,24):
#         value=db_read(group,str(h))
#         if value != None:
#             data_rows=data_rows+1
#             if value > max:
#                 max=value
#             if value < min:
#                 min = value
#             average+=value
#         
#     average=average/data_rows
#     
#     db_write(group,"maximum",max)
#     db_write(group,"minimum",min)
#     db_write(group,"average",average)
#     db_write(group,"data_rows",data_rows)
#     db_write(group,"calculated",time.mktime(time.localtime()))

#############################################################################
def scale_to_range(value,value_min,value_max,range_min,range_max):
    return (range_max-range_min) * (value - value_min) / (value_max - value_min) + range_min

# def draw_diagram():
#     
#     timeFI = get_time("FI")
#     
#     ih.report_status(ih.DEBUG, "Drawing diagram %s" % str(timeFI))
#     
#     # Calculate first and last hour of day in secods
#     timeStartFI = time.mktime((timeFI[0],timeFI[1],timeFI[2],0,0,0,timeFI[6],timeFI[7]))
#     timeEndFI = timeStartFI + 48 * 3600 # Two days
# 
#     dx = 20
#     dy = 40
# 
#     dBarGap=4
#     dBarWidth=8
# 
#     dBarMaxHeight=100
#     
#     pMin= 0  #db_read(group,"minimum")
#     pMax= 15 #db_read(group,"maximum")
#     #pAverage= db_read(group,"average")
#     
#     hourlyBarCounter = 0
#     
#     # Draw background lines    
#     screen.set_font("bitmap8")
#     for p in range(0,pMax+1,1):
#         lineY = int(scale_to_range(p, pMin, pMax, dy+dBarMaxHeight,dy))
#         
#         if p % 5 == 0:
#             lw=1
#             screen.set_pen(inky_frame.BLACK)
#         else:
#             lw=1
#             screen.set_pen(inky_frame.YELLOW)
#         
#         screen.line(dx,lineY,dx+48*(dBarGap+dBarWidth),lineY,lw)
#         
#         if p % 5 == 0:
#             screen.text(str(p),dx-10,lineY-3,640,scale=1)
#     
#     
#     for ts in range(timeStartFI,timeEndFI, 3600):
# 
#         hourFI = time.localtime(ts)[3]
#         #FIXME: kesäaikä 
#         
#         timeUTC = time.localtime(ts-timeUTCtoFI)
#         hourUTC = timeUTC[3]
#         
#         groupUTC="%04d-%02d-%02d" % (timeUTC[0],timeUTC[1],timeUTC[2])
#     
#         calculate_group(groupUTC)
#              
#         hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
#         
#         db2_write(ts,"price_utc",hPrice)
#         db2_write(ts,"price_modified_utc",time.gmtime())
#         db2_write(ts,"day_prices_modified_utc",time.gmtime())
#         
#         if hPrice != None:
#             dby = int(scale_to_range(hPrice, pMin, pMax, 0,dBarMaxHeight))
#                 
#             if hourlyBarCounter > 23:
#                 screen.set_pen(inky_frame.BLUE)
#             else:
#                 screen.set_pen(inky_frame.GREEN)
#                 
#             screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight-dby,dBarWidth,dby)
#             
#             screen.set_pen(inky_frame.BLACK)
#             screen.set_font("bitmap6")
#             screen.text(str(round(hPrice,2)),dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight+45,640,scale=1,angle=270)
#               
#         # Hourly numbers
#         if hourlyBarCounter % 2 == 0:
#             screen.set_pen(inky_frame.BLACK)
#             screen.set_font("bitmap8")
#             screen.text(str(hourFI),dx+hourlyBarCounter*(dBarWidth+dBarGap)+1,dy+dBarMaxHeight+8,640,scale=1)
#         
#         hourlyBarCounter+=1

#############################################################################
def draw_diagram2(screen):
 
 
    #FIXME laske kuukauden hinnan keskiarvo ja lisää se näyttöön
    #FIXME lisää oman kulutuksen tietojen haku
 
    timeFI = get_time("FI")
    #print("timeFI:",timeFI)
    #print("timeUTC:",get_time("UTC"))
    
    #ih.report_status(ih.DEBUG, "draw_diagram2")
    
    # Calculate first and last hour of day in secods
    timeStartFI = time.mktime((timeFI[0],timeFI[1],timeFI[2],0,0,0,timeFI[6],timeFI[7]))
    timeEndFI_Day1 = timeStartFI + 24 * 3600 # Two days
    timeEndFI_Day2 = timeStartFI + 48 * 3600 # Two days

    dx = 20
    dy = 70

    dBarGap=4
    dBarWidth=8

    dBarMaxHeight=300
    
    # Count min, max and avg           
    pMin_Day1= 9999 
    pMax_Day1= -9999
    pMin_Day2= 9999 
    pMax_Day2= -9999
    pAverage_Day1 = 0
    pAverage_Day2 = 0 
    pCount_Day1 = 0
    pCount_Day2 = 0
    
    # Etsitään tämän päivän minimi, maximi ja keskiarvo
    for ts in range(timeStartFI-timeUTCtoFI,timeEndFI_Day1-timeUTCtoFI, 3600): 
        hPrice = db2_read(ts,"price_utc")
        if hPrice != None:
            pAverage_Day1 += hPrice
            pCount_Day1 += 1
            #hPrice = - hPrice
            if hPrice < pMin_Day1:
                pMin_Day1 = hPrice
            if hPrice > pMax_Day1:
                pMax_Day1 = hPrice
    
    # Etsitään huomisen minimi, maksimi ja keskiarvo
    for ts in range(timeEndFI_Day1-timeUTCtoFI,timeEndFI_Day2-timeUTCtoFI, 3600): 
        hPrice = db2_read(ts,"price_utc")
        if hPrice != None:
            pAverage_Day2 += hPrice
            pCount_Day2 += 1
            #hPrice = - hPrice
            if hPrice < pMin_Day2:
                pMin_Day2 = hPrice
            if hPrice > pMax_Day2:
                pMax_Day2 = hPrice

    pAverage_Day1 = pAverage_Day1 / pCount_Day1
    pAverage_Day2 = pAverage_Day2 / pCount_Day2 

    #print(pMin_Day1, pMax_Day1, pAverage_Day1)
    #print(pMin_Day2, pMax_Day2, pAverage_Day2)
        
 
    pScaleMin = (min(pMin_Day1,pMin_Day2)//5)*5

    pScaleMax = (max(pMax_Day1,pMax_Day2)//5+1)*5
    
    if pScaleMin>0 and pScaleMax > 0:
        pScaleMin = 0

    if pScaleMin<0 and pScaleMax < 0:
        pScaleMax = 0

    
    #print(pScaleMin,pScaleMax)
    
    dayInfoText1 ="Päivä 1: min %3.2f, max %3.2f, ka. %3.2f" % (pMin_Day1, pMax_Day1, pAverage_Day1)
    dayInfoText2 ="Päivä 2: min %3.2f, max %3.2f, ka. %3.2f" % (pMin_Day2, pMax_Day2, pAverage_Day2)
    
    # Draw background lines
    screen.set_font("bitmap8")
    for p in range(pScaleMin,pScaleMax+1,1):
        lineY = int(scale_to_range(p, pScaleMin, pScaleMax, dy+dBarMaxHeight,dy))
        
        if p % 5 == 0:
            lw=1
            screen.set_pen(ih.inky_frame.BLACK)
        else:
            lw=1
            screen.set_pen(ih.inky_frame.YELLOW)
        
        screen.line(dx,lineY,dx+48*(dBarGap+dBarWidth),lineY,lw)
        
        if p % 5 == 0:
            screen.text(str(int(p)),dx-14,lineY-3,640,scale=1)
    
    hourlyBarCounter = 0
    for ts in range(timeStartFI,timeEndFI_Day2, 3600): 

        hourFI = time.localtime(ts)[3]
        #FIXME: kesäaikä 
        
        timeUTC = ts-timeUTCtoFI
        # = timeUTC[3]
        
        #groupUTC="%04d-%02d-%02d" % (timeUTC[0],timeUTC[1],timeUTC[2])
    
        #calculate_group(groupUTC)
             
        #hPrice=db_read(groupUTC,str(hourUTC)) # Data is stored in UTC timezone
        
        hPrice = db2_read(timeUTC,"price_utc")
        
        if hPrice != None:
            
            dby1 = int(scale_to_range(abs(hPrice), pScaleMin, pScaleMax, dBarMaxHeight,0))
            dby0 = int(scale_to_range(0, pScaleMin, pScaleMax,dBarMaxHeight,0))
            dbyAvgDay1 = int(scale_to_range(pAverage_Day1, pScaleMin, pScaleMax,dBarMaxHeight,0))
            dbyAvgDay2 = int(scale_to_range(pAverage_Day2, pScaleMin, pScaleMax,dBarMaxHeight,0))
            
            if hourlyBarCounter > 23:
                screen.set_pen(ih.inky_frame.BLACK)
                screen.line(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dbyAvgDay2,dx+hourlyBarCounter*(dBarWidth+dBarGap)+dBarWidth+dBarGap,dy+dbyAvgDay2,2)
                if hPrice > pAverage_Day2:
                    pen=screen.create_pen(128,0,0)
                    screen.set_pen(pen)
                else:
                    pen=screen.create_pen(0,128,0)
                    screen.set_pen(pen)
            else:
                screen.set_pen(ih.inky_frame.BLACK)
                screen.line(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dbyAvgDay1,dx+hourlyBarCounter*(dBarWidth+dBarGap)+dBarWidth+dBarGap,dy+dbyAvgDay1,2)
                if hPrice > pAverage_Day1:                        
                    screen.set_pen(ih.inky_frame.RED)
                else:
                    screen.set_pen(ih.inky_frame.GREEN)
                    
            if hPrice >=0:
                screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dby1,dBarWidth,dby0-dby1)
            else:
                screen.rectangle(dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dby0,dBarWidth,dby0-dby1)
            
            # Hourly prices
            screen.set_pen(ih.inky_frame.BLACK)
            screen.set_font("bitmap6")
            pText = "%3.2f" % hPrice #   str(round(hPrice,2)
            
            pyDiff = screen.measure_text("999.99",1) -  screen.measure_text(pText,1)
            print(pyDiff)
        
            screen.text(pText,dx+hourlyBarCounter*(dBarWidth+dBarGap),dy+dBarMaxHeight+50-pyDiff,640,scale=1,angle=270)
              
        # Hourly numbers
        if hourlyBarCounter % 2 == 0:
            screen.set_pen(ih.inky_frame.BLACK)
            screen.set_font("bitmap8")
            screen.text(str(hourFI),dx+hourlyBarCounter*(dBarWidth+dBarGap)+1,dy+dBarMaxHeight+4,640,scale=1)
        
        hourlyBarCounter+=1
        
    screen.set_font("bitmap8")
    screen.text(dayInfoText2,dx,dy-20,640,scale=2)
    screen.text(dayInfoText1,dx,dy-42,640,scale=2)

#############################################################################
def draw_time_and_date():
    #ih.report_status(ih.DEBUG, "draw_time_and_date")
    
    wd=["MA","TI","KE","TO","PE","LA","SU"]
    lt = get_time("FI")
    #print ("lt:",lt)
    timeFI="FI: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    lt = get_time("UTC")
    timeUTC=" UTC: %d.%d.%d %s %d:%02d" % (lt[2],lt[1],lt[0],wd[lt[6]],lt[3],lt[4])
    
    tpHeight = 20
    tpY = 10
    
    # Top bar
    screen.set_pen(ih.inky_frame.RED)
    screen.rectangle(0,tpY,SCREEN_WIDTH,tpHeight)
    screen.set_font("bitmap8")
    screen.set_pen(ih.inky_frame.WHITE)
    screen.text(timeFI+timeUTC,2,tpY+3,SCREEN_WIDTH,scale=2)

#############################################################################
def draw_menu_bar(screen):
    #ih.report_status(ih.DEBUG, "draw_menu_bar")
    
    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()
    
    menu_options=["Väritesti","-","Värilaatikot","Hae hinnat","Hinnat"]
    
    text_area = int(SCREEN_WIDTH/len(menu_options))

    #FIXME add texts to menubar
    screen.set_pen(ih.inky_frame.BLACK)
    screen.rectangle(0,SCREEN_HEIGHT-23,SCREEN_WIDTH,23)
    
    screen.set_font("bitmap8")
    screen.set_thickness(2)
    screen.set_pen(ih.inky_frame.YELLOW)
    size=2
    for n in range(0,5):
        x = int(text_area*n+text_area/2-screen.measure_text(menu_options[n],size)/2)
        screen.text(menu_options[n],x,SCREEN_HEIGHT-17,640,size)
    
    

    
############################################################################# 
def draw_status_bar(screen):
    global AppStatus
    #ih.report_status(ih.DEBUG, "draw_status_bar")
    
    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()
    
    screen.set_pen(ih.inky_frame.BLACK)

        
    screen.rectangle(0,0,SCREEN_WIDTH,22)
    screen.set_font("bitmap8")

    screen.set_pen(ih.inky_frame.WHITE)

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

#############################################################################
    
DB2_DATAGROUPS = ["hour_data_utc","day_data_utc","day_data_local"]
DB2_DATA_HOURLY = ["price_utc","price_modified_utc","start_time_utc","end_time_utc","time_period_utc"]
DB2_DATA_DAILY = ["day_prices_modified_utc"]

def db2_write(dbTimeUTC, dbKey, dbValue):
    global db2CacheFileName, db2CacheFileData, db2CacheDataModified
    
    #ih.report_status(ih.DEBUG, "db2_write: %s %s %s" %(dbTimeUTC, dbKey, dbValue))
    #ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % (dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))
          
          
    db2_file_to_cache(dbTimeUTC)
    
    dbData = db2CacheFileData
          
    #print("dbTimeUTC:",dbTimeUTC)
    dbT = time.gmtime(dbTimeUTC)
    dbYear = dbT[0]
    dbMonth = dbT[1]
    dbDay =  dbT[2]
    dbHour =  dbT[3]
    dbMinute =  dbT[4]
    dbSecond=  dbT[5]
    
    #print("dbT:",dbT,dbT[0],dbT[1],dbT[2],dbT[3],dbT[4],dbT[5])
    #return
        
    # Add missing root keys
    # hour_data_utc - All hourly based data in UTC time, like hourly price
    # day_data_utc - All daily bases data in UTC time, like daily average, min and max
    # day_data_local - All daily bases data in local time, like daily average, min and max
    #
    # All keys must end to "_utc", or "_local" to keep data in correct time zone

    if dbKey[-4:] != "_utc" and dbKey[-6:] != "_local":
        ih.report_status(ih.ERROR, "db2_write: incorrect timezone: %s" % dbKey)
    
    # All keys stored as hourly based
    if dbKey in DB2_DATA_HOURLY: 
        dtime = "%s:%s:%s" % (dbHour,dbMinute,dbSecond)
        if not dtime in dbData['hour_data_utc']:
            dbData['hour_data_utc'][dtime] = {}

        dbData['hour_data_utc'][dtime][dbKey]=dbValue
   
    # Keys stored as daily based
    elif dbKey in DB2_DATA_DAILY: 
        dbData["day_data_utc"][dbKey]=dbValue          
    else:    
        ih.report_status(ih.ERROR,"Ddb2_write: unknown key: %s" % dbKey)
       
    db2CacheFileData = dbData
    db2CacheDataModified = True

#############################################################################
def db2_read(dbTimeUTC, dbKey):
    
    #ih.report_status(ih.DEBUG, "db2_read: %s %s" % (dbTimeUTC, dbKey))     
      
    db2_file_to_cache(dbTimeUTC)
      
    dbFolder = "/sd/db"

    dbT = time.gmtime(dbTimeUTC)
    dbYear = dbT[0]
    dbMonth = dbT[1]
    dbDay =  dbT[2]
    dbHour =  dbT[3]
    dbMinute =  dbT[4]
    dbSecond=  dbT[5]
    dbWeekday=  dbT[6]
    dbYearDay=  dbT[7]
    
    #ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % ( dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))

    dbData = db2CacheFileData
 
    # Add missing root keys
    # hour_data_utc - All hourly based data in UTC time, like hourly price
    # day_data_utc - All daily bases data in UTC time, like daily average, min and max
    # day_data_local - All daily bases data in local time, like daily average, min and max
    #
    # All keys must end to "_utc", or "_local" to keep data in correct time zone

    if dbKey[-4:] != "_utc" and dbKey[-6:] != "_local":
        ih.report_status(ih.ERROR, "db2_read: incorrect timezone: %s" % dbKey)


    #print("dbData:", dbData)

    # All keys stored as hourly based
    if dbKey in DB2_DATA_HOURLY: 
        dTime = "%s:%s:%s" % (dbHour,dbMinute,dbSecond)
        if not dTime in dbData['hour_data_utc']:
            dbData['hour_data_utc'][dTime] = {}

        #print("dTime:",dTime)
        #print("dbKey.", dbKey)
        try:
            dbValue = dbData['hour_data_utc'][dTime][dbKey]
        except KeyError:
            dbValue = None
   
    # Keys stored as daily based
    elif dbKey in DB2_DATA_DAILY:
        dbValue = dbData["day_data_utc"][dbKey]          
    else:    
        ih.report_status(ih.ERROR, "db2_read: unknown key: %s" % dbKey)
         
    return dbValue

#############################################################################
def db2_file_to_cache(dbTimeUTC):
    global db2CacheFileName, db2CacheFileData, db2CacheDataModified
    
    #ih.report_status(ih.DEBUG, "db2_file_to_cache: %s" % (dbTimeUTC))     
      
    dbFolder = "/sd/db"

    dbT = time.gmtime(dbTimeUTC)
    dbYear = dbT[0]
    dbMonth = dbT[1]
    dbDay =  dbT[2]
    #dbHour =  dbT[3]
    #dbMinute =  dbT[4]
    #dbSecond=  dbT[5]
    #dbWeekday=  dbT[6]
    #dbYearDay=  dbT[7]
    
    #ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % ( dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))

    if not ih.dir_exists(dbFolder):
        os.mkdir(dbFolder)
        
    dbFile = dbFolder + "/%04d-%02d-%02d.json" % (dbYear, dbMonth, dbDay)
    
    if dbFile == db2CacheFileName: # We have file already in cache
        #ih.report_status(ih.DEBUG, "db2_file_to_cache: Cache hit %s" % (dbFile)) 
        return
          
    if db2CacheDataModified == True: # Save modified cache
        #ih.report_status(ih.DEBUG, "db2_file_to_cache: Saving cache to %s " % (db2CacheFileName))    
        db2_cache_to_file()
    
    #ih.report_status(ih.DEBUG, "db2_file_to_cache: Reading file %s to cache" % (dbFile)) 
    
    try:
        with open(dbFile, 'r') as f:
            dbData = json.load(f)
            f.close()
    except OSError as err:
        if err.errno == 2:
            dbData={}
        else:
            ih.report_status(ih.ERROR, "db2_file_to_cache OSError: %s" % str(err))
    except ValueError as err:
        #dbData={}
        ih.report_status(ih.ERROR, "db2_file_to_cache: File: %s ValueError: %s" % (dbFile,str(err)))

    for k in DB2_DATAGROUPS:
        if not k in dbData:
            dbData[k]={}
        
    # Update cache
    db2CacheFileName = dbFile
    db2CacheFileData = dbData
    db2CacheDataModified = False

    #print("db2CacheFileName:", db2CacheFileName)
    #print("db2CacheFileData:", db2CacheFileData)
    
#############################################################################
def db2_cache_to_file():
    global db2CacheFileName, db2CacheFileData, db2CacheDataModified
    
    #ih.report_status(ih.DEBUG, "db2_cache_to_file: %s" % (db2CacheFileName))    
    
    if db2CacheDataModified == False: # No need for write
        return
    
    dbFolder = "/sd/db"

    #dbT = time.gmtime(dbTimeUTC)
    #dbYear = dbT[0]
    #dbMonth = dbT[1]
    #dbDay =  dbT[2]
    #dbHour =  dbT[3]
    #dbMinute =  dbT[4]
    #dbSecond=  dbT[5]
    #dbWeekday=  dbT[6]
    #dbYearDay=  dbT[7]
    
    #ih.report_status(ih.DEBUG, "db* values: %s %s %s %s %s %s %s %s" % ( dbYear,dbMonth,dbDay,dbHour,dbMinute,dbSecond,dbWeekday,dbYearDay))

    if not ih.dir_exists(dbFolder):
        os.mkdir(dbFolder)
    
    #ih.report_status(ih.DEBUG,"Saving cache to file %s" %  db2CacheFileName)
    
    with open(db2CacheFileName, 'w') as f:
        json.dump(db2CacheFileData,f)   
        f.close()
        
    db2CacheDataModified = False
   
        
#############################################################################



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
        configData={}
        ih.report_status(ih.WARNING, "Config write value error: %s %s (config cleared)" % (configKey, configValue))

    
    configData[configKey]=configValue
                        
    with open(configFile, 'w') as f:
        json.dump(configData,f)   
        f.close()  

#############################################################################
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
def download_prices2():
    #ih.report_status(ih.DEBUG, "get_prices2") 
    
    #print("Before getting new prices:",ih.free_memory())
    #VERO_SAHKOVERO = 2.7937
    #VERO_ALV = 0.24
     
    # Tämä on hieompi tapa hakea tiedot
    #api_url = "https://api.porssisahko.net/v1/latest-prices.json"
    #api_url="http://maps.googleapis.com/maps/api/geocode/json?address=google"
    #socket = None
    #with urequest.urlopen(api_url) as url:
    #    print(ureguest.usocket)
    #    jd = json.load(url)
    
    ih.network_connect("Koivikko", "minnajasanttu")
    
    
    url = "https://api.porssisahko.net/v1/latest-prices.json"
    socket = urequest.urlopen(url)
    jd = json.load(socket)
    socket.close()
     
    #print("After download",ih.free_memory())
     
    #ih.report_status(ih.DEBUG, "jd: %s " % jd)
    
    for d in jd['prices']:
        jsonStartTime=d['startDate']
        jsonEndTime=d['endDate']
        
        dbTimeStartUTC =time.mktime((int(jsonStartTime[0:4]),int(jsonStartTime[5:7]),int(jsonStartTime[8:10]),int(jsonStartTime[11:13]),int(jsonStartTime[14:16]),int(jsonStartTime[17:19]),None,None))
        dbTimeEndUTC =time.mktime((int(jsonEndTime[0:4]),int(jsonEndTime[5:7]),int(jsonEndTime[8:10]),int(jsonEndTime[11:13]),int(jsonEndTime[14:16]),int(jsonEndTime[17:19]),None,None))
        gValue=float(d['price'])


        #print("JSON times:", jsonStartTime,jsonEndTime)
        #print(time.gmtime(dbTimeStartUTC))
        #print(time.gmtime(dbTimeEndUTC))
        #print("DB price:",dbTimeStartUTC,dbTimeEndUTC,gValue)
        #print("time period:",dbTimeEndUTC-dbTimeStartUTC)
      
        db2_write(dbTimeStartUTC,"price_utc",gValue)
        db2_write(dbTimeStartUTC,"price_modified_utc",time.gmtime())
        db2_write(dbTimeStartUTC,"day_prices_modified_utc",time.gmtime())
        db2_write(dbTimeStartUTC,"start_time_utc",dbTimeStartUTC)
        db2_write(dbTimeStartUTC,"end_time_utc",dbTimeEndUTC)
        db2_write(dbTimeStartUTC,"time_period_utc",dbTimeEndUTC-dbTimeStartUTC)
        #price_utc
        #print("After writing single day values:",ih.free_memory())
      
    db2_cache_to_file() # Save last values into file
    #print("After getting new prices:",ih.free_memory())
    
#############################################################################      
def update():
    global AppStatus
    #ih.report_status(ih.DEBUG, "update")
    
    config_write("start_time_utc", str(time.gmtime()))
    
    run_counter = int(config_read("run_counter", 0)) + 1
    config_write("run_counter", run_counter)
    
    ih.report_status(ih.INFO, "RUN_COUNTER: %s" % run_counter)

    #ih.network_connect("Koivikko", "minnajasanttu")

    updated = update_prices(False)
    
    if updated == True:
        ih.report_status(ih.INFO, "Haettu uusia hintoja")
        
#     if ih.app_refresh_check() == True:
#         ih.report_status(ih.INFO, "Pyydetty näytön päivitystä")
#         updated = True
    
    if ih.inky_frame.button_e.read():
        ih.report_status(ih.INFO, "E-nappi: päivitä näyttö")
        updated = True

    if ih.inky_frame.button_d.read():
        ih.report_status(ih.INFO, "D-nappi: pakotettu tietojen päivitys")
        updated = update_prices(True)

    if ih.inky_frame.button_c.read():
        ih.report_status(ih.INFO, "C-nappi: dither test")
        dither_test()

    if ih.inky_frame.button_a.read():
        ih.report_status(ih.INFO, "A-nappi: color test")
        color_test()

    timeFI = get_time("FI")

    if timeFI[2]== 15 :
        #FIXME äly puuttuu
        ih.report_status(ih.INFO, "Ajastettu hintojen päivitys")
        updated = update_prices(True)

    if timeFI[2]==6 or timeFI[2]== 15 :
        ih.report_status(ih.INFO, "Ajastettu näytön päivitys")
        updated = True

    if updated == True:
        # Setup for the display.
        #print("Before clearing db2cache:",ih.free_memory())
#         db2CacheFileData = None
#         db2CacheFileName = None
#         db2CacheDataModified = False
        #print("Before allocating screen:",ih.free_memory())
        screen = PicoGraphics(DISPLAY)
        #print("After allocating screen:",ih.free_memory())
    
        screen.set_pen(ih.inky_frame.WHITE)
        screen.clear()
        draw_diagram2(screen)
        #draw_time_and_date()
        draw_status_bar(screen) # Tämä nollaa AppStatus muuttujan
        draw_menu_bar(screen) 
        # Update screen
        screen.update()
        screen = None

    config_write("stop_time_utc", str(time.gmtime()))
    
    #ih.report_status(ih.DEBUG, "start_time_utc: %s" % config_read("start_time_utc",None))
    #ih.report_status(ih.DEBUG, "stop_time_utc: %s" % config_read("stop_time_utc",None))
     
def dither_test():
    
    random.seed()

    screen = PicoGraphics(DISPLAY)
    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()
    
    screen.set_pen(ih.inky_frame.WHITE)
    screen.clear()
    screen.set_font("bitmap8")
    
        
    levels=8
    colors = 8
    
    for l in range(0,levels):
        print ("Level:",l)
        
        l_value = int(255 / levels * l)+1
        
        x = int(SCREEN_WIDTH / levels * l)
        print("x:",x)
        
        c = 0
        g = screen.create_pen(l_value,l_value,l_value)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        g = screen.create_pen(l_value,0,0)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))
        
        c += 1
        g = screen.create_pen(0,l_value,0)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        g = screen.create_pen(0,0,l_value)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        g = screen.create_pen(0,l_value,l_value)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        g = screen.create_pen(l_value,255-l_value,0)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        g = screen.create_pen(l_value,0,l_value)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))

        c += 1
        l_list = [0,1,13,26,39,52,64,77,90,103,115,128,141,154,166,179,192,205,217,230,242,255]
        rc = random.randrange(0,255) #random.choice(l_list)
        gc = random.randrange(0,255) #random.choice(l_list)
        bc = random.randrange(0,255) #random.choice(l_list)
        g = screen.create_pen(rc,gc,bc)
        screen.set_pen(g)
        screen.rectangle(x,int(SCREEN_HEIGHT/colors*c),int(SCREEN_WIDTH / levels),int(SCREEN_HEIGHT/colors*(c+1)))
        
        if (rc+gc+bc)/3 > 128:
            screen.set_pen(ih.inky_frame.BLACK)
        else:
            screen.set_pen(ih.inky_frame.WHITE)
            
        screen.text(str(rc),x+int(SCREEN_WIDTH / levels/3),int(SCREEN_HEIGHT/colors*c)+1,640,1)
        screen.text(str(gc),x+int(SCREEN_WIDTH / levels/3),int(SCREEN_HEIGHT/colors*c)+11,640,1)
        screen.text(str(bc),x+int(SCREEN_WIDTH / levels/3),int(SCREEN_HEIGHT/colors*c)+21,640,1)
                
        screen.set_pen(ih.inky_frame.BLACK)
        screen.line(x,0,x,SCREEN_HEIGHT)
        screen.text(str(l),x+int(SCREEN_WIDTH / levels/2),10,640,1)
        screen.text(str(l_value),x+int(SCREEN_WIDTH / levels/2),30,640,1)        
         
        screen.set_pen(ih.inky_frame.WHITE)
        screen.text(str(l),x+int(SCREEN_WIDTH / levels/2),110,640,1)
        screen.text(str(l_value),x+int(SCREEN_WIDTH / levels/2),130,640,1)        


    draw_menu_bar(screen)
    screen.update()

def color_test():
    
    random.seed()

    screen = PicoGraphics(DISPLAY)
    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()

    rc = random.randrange(0,255) #random.choice(l_list)
    gc = random.randrange(0,255) #random.choice(l_list)
    bc = random.randrange(0,255) #random.choice(l_list)
    g = screen.create_pen(rc,gc,bc)
    screen.set_pen(g)
 
    screen.rectangle(0,0,SCREEN_WIDTH,SCREEN_HEIGHT)
   
    if (rc+gc+bc)/3 > 128:
        screen.set_pen(ih.inky_frame.BLACK)
    else:
        screen.set_pen(ih.inky_frame.WHITE)
        
    screen.set_font("bitmap8")
    scale = 3
    txt ="Punainen=%s Vihreä=%s Sininen=%s" % (rc,gc,bc)
    tx = SCREEN_WIDTH//2-screen.measure_text(txt,scale)//2
    ty = SCREEN_HEIGHT//2 - (scale*8)//2
    screen.text(txt,tx,ty,640,scale)
    print(txt)
    draw_menu_bar(screen)
    screen.update()

#############################################################################
      
#dither_test()
#sys.exit()
                    
ih.mount_sdcard()

# gc.collect()
# url = "https://api.porssisahko.net/v1/latest-prices.json"
# socket = urequest.urlopen(url)
# jd = json.load(socket)
# socket.close()
#print("Before loop:",ih.free_memory())

while True:
    ih.warn_led_pwm.duty_u16(30000)
    ih.led_warn.on()
    update()
    ih.led_warn.off()
    ih.warn_led_pwm.duty_u16(0)
    ih.free_memory()
    ih.deep_sleep(UPDATE_INTERVAL)
