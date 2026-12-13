#include "pc/esp_photo_nor.hpp"
#ifdef ESP_PLATFORM
#include "esp_flash_spi_init.h"
#include "pc/w25q512_id.hpp"
namespace pc {
bool EspPhotoNor::identified_external() const {return identified_ && chip_ && chip_!=esp_flash_default_chip;}
Status EspPhotoNor::identify() {
    identified_=false;
    if(!chip_ || chip_==esp_flash_default_chip)return Status::Blocked;
    uint32_t id=0,size=0;
    if(esp_flash_read_id(chip_,&id)!=ESP_OK || esp_flash_get_size(chip_,&size)!=ESP_OK)return Status::IoError;
    if(!w25q512::matches(id, size))return Status::Invalid;
    identified_=true;return Status::Ok;
}
bool EspPhotoNor::range(uint32_t a,std::size_t n) const {
    return identified_external() && n<=4096 && a<bytes() && n<=bytes()-a;
}
Status EspPhotoNor::read(uint32_t a,void *p,std::size_t n) {
    if(!range(a,n) || (!p && n))return Status::Invalid;
    return esp_flash_read(chip_,p,a,uint32_t(n))==ESP_OK?Status::Ok:Status::IoError;
}
Status EspPhotoNor::program(uint32_t a,const void *p,std::size_t n) {
    if(!range(a,n) || (!p && n))return Status::Invalid;
    return esp_flash_write(chip_,p,a,uint32_t(n))==ESP_OK?Status::Ok:Status::IoError;
}
Status EspPhotoNor::erase(uint32_t a,std::size_t n) {
    if(!range(a,n) || a%4096 || n!=4096)return Status::Invalid;
    return esp_flash_erase_region(chip_,a,uint32_t(n))==ESP_OK?Status::Ok:Status::IoError;
}
} // namespace pc
#endif
