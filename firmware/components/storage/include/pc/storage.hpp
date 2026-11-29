#pragma once
#include "pc/board.hpp"
#include <cstdint>
#include <functional>
#include <string>
#include <string_view>
namespace pc {
// Two independently committed slots: a torn write cannot destroy both generations.
class SessionStore {
  public:
    static constexpr std::size_t max_bytes=32768;
    virtual ~SessionStore()=default;
    virtual Status read(unsigned slot,std::string &)=0;
    virtual Status write(unsigned slot,std::string_view)=0;
};
class SessionJournal {
    SessionStore &store_;
    uint64_t generation_=0;
    unsigned slot_=1;
  public:
    explicit SessionJournal(SessionStore &s):store_(s){}
    Status load(std::string &,const std::function<bool(std::string_view)> &validator={});
    Status save(std::string_view);
    uint64_t generation() const {return generation_;}
};
#ifndef ESP_PLATFORM
class FileSessionStore final : public SessionStore {
    std::string base_;
  public:
    explicit FileSessionStore(std::string base):base_(std::move(base)){}
    Status read(unsigned,std::string &) override;
    Status write(unsigned,std::string_view) override;
};
#endif
class ModeStore {
  public:
    virtual ~ModeStore() = default;
    virtual Status load(bool &restricted) = 0;
    virtual Status commit_restricted() = 0;
};
class InitialModeStore : public ModeStore {
  protected:
    virtual Status verify_unused_storage() = 0;
    virtual Status commit_initial_normal_record() = 0;

  public:
    Status commission_normal();
};
class UnavailableStore final : public ModeStore {
  public:
    Status load(bool &) override { return Status::Unavailable; }
    Status commit_restricted() override { return Status::Unavailable; }
};
class ExamPolicy {
    bool restricted_ = true;
    Status persistence_ = Status::Unavailable;

  public:
    Status boot(ModeStore &);
    Status enter(ModeStore &);
    bool restricted() const { return restricted_; }
    Status persistence() const { return persistence_; }
    bool confirmed_restriction() const { return restricted_ && persistence_ == Status::Ok; }
    bool stored_data_allowed() const { return !restricted_; }
    Status exit_request() const { return Status::Blocked; } // no unauthenticated software exit
};
} // namespace pc
