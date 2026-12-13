#include "pc/bench_motion_guard.hpp"
extern void check(bool, const char *);

void run_peripheral_bench_tests() {
    using G = pc::BenchMotionGuard;
    using D = pc::CameraDrive;
    G guard;
    check(!guard.start(D::Extend, 0, true, false), "bench motor defaults unarmed");
    check(!guard.drive_in1() && !guard.drive_in2(), "bench motor default pins low");
    check(!guard.arm(true, 10, true, false) && !guard.arm(true, 2501, true, false), "bench window bounds");
    check(!guard.arm(true, 500, true, true), "conflicting Hall inputs refuse arm");
    check(guard.arm(true, 500, true, false), "measured in1 direction and travel window arm");
    check(!guard.start(D::Retract, 0, true, false), "never drive into an asserted target at start");
    check(guard.start(D::Extend, 1000, true, false) && guard.drive_in1() && !guard.drive_in2(), "extend drives only confirmed input");
    check(!guard.arm(false, 500, false, false), "no polarity or travel change while live");
    check(!guard.poll(21000, false, false, true), "application service refreshes heartbeat");
    check(guard.poll(26000, false, true, false) && guard.reason() == G::Stop::Target, "timer stops at physical limit without UI heartbeat");
    check(!guard.drive_in1() && !guard.drive_in2() && guard.consumed(), "limit stop keeps both low and consumes arm");
    check(!guard.start(D::Retract, 27000, false, true), "one operation per arm");
    check(guard.arm(false, 1000, false, true), "manual rearm with measured reversed wiring");
    check(guard.start(D::Retract, 30000, false, true) && guard.drive_in1(), "retract mapping reversed");
    check(guard.poll(130000, false, false, true) && guard.reason() == G::Stop::StaleService, "late heartbeat cannot extend motor energization");
    check(guard.fault() && !guard.drive_in1() && !guard.drive_in2(), "service fault cuts motion");
    check(guard.arm(true, 50, true, false) && guard.start(D::Extend, 200000, true, false), "short supervised window");
    check(guard.poll(250000, false, false, false) && guard.reason() == G::Stop::Timeout, "absolute travel timeout independent of UI");
    check(guard.arm(true, 500, false, false) && guard.start(D::Retract, 300000, false, false), "retract commissioning");
    check(guard.poll(301000, true, true, false) && guard.reason() == G::Stop::ConflictingLimits, "timer detects contradictory limits");
    check(guard.arm(false, 500, false, false) && guard.start(D::Extend, 400000, false, false), "alternate direction");
    check(guard.drive_in2() && !guard.drive_in1(), "alternate extend output");
    check(guard.poll(399999, false, false, true) && guard.reason() == G::Stop::Clock, "clock regression cuts outputs");
    check(guard.arm(false, 500, false, false) && guard.start(D::Extend, 450000, false, false), "new supervised operation");
    guard.disarm();
    check(!guard.armed() && !guard.moving() && !guard.drive_in1() && !guard.drive_in2(), "application policy disarm stops both commands");
    check(!guard.start(D::Extend, 451000, false, false), "no restart after disarm");
}
