#include "pc/storage.hpp"
namespace pc {
Status InitialModeStore::commission_normal() {
    const auto unused = verify_unused_storage();
    if (unused != Status::Ok) return unused;
    const auto committed = commit_initial_normal_record();
    if (committed != Status::Ok) return committed;
    bool restricted = true;
    return load(restricted) == Status::Ok && !restricted ? Status::Ok : Status::IoError;
}
Status ExamPolicy::boot(ModeStore &s) {
    bool loaded = true;
    persistence_ = s.load(loaded);
    restricted_ = persistence_ == Status::Ok ? loaded : true;
    return persistence_;
}
Status ExamPolicy::enter(ModeStore &s) {
    restricted_ = true;
    persistence_ = s.commit_restricted();
    if (persistence_ != Status::Ok) return persistence_;
    bool saved = false;
    if (s.load(saved) != Status::Ok || !saved) persistence_ = Status::IoError;
    return persistence_;
}
} // namespace pc
