// Uima-altaan lämmitin v1.0
// #define DISPLAY_TYPE_TFT
#define DISPLAY_TYPE_LCD
#define TEMPERATURE_SENSOR_DS18B20

#include <BufferedOutput.h>
#include <loopTimer.h>  // SafeString

// Lämpötila-anturit
#ifdef TEMPERATURE_SENSOR_DS18B20
#include <OneWire.h>
#include <DallasTemperature.h>
#include <NonBlockingDallas.h>
#endif

// LCD 16x2 I2C
#ifdef DISPLAY_TYPE_LCD
#include <LiquidCrystal_I2C.h>
#endif

// TFT näyttö
#ifdef DISPLAY_TYPE_TFT
#include <Adafruit_GFX.h>     // Core graphics library
#include <Adafruit_ST7735.h>  // Hardware-specific library for ST7735
#include <Adafruit_ST7789.h>  // Hardware-specific library for ST7789
#include <SPI.h>
#endif

// EEPROM
#include <EEPROM.h>

struct heating_parameters {
  int version;  // 0=not initialized
  // Heating parameters
  int pumpMinStopTime;
  int pumpMinRunTime;
  double heaterWarmLimit;
  double heaterHotLimit;
  byte systemMode;
  double temperatureCorrectionValue[3];
};
struct heating_parameters systemParameters;

/////////////////////////////////////////////////////////////////////////////////

#define INFOt(var) bufferedOut.print(var)
#define INFOtLN(var) bufferedOut.println(var)

