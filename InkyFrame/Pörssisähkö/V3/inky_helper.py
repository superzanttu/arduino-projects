from pimoroni_i2c import PimoroniI2C
from pcf85063a import PCF85063A
import math
from machine import Pin, PWM, Timer, RTC, SPI, reset, ADC
import time
import inky_frame
import network
import os
import ntptime
import sdcard
import gc
from micropython import mem_info

# Pin setup for VSYS_HOLD needed to sleep and wake.
HOLD_VSYS_EN_PIN = 2
hold_vsys_en_pin = Pin(HOLD_VSYS_EN_PIN, Pin.OUT)

# intialise the pcf85063a real time clock chip
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5
i2c = PimoroniI2C(I2C_SDA_PIN, I2C_SCL_PIN, 100000)
rtc = PCF85063A(i2c)

led_warn = Pin(6, Pin.OUT)
led_onboard = Pin("LED", Pin.OUT)

# set up for the network LED
network_led_pwm = PWM(Pin(7))
network_led_pwm.freq(1000)
network_led_pwm.duty_u16(0)

warn_led_pwm = PWM(Pin(6))
network_led_pwm.freq(1000)
network_led_pwm.duty_u16(0)

AppStatus = []


#################################
# these are our reference voltages for a full/empty battery, in volts
# the values could vary by battery size/manufacturer so you might need to adjust them
# e.g. for 2xAA or AAA batteries, try max 3.4 min 3.0
full_battery = 4.2
empty_battery = 2.8

# set up the ADC that's connected to the system input voltage
vsys = ADC(29)

# on a Pico W we need to pull GP25 high to be able to read vsys
# this is because this pin is shared with the wireless module's SPI interface
spi_output = (Pin(25, Pin.OUT))
spi_output.value(True)




def battery_powered(mode):
    
    
    # how we convert the reading into a voltage
    conversion_factor = 3 * 3.3 / 65535
         
    # convert the raw ADC read into a voltage, and then a percentage
    voltage = vsys.read_u16() * conversion_factor
    percentage = 100 * ((voltage - empty_battery) / (full_battery - empty_battery))
    if percentage > 100:
        percentage = 100.00
    

    # monitoring vbus tells us if Inky is being USB powered
    # it seems to not always identify USB power correctly when run through Thonny?
    vbus = Pin('WL_GPIO2', Pin.IN)


    if mode == "":
        print("System voltage: %s / %s" % (voltage, percentage))
        print("USB powered: %s" % (vbus.value()))

    elif mode =="V":
        return voltage
    
    elif mode =="P":
        return percentage
    elif mode =="USB":
        return vbus.value()
    else:
        report_status(ERROR, "Unknown mode at battery_powered()")


def mount_sdcard():
    # Set up the SD card
    try:
        sd_spi = SPI(0, sck=Pin(18, Pin.OUT), mosi=Pin(19, Pin.OUT), miso=Pin(16, Pin.OUT))
        sd = sdcard.SDCard(sd_spi, Pin(22))
        os.mount(sd, "/sd")
    except:
        report_status(ERROR,"Can't mound SDcard")

# set the brightness of the network led
def network_led(brightness):
    brightness = max(0, min(100, brightness))  # clamp to range
    # gamma correct the brightness (gamma 2.8)
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    network_led_pwm.duty_u16(value)


network_led_timer = Timer(-1)
network_led_pulse_speed_hz = 1

warn_led_timer = Timer(-1)
warn_led_pulse_speed_hz = 1


def network_led_callback(t):
    # updates the network led brightness based on a sinusoid seeded by the current time
    brightness = (math.sin(time.ticks_ms() * math.pi * 2 / (1000 / network_led_pulse_speed_hz)) * 40) + 60
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    network_led_pwm.duty_u16(value)

def warn_led_callback(t):
    # updates the network led brightness based on a sinusoid seeded by the current time
    brightness = (math.sin(time.ticks_ms() * math.pi * 2 / (1000 / warn_led_pulse_speed_hz)) * 40) + 60
    value = int(pow(brightness / 100.0, 2.8) * 65535.0 + 0.5)
    warn_led_pwm.duty_u16(value)

# set the network led into pulsing mode
def pulse_network_led(speed_hz=1):
    global network_led_timer, network_led_pulse_speed_hz
    network_led_pulse_speed_hz = speed_hz
    network_led_timer.deinit()
    network_led_timer.init(period=50, mode=Timer.PERIODIC, callback=network_led_callback)
    
def pulse_warn_led(speed_hz=1):
    global warn_led_timer, warn_led_pulse_speed_hz
    warn_led_pulse_speed_hz = speed_hz
    warn_led_timer.deinit()
    warn_led_timer.init(period=50, mode=Timer.PERIODIC, callback=warn_led_callback)


# turn off the network led and disable any pulsing animation that's running
def stop_network_led():
    global network_led_timer
    network_led_timer.deinit()
    network_led_pwm.duty_u16(0)

def stop_warn_led():
    global warn_led_timer
    warn_led_timer.deinit()
    warn_led_pwm.duty_u16(0)

