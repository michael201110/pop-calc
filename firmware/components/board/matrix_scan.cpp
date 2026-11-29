#include "pc/matrix_scan.hpp"
namespace pc {
Status scan_matrix(MatrixBus &bus,std::array<bool,49> &raw) {
    raw.fill(false);std::array<bool,49> candidate{};
    auto release=[&] {Status status=Status::Ok;for(unsigned r=0;r<7;++r)if(bus.row(r,true)!=Status::Ok)status=Status::IoError;return status;};
    if(release()!=Status::Ok)return Status::IoError;
    for(unsigned r=0;r<7;++r) {
        if(bus.row(r,false)!=Status::Ok) {release();return Status::IoError;}
        bus.settle();unsigned columns=0;
        auto status=bus.columns(columns);
        if(status!=Status::Ok || (columns&~127u)) {release();return status==Status::Ok?Status::Invalid:status;}
        for(unsigned c=0;c<7;++c)candidate[r*7+c]=(columns&(1u<<c))==0;
        if(bus.row(r,true)!=Status::Ok) {release();return Status::IoError;}
    }
    raw=candidate;return Status::Ok;
}
}
