#include "../main/policy.hpp"
#include <cassert>
#include <unordered_map>
#include <vector>
#include <cstdio>
#include <cstring>
using namespace flash23d;
static bool alias_model(uint32_t capacity){
 std::unordered_map<uint32_t,std::vector<uint8_t>> memory;
 for(auto a:scratch){auto& b=memory[a%capacity];b.resize(sector);for(uint32_t i=0;i<sector;++i)b[i]=pattern(a,i);}
 for(auto a:scratch)for(uint32_t i=0;i<sector;++i)if(memory[a%capacity][i]!=pattern(a,i))return false;
 return true;
}
int main(){
 using namespace pc::w25q512;
 for(auto part:{0xEF7020u,0xEF4020u}){
  assert(matches(part,size));
  assert(!matches(part,size/2) && !matches(part,size+1));
  for(int sr=0;sr<256;sr++)assert(factory_qe(part,sr)==((part==0xEF4020u)==bool(sr&2)));
 }
 for(auto part:{0u,0xEF4019u,0xEF7021u,0xC24020u,0xEF6020u,0xFFFFFFFFu}){
  assert(!matches(part,size) && !factory_qe(part,0) && !factory_qe(part,2));
 }
 puts("PASS: IM/IQ identity, capacity, QE and rejection tests.");
 assert(in_range(0,size));assert(in_range(size-1,1));assert(!in_range(size,1));
 assert(!in_range(0,0));assert(!in_range(0xffffffff,2));assert(!in_range(0,size_t(-1)));assert(!in_range(1,size_t(-1)));
 for(auto a:scratch){assert(a%sector==0);assert(writable(a,sector));assert(writable(a+255,256));assert(!writable(a+sector-1,2));}
 assert(!writable(0x3010000,sector));assert(!writable(size,sector));
 assert(alias_model(size));assert(!alias_model(0x1000000));assert(!alias_model(0x2000000));
 for(int p=0;p<2;++p)for(int u=0;u<2;++u)for(int s=0;s<2;++s){
  bool different=strcmp(jtag(p,u,s,false),jtag(p,u,s,true))!=0;assert(different==(!p&&!u&&s));
 }
 puts("PASS: range/overflow/scratch whitelist;64MiB model positive,16/32MiB alias negatives;8 JTAG configurations. HOST POLICY ONLY.");
}
