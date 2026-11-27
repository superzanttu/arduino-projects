import gc
import time
from machine import reset
import inky_helper as ih
import inky_frame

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
SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()
screen.set_font("bitmap8")

#TEST
#RP2_GPIO24 = 24
#pin24 = machine.Pin(RP2_GPIO24, machine.Pin.IN)

def lancher_update():
    print ("main/lancher_update")
    ih.app_refresh_request()

    #ih.system_error(screen,"KÄÄK!")

    ih.pulse_warn_led()

    # Apply an offset for the Inky Frame 5.7".
    if SCREEN_HEIGHT == 448:
        y_offset = 20
    # Inky Frame 7.3"
    elif SCREEN_HEIGHT == 480:
        y_offset = 35
    # Inky Frame 4"
    else:
        y_offset = 0

    # Draws the menu
    print("Updating screen")
    screen.set_pen(1)
    screen.clear()
    screen.set_pen(0)

    screen.set_pen(screen.create_pen(255, 215, 0))
    screen.rectangle(0, 0, SCREEN_WIDTH, 50)
    screen.set_pen(0)
    title = "Valikko"
    title_len = screen.measure_text(title, 4) // 2
    screen.text(title, (SCREEN_WIDTH // 2 - title_len), 10, SCREEN_WIDTH, 4)
    #screen.text(PsuName, 10, 10, SCREEN_WIDTH, 4) # Show current powersource name

    screen.set_pen(4)
    screen.rectangle(30, SCREEN_HEIGHT - (340 + y_offset), SCREEN_WIDTH - 100, 50)
    screen.set_pen(1)
    screen.text("A. Pörssisähkö", 35, SCREEN_HEIGHT - (325 + y_offset), 600, 3)

    screen.set_pen(6)
    screen.rectangle(30, SCREEN_HEIGHT - (280 + y_offset), SCREEN_WIDTH - 150, 50)
    screen.set_pen(1)
    screen.text("B. Kalenteri", 35, SCREEN_HEIGHT - (265 + y_offset), 600, 3)

    screen.set_pen(2)
    screen.rectangle(30, SCREEN_HEIGHT - (220 + y_offset), SCREEN_WIDTH - 200, 50)
    screen.set_pen(1)
    screen.text("C. Word Clock", 35, SCREEN_HEIGHT - (205 + y_offset), 600, 3)

    screen.set_pen(3)
    screen.rectangle(30, SCREEN_HEIGHT - (160 + y_offset), SCREEN_WIDTH - 250, 50)
    screen.set_pen(1)
    screen.text("D. Test system error", 35, SCREEN_HEIGHT - (145 + y_offset), 600, 3)

    screen.set_pen(0)
    screen.rectangle(30, SCREEN_HEIGHT - (100 + y_offset), SCREEN_WIDTH - 300, 50)
    screen.set_pen(1)
    screen.text("E. System", 35, SCREEN_HEIGHT - (85 + y_offset), 600, 3)

    screen.set_pen(screen.create_pen(220, 220, 220))
    screen.rectangle(SCREEN_WIDTH - 100, SCREEN_HEIGHT - (340 + y_offset), 70, 50)
    screen.rectangle(SCREEN_WIDTH - 150, SCREEN_HEIGHT - (280 + y_offset), 120, 50)
    screen.rectangle(SCREEN_WIDTH - 200, SCREEN_HEIGHT - (220 + y_offset), 170, 50)
    screen.rectangle(SCREEN_WIDTH - 250, SCREEN_HEIGHT - (160 + y_offset), 220, 50)
    screen.rectangle(SCREEN_WIDTH - 300, SCREEN_HEIGHT - (100 + y_offset), 270, 50)

    screen.set_pen(0)
    note = "Restointi E-nappi painettuna palauttaa valikkoon"
    note_len = screen.measure_text(note, 2) // 2
    screen.text(note, (SCREEN_WIDTH // 2 - note_len), SCREEN_HEIGHT - 30, 600, 2)

    #ih.led_warn.on()
    screen.update()
    #ih.led_warn.off()

    # Now we've drawn the menu to the screen, we wait here for the user to select an app.
    # Then once an app is selected, we set that as the current app and reset the device and load into it.

    # You can replace any of the included examples with one of your own,
    # just replace the name of the app in the line "ih.update_last_app("nasa_apod")"


    ih.stop_warn_led()
    #ih.led_warn.on()
    ih.warn_led_pwm.duty_u16(0)
    print("Waiting for button")
    
    while True:
        if ih.inky_frame.button_a.read():
            print("Button A activated")
            ih.inky_frame.button_a.led_on()
            ih.update_state("porssisahko")
            time.sleep(0.5)
            reset()
        if ih.inky_frame.button_b.read():
            print("Button B activated")
            ih.inky_frame.button_b.led_on()
            ih.update_state("kalenteri")
            time.sleep(0.5)
            reset()
        if ih.inky_frame.button_c.read():
            print("Button C activated")
            ih.inky_frame.button_c.led_on()
            ih.update_state("word_clock")
            time.sleep(0.5)
            reset()
        if ih.inky_frame.button_d.read():
            print("Button D activated")
            ih.inky_frame.button_d.led_on()
            ih.system_error(screen, "This is just a test. Keep calm")
            #ih.update_state("system")
            #time.sleep(0.5)
            #reset()
        if ih.inky_frame.button_e.read():
            print("Button D activated")
            ih.inky_frame.button_e.led_on()
            ih.update_state("system")
            time.sleep(0.5)
            reset()


# Turn any LEDs off that may still be on from last run.
ih.clear_button_leds()
ih.led_warn.off()

if ih.inky_frame.button_e.read():
    print("Button E activated during reset")
    if ih.file_exists("state.json"):
        ih.clear_state()
    lancher_update()

if ih.file_exists("state.json"):
    print("Loading previous state")
    # Loads the JSON and launches the app
    ih.load_state()
    ih.launch_app(ih.state['run'])

    # Passes the the graphics object from the launcher to the app
    ih.app.screen = screen
    ih.app.SCREEN_WIDTH = SCREEN_WIDTH
    ih.app.SCREEN_HEIGHT = SCREEN_HEIGHT

else:
    lancher_update()

ih.network_connect(screen,"Koivikko", "minnajasanttu")
ih.mount_sdcard()


# Get some memory back, we really need it!
gc.collect()

# The main loop executes the update and draw function from the imported app,
# and then goes to sleep ZzzzZZz

file = ih.file_exists("state.json")

print("file:",file)

print("Looping", ih.app)
while True:       
    ih.warn_led_pwm.duty_u16(30000)
    ih.led_warn.on()
    ih.app.update()
    ih.app.draw()
    ih.led_warn.off()
    ih.warn_led_pwm.duty_u16(0)
    ih.deep_sleep(ih.app.UPDATE_INTERVAL)