def deep_sleep(t):
    # Time to have a little nap until the next update
    rtc.clear_timer_flag()
    rtc.set_timer(t, ttp=rtc.TIMER_TICK_1_OVER_60HZ)
    rtc.enable_timer_interrupt(True)

    # Set the HOLD VSYS pin to an input
    # this allows the device to go into sleep mode when on battery power.
    hold_vsys_en_pin.init(Pin.IN)

    # Regular time.sleep for those powering from USB
    print("Sleeping for %s minutes..." % (t))
    time.sleep(60 * t)
    

# Turns off the button LEDs
def clear_button_leds():
    inky_frame.button_a.led_off()
    inky_frame.button_b.led_off()
    inky_frame.button_c.led_off()
    inky_frame.button_d.led_off()
    inky_frame.button_e.led_off()



DEBUG = const(0)
INFO = const(1)
WARNING = const(2)
ERROR = const(3)

def report_status(message_level, message_text):
    level_text = ["! DEBUG", "! INFO", "! WARNING","! ERROR"]
    global AppStatus
    print(level_text[message_level], message_text)
    if message_level >= ERROR:
        pulse_warn_led(5)        
        print("SYSTEM HALTED Restarting after 5 minutes!")
        time.sleep(60*5)
        reset()
        
def network_connect(SSID, PSK):
    # Enable the Wireless
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    # Number of attempts to make before timeout
    max_wait = 30

    # Sets the Wireless LED pulsing and attempts to connect to your local network.
    pulse_network_led()
    wlan.config(pm=0xa11140)  # Turn WiFi power saving off for some slow APs
    wlan.connect(SSID, PSK)

    while max_wait > 0:
        if wlan.status() < 0 or wlan.status() >= 3:
            break
        max_wait -= 1
        report_status(INFO, 'waiting for connection (%s)...' % max_wait)
        time.sleep(1)

    stop_network_led()
    network_led_pwm.duty_u16(30000)

    # Handle connection error. Switches the Warn LED on.
    #print("WLAN:", wlan, wlan.status())
    if wlan.status() != 3:
        stop_network_led()
        report_status(ERROR, "Can't connect to WLAN")
    else:
        report_status(INFO, "WLAN: %s" % SSID)
        
    # Setup RTC
    rtc = RTC()

    # grab the current time from the ntp server and update the Pico RTC
    if rtc.datetime()[0] < 2023:
        try:
            ntptime.settime()
            inky_frame.pico_rtc_to_pcf()
        except OSError:
            report_status(ERROR, "Can't connect to NTP server")
    
    print("rtc=",rtc.datetime())


# def app_refresh_request():
#     report_status(DEBUG, "App refresh requested")
#     with open("/refresh_app.lock", "w") as f:
#         f.write("REFRESH")
#         f.flush()
#  
# def app_refresh_check():
#     
#     f = "/refresh_app.lock"
#     
#     try:
#         r = (os.stat(f)[0] & 0x4000) == 0
#         os.remove(f)
#         report_status(DEBUG,"App refresh requested")
#         return r
#     except OSError:
#         report_status(DEBUG, "App refresh not requested")
#         return False
    
def file_exists(filename):
    try:
        return (os.stat(filename)[0] & 0x4000) == 0
    except OSError:
        return False


def dir_exists(path):
    try:
        return os.stat(path)[0] & 0o170000 == 0o040000
    except OSError:
        return False
    
    
# def clear_state():
#     if file_exists("/state.json"):
#         os.remove("/state.json")       
# 
# 
# def save_state(data):
#     with open("/state.json", "w") as f:
#         f.write(json.dumps(data))
#         f.flush()
# 
# 
# def load_state():
#     global state
#     data = json.loads(open("/state.json", "r").read())
#     if type(data) is dict:
#         state = data
# 
# 
# def update_state(running):
#     global state
#     state['run'] = running
#     save_state(state)
# 
# 
# def launch_app(app_name):
#     global app
#     app = __import__(app_name)
#     report_status(DEBUG, app)
#     update_state(app_name)

def free_memory(prev_free_mem = -1):
  gc.collect()
  F = gc.mem_free()
  A = gc.mem_alloc()
  T = F+A
  P = '{0:.2f}%'.format(F/T*100)
  mem_info(True)
  return ('Total:{0} Free:{1} ({2})'.format(T,F,P))


def sleep_until_pong():
    print("sleep_until_pong",rtc.datetime())
    year, month, day, hour, minute, second, dow = rtc.datetime()

    # if the time is very close to the end of the minute, advance to the next minute
    # this aims to fix the edge case where the board goes to sleep right as the RTC triggers, thus never waking up
    #if second >= 55:
    #    minute += 1

    # Can't sleep beyond a month, so clamp the sleep to a 28 day maximum
    #minutes = min(minutes, 40320)

    # Calculate the future alarm date; first, turn the current time into seconds since epoch
    sec_since_epoch = time.mktime((year, month, day, hour, 0, 0, dow, 0))

    # Add the required minutes to this
    sec_since_epoch += 60*60 # 1 hour

    # And convert it back into a more useful tuple
    (ayear, amonth, aday, ahour, aminute, asecond, adow, adoy) = time.localtime(sec_since_epoch)

    print(ayear, amonth, aday, ahour, aminute, asecond, adow, adoy)

    # And now set the alarm as before, now including the day
    rtc.clear_alarm_flag()
    rtc.set_alarm(0, aminute, ahour, aday)
    rtc.enable_alarm_interrupt(True)