#pragma once
#include "pc/board.hpp"
namespace pc {
class MatrixBus {
  public:
    virtual ~MatrixBus()=default;
    virtual Status row(unsigned index,bool released)=0;
    virtual Status columns(unsigned &high_bits)=0;
    virtual void settle()=0;
};
// Open-drain rows, active-low columns. Release every row on success and every error.
Status scan_matrix(MatrixBus &,std::array<bool,49> &);
}
