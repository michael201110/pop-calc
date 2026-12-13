#include "policy.hpp"
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cinttypes>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/spi_master.h"
#include "driver/gpio.h"
#include "esp_chip_info.h"
#include "esp_system.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "esp_flash.h"
#include "esp_flash_spi_init.h"
#include "esp_efuse.h"
#include "esp_efuse_table.h"
#include "soc/soc.h"
#include "soc/gpio_reg.h"
using namespace flash23d;
static esp_flash_t* ext=nullptr;
static bool bus=false,fixture=false,qualified=false;
static constexpr gpio_num_t cs=GPIO_NUM_53;
static bool ok(esp_err_t e,const char* what){
 if(e==ESP_OK)return true;
 printf("FAIL %s: %s (0x%x)\n",what,esp_err_to_name(e),unsigned(e));return false;
}
static bool read(uint32_t a,void* b,size_t n){
 if(!qualified||!ext||ext==esp_flash_default_chip||!in_range(a,n))return false;
 return ok(esp_flash_read(ext,b,a,n),"external read");
}
static bool erase(uint32_t a){
 if(!qualified||!ext||ext==esp_flash_default_chip||a%sector||!writable(a,sector))return false;
 return ok(esp_flash_erase_region(ext,a,sector),"scratch erase");
}
static bool write(uint32_t a,const void* p,size_t n){
 if(!qualified||!ext||ext==esp_flash_default_chip||!writable(a,n))return false;
 return ok(esp_flash_write(ext,p,a,n),"scratch write");
}
#ifdef CONFIG_ESP32P4_SELECTS_REV_LESS_V3
static constexpr const char* profile="legacy<3";
#else
static constexpr const char* profile="rev>=3";
#endif
static void identify(){
 esp_chip_info_t c{};esp_chip_info(&c);
 printf("IDENT model=%d revision=%d.%02d cores=%d IDF=%s reset=%d wake_bitmap=%x profile=%s\n",
 int(c.model),c.revision/100,c.revision%100,c.cores,esp_get_idf_version(),int(esp_reset_reason()),unsigned(esp_sleep_get_wakeup_causes()),
 profile);
 const bool p=esp_efuse_read_field_bit(ESP_EFUSE_DIS_PAD_JTAG),u=esp_efuse_read_field_bit(ESP_EFUSE_DIS_USB_JTAG),s=esp_efuse_read_field_bit(ESP_EFUSE_JTAG_SEL_ENABLE);
 uint8_t soft=0;ok(esp_efuse_read_field_blob(ESP_EFUSE_SOFT_DIS_JTAG,&soft,3),"read SOFT_DIS_JTAG");
 printf("READ_ONLY_EFUSES DIS_PAD_JTAG=%u DIS_USB_JTAG=%u JTAG_SEL_ENABLE=%u SOFT_DIS_JTAG=%u\n",p,u,s,soft);
 printf("JTAG gpio34_LOW=%s HIGH=%s significant=%u; soft-disable parity is separate\n",jtag(p,u,s,false),jtag(p,u,s,true),!p&&!u&&s);
 printf("STRAP_RAW=0x%08" PRIx32 " (not a live pin waveform)\n",uint32_t(REG_READ(GPIO_STRAP_REG)));
 puts("Module PCB revision/SKU/marking require photographs; chip info is not module identification.");
}
static bool idle_pins(){
 // Remove matrix/holds only after no operation is in flight. Never hold CS LOW.
 bool pass=ok(gpio_set_level(cs,1),"preload CS HIGH");
 pass=ok(gpio_set_direction(cs,GPIO_MODE_OUTPUT),"CS output")&&pass;
 pass=ok(gpio_hold_dis(cs),"release CS hold")&&pass;
 for(auto pin:{GPIO_NUM_12,GPIO_NUM_13}){
  pass=ok(gpio_set_level(pin,0),"idle preload")&&pass;
  pass=ok(gpio_set_direction(pin,GPIO_MODE_OUTPUT),"idle output")&&pass;
 }
 pass=ok(gpio_set_pull_mode(GPIO_NUM_34,GPIO_FLOATING),"34 pulls disabled")&&pass;
 pass=ok(gpio_set_direction(GPIO_NUM_34,GPIO_MODE_INPUT),"34 input")&&pass;
 return pass;
}
static bool detach(){
 qualified=false;
 if(ext){if(!ok(spi_bus_remove_flash_device(ext),"remove flash"))return false;ext=nullptr;}
 if(bus){if(!ok(spi_bus_free(SPI2_HOST),"free SPI2"))return false;bus=false;}
 return !fixture||idle_pins();
}
static bool probe_registers(uint32_t& found){
 spi_device_handle_t dev=nullptr;spi_device_interface_config_t c{};
 c.clock_speed_hz=20000000;c.mode=0;c.spics_io_num=53;c.queue_size=1;c.input_delay_ns=7;
 if(!ok(spi_bus_add_device(SPI2_HOST,&c,&dev),"probe device"))return false;
 auto command=[&](uint8_t opcode,uint8_t* bytes,size_t n,bool sfdp){
  // Raw TX bytes permit exact05/35/15/9F/5A without status-register writes.
  uint8_t tx[24]{},rx[24]{};tx[0]=opcode;size_t prefix=sfdp?5:1;
  spi_transaction_t t{};t.length=(prefix+n)*8;t.tx_buffer=tx;t.rx_buffer=rx;
  bool pass=ok(spi_device_polling_transmit(dev,&t),"read-only probe command");
  if(pass){memcpy(bytes,rx+prefix,n);}
  return pass;
 };
 uint8_t idbytes[3]{},sr1=0,sr2=0,sr3=0,sfdp[8]{};
 bool pass=command(0x9f,idbytes,3,false)&&command(0x05,&sr1,1,false)&&command(0x35,&sr2,1,false)&&command(0x15,&sr3,1,false)&&command(0x5a,sfdp,8,true);
 if(pass){
  found=(uint32_t(idbytes[0])<<16)|(uint32_t(idbytes[1])<<8)|idbytes[2];
  printf("RAW ID=%06" PRIx32 " SR1=%02x SR2=%02x SR3=%02x SFDP=%02x%02x%02x%02x\n",found,sr1,sr2,sr3,sfdp[0],sfdp[1],sfdp[2],sfdp[3]);
  pass=pc::w25q512::factory_qe(found,sr2) && !(sr1&1) && !(sr3&3) && !memcmp(sfdp,"SFDP",4);
  if(!pass)puts("REFUSED unexpected ID/BUSY/QE/ADS/ADP/SFDP. No status/OTP/address-mode rewrite.");
 }
 bool removed=ok(spi_bus_remove_device(dev),"remove probe device");
 return idle_pins()&&removed&&pass;
}
static bool attach(){
 if(!fixture){puts("REFUSED: first type fixture VERIFIED-3V3; requires inspected, approved test wiring.");return false;}
 if(!detach()||!idle_pins())return false;
 vTaskDelay(pdMS_TO_TICKS(10)); // exceeds flash read/write startup waits after operator verified power stable
 spi_bus_config_t b{};b.mosi_io_num=13;b.miso_io_num=34;b.sclk_io_num=12;
 b.quadwp_io_num=-1;b.quadhd_io_num=-1;b.data4_io_num=-1;b.data5_io_num=-1;b.data6_io_num=-1;b.data7_io_num=-1;
 b.max_transfer_sz=sector;
 if(!ok(spi_bus_initialize(SPI2_HOST,&b,SPI_DMA_DISABLED),"SPI2 init"))return false;
 bus=true;
 uint32_t probed=0;
 if(!probe_registers(probed)){detach();return false;}
 esp_flash_spi_device_config_t d{};d.host_id=SPI2_HOST;d.cs_io_num=53;d.io_mode=SPI_FLASH_FASTRD;d.freq_mhz=20;d.input_delay_ns=7;
 if(!ok(spi_bus_add_flash_device(&ext,&d),"add flash")||!ok(esp_flash_init(ext),"flash init")){detach();return false;}
 uint32_t actual=0,bytes=0;
 if(!ok(esp_flash_read_id(ext,&actual),"JEDEC ID")||!ok(esp_flash_get_size(ext,&bytes),"flash size")){detach();return false;}
 printf("DETECT ID=%06" PRIx32 " bytes=%" PRIu32 " SPI2 CLK12/MOSI13/MISO34/CS53 FASTRD20MHz\n",actual,bytes);
 if(actual!=probed||!pc::w25q512::matches(actual,bytes)||ext==esp_flash_default_chip){puts("REFUSED unexpected exact part/size/boot pointer");detach();return false;}
 qualified=true;gpio_dump_io_configuration(stdout,(1ULL<<12)|(1ULL<<13)|(1ULL<<34)|(1ULL<<53));return true;
}
static uint32_t hash(uint32_t h,const uint8_t* b,size_t n){for(size_t i=0;i<n;++i){h^=b[i];h*=16777619u;}return h;}
static bool scan(){
 if(!qualified){puts("REFUSED: attach exact M device first");return false;}
 auto b=static_cast<uint8_t*>(malloc(sector));if(!b){puts("FAIL scan allocation");return false;}
 uint32_t checks[2][4]{};bool pass=true;
 for(int run=0;run<2&&pass;++run){
  const auto start=esp_timer_get_time();for(auto& h:checks[run])h=2166136261u;
  for(uint32_t a=0;a<size;a+=sector){
   if(!read(a,b,sector)){printf("FAIL read at %08" PRIx32 "\n",a);pass=false;break;}
   checks[run][a>>24]=hash(checks[run][a>>24],b,sector);
   if((a&0xffff)==0)vTaskDelay(1);
  }
  const auto us=esp_timer_get_time()-start;
  printf("SCAN pass=%d complete=%u bytes=%" PRIu32 " elapsed_us=%" PRId64 " (includes yielding/hash)\n",run,pass,pass?size:0,us);
  for(int w=0;w<4;++w)printf("WINDOW%d FNV32=%08" PRIx32 "\n",w,checks[run][w]);
 }
 if(pass)pass=memcmp(checks[0],checks[1],sizeof checks[0])==0;
 if(!pass)qualified=false;
 free(b);puts(pass?"PASS full-range repeat read; alias freedom NOT established by reads alone":"FAIL scan mismatch/read");return pass;
}
static bool scratch_test(){
 if(!qualified)return false;
 auto b=static_cast<uint8_t*>(malloc(sector));if(!b){puts("FAIL scratch allocation");return false;}
 bool pass=true;
 // Refuse every write if any designated scratch sector contains existing bytes.
 for(auto a:scratch){
  if(!read(a,b,sector)){pass=false;break;}
  for(unsigned i=0;i<sector;++i)if(b[i]!=0xff){printf("REFUSED nonblank scratch %08" PRIx32 "; export/review manually, no auto erase\n",a);pass=false;break;}
  if(!pass)break;
 }
 if(!pass){free(b);return false;}
 auto start=esp_timer_get_time();
 for(auto a:scratch){
  if(!erase(a)){pass=false;break;}
  for(uint32_t i=0;i<sector;++i)b[i]=pattern(a,i);
  if(!write(a,b,sector)){pass=false;break;}vTaskDelay(1);
 }
 printf("SCRATCH program/erase elapsed_us=%" PRId64 "\n",esp_timer_get_time()-start);
 // Verify all simultaneously: exposes16MiB wrap and tested address-bit aliasing.
 if(pass)for(auto a:scratch){
  if(!read(a,b,sector)){pass=false;break;}
  for(uint32_t i=0;i<sector;++i)if(b[i]!=pattern(a,i)){printf("FAIL address/pattern %08" PRIx32 "+%" PRIu32 "\n",a,i);pass=false;break;}
  if(!pass)break;
 }
 if(pass){
  for(auto a:scratch){if(!erase(a)||!read(a,b,sector)){pass=false;break;}
   for(unsigned i=0;i<sector;++i)if(b[i]!=0xff){pass=false;break;}
   if(!pass)break;
   vTaskDelay(1);
  }
 }
 if(!pass)qualified=false;
 free(b);
 puts(pass?"PASS20 scratch sectors/address patterns/erase-to-FF":"FAIL scratch; may retain test data, no automatic recovery or format");return pass;
}
static void sleep_test(bool deep){
 if(!fixture){puts("REFUSED: fixture not verified");return;}
 if(!detach())return;
 if(!ok(esp_sleep_enable_timer_wakeup(2000000),"timer wake"))return;
 puts("SLEEP2s CS HIGH, CLK/MOSI LOW; observe scope. No hold guarantee claimed.");fflush(stdout);vTaskDelay(pdMS_TO_TICKS(100));
 if(deep){esp_deep_sleep_start();}
 else {
  auto start=esp_timer_get_time();ok(esp_light_sleep_start(),"light sleep");
  printf("WAKE elapsed_us=%" PRId64 "\n",esp_timer_get_time()-start);idle_pins();identify();
  puts("Re-attach and scan to verify flash after wake.");
 }
}
extern "C" void app_main(){
 setvbuf(stdin,nullptr,_IONBF,0);identify();
 puts("NO EXTERNAL SPI ACCESS AT BOOT. No erase/format/eFuse writes/charging/peripheral power controls.");
 puts("Commands: info | fixture VERIFIED-3V3 | attach | scan | scratch SACRIFICIAL-CHIP | detach | light-sleep | deep-sleep | restart");
 char line[96];for(;;){
  if(!fgets(line,sizeof line,stdin)){clearerr(stdin);vTaskDelay(pdMS_TO_TICKS(25));continue;}
  if(!strchr(line,'\n')){int c;while((c=getchar())!='\n'&&c!=EOF){}puts("REFUSED incomplete/oversized command");continue;}
  line[strcspn(line,"\r\n")]=0;
  if(!strcmp(line,"info"))identify();
  else if(!strcmp(line,"fixture VERIFIED-3V3")){fixture=true;puts("Operator attested fixture wiring/rails; NOT a voltage measurement.");}
  else if(!strcmp(line,"attach"))attach();
  else if(!strcmp(line,"scan"))scan();
  else if(!strcmp(line,"scratch SACRIFICIAL-CHIP"))scratch_test();
  else if(!strcmp(line,"detach"))detach();
  else if(!strcmp(line,"light-sleep"))sleep_test(false);
  else if(!strcmp(line,"deep-sleep"))sleep_test(true);
  else if(!strcmp(line,"restart")){if(detach()){fflush(stdout);esp_restart();}}
  else puts("REFUSED unknown command; no state change");
 }
}
