#pragma once
#ifdef ESP_PLATFORM
#include "pc/nor_photos.hpp"
#include "esp_flash.h"
namespace pc {
// Borrows an already initialized external flash handle; never attaches a bus,
// selects GPIOs, changes flash modes, formats, or uses the default boot chip.
class EspPhotoNor final:public PhotoNorDevice {
    esp_flash_t *chip_=nullptr;
    bool identified_=false;
    bool range(uint32_t,std::size_t) const;
  public:
    explicit EspPhotoNor(esp_flash_t *chip):chip_(chip){}
    Status identify();
    bool identified_external() const override;
    uint32_t bytes() const override {return identified_external()?64u*1024*1024:0;}
    Status read(uint32_t,void *,std::size_t) override;
    Status program(uint32_t,const void *,std::size_t) override;
    Status erase(uint32_t,std::size_t) override;
    Status sync() override {return identified_external()?Status::Ok:Status::Unavailable;}
};
} // namespace pc
#endif
