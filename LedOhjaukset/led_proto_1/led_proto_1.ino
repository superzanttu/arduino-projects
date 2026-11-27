const int led_WHITE_pin = 3;
const int led_RED_pin = 5;
const int led_YELLOW_pin = 9;
const int led_GREEN_pin = 10;

const int delay1 = 250;


void setup() {
  Serial.begin(9600);
  pinMode(led_WHITE_pin, OUTPUT);
  pinMode(led_RED_pin, OUTPUT);
  pinMode(led_YELLOW_pin, OUTPUT);
  pinMode(led_GREEN_pin, OUTPUT);
}

void ledflash(int pin){

  for (int i=0; i<255; i++){
    analogWrite(pin,i );
    delay(2);
  }

  for (int i=0; i<2*1024; i++){
    analogWrite(pin,random(150,255));
    delay(1);
  }


  for (int i=255; i>0; i--){
    analogWrite(pin,i);
    delay(1);
  }

  analogWrite(pin,0);
}


void loop() {

  ledflash(led_GREEN_pin);
  ledflash(led_WHITE_pin);
  ledflash(led_RED_pin);
  ledflash(led_YELLOW_pin);
  



}


