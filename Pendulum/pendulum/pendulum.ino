#define THRESHOLD 11
#define PUSH_TIME 50
#define A_PIN  A0

void setup() {
  pinMode(A_PIN,INPUT);
  analogReference(INTERNAL);
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  if(analogRead(A_PIN)>THRESHOLD) {
    digitalWrite(LED_BUILTIN, HIGH);
    pinMode(A_PIN,OUTPUT);
    digitalWrite(A_PIN,HIGH); 
    delay(PUSH_TIME);
    pinMode(A_PIN,INPUT);
    digitalWrite(LED_BUILTIN, LOW);
  }
  delay(1);
}

