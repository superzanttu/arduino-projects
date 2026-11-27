import machine
import ntptime
import time

# Length of time between updates in minutes.
UPDATE_INTERVAL = 1
screen = None

rtc = machine.RTC()
time_string = None
words = ["it", "d", "is", "m", "about", "l", "half", "c", "quarter", "b", "to", "u", "past", "n", "one",
         "two", "three", "four", "five", "six", "eleven", "ten", "nine", "eight", "seven", "rm", "twelve", "rt", "O'Clock", "q"]

previous_time_string = ""


def approx_time(hours, minutes):
    #print("approx_time", hours, minutes)
    
    nums = {0: "twelve", 1: "one", 2: "two",
            3: "three", 4: "four", 5: "five", 6: "six",
            7: "seven", 8: "eight", 9: "nine", 10: "ten",
            11: "eleven", 12: "twelve"}

    if hours == 12:
        hours = 0
    if minutes > 0 and minutes < 8:
        return "it is about " + nums[hours] + " O'Clock"
    elif minutes >= 8 and minutes < 23:
        return "it is about quarter past " + nums[hours]
    elif minutes >= 23 and minutes < 38:
        return "it is about half past " + nums[hours]
    elif minutes >= 38 and minutes < 53:
        return "it is about quarter to " + nums[hours + 1]
    else:
        return "it is about " + nums[hours + 1] + " O'Clock"


def update():
    #print("update")
    global time_string
    # grab the current time from the ntp server and update the Pico RTC
    try:
        ntptime.settime()
    except OSError:
        print("Unable to contact NTP server")




    local_t = time.mktime(time.localtime()) 
    local_t = local_t + 2*60*60
    current_t = time.localtime(local_t)
    time_string = approx_time(current_t[3] - 12 if current_t[3] > 12 else current_t[3], current_t[4])
    #print("time_string:",time_string)

    # Splits the string into an array of words for displaying later
    time_string = time_string.split()

    #print(time_string)


def draw():
    #print("draw")
    global time_string
    global previous_time_string
    
    if time_string == previous_time_string:
        print("Nothing to do")
        return
    else:
        print("Update screen")
        previous_time_string = time_string
    
    screen.set_font("bitmap8")

    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_bounds()

    # Clear the screen
    screen.set_pen(1)
    screen.clear()
    screen.set_pen(6)

    # Values for the layout and spacing
    if SCREEN_WIDTH == 640:  # Inky Frame 4.0"
        default_x = 5
        x = default_x
        y = 10
        line_space = 70
        letter_space = 40
    elif SCREEN_WIDTH == 800:
        default_x = 5
        x = default_x
        y = 70
        line_space = 60
        letter_space = 50
    else:  # Inky Frame 5.7"
        default_x = 20
        x = default_x
        y = 40
        line_space = 65
        letter_space = 35

    #print("SCREEN:", SCREEN_WIDTH,SCREEN_HEIGHT)
    #print(default_x, x,y,line_space, letter_space)
    scale = 5
    spacing = 2

    for word in words:

        #print ("word:",word)
        if word in time_string:
            screen.set_pen(0)
            #print("pen: 0")
        else:
            screen.set_pen(screen.create_pen(220, 220, 220))
            #print("pen: 220,220,220")

        for letter in word:
            #print ("letter:", letter,"of",word)
            text_length = screen.measure_text(letter, scale, spacing)
            if not x + text_length <= SCREEN_WIDTH:
                y += line_space
                x = default_x
            #print("  ", letter.upper(), x, y)
            #screen.text(letter.upper(), x, y, 640, scale, spacing)
            screen.text(letter.upper(), x, y, 640, scale)
            x += letter_space

    screen.update()
    