#define INFOp(var) \
  bufferedOut.print(#var ":\t"); \
  bufferedOut.print(var); \
  bufferedOut.print('\t')
#define INFOpLN(var) \
  bufferedOut.print(#var ":\t"); \
  bufferedOut.println(var)

#define VARIABLENAME(var) #var


////////////////////////////////////////////////////////////////////////////////
// IO-pin definitions
#ifdef TEMPERATURE_SENSOR_DS18B20
const byte pinOneWire = 2;
#endif

#ifdef DISPLAY_TYPE_LCD
const byte pinButtonRight = 3;
const byte pinButtonLeft = 4;
const byte pinButtonUp = 5;
const byte pinButtonDown = 6;
#endif

#ifdef DISPLAY_TYPE_TFT
const byte pinJoy1 = A3;
#if defined(ARDUINO_FEATHER_ESP32)  // Feather Huzzah32
#define TFT_CS 14
#define TFT_RST 15
#define TFT_DC 32
#elif defined(ESP8266)
#define TFT_CS 4
#define TFT_RST 16
#define TFT_DC 5
#else
// For the breakout board, you can use any 2 or 3 pins.
// These pins will also work for the 1.8" TFT shield.
#define TFT_CS 10
#define TFT_RST 9  // Or set to -1 and connect to Arduino RESET pin
#define TFT_DC 8
#endif
#endif

const byte pinPump = 8;
//const byte pinI2Crx = A4; // Reservation
//const byte pinI2Ctx = A5; // Reservation

////////////////////////////////////////////////////////////////////////////////
#ifdef TEMPERATURE_SENSOR_DS18B20
OneWire oneWire(pinOneWire);
DallasTemperature dallasTemp(&oneWire);
NonBlockingDallas temperatureSensors(&dallasTemp);
const int temperatureUpdateInterval = 1500;
#endif

double temperatureSensorValue[3] = { 0, 0, 0 };

////////////////////////////////////////////////////////////////////////////////
#ifdef DISPLAY_TYPE_LCD
LiquidCrystal_I2C lcd(0x27, 16, 2);  // I2C address 0x27, 16 column and 2 rows

// const byte arrow_up[] = { 0x0, 0x0, 0x4, 0xe, 0x1f, 0x0, 0x0, 0x0 };
// const byte arrow_down[] = { 0x0, 0x0, 0x1f, 0xe, 0x4, 0x0, 0x0, 0x0 };
// const byte arrow_left[] = { 0x0, 0x2, 0x6, 0xe, 0x6, 0x2, 0x0, 0x0 };
// const byte arrow_right[] = { 0x0, 0x8, 0xc, 0xe, 0xc, 0x8, 0x0, 0x0 };
#endif

// #ifdef DISPLAY_TYPE_TFT
// Adafruit_ST7735 tft = Adafruit_ST7735(TFT_CS, TFT_DC, TFT_RST);
// #endif

////////////////////////////////////////////////
double temp_sun, temp_heat, temp_pool;
bool heaterIsWarm, heaterIsHot;

const byte PUMP_ON = 0;
const byte PUMP_OFF = 1;
const byte PUMP_ERROR = 2;
byte pumpStatus = PUMP_OFF;
int pumpTimerRunning = 0;
int pumpTimerStopped = 0;


byte menuSelected = 0;
int menuTimeOut = -1;
int menuSaveTimeOut = -1;
const int SYSTEM_TIMEOUT_MENU = 10;
const int SYSTEM_TIMEOUT_SAVE = 120;
const byte SYSTEM_MAN = 0;
const byte SYSTEM_AUTO = 1;
const byte SYSTEM_ERROR = 99;
const byte SYSTEM_EEPROM_VERSION = 2;


byte statusCycleCounter = 0;
#ifdef DISPLAY_TYPE_LCD
const char statusCycleCharacters[] = "\xFF\xFF\xFF   ";
#endif
#ifdef DISPLAY_TYPE_TFT
const char statusCycleCharacters[] = "XXX   ";
#endif


const byte statusCycleCounterMax = sizeof(statusCycleCharacters) - 2;

bool ledOn = false;  // keep track of the led state
millisDelay delayLed;
millisDelay delayTemperatureProcessing;
millisDelay delayScreenUpdate;
millisDelay delayUpdateSimulation;
millisDelay delayProcessTimers;
millisDelay delayPumpProcessing;

// Button debounce. Used also for custom characters!
const byte BUTTON_UP = 0;
const byte BUTTON_DOWN = 1;
const byte BUTTON_LEFT = 2;
const byte BUTTON_RIGHT = 3;
byte buttonState[4] = { HIGH, HIGH, HIGH, HIGH };
byte buttonLastState[4] = { HIGH, HIGH, HIGH, HIGH };
unsigned long lastDebounceTime[4] = { 0, 0, 0, 0 };  // the last time the output pin was toggled
unsigned long debounceDelay = 60;                    //50;                    // the debounce time; increase if the output flickers


// Menu
const byte MENU_STATUS = 0;
const byte MENU_HEATER_HOT_LIMIT = 1;
const byte MENU_HEATER_WARM_LIMIT = 2;
const byte MENU_PUMP_MIN_RUN_TIME = 3;
const byte MENU_PUMP_MIN_STOP_TIME = 4;
const byte MENU_SENSOR_0_CORRECTION = 5;
const byte MENU_SENSOR_1_CORRECTION = 6;
const byte MENU_SENSOR_2_CORRECTION = 7;

///////////////////////////////////////////////////////////////////////////////////////////////////////
// Create buffer for serial output
createBufferedOutput(bufferedOut, 80, BLOCK_IF_FULL);  // DROP_UNTIL_EMPTY

double round_to_dp(double in_value, int decimal_place) {
  double multiplier = powf(10.0f, decimal_place);
  in_value = roundf(in_value * multiplier) / multiplier;
  return in_value;
}

///////////////////////////////////////////////////////////////////////////////////////////////////////
void setup() {

  // Pin setups
  pinMode(LED_BUILTIN, OUTPUT);

#ifdef DISPLAY_TYPE_LCD
  pinMode(pinButtonUp, INPUT_PULLUP);
  pinMode(pinButtonDown, INPUT_PULLUP);
  pinMode(pinButtonLeft, INPUT_PULLUP);
  pinMode(pinButtonRight, INPUT_PULLUP);
#endif

#ifdef DISPLAY_TYPE_TFT
  tft.initR(INITR_BLACKTAB);  // Init ST7735S chip, black tab
  tft.setRotation(3);
  tft.setTextSize(1);
  screenClear();
  tft.setTextColor(ST77XX_RED);
  tft.setTextColor(ST77XX_BLUE);
  drawText(0, 6, "** SunHeater **");
  tft.setTextColor(ST77XX_BLACK);
#endif


  // Pump control
  pinMode(pinPump, OUTPUT);
  digitalWrite(pinPump, HIGH);

  Serial.begin(115200);
  Serial.println("Setup...");
  for (int i = 10; i > 0; i--) {
    Serial.println(i);
    delay(100);
  }
  bufferedOut.connect(Serial);  // connect buffered stream to Serial

//Initialize the sensor passing the resolution and reading interval [milliseconds]
#ifdef TEMPERATURE_SENSOR_DS18B20
  temperatureSensors.begin(NonBlockingDallas::resolution_12, temperatureUpdateInterval);

  //Callbacks
  temperatureSensors.onIntervalElapsed(handleIntervalElapsed);
  temperatureSensors.onTemperatureChange(handleTemperatureChange);
  temperatureSensors.onDeviceDisconnected(handleDeviceDisconnected);

  //Call the following function whenever you want to request a new temperature reading without waiting for temperatureUpdateInterval to elapse
  temperatureSensors.requestTemperature();
#else
  // Just some temp valuest to show
  temperatureSensorValue[0] = 25.0;
  temperatureSensorValue[1] = 25.1;
  temperatureSensorValue[2] = 25.2;
#endif

#ifdef DISPLAY_TYPE_LCD
  lcd.init();       //initialize the lcd
  lcd.backlight();  //open the backlight
  screenClear();
  // lcd.createChar(BUTTON_UP, arrow_up);
  // lcd.createChar(BUTTON_DOWN, arrow_down);
  // lcd.createChar(BUTTON_LEFT, arrow_left);
  // lcd.createChar(BUTTON_RIGHT, arrow_right);
#endif

  delayLed.start(500);                      // start the ledDelay, toggle every 1000ms
  delayTemperatureProcessing.start(10000);  // start the printDelay, print every 5000m
  delayScreenUpdate.start(250);
  delayProcessTimers.start(1000);
  delayPumpProcessing.start(1000);
  bufferedOut.println("...done");

  EEPROM.get(0, systemParameters);
  if (systemParameters.version != SYSTEM_EEPROM_VERSION) {
    systemParameters.version = SYSTEM_EEPROM_VERSION;
    systemParameters.systemMode = SYSTEM_MAN;
    systemParameters.heaterHotLimit = 2.5;
    systemParameters.heaterWarmLimit = 1.5;
    systemParameters.pumpMinRunTime = 120;
    systemParameters.pumpMinStopTime = 120;
    systemParameters.temperatureCorrectionValue[0] = 0;
    systemParameters.temperatureCorrectionValue[1] = 0;
    systemParameters.temperatureCorrectionValue[2] = 0;
    EEPROM.put(0, systemParameters);
    bufferedOut.println("System parameters reset done!");
  }
  // systemPrintParameters();
}


//////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
// void systemPrintParameters() {

//   INFOpLN(systemParameters.version);
//   INFOpLN(systemParameters.heaterWarmLimit);
//   INFOpLN(systemParameters.heaterHotLimit);
//   INFOpLN(systemParameters.pumpMinRunTime);
//   INFOpLN(systemParameters.pumpMinStopTime);
//   INFOpLN(systemParameters.systemMode);
//   INFOpLN(systemParameters.temperatureCorrectionValue[0]);
//   INFOpLN(systemParameters.temperatureCorrectionValue[1]);
//   INFOpLN(systemParameters.temperatureCorrectionValue[2]);
// }

//////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
void screenClear() {
#ifdef DISPLAY_TYPE_LCD
  lcd.clear();
#endif
#ifdef DISPLAY_TYPE_TFT
  tft.fillScreen(ST77XX_WHITE);
#endif
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void temperatureProcessing() {

  if (delayTemperatureProcessing.justFinished()) {  // check if delay has timed out
    delayTemperatureProcessing.repeat();            // start delay again without drift

    temp_sun = temperatureSensorValue[1] + systemParameters.temperatureCorrectionValue[1];
    if (temp_sun < 5.0 or temp_sun > 99.9) {
      systemParameters.systemMode = SYSTEM_ERROR;
      menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
    }

    temp_heat = temperatureSensorValue[2] + systemParameters.temperatureCorrectionValue[2];
    if (temp_heat < 5.0 or temp_heat > 99.9) {
      systemParameters.systemMode = SYSTEM_ERROR;
      menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
    }

    temp_pool = temperatureSensorValue[0] + systemParameters.temperatureCorrectionValue[0];
    if (temp_pool < 5.0 or temp_pool > 99.9) {
      systemParameters.systemMode = SYSTEM_ERROR;
      menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
    }

    bufferedOut.print("sun: ");
    bufferedOut.print(temp_sun);
    bufferedOut.print(" (");
    bufferedOut.print(systemParameters.temperatureCorrectionValue[1]);
    bufferedOut.print(") heat: ");
    bufferedOut.print(temp_heat);
    bufferedOut.print(" (");
    bufferedOut.print(systemParameters.temperatureCorrectionValue[2]);
    bufferedOut.print(") pool: ");
    bufferedOut.print(temp_pool);
    bufferedOut.print(" (");
    bufferedOut.print(systemParameters.temperatureCorrectionValue[0]);
    bufferedOut.println(")");
  }
}


//////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
void drawText(byte x, byte y, String text) {
#ifdef DISPLAY_TYPE_LCD
  lcd.setCursor(x, y);
  lcd.print(text);
#endif

#ifdef DISPLAY_TYPE_TFT
  tft.fillRect(4 + x * 7, 4 + y * 12, 7 * (text.length()) - 1, 8, ST77XX_WHITE);
  tft.setCursor(4 + x * 7, 4 + y * 12);
  // tft.setTextWrap(false);
  tft.print(text);
#endif

  bufferedOut.print("TEST: '");
  bufferedOut.print(text);
  bufferedOut.print("' ");
  bufferedOut.print(text.length());
  bufferedOut.print(" ");
  bufferedOut.println(sizeof(text));
}





///////////////////////////////////////////////////////////////////////////////////////////////////////
void drawScreen_ShowParameterDouble(double param, const char* name, int decimals) {
  drawText(0, 0, name);
  drawText(2, 1, String(param, decimals));
}

void processButtons_ShowParameterDouble(byte button, double& param, int decimals, double value_min, double value_max) {
  double value_interval;

  switch (decimals) {
    case 1:
      value_interval = 0.1;
      break;
    case 2:
      value_interval = 0.01;
      break;
    default:
      systemParameters.systemMode = SYSTEM_ERROR;
      bufferedOut.println("VIRHE: tuntematon määrä desimaaleja");
      break;
  }

  switch (button) {
    case BUTTON_LEFT:
      if (param - value_interval >= value_min) {
        param = param - value_interval;
        menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
      }
      break;
    case BUTTON_RIGHT:
      if (param + value_interval <= value_max) {
        param = param + value_interval;
        menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
      }
      break;
  }
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void drawScreen_ShowParameterInteger(int param, const char* name) {
  drawText(0, 0, name);
  drawText(2, 1, String(param));
}

void processButtons_ShowParameterInteger(byte button, int& param) {
  const int value_min = 0;
  const int value_max = 10000;

  switch (button) {
    case BUTTON_LEFT:
      if (param > value_min) {
        param = param - 1;
        menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
      }
      break;
    case BUTTON_RIGHT:
      if (param < value_max) {
        param = param + 1;
        menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
      }
      break;
  }
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void drawScreen_Status() {
  drawText(0, 1, "s" + String(temp_sun, 1));
  drawText(6, 0, "h" + String(temp_heat, 1));
  drawText(0, 0, "p" + String(temp_pool, 1));

  statusCycleCounter++;
  if (statusCycleCounter > statusCycleCounterMax) {
    statusCycleCounter = 0;
  }

  char statusIndicator = statusCycleCharacters[statusCycleCounter];

  switch (systemParameters.systemMode) {
    case SYSTEM_MAN:  // MANUAL
      drawText(12, 0, "M");
      break;
    case SYSTEM_AUTO:  // AUTO
      drawText(12, 0, "A");
      break;
    case SYSTEM_ERROR:  // ERROR
      drawText(12, 0, "E");
      break;
    default:
      drawText(12, 0, "?");
      break;
  }
  switch (pumpStatus) {
    case PUMP_ON:  // ON
      drawText(13, 0, "P");
      break;
    case PUMP_OFF:  // OFF
      drawText(13, 0, "-");
      break;
    case PUMP_ERROR:  // ERROR
      drawText(13, 0, "E");
      break;
    default:
      drawText(13, 0, "?");
      break;
  }

  if (menuSaveTimeOut >= 0) {
    drawText(14, 0, "!");
  } else {
    drawText(14, 0, "-");
  }

  if (pumpTimerRunning > 0) {
    drawText(6, 1, (String)pumpTimerRunning);
  }

  if (pumpTimerStopped > 0) {
    drawText(6, 1, (String)pumpTimerStopped);
  }


  // Lämmitin on allasta lämpöisempi
  if (heaterIsWarm) {
    drawText(11, 1, "W");
  } else {
    drawText(11, 1, "-");
  }

  // Lämmitin lämmittää vettä tarpeeksi
  if (heaterIsHot) {
    drawText(12, 1, "H");
  } else {
    drawText(12, 1, "-");
  }

  // Status
  drawText(15, 1, (String)statusIndicator);
}

///////////////////////////////////////////////////////////////////////////////////////////////////////
void processButtons_Status(byte button) {

  switch (button) {
    case BUTTON_LEFT:
      menuSaveTimeOut = SYSTEM_TIMEOUT_SAVE;
      if (systemParameters.systemMode == SYSTEM_MAN) {
        bufferedOut.println("AUTO");
        systemParameters.systemMode = SYSTEM_AUTO;
      } else {
        bufferedOut.println("MAN");
        systemParameters.systemMode = SYSTEM_MAN;
      }
      break;
    case BUTTON_RIGHT:
      if (systemParameters.systemMode == SYSTEM_MAN) {
        if (pumpStatus == PUMP_ON) {
          bufferedOut.println("PUMP OFF");
          pumpStatus = PUMP_OFF;
          digitalWrite(pinPump, HIGH);
        } else if (pumpStatus == PUMP_OFF) {
          bufferedOut.println("PUMP ON");
          pumpStatus = PUMP_ON;
          digitalWrite(pinPump, LOW);
        }
      }
      break;
  }
}

//////////////////////////////////////////////////////////////////////////////////////////////////////////////////////

void blinkLed13() {
  if (delayLed.justFinished()) {                    // check if delay has timed out
    delayLed.repeat();                              // start delay again without drift
    ledOn = !ledOn;                                 // toggle the led
    digitalWrite(LED_BUILTIN, ledOn ? HIGH : LOW);  // turn led on/off
  }                                                 // else nothing to do this call just return, quickly
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void readButtons() {

  // None = 674
  // Y = 612
  // A = 119
  // V = 12
  // O = 335
  // ok = 213

  bool buttonReading[4];

#ifdef DISPLAY_TYPE_TFT
  int joy = analogRead(pinJoy1);

  if (joy > 590 and joy < 620) {
    buttonReading[BUTTON_UP] = LOW;
  } else {
    buttonReading[BUTTON_UP] = HIGH;
  }

  if (joy > 100 and joy < 150) {
    buttonReading[BUTTON_DOWN] = LOW;
  } else {
    buttonReading[BUTTON_DOWN] = HIGH;
  }

  if (joy > 0 and joy < 30) {
    buttonReading[BUTTON_LEFT] = LOW;
  } else {
    buttonReading[BUTTON_LEFT] = HIGH;
  }

  if (joy > 300 and joy < 350) {
    buttonReading[BUTTON_RIGHT] = LOW;
  } else {
    buttonReading[BUTTON_RIGHT] = HIGH;
  }
#endif

#ifdef DISPLAY_TYPE_LCD
  buttonReading[BUTTON_UP] = digitalRead(pinButtonUp);
  buttonReading[BUTTON_DOWN] = digitalRead(pinButtonDown);
  buttonReading[BUTTON_LEFT] = digitalRead(pinButtonLeft);
  buttonReading[BUTTON_RIGHT] = digitalRead(pinButtonRight);
#endif

  for (byte button = 0; button <= 3; button++) {
    if (buttonReading[button] == LOW and lastDebounceTime[button] == 0) {
      lastDebounceTime[button] = millis();
    }

    if (buttonReading[button] == HIGH and lastDebounceTime[button] != 0) {
      lastDebounceTime[button] = 0;
      buttonState[button] = HIGH;
    }

    if (buttonState[button] == HIGH and lastDebounceTime[button] != 0 and (millis() - lastDebounceTime[button]) > debounceDelay) {
      buttonState[button] = LOW;
      processButtons(button);
    }
  }
}


////////////////////////////////////////////////////////////////////////////////////////////////////////////////
//Invoked at every VALID sensor reading. "valid" parameter will be removed in a feature version
void handleIntervalElapsed(int deviceIndex, int32_t temperatureRAW) {
}


////////////////////////////////////////////////////////////////////////////////////////////////////////////////
//Invoked ONLY when the temperature changes between two VALID sensor readings. "valid" parameter will be removed in a feature version
void handleTemperatureChange(int deviceIndex, int32_t temperatureRAW) {
#ifdef TEMPERATURE_SENSOR_DS18B20
  temperatureSensorValue[deviceIndex] = temperatureSensors.rawToCelsius(temperatureRAW);
#endif
}


////////////////////////////////////////////////////////////////////////////////////////////////////////////////
//Invoked when the sensor reading fails
void handleDeviceDisconnected(int deviceIndex) {
  bufferedOut.print(F("[NonBlockingDallas] handleDeviceDisconnected ==> deviceIndex="));
  bufferedOut.print(deviceIndex);
  bufferedOut.println(F(" disconnected."));
}


////////////////////////////////////////////////////////////////////////////////
void processButtons(byte button) {

  menuTimeOut = SYSTEM_TIMEOUT_MENU;
  switch (button) {
    case BUTTON_LEFT:
    case BUTTON_RIGHT:
      switch (menuSelected) {
        case MENU_STATUS:
          processButtons_Status(button);
          break;
        case MENU_HEATER_HOT_LIMIT:
          processButtons_ShowParameterDouble(button, systemParameters.heaterHotLimit, 1, 0, 10);
          break;
        case MENU_HEATER_WARM_LIMIT:
          processButtons_ShowParameterDouble(button, systemParameters.heaterWarmLimit, 1, 0, 10);
          break;
        case MENU_PUMP_MIN_RUN_TIME:
          processButtons_ShowParameterInteger(button, systemParameters.pumpMinRunTime);
          break;
        case MENU_PUMP_MIN_STOP_TIME:
          processButtons_ShowParameterInteger(button, systemParameters.pumpMinStopTime);
          break;
        case MENU_SENSOR_0_CORRECTION:
          processButtons_ShowParameterDouble(button, systemParameters.temperatureCorrectionValue[0], 2, -10, 10);
          break;
        case MENU_SENSOR_1_CORRECTION:
          processButtons_ShowParameterDouble(button, systemParameters.temperatureCorrectionValue[1], 2, -10, 10);
          break;
        case MENU_SENSOR_2_CORRECTION:
          processButtons_ShowParameterDouble(button, systemParameters.temperatureCorrectionValue[2], 2, -10, 10);
          break;
      }
      break;
    case BUTTON_UP:
      menuSelected++;
      break;
    case BUTTON_DOWN:
      menuSelected--;
      break;
  }
}

////////////////////////////////////////////////////////////////////////////////////////////////////////////////
void pumpProcessing() {

  if (delayPumpProcessing.justFinished()) {  // check if delay has timed out
    delayPumpProcessing.repeat();            // start delay again without drift

    // Lämmitin on allasta lämpöisempi
    if (temp_heat >= temp_pool + systemParameters.heaterWarmLimit) {
      heaterIsWarm = true;
    } else {
      heaterIsWarm = false;
    }

    // Lämmitin lämmittää vettä tarpeeksi
    if (temp_heat >= temp_pool + systemParameters.heaterHotLimit) {
      heaterIsHot = true;
    } else {
      heaterIsHot = false;
    }

    if (systemParameters.systemMode == SYSTEM_AUTO) {
      if (pumpTimerStopped > systemParameters.pumpMinStopTime)  // Pumppu on seissyt tarpeeksi kauan
      {
        if (heaterIsHot) {
          pumpStatus = PUMP_ON;
          digitalWrite(pinPump, LOW);
        }
      }

      if (pumpTimerRunning > systemParameters.pumpMinRunTime)  // Pumppu on käynyt tarpeeksi kauan, jotta lämpötiloihin voi luottaa
      {
        if (not heaterIsWarm) {
          pumpStatus = PUMP_OFF;
          digitalWrite(pinPump, HIGH);
        }
      }
    }
  }
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void processTimers() {
  if (delayProcessTimers.justFinished()) {  // check if delay has timed out
    delayProcessTimers.repeat();            // start delay again without drift

    if (menuTimeOut > 0) {
      menuTimeOut--;

    } else if (menuTimeOut == 0) {
      menuTimeOut = -1;
      menuSelected = MENU_STATUS;
    }

    if (menuSaveTimeOut > 0) {
      menuSaveTimeOut--;
    } else if (menuSaveTimeOut == 0) {
      menuSaveTimeOut = -1;
      EEPROM.put(0, systemParameters);
      // bufferedOut.println("Saving parameters:");
      // systemPrintParameters();
    }

    switch (pumpStatus) {
      case PUMP_ON:
        if (pumpTimerRunning < 999) {
          pumpTimerRunning++;
        }
        pumpTimerStopped = 0;
        break;
      case PUMP_OFF:
        if (pumpTimerStopped < 999) {
          pumpTimerStopped++;
        }
        pumpTimerRunning = 0;
        break;
    }
  }
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void updateScreen() {
  if (delayScreenUpdate.justFinished()) {  // check if delay has timed out
    delayScreenUpdate.repeat();            // start delay again without drift

    static byte previousMenu;

    if (previousMenu != menuSelected) {
      previousMenu = menuSelected;
      screenClear();
    }

    switch (menuSelected) {
      case MENU_STATUS:
        drawScreen_Status();
        break;
      case MENU_HEATER_HOT_LIMIT:
        drawScreen_ShowParameterDouble(systemParameters.heaterHotLimit, "Heater hot limit", 1);
        break;
      case MENU_HEATER_WARM_LIMIT:
        drawScreen_ShowParameterDouble(systemParameters.heaterWarmLimit, "Heater warm limit", 1);
        break;
      case MENU_PUMP_MIN_RUN_TIME:
        drawScreen_ShowParameterInteger(systemParameters.pumpMinRunTime, "Pump min run time");
        break;
      case MENU_PUMP_MIN_STOP_TIME:
        drawScreen_ShowParameterInteger(systemParameters.pumpMinStopTime, "Pump min stop time");
        break;
      case MENU_SENSOR_0_CORRECTION:
        drawScreen_ShowParameterDouble(systemParameters.temperatureCorrectionValue[0], "Sensor 0 (pool)", 2);
        break;
      case MENU_SENSOR_1_CORRECTION:
        drawScreen_ShowParameterDouble(systemParameters.temperatureCorrectionValue[1], "Sensor 1 (sun)", 2);
        break;
      case MENU_SENSOR_2_CORRECTION:
        drawScreen_ShowParameterDouble(systemParameters.temperatureCorrectionValue[2], "Sensor 2 (heat)", 2);
        break;
      default:
        screenClear();
        drawText(0, 0, "!Lost in Menu!");
        delay(1000);
        menuSelected = MENU_STATUS;
        break;
    }
  }
}


///////////////////////////////////////////////////////////////////////////////////////////////////////
void loop() {
#ifdef TEMPERATURE_SENSOR_DS18B20
  temperatureSensors.update();
#endif
  bufferedOut.nextByteOut();  // call at least once per loop to release chars
  loopTimer.check(bufferedOut);
  blinkLed13();  // call the method to blink the led
  readButtons();
  processTimers();
  temperatureProcessing();
  pumpProcessing();
  updateScreen();
}