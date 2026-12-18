#include "pc/camera_motion.hpp"
#include "pc/runtime.hpp"
#include <array>
#include <iostream>
extern void check(bool,const char *);
namespace {
struct Motor final:pc::CameraMotorBackend {
    pc::CameraMotorInputs inputs{true,false,false,false,true};
    pc::Status input_status=pc::Status::Ok,stop_status=pc::Status::Ok,run_status=pc::Status::Ok;
    pc::CameraDrive output=pc::CameraDrive::Stop;
    unsigned stops=0,starts=0;
    pc::Status sample(pc::CameraMotorInputs &value) override {value=inputs;return input_status;}
    pc::Status drive(pc::CameraDrive value) override {
        if(value==pc::CameraDrive::Stop) {++stops;if(stop_status==pc::Status::Ok)output=value;return stop_status;}
        ++starts;if(run_status==pc::Status::Ok)output=value;return run_status;
    }
};
bool fault(const pc::CameraMotion &motion,pc::CameraMotionFault value) {
    return motion.status().state==pc::CameraMotionState::Fault && motion.status().fault==value && !motion.status().moving;
}
}
void run_phase27_tests() {
    using namespace pc;
    UnavailableCameraMotor unavailable;
    CameraMotion absent(unavailable);
    check(absent.initialize(0)==Status::Unavailable,"camera missing backend starts explicitly unavailable");
    check(absent.request(CameraDrive::Extend,0)==Status::Unavailable,"unqualified backend cannot start motor");
    check(absent.update(0)==Status::Unavailable,"unqualified backend cannot invent endpoint status");
    absent.shutdown();
    check(absent.status().state==CameraMotionState::Shutdown && absent.status().fault==CameraMotionFault::None,"never-initialized unavailable camera supports benign shutdown");
    check(absent.request(CameraDrive::Extend,10)==Status::Blocked,"absent backend shutdown remains terminal");

    Motor bus;CameraMotion motion(bus);
    check(motion.initialize(100)==Status::Ok && bus.stops==1 && bus.starts==0,"startup stops motor before reading endpoints");
    check(motion.status().state==CameraMotionState::Retracted,"startup reports observed retracted endpoint");
    check(motion.initialize(100)==Status::Blocked,"repeat initialization cannot reset running safety owner");
    check(motion.request(CameraDrive::Stop,100)==Status::Invalid,"motion API rejects unsupported request");
    check(motion.request(CameraDrive::Retract,100)==Status::Ok && bus.starts==0,"already at endpoint does not energize motor");
    check(motion.request(CameraDrive::Extend,110)==Status::Ok && bus.output==CameraDrive::Extend,"explicit request starts extension");
    const auto first=motion.status().operation;
    check(first==1 && motion.status().moving,"movement has bounded single active operation identifier");
    check(motion.request(CameraDrive::Retract,120)==Status::Blocked && bus.output==CameraDrive::Extend,"busy request cannot reverse running motor");
    check(motion.cancel(first+1)==Status::Invalid && bus.output==CameraDrive::Extend,"stale cancellation cannot affect current motion");
    bus.inputs.retracted=false;
    check(motion.update(150)==Status::Ok,"origin endpoint releases during movement");
    bus.inputs.deployed=true;
    check(motion.update(200)==Status::Ok && bus.output==CameraDrive::Stop && motion.status().moving,"target immediately stops drive before debounce completes");
    check(motion.update(219)==Status::Ok && motion.status().moving,"target must remain stable for configured settling interval");
    check(motion.update(220)==Status::Ok && motion.status().state==CameraMotionState::Deployed && !motion.status().moving,"stable endpoint completes without timed automatic movement");
    check(motion.request(CameraDrive::Retract,230)==Status::Ok && motion.status().operation==first+1,"new motion uses a new operation identifier");
    check(motion.cancel(first)==Status::Invalid,"previous operation token cannot cancel replacement");
    check(motion.cancel(first+1)==Status::Ok && bus.output==CameraDrive::Stop && motion.status().state==CameraMotionState::Unknown,"cancellation stops and discards assumed position");
    motion.inhibit(true);
    check(motion.request(CameraDrive::Retract,240)==Status::Blocked,"restricted policy prevents movement");
    motion.inhibit(false);
    check(motion.request(CameraDrive::Retract,240)==Status::Ok,"explicit new request permitted after policy release");
    motion.inhibit(true);
    check(!motion.status().moving && bus.output==CameraDrive::Stop,"policy inhibition cancels active motion");
    motion.shutdown();
    check(motion.status().state==CameraMotionState::Shutdown && bus.output==CameraDrive::Stop,"shutdown stops owned motor synchronously");
    check(motion.update(250)==Status::Blocked && motion.request(CameraDrive::Extend,250)==Status::Blocked,"shutdown is terminal");

    // Every hazardous input stops and latches independently, without auto reversal.
    const std::array<CameraMotionFault,5> hazards{{CameraMotionFault::ContradictoryLimits,CameraMotionFault::Driver,CameraMotionFault::PowerLost,CameraMotionFault::Obstruction,CameraMotionFault::SensorIo}};
    for(auto hazard:hazards) {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);
        switch(hazard) {
        case CameraMotionFault::ContradictoryLimits:test.inputs.deployed=true;break;
        case CameraMotionFault::Driver:test.inputs.driver_fault=true;break;
        case CameraMotionFault::PowerLost:test.inputs.power_good=false;break;
        case CameraMotionFault::Obstruction:test.inputs.obstruction=true;break;
        default:test.input_status=Status::IoError;break;
        }
        check(control.update(10)==Status::IoError && fault(control,hazard) && test.output==CameraDrive::Stop,"hazard stops output and latches specific fault");
        check(control.request(CameraDrive::Retract,20)==Status::Blocked && test.starts==1,"fault cannot automatically retry or reverse");
        check(control.acknowledge(20)==Status::IoError,"fault acknowledgement requires healthy sensors");
        test.inputs={true,false,false,false,true};test.input_status=Status::Ok;
        check(control.acknowledge(30)==Status::Ok && test.starts==1,"healthy explicit acknowledgement clears latch without movement");
        check(control.request(CameraDrive::Extend,30)==Status::Ok,"separate explicit command required after recovery");
    }
    {
        Motor test;CameraMotion control(test,CameraMotionLimits{500,100,20,100});
        control.initialize(0);control.request(CameraDrive::Extend,0);control.update(50);
        check(control.update(100)==Status::IoError && fault(control,CameraMotionFault::EndpointStuck),"origin stuck active stops at departure bound");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);
        test.inputs.retracted=false;control.update(10);test.inputs.retracted=true;
        check(control.update(20)==Status::IoError && fault(control,CameraMotionFault::EndpointStuck),"origin reassertion while moving fails closed");
    }
    {
        Motor test;CameraMotion control(test,CameraMotionLimits{500,100,20,100});
        control.initialize(0);control.request(CameraDrive::Extend,0);test.inputs.retracted=false;
        for(uint64_t now=100;now<500;now+=100)control.update(now);
        check(control.update(500)==Status::IoError && fault(control,CameraMotionFault::Timeout) && test.output==CameraDrive::Stop,"missing destination stops at total travel bound");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);test.inputs.retracted=false;
        check(control.update(101)==Status::IoError && fault(control,CameraMotionFault::Timeout),"missed servicing deadline stops on next owner update");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(100);control.request(CameraDrive::Extend,100);
        check(control.update(99)==Status::IoError && fault(control,CameraMotionFault::ClockRegression),"backward clock cannot extend motion deadline");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);
        test.inputs.retracted=false;control.update(10);test.inputs.deployed=true;control.update(20);test.inputs.deployed=false;
        check(control.update(25)==Status::IoError && fault(control,CameraMotionFault::EndpointUnstable) && test.starts==1,"target bounce latches stopped fault instead of motor chatter");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);test.stop_status=Status::IoError;
        check(control.cancel(1)==Status::IoError && fault(control,CameraMotionFault::StopFailed),"unconfirmed physical stop produces explicit critical fault");
        check(test.output==CameraDrive::Extend && !control.status().stop_confirmed,"fault report does not pretend failed hardware stop de-energized motor");
    }
    {
        Motor test;test.run_status=Status::IoError;CameraMotion control(test);control.initialize(0);
        check(control.request(CameraDrive::Extend,0)==Status::IoError && fault(control,CameraMotionFault::Driver) && test.output==CameraDrive::Stop,"failed start requests stop and latch driver fault");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);test.stop_status=Status::Unavailable;control.shutdown();
        check(control.status().state==CameraMotionState::Shutdown && control.status().fault==CameraMotionFault::StopFailed && !control.status().stop_confirmed && test.output==CameraDrive::Extend,"lost transport during active shutdown reports unconfirmed stop");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);test.stop_status=Status::Unavailable;control.shutdown();
        check(control.status().fault==CameraMotionFault::StopFailed && !control.status().stop_confirmed,"initialized idle transport loss also cannot certify shutdown stop");
    }
    {
        Motor test;CameraMotion control(test,CameraMotionLimits{0,100,20,100});
        check(control.initialize(0)==Status::IoError && fault(control,CameraMotionFault::InvalidConfiguration) && test.starts==0,"unbounded configuration rejected before movement");
    }
    {
        Motor test;test.inputs.retracted=false;CameraMotion control(test);control.initialize(0);
        check(control.status().state==CameraMotionState::Unknown && test.starts==0,"restart between endpoints never assumes position or auto homes");
    }
    {
        Motor test;test.inputs.deployed=true;CameraMotion control(test);
        check(control.initialize(0)==Status::IoError && fault(control,CameraMotionFault::ContradictoryLimits) && test.starts==0,"contradictory startup endpoints never authorize movement");
    }
    {
        Motor test;CameraMotion control(test);control.initialize(0);control.request(CameraDrive::Extend,0);
        bool rejected=true;
        for(unsigned i=0;i<1000;++i)rejected=rejected && control.request(CameraDrive::Retract,0)==Status::Blocked;
        check(rejected && test.starts==1 && control.status().operation==1,"rapid requests use no unbounded motor queue");
        control.shutdown();
    }
    {
        Runtime runtime(true);runtime.start();runtime.update(10);
        check(runtime.command("camera extend")==Status::Unavailable,"real shared runtime reports missing camera motor backend");
        check(runtime.json().find("\"camera_motion\":\"unavailable\"")!=std::string::npos,"shared diagnostics distinguish absent hardware from simulation");
        check(runtime.command("calc 1/3")==Status::Ok,"offline calculator remains usable with motor unavailable");
    }
    {
        Motor test;Runtime runtime(true,nullptr,false,&test);runtime.start();runtime.update(10);
        check(runtime.command("camera extend")==Status::Ok && test.output==CameraDrive::Extend,"shared runtime invokes injected camera control interface");
        runtime.command("calc 2+2");runtime.update(20);
        check(runtime.json().find("\"camera_moving\":true")!=std::string::npos,"ordinary calculations continue while bounded motor state advances");
        runtime.key({33,KeyType::Press,21});
        check(test.output==CameraDrive::Stop && runtime.json().find("\"camera_moving\":false")!=std::string::npos,"physical AC identity cancels camera motion through actual runtime");
        runtime.command("camera extend");runtime.command("exam");
        check(test.output==CameraDrive::Stop && runtime.command("camera extend")==Status::Blocked,"exam policy stops and prohibits injected motor backend");
    }
    {
        Motor test;Runtime runtime(true,nullptr,false,&test);runtime.start();runtime.update(1);runtime.command("camera extend");runtime.shutdown();
        check(test.output==CameraDrive::Stop && runtime.command("camera extend")==Status::Blocked,"runtime shutdown cannot leave owned camera work active");
    }
    {
        Motor test;Runtime runtime(true,nullptr,false,&test);runtime.start();runtime.update(1);runtime.command("camera extend");
        check(runtime.command("shutdown")==Status::Ok && test.output==CameraDrive::Stop,"application shutdown command quiesces camera immediately");
        check(runtime.command("camera extend")==Status::Blocked,"application shutdown command prevents later camera restart");
        check(runtime.command("wake")==Status::Blocked && test.starts==1,"application shutdown remains terminal across wake commands");
    }
    for(const char *power_command:{"sleep","idle"}) {
        Motor test;Runtime runtime(true,nullptr,false,&test);runtime.start();runtime.update(1);runtime.command("camera extend");
        check(runtime.command(power_command)==Status::Ok && test.output==CameraDrive::Stop,"non-active application power state cancels camera immediately");
        check(runtime.command("camera extend")==Status::Blocked,"sleep and idle prevent new camera motion");
        check(runtime.command("wake")==Status::Ok && test.output==CameraDrive::Stop && test.starts==1,"wake does not automatically resume cancelled camera movement");
        check(runtime.command("camera extend")==Status::Ok && test.starts==2,"awake camera requires separate explicit movement request");
        runtime.shutdown();
    }
    std::cout << "CameraMotion host object=" << sizeof(CameraMotion) << " bytes; fixed storage, no motor hardware execution\n";
}
