#include "pc/camera_motion.hpp"
#include <limits>
namespace pc {
const char *camera_motion_state_name(CameraMotionState value) {
    switch(value) {
    case CameraMotionState::Unavailable:return "unavailable";
    case CameraMotionState::Unknown:return "unknown";
    case CameraMotionState::Retracted:return "retracted";
    case CameraMotionState::Deploying:return "deploying";
    case CameraMotionState::Deployed:return "deployed";
    case CameraMotionState::Retracting:return "retracting";
    case CameraMotionState::Fault:return "fault";
    case CameraMotionState::Shutdown:return "shutdown";
    }
    return "invalid";
}
const char *camera_motion_fault_name(CameraMotionFault value) {
    switch(value) {
    case CameraMotionFault::None:return "none";
    case CameraMotionFault::InvalidConfiguration:return "invalid configuration";
    case CameraMotionFault::SensorIo:return "sensor unavailable";
    case CameraMotionFault::ContradictoryLimits:return "both endpoints active";
    case CameraMotionFault::Driver:return "motor driver fault";
    case CameraMotionFault::PowerLost:return "motor power unavailable";
    case CameraMotionFault::Obstruction:return "camera obstructed";
    case CameraMotionFault::Timeout:return "motion/service timeout";
    case CameraMotionFault::EndpointStuck:return "origin endpoint stuck";
    case CameraMotionFault::EndpointUnstable:return "endpoint unstable";
    case CameraMotionFault::ClockRegression:return "clock moved backwards";
    case CameraMotionFault::StopFailed:return "motor stop unconfirmed";
    }
    return "invalid";
}
Status CameraMotion::stop() {
    auto result=backend_.drive(CameraDrive::Stop);
    status_.stop_confirmed=result==Status::Ok;
    direction_=CameraDrive::Stop;status_.moving=false;settling_=false;
    return result;
}
Status CameraMotion::fail(CameraMotionFault fault) {
    auto stopped=stop();
    status_.fault=stopped==Status::Ok?fault:CameraMotionFault::StopFailed;
    status_.state=CameraMotionState::Fault;
    return Status::IoError;
}
bool CameraMotion::clock(uint64_t now) {
    if(now<now_) {fail(CameraMotionFault::ClockRegression);return false;}
    now_=now;return true;
}
Status CameraMotion::read(CameraMotorInputs &in) {
    auto result=backend_.sample(in);
    if(result!=Status::Ok)return fail(CameraMotionFault::SensorIo);
    if(in.retracted && in.deployed)return fail(CameraMotionFault::ContradictoryLimits);
    if(in.driver_fault)return fail(CameraMotionFault::Driver);
    if(!in.power_good)return fail(CameraMotionFault::PowerLost);
    if(in.obstruction)return fail(CameraMotionFault::Obstruction);
    return Status::Ok;
}
Status CameraMotion::initialize(uint64_t now) {
    if(status_.state==CameraMotionState::Shutdown || initialized_)return Status::Blocked;
    now_=now;
    if(limits_.travel_ms==0 || limits_.travel_ms>20000 || !limits_.depart_ms ||
       limits_.depart_ms>=limits_.travel_ms || !limits_.settle_ms ||
       limits_.settle_ms>=limits_.travel_ms || !limits_.service_gap_ms || limits_.service_gap_ms>1000)
        return fail(CameraMotionFault::InvalidConfiguration);
    auto stopped=stop();
    if(stopped==Status::Unavailable) {status_.state=CameraMotionState::Unavailable;return Status::Unavailable;}
    if(stopped!=Status::Ok)return fail(CameraMotionFault::StopFailed);
    initialized_=true;
    CameraMotorInputs in;
    if(read(in)!=Status::Ok)return Status::IoError;
    status_.fault=CameraMotionFault::None;
    status_.state=in.retracted?CameraMotionState::Retracted:in.deployed?CameraMotionState::Deployed:CameraMotionState::Unknown;
    return Status::Ok;
}
Status CameraMotion::request(CameraDrive direction,uint64_t now) {
    if(direction!=CameraDrive::Extend && direction!=CameraDrive::Retract)return Status::Invalid;
    if(status_.state==CameraMotionState::Shutdown)return Status::Blocked;
    if(!initialized_)return Status::Unavailable;
    if(status_.state==CameraMotionState::Shutdown || status_.state==CameraMotionState::Fault || status_.inhibited || status_.moving)return Status::Blocked;
    if(!clock(now))return Status::IoError;
    CameraMotorInputs in;
    if(read(in)!=Status::Ok)return Status::IoError;
    bool target=direction==CameraDrive::Extend?in.deployed:in.retracted;
    if(target) {status_.state=direction==CameraDrive::Extend?CameraMotionState::Deployed:CameraMotionState::Retracted;return Status::Ok;}
    if(status_.operation==std::numeric_limits<uint64_t>::max())return Status::Blocked;
    ++status_.operation;started_=now;direction_=direction;settling_=false;left_origin_=false;
    if(backend_.drive(direction)!=Status::Ok)return fail(CameraMotionFault::Driver);
    status_.stop_confirmed=false;
    status_.moving=true;
    status_.state=direction==CameraDrive::Extend?CameraMotionState::Deploying:CameraMotionState::Retracting;
    return Status::Ok;
}
Status CameraMotion::update(uint64_t now) {
    if(status_.state==CameraMotionState::Shutdown)return Status::Blocked;
    if(!initialized_)return Status::Unavailable;
    if(status_.state==CameraMotionState::Fault)return Status::Blocked;
    auto previous=now_;
    if(!clock(now))return Status::IoError;
    CameraMotorInputs in;
    if(read(in)!=Status::Ok)return Status::IoError;
    if(!status_.moving) {
        status_.state=in.retracted?CameraMotionState::Retracted:in.deployed?CameraMotionState::Deployed:CameraMotionState::Unknown;
        return Status::Ok;
    }
    if(now-previous>limits_.service_gap_ms || now-started_>=limits_.travel_ms)return fail(CameraMotionFault::Timeout);
    bool target=direction_==CameraDrive::Extend?in.deployed:in.retracted;
    bool origin=direction_==CameraDrive::Extend?in.retracted:in.deployed;
    if(!origin)left_origin_=true;
    else if(left_origin_ || now-started_>=limits_.depart_ms)return fail(CameraMotionFault::EndpointStuck);
    if(target) {
        if(!settling_) {
            // Stop immediately; do not keep driving while debouncing the limit.
            if(backend_.drive(CameraDrive::Stop)!=Status::Ok)return fail(CameraMotionFault::StopFailed);
            status_.stop_confirmed=true;
            settling_=true;reached_=now;
        }
        if(now-reached_>=limits_.settle_ms) {
            status_.state=direction_==CameraDrive::Extend?CameraMotionState::Deployed:CameraMotionState::Retracted;
            status_.moving=false;direction_=CameraDrive::Stop;settling_=false;
        }
    } else if(settling_)return fail(CameraMotionFault::EndpointUnstable);
    return Status::Ok;
}
Status CameraMotion::cancel(uint64_t operation) {
    if(!initialized_)return Status::Unavailable;
    if(status_.state==CameraMotionState::Shutdown || status_.state==CameraMotionState::Fault)return Status::Blocked;
    if(!status_.moving || operation!=status_.operation)return Status::Invalid;
    if(stop()!=Status::Ok)return fail(CameraMotionFault::StopFailed);
    status_.state=CameraMotionState::Unknown;return Status::Ok;
}
Status CameraMotion::acknowledge(uint64_t now) {
    if(!initialized_)return Status::Unavailable;
    if(status_.state!=CameraMotionState::Fault || status_.inhibited)return Status::Blocked;
    if(!clock(now))return Status::IoError;
    if(stop()!=Status::Ok)return fail(CameraMotionFault::StopFailed);
    CameraMotorInputs in;
    if(read(in)!=Status::Ok)return Status::IoError;
    status_.fault=CameraMotionFault::None;
    status_.state=in.retracted?CameraMotionState::Retracted:in.deployed?CameraMotionState::Deployed:CameraMotionState::Unknown;
    return Status::Ok;
}
void CameraMotion::inhibit(bool value) {
    status_.inhibited=value;
    if(value && status_.moving)cancel(status_.operation);
}
void CameraMotion::shutdown() {
    if(status_.state==CameraMotionState::Shutdown)return;
    auto result=stop();
    // An absent default backend is benign only before successful initialization.
    // Losing an initialized transport cannot certify that its last drive stopped.
    if(result!=Status::Ok && (initialized_ || result!=Status::Unavailable))status_.fault=CameraMotionFault::StopFailed;
    status_.inhibited=true;status_.state=CameraMotionState::Shutdown;
}
} // namespace pc
