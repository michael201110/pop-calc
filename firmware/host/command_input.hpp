#pragma once
#include <algorithm>
#include <array>
#include <string>
#ifdef _WIN32
#include <windows.h>
#include <conio.h>
#else
#include <sys/select.h>
#include <unistd.h>
#endif
// Bounded, nonblocking stdin service. No reader thread can outlive the runtime.
class CommandInput {
    std::array<char,64> chunk_{};
    unsigned used_=0,position_=0;
    std::string partial_;
    bool ended_=false;
  public:
    enum class Event { None,Line,End };
    Event poll(std::string &line) {
        unsigned processed=0;
        for(;;) {
            while(position_<used_) {
                if(processed++==256)return Event::None;
                char c=chunk_[position_++];
                if(c=='\r')continue;
                if(c=='\n') {line=std::move(partial_);partial_.clear();return Event::Line;}
                if(partial_.size()<513)partial_+=c; // retain a sentinel oversized command
            }
            if(ended_) {
                if(!partial_.empty()) {line=std::move(partial_);partial_.clear();return Event::Line;}
                return Event::End;
            }
            position_=used_=0;
#ifdef _WIN32
            auto handle=GetStdHandle(STD_INPUT_HANDLE);auto type=GetFileType(handle);
            DWORD available=0,count=0;
            if(type==FILE_TYPE_CHAR) {
                if(!_kbhit())return Event::None;
                char c=char(_getch());chunk_[0]=c=='\r'?'\n':c;used_=1;
            } else {
                if(type==FILE_TYPE_PIPE && !PeekNamedPipe(handle,nullptr,0,nullptr,&available,nullptr)) {ended_=true;continue;}
                if(type==FILE_TYPE_PIPE && !available)return Event::None;
                DWORD capacity=type==FILE_TYPE_PIPE?std::min<DWORD>(available,64):64;
                if(!ReadFile(handle,chunk_.data(),capacity,&count,nullptr)||!count) {ended_=true;continue;}
                used_=count;
            }
#else
            fd_set read;FD_ZERO(&read);FD_SET(STDIN_FILENO,&read);timeval timeout{};
            if(select(STDIN_FILENO+1,&read,nullptr,nullptr,&timeout)<=0)return Event::None;
            auto count=::read(STDIN_FILENO,chunk_.data(),chunk_.size());
            if(count<=0) {ended_=true;continue;}used_=unsigned(count);
#endif
        }
    }
};
