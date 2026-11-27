from pimoroni_i2c import PimoroniI2C
from pcf85063a import PCF85063A
import math
from machine import Pin, PWM, Timer, RTC, SPI, reset
import time
import inky_frame
import json
import network
import os
import ntptime
import sdcard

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

def mount_sdcard():
    # Set up the SD card
    print("ih/mounting SDCARD to /sd")
    try:
        sd_spi = SPI(0, sck=Pin(18, Pin.OUT), mosi=Pin(19, Pin.OUT), miso=Pin(16, Pin.OUT))
        sd = sdcard.SDCard(sd_spi, Pin(22))
        os.mount(sd, "/sd")
    except:
        system_error("Can't mound SDcard")

# set the brightness of the network led
def network_led(brightness):
    print("ih/network_led",brightness)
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
    print("ih/pulse_network_led",speed_hz)
    global network_led_timer, network_led_pulse_speed_hz
    network_led_pulse_speed_hz = speed_hz
    network_led_timer.deinit()
    network_led_timer.init(period=50, mode=Timer.PERIODIC, callback=network_led_callback)
    
def pulse_warn_led(speed_hz=1):
    print("ih/pulse_warn_led",speed_hz)
    global warn_led_timer, warn_led_pulse_speed_hz
    warn_led_pulse_speed_hz = speed_hz
    warn_led_timer.deinit()
    warn_led_timer.init(period=50, mode=Timer.PERIODIC, callback=warn_led_callback)


# turn off the network led and disable any pulsing animation that's running
def stop_network_led():
    print("ih/stop_network_led")
    global network_led_timer
    network_led_timer.deinit()
    network_led_pwm.duty_u16(0)

def stop_warn_led():
    print("ih/stop_warn_led")
    global warn_led_timer
    warn_led_timer.deinit()
    warn_led_pwm.duty_u16(0)

def deep_sleep(t):
    print("ih/deep_sleep",t)
    # Time to have a little nap until the next update
    rtc.clear_timer_flag()
    rtc.set_timer(t, ttp=rtc.TIMER_TICK_1_OVER_60HZ)
    rtc.enable_timer_interrupt(True)

    # Set the HOLD VSYS pin to an input
    # this allows the device to go into sleep mode when on battery power.
    hold_vsys_en_pin.init(Pin.IN)

    # Regular time.sleep for those powering from USB
    time.sleep(60 * t)
    

# Turns off the button LEDs
def clear_button_leds():
    print("ih/clear_button_leds")
    inky_frame.button_a.led_off()
    inky_frame.button_b.led_off()
    inky_frame.button_c.led_off()
    inky_frame.button_d.led_off()
    inky_frame.button_e.led_off()


def network_connect(screen, SSID, PSK):
    print("ih/network_connect",SSID,PSK)
    # Enable the Wireless
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    # Number of attempts to make before timeout
    max_wait = 10

    # Sets the Wireless LED pulsing and attempts to connect to your local network.
    pulse_network_led()
    wlan.config(pm=0xa11140)  # Turn WiFi power saving off for some slow APs
    wlan.connect(SSID, PSK)

    while max_wait > 0:
        if wlan.status() < 0 or wlan.status() >= 3:
            break
        max_wait -= 1
        print('waiting for connection...')
        time.sleep(1)

    stop_network_led()
    network_led_pwm.duty_u16(30000)

    # Handle connection error. Switches the Warn LED on.
    if wlan.status() != 3:
        stop_network_led()
        #led_warn.on()
        system_error(screen,"Can't connect to WLAN")
        
    # Setup RTC
    rtc = RTC()
    print("rtc:", rtc)
    # grab the current time from the ntp server and update the Pico RTC
    try:
        ntptime.settime()
    except OSError:
        system_error(screen, "Unable to contact NTP server")
        


state = {"run": None}
app = None

def system_error(screen, error_message):
    pulse_warn_led(5)

    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()
    
    # Get CPU time
    lt = time.localtime()
    timeSYS="SYS: %d.%d.%d %d:%02d:%02d" % (lt[2],lt[1],lt[0],lt[3],lt[4],lt[5])
    lt = rtc.datetime()
    timeRTC="RTC: %d.%d.%d %d:%02d:%02d" % (lt[2],lt[1],lt[0],lt[3],lt[4],lt[5])
    
    print("ERROR:", error_message)
    print("SYSTEM HALTED at", timeSYS, timeRTC)
    
    screen.set_pen(inky_frame.RED)
    screen.clear()
    
    # Header
    text="SYSTEM ERROR!"  
    text_height = 8
    text_scale = 8
    
    screen.set_font("bitmap8")
    screen.set_pen(inky_frame.YELLOW)

    text_len = screen.measure_text(text, text_scale) // 2
    text_y=text_height*(text_scale+1)
    screen.text(text, (SCREEN_WIDTH // 2 - text_len), text_y, 640, text_scale)
    text_y=text_y+text_height*text_scale
    screen.set_pen(inky_frame.WHITE)

    # Error message
    text = error_message
    text_scale = 2
    text_len = screen.measure_text(text, text_scale) // 2
    text_y=text_y+text_height*(text_scale+1)
    screen.text(text, (SCREEN_WIDTH // 2 - text_len), text_y, 640, text_scale)
    text_y=text_y+text_height*text_scale      

    # SYS time
    text = timeSYS
    text_len = screen.measure_text(text, text_scale) // 2
    text_y=text_y+text_height*(text_scale+1)
    screen.text(text, (SCREEN_WIDTH // 2 - text_len), text_y, 640, text_scale)

    # RTC time
    text = timeRTC
    text_len = screen.measure_text(text, text_scale) // 2
    text_y=text_y+text_height*(text_scale+1)
    screen.text(text, (SCREEN_WIDTH // 2 - text_len), text_y, 640, text_scale)
    
    # Restart note
    text = "Trying again after 5 minutes!"
    text_len = screen.measure_text(text, text_scale) // 2
    text_y=text_y+text_height*(text_scale+1)
    screen.text(text, (SCREEN_WIDTH // 2 - text_len), text_y, 640, text_scale)
    screen.update()
    print("Sleeping")
    time.sleep(60*5)
    print("Reset")
    reset()

def app_refresh_request():
    print("App refresh requested")
    with open("/refresh_app.lock", "w") as f:
        f.write("REFRESH")
        f.flush()
 
def app_refresh_check():
    
    f = "/refresh_app.lock"
    
    try:
        r = (os.stat(f)[0] & 0x4000) == 0
        os.remove(f)
        print("App refresh requested")
        return r
    except OSError:
        print("App refresh not requested")
        return False
    
def file_exists(filename):
    try:
        return (os.stat(filename)[0] & 0x4000) == 0
    except OSError:
        return False


def clear_state():
    if file_exists("/state.json"):
        os.remove("/state.json")       


def save_state(data):
    with open("/state.json", "w") as f:
        f.write(json.dumps(data))
        f.flush()


def load_state():
    global state
    data = json.loads(open("/state.json", "r").read())
    if type(data) is dict:
        state = data


def update_state(running):
    global state
    state['run'] = running
    save_state(state)


def launch_app(app_name):
    global app
    app = __import__(app_name)
    print(app)
    update_state(app_name)