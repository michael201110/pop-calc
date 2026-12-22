#pragma once
#include "pc/board.hpp"
#include <cstdint>

namespace pc {
enum class CameraDrive { Stop, Extend, Retract };
enum class CameraMotionState { Unavailable, Unknown, Retracted, Deploying, Deployed, Retracting, Fault, Shutdown };
enum class CameraMotionFault {
    None, InvalidConfiguration, SensorIo, ContradictoryLimits, Driver, PowerLost,
    Obstruction, Timeout, EndpointStuck, EndpointUnstable, ClockRegression, StopFailed
};
const char *camera_motion_state_name(CameraMotionState);
const char *camera_motion_fault_name(CameraMotionFault);

// A future qualified driver must return a complete, current sensor snapshot and
// perform bounded synchronous I/O. Stop must de-energize the motor, not just queue
// a command. Hardware current limiting/interlocks remain mandatory design work.
struct CameraMotorInputs {
    bool retracted=false, deployed=false, obstruction=false, driver_fault=false, power_good=false;
};
class CameraMotorBackend {
  public:
    virtual ~CameraMotorBackend() = default;
    virtual Status sample(CameraMotorInputs &) = 0;
    virtual Status drive(CameraDrive) = 0;
    // Optional telemetry for simulation/display: carriage extension in mm (0..8).
    virtual double position_mm() const { return 0.0; }
};
class UnavailableCameraMotor final : public CameraMotorBackend {
  public:
    Status sample(CameraMotorInputs &) override {return Status::Unavailable;}
    Status drive(CameraDrive) override {return Status::Unavailable;}
};
struct CameraMotionLimits {
    // Software exploration bounds, not approved motor or mechanical ratings.
    uint32_t travel_ms=3000, depart_ms=300, settle_ms=20, service_gap_ms=100;
};
struct CameraMotionStatus {
    CameraMotionState state=CameraMotionState::Unavailable;
    CameraMotionFault fault=CameraMotionFault::None;
    uint64_t operation=0;
    // moving describes the operation; a failed stop can leave physical motion
    // unknown even after the operation faults. Always inspect stop_confirmed.
    bool moving=false, inhibited=false, stop_confirmed=false;
};

// Single application-owner interface; no thread, queue, allocation or GPIO.
// Call update at <= service_gap_ms while moving. Delayed servicing is detected
// on the next call; this is not an autonomous hardware emergency cutoff.
class CameraMotion {
    CameraMotorBackend &backend_;
    CameraMotionLimits limits_;
    CameraMotionStatus status_;
    uint64_t now_=0, started_=0, reached_=0;
    bool initialized_=false, settling_=false, left_origin_=false;
    CameraDrive direction_=CameraDrive::Stop;
    Status fail(CameraMotionFault);
    Status read(CameraMotorInputs &);
    Status stop();
    bool clock(uint64_t);
  public:
    explicit CameraMotion(CameraMotorBackend &backend, CameraMotionLimits limits={}) : backend_(backend),limits_(limits) {}
    Status initialize(uint64_t now);
    Status request(CameraDrive direction,uint64_t now);
    Status update(uint64_t now);
    Status cancel(uint64_t operation);
    Status acknowledge(uint64_t now);
    void inhibit(bool);
    void shutdown();
    const CameraMotionStatus &status() const {return status_;}
    double position_mm() const {return backend_.position_mm();}
};
} // namespace pc
