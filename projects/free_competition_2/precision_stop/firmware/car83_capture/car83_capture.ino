// Supervised straight-line capture only. No autonomous finish detection.
#include <Arduino.h>
#include <pwm.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

constexpr int neutralUs=1515, defaultCenterUs=1822;
int steeringUs=defaultCenterUs;
constexpr uint32_t timeoutMs=350;
PwmOut esc(D6), steering(D5);
bool pwmOk=false, initialized=false, running=false, locked=false;
uint32_t lastCommand=0, reportSince=0;
unsigned sequence=0;
int outputUs=neutralUs;
char buffer[80]; unsigned length=0; bool discard=false;

void stopOutput() {
  running=false;
  if (pwmOk && !esc.pulseWidth_us(neutralUs)) pwmOk=false;
  outputUs=neutralUs;
}
void report() {
  char payload[100];
  const char* state=!pwmOk?"FAULT":millis()<3000?"SETTLING":locked?"LOCKED":running?"RUNNING":"READY";
  snprintf(payload,sizeof(payload),"ccap2,%lu,%u,%s,%d,%d",(unsigned long)millis(),sequence,state,steeringUs,outputUs);
  unsigned sum=0; for (const char* p=payload;*p;++p) sum+=(unsigned char)*p;
  char suffix[6]; snprintf(suffix,sizeof(suffix),",%02x",sum&255);
  Serial.print(payload); Serial.println(suffix);
}
void command() {
  buffer[length]=0;
  char* checksum=strrchr(buffer,',');
  if (!checksum || strlen(checksum+1)!=2) {stopOutput(); locked=true; return;}
  unsigned sum=0; for(char* p=buffer;p<checksum;++p) sum+=(unsigned char)*p;
  char* end; unsigned long received=strtoul(checksum+1,&end,16);
  if (*end || received!=(sum&255)) {stopOutput(); locked=true; return;}
  *checksum=0; unsigned seq; char mode[8]; int offset, requestedSteering; char extra;
  if(sscanf(buffer,"cap2,%u,%7[^,],%d,%d%c",&seq,mode,&offset,&requestedSteering,&extra)!=4 || seq>65535) {stopOutput();locked=true;return;}
  if(requestedSteering<1150 || requestedSteering>1950) {stopOutput();locked=true;return;}
  if(strcmp(mode,"stop")==0 && offset==0) {
    stopOutput();
    if(requestedSteering<1700 || requestedSteering>1900) {locked=true;return;}
    if(pwmOk && !steering.pulseWidth_us(requestedSteering)) pwmOk=false;
    steeringUs=requestedSteering; initialized=true; locked=false; sequence=seq; lastCommand=millis(); return;
  }
  if(strcmp(mode,"run")!=0 || offset<100 || offset>150) {stopOutput();locked=true;return;}
  if(!pwmOk || !initialized || locked || millis()<3000) return;
  if(!steering.pulseWidth_us(requestedSteering)) {pwmOk=false;stopOutput();return;}
  steeringUs=requestedSteering;
  if(!esc.pulseWidth_us(neutralUs+offset)) {pwmOk=false;stopOutput();return;}
  outputUs=neutralUs+offset;running=true;lastCommand=millis();sequence=seq;
}
void setup() {
  Serial.begin(115200);
  bool e=esc.begin(uint32_t(10000),uint32_t(neutralUs));
  bool s=steering.begin(uint32_t(20000),uint32_t(defaultCenterUs));
  pwmOk=e&&s;
}
void loop() {
  uint32_t now=millis();
  if(running && uint32_t(now-lastCommand)>=timeoutMs) {
    stopOutput();locked=true;
  }
  for(unsigned i=0;i<64 && Serial.available();++i) {
    char c=char(Serial.read());
    if(c=='\r') continue;
    if(c=='\n') {if(!discard)command();length=0;discard=false;continue;}
    if(discard)continue;
    if(length>=sizeof(buffer)-1){length=0;discard=true;stopOutput();locked=true;}
    else buffer[length++]=c;
  }
  if(uint32_t(now-reportSince)>=100){reportSince=now;report();}
}
