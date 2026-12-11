#include <Arduino.h>
#include <NimBLEDevice.h>
#include <esp_timer.h>
#include <stdarg.h>

// Passive BLE receiver. Wi-Fi is deliberately not started.
struct Event { uint64_t us; int rssi; uint8_t payload[11]; char address[18]; bool project; };
static volatile bool includeAmbient=false;
#ifdef DIAGNOSTIC_SCAN
static constexpr unsigned CAPACITY=512, BATCH=32;
#else
static constexpr unsigned CAPACITY=128, BATCH=16;
#endif
static Event ring[CAPACITY], output[BATCH];
static char response[32768];
static size_t used;
static void append(const char* format, ...) {
  va_list args; va_start(args,format);
  int n=vsnprintf(response+used,sizeof(response)-used,format,args);va_end(args);
  if(n>0 && static_cast<size_t>(n)<sizeof(response)-used) used+=n;
}
static unsigned count = 0, dropped = 0;
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static uint32_t boot;
class Callbacks : public NimBLEScanCallbacks {
  void onResult(const NimBLEAdvertisedDevice* device) override {
    auto data = device->getManufacturerData();
#ifndef DIAGNOSTIC_SCAN
    const auto* p = reinterpret_cast<const uint8_t*>(data.data());
    unsigned id=data.size()==11?(p[6] | (p[7]<<8)):0;
    bool project=data.size()==11 && p[0]==255 && p[1]==255 && p[2]=='B' && p[3]=='I' && p[4]==1 &&
       (p[5]==1 || p[5]==2) && id>=1 && id<=999;
    if(!project && !includeAmbient) return;
    Event e{}; e.us=esp_timer_get_time(); e.rssi=device->getRSSI();e.project=project;
    if(project)memcpy(e.payload,p,11);
    snprintf(e.address,sizeof(e.address),"%s",device->getAddress().toString().c_str());
#else
    Event e{}; e.us=esp_timer_get_time(); e.rssi=device->getRSSI();
    snprintf(e.address,sizeof(e.address),"%s",device->getAddress().toString().c_str());
#endif
    portENTER_CRITICAL(&mux);
#ifndef DIAGNOSTIC_SCAN
    // Keep the latest advertisement per transmitter within each host poll.
    for(unsigned k=0;k<count;k++) {
      if(ring[k].project==e.project && (e.project?memcmp(ring[k].payload,e.payload,8)==0:strcmp(ring[k].address,e.address)==0)) {
        ring[k]=e;portEXIT_CRITICAL(&mux);return;
      }
    }
#endif
#ifdef DIAGNOSTIC_SCAN
    if(count<CAPACITY) ring[count++]=e;else dropped++;
#else
    if(count<CAPACITY-(e.project?0:16)) ring[count++]=e;
    else if(e.project) dropped++;
#endif
    portEXIT_CRITICAL(&mux);
  }
} callbacks;

void setup() {
  Serial.begin(115200); boot=esp_random();
  NimBLEDevice::init("S01");
  auto* scan=NimBLEDevice::getScan();
  scan->setScanCallbacks(&callbacks,true);
  scan->setActiveScan(false); scan->setInterval(100); scan->setWindow(100);
  scan->setMaxResults(0); scan->start(0);
}
void loop() {
  // Host request / response bounds the UTC mapping uncertainty by its RTT.
  static char command[48]; static unsigned length=0;
  while(Serial.available()) {
    char ch=Serial.read();
    if(ch=='\n') {
      command[length]=0; length=0;
      unsigned request; char option[8]={0}, extra;
      int parsed=sscanf(command,"POLL %u %7s %c",&request,option,&extra);
      if(parsed!=1 && !(parsed==2 && strcmp(option,"ALL")==0)) continue;
      includeAmbient=parsed==2;
      portENTER_CRITICAL(&mux);
#ifndef DIAGNOSTIC_SCAN
      unsigned front=0;
      for(unsigned k=0;k<count;k++)if(ring[k].project){Event tmp=ring[front];ring[front++]=ring[k];ring[k]=tmp;}
#endif
      unsigned n=count<BATCH?count:BATCH, lost=dropped; dropped=0;
      memcpy(output,ring,n*sizeof(Event));
      count-=n;memmove(ring,ring+n,count*sizeof(Event));
      portEXIT_CRITICAL(&mux);
      uint64_t now=esp_timer_get_time();
#ifdef DIAGNOSTIC_SCAN
      // Packed diagnostic transport: 26-byte header, 11 bytes/event, CRC32.
      uint8_t frame[26+BATCH*11+4];size_t pos=0;
      memcpy(frame,"XD01",4);pos=4;
      memcpy(frame+pos,&request,4);pos+=4;memcpy(frame+pos,&boot,4);pos+=4;
      memcpy(frame+pos,&now,8);pos+=8;memcpy(frame+pos,&lost,4);pos+=4;
      uint16_t items=n;memcpy(frame+pos,&items,2);pos+=2;
      for(unsigned i=0;i<n;i++) {
        uint32_t age=static_cast<uint32_t>(now-output[i].us);
        memcpy(frame+pos,&age,4);pos+=4;frame[pos++]=static_cast<uint8_t>(output[i].rssi);
        for(unsigned j=0;j<6;j++)frame[pos++]=static_cast<uint8_t>(strtoul(output[i].address+3*j,nullptr,16));
      }
      uint32_t crc=0xffffffff;
      for(size_t i=0;i<pos;i++) {crc^=frame[i];for(unsigned j=0;j<8;j++)crc=(crc>>1)^(0xedb88320U & (0U-(crc&1U)));}
      crc^=0xffffffff;memcpy(frame+pos,&crc,4);pos+=4;Serial.write(frame,pos);
#else
      const char* protocol="xiao-scan-v1";
      used=0;
      append("{\"protocol\":\"%s\",\"capabilities\":[\"ambient-v1\"],\"request\":%u,\"boot\":%u,\"uptime_us\":%llu,\"dropped\":%u,\"events\":[",protocol,request,boot,now,lost);
      for(unsigned i=0;i<n;i++) {
        auto& e=output[i];
        if(e.project) {
          append("%s{\"age_us\":%llu,\"rssi_dbm\":%d,\"manufacturer_hex\":\"",i?",":"",now-e.us,e.rssi);
          for(auto b:e.payload) append("%02x",b);
          append("\"}");
        } else append("%s{\"age_us\":%llu,\"rssi_dbm\":%d,\"manufacturer_hex\":\"\",\"address\":\"%s\"}",i?",":"",now-e.us,e.rssi,e.address);
      }
      append("]}\n");Serial.write(reinterpret_cast<const uint8_t*>(response),used);
#endif
    } else if(ch!='\r') {
      if(length<sizeof(command)-1) command[length++]=ch; else length=0;
    }
  }
  delay(2);
}
