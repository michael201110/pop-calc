void run_phase14_tests();
void run_phase27_tests();
void run_phase27_media_tests();
void run_phase27_photo_ui_tests();
void run_phase27_gallery_tests();
void run_phase27_jpeg_tests();
void run_phase27_image_ui_tests();
void run_phase27_nor_tests();
void run_phase13_tests();
void run_peripheral_bench_tests();
void run_phase29_cg100_tests();
void run_phase31_tests();
void run_phase32_tests();
void run_phase33_motion_tests();
void run_phase34_theme_tests();
#include "pc/camera.hpp"
#include "pc/connectivity.hpp"
#include "pc/storage.hpp"
#include "pc/runtime.hpp"
#include "pc/ui.hpp"
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <string>
int count = 0;
void run_phase11_tests();
void run_phase12_tests();
void check(bool b, const char *description) {
    ++count;
    if (!b) {
        std::cerr << "FAIL " << description << '\n';
        std::exit(1);
    }
}
namespace {
class ExamRecord final : public pc::ModeStore {
  public:
    bool valid = true;
    bool locked = false;
    bool applies_write = true;
    pc::Status load(bool &value) override {
        if (!valid) return pc::Status::Unavailable;
        value = locked;
        return pc::Status::Ok;
    }
    pc::Status commit_restricted() override {
        if (applies_write) {
            locked = true;
            valid = true;
        }
        return pc::Status::Ok;
    }
};
class CommissionableRecord final : public pc::InitialModeStore {
    pc::Status verify_unused_storage() override {
        return present ? pc::Status::Blocked : empty_check;
    }
    pc::Status commit_initial_normal_record() override {
        ++commission_writes;
        if (write_result != pc::Status::Ok) return write_result;
        present = true;
        locked = false;
        return pc::Status::Ok;
    }

  public:
    bool present = false;
    bool locked = false;
    bool readable = true;
    unsigned commission_writes = 0;
    pc::Status empty_check = pc::Status::Ok;
    pc::Status write_result = pc::Status::Ok;
    pc::Status load(bool &restricted) override {
        if (!present || !readable) return pc::Status::Unavailable;
        restricted = locked;
        return pc::Status::Ok;
    }
    pc::Status commit_restricted() override {
        present = true;
        locked = true;
        return pc::Status::Ok;
    }
};
void verify_first_unit_commissioning() {
    using pc::Status;
    CommissionableRecord box;
    pc::ExamPolicy policy;
    check(policy.boot(box) == Status::Unavailable && policy.restricted(),
          "uncommissioned unit boots restricted");
    check(box.commission_normal() == Status::Ok && box.commission_writes == 1 &&
          policy.restricted(),
          "first commissioning writes one verified record and leaves the running policy restricted");
    check(policy.boot(box) == Status::Ok && !policy.restricted() && !policy.confirmed_restriction(),
          "new boot sees commissioned normal mode without a D50 witness");
    pc::Runtime target_runtime;
    target_runtime.attach_exam_policy(policy, box);
    target_runtime.start();
    check(!target_runtime.restricted() && !target_runtime.exam_indicator_ready() &&
          target_runtime.command("diff x^2") == Status::Ok,
          "the non-simulated runtime exposes normal calculator functions after commissioning");
    check(box.commission_normal() == Status::Blocked && box.commission_writes == 1,
          "an existing normal record cannot be recommissioned");
    check(policy.enter(box) == Status::Ok && policy.confirmed_restriction() &&
          box.commission_normal() == Status::Blocked && box.locked && box.commission_writes == 1,
          "commissioning cannot exit a saved exam lock");
    for (const Status fault : {Status::IoError, Status::Unavailable, Status::Blocked}) {
        CommissionableRecord unverified;
        unverified.empty_check = fault;
        check(unverified.commission_normal() == fault && unverified.commission_writes == 0,
              "unverified storage never receives a normal commissioning write");
    }
    CommissionableRecord failed;
    failed.write_result = Status::IoError;
    check(failed.commission_normal() == Status::IoError && !failed.present,
          "commissioning reports commit failure");
    CommissionableRecord unreadable;
    unreadable.readable = false;
    check(unreadable.commission_normal() == Status::IoError && unreadable.commission_writes == 1 &&
          unreadable.commission_normal() == Status::Blocked && unreadable.commission_writes == 1,
          "failed readback cannot report success or allow a second initial write");
}
int exam_test_key(std::string_view action) {
    for (int key = 0; key < 49; ++key)
        if (pc::default_keymap()[key].action == action) return key;
    return -1;
}
void verify_exam_indicator_policy() {
    using pc::Status;
    ExamRecord record;
    pc::ExamPolicy policy;
    pc::Runtime runtime(true);
    runtime.attach_exam_policy(policy, record);
    runtime.start();
    check(!runtime.restricted() && !runtime.exam_indicator_ready(), "normal boot leaves D50 dark");
    check(runtime.command("calc 42") == Status::Ok && runtime.application().result() == "42",
          "normal session has pre-exam data");
    check(runtime.application().set_keymap(0, {"123", "1234", "12345"}), "pre-exam custom key stored");
    runtime.command("settings");
    runtime.key({exam_test_key(":UP"), pc::KeyType::Press});
    const int accept = exam_test_key(":EQUALS");
    runtime.key({accept, pc::KeyType::Press});
    runtime.key({accept, pc::KeyType::Repeat});
    check(!record.locked && !runtime.exam_indicator_ready(), "held equals cannot confirm exam entry");
    runtime.key({accept, pc::KeyType::Release});
    runtime.key({accept, pc::KeyType::Press});
    check(record.locked && runtime.restricted() && runtime.exam_indicator_ready(),
          "separate confirmation commits an active exam lock and enables the heartbeat");
    check(runtime.application().result().empty() && runtime.application().history_count() == 0,
          "exam entry clears pre-exam input and history before indication");
    runtime.key({0, pc::KeyType::Press});
    check(runtime.application().expression().empty(),
          "exam entry clears pre-exam custom keymap before indication");
    check(runtime.command("diff x^2") == Status::Blocked &&
          runtime.command("async integral 0 1 x") == Status::Blocked &&
          !runtime.submit("diff x") && !runtime.replace("simplify x") &&
          runtime.command("exact") == Status::Blocked,
          "exam symbolic, calculus and exact tools are gated at direct and worker APIs");
    check(runtime.command("save session") == Status::Blocked &&
          runtime.command("camera extend") == Status::Blocked &&
          runtime.command("photo list") == Status::Blocked,
          "exam lock blocks durable user data, camera motion and photos");
    check(runtime.command("calc 6*7") == Status::Ok && runtime.application().result() == "42",
          "permitted current-session arithmetic works");
    pc::Runtime restarted(true);
    restarted.attach_exam_policy(policy, record);
    restarted.start();
    check(restarted.exam_requested() && restarted.exam_indicator_ready() && restarted.restricted(),
          "valid exam lock restores on restart before indication");

    ExamRecord failing;
    failing.applies_write = false;
    pc::ExamPolicy failed_policy;
    pc::Runtime failed(true);
    failed.attach_exam_policy(failed_policy, failing);
    failed.start();
    check(failed.command("exam") == Status::IoError && failed.restricted() &&
          failed.exam_requested() && !failed.exam_indicator_ready(),
          "wrong readback stays restricted and leaves D50 dark");
    failing.valid = false;
    pc::Runtime recovery(true);
    recovery.attach_exam_policy(failed_policy, failing);
    recovery.start();
    check(recovery.restricted() && !recovery.exam_indicator_ready() &&
          recovery.command("diff x^3") == Status::Blocked,
          "unknown record fails closed without lighting D50");
}
} // namespace
void math(pc::Calculator &c, const char *expr, double expected, pc::Environment env = {}) {
    auto r = c.evaluate(expr, env);
    check(bool(r) && std::abs(r.value - expected) <= 1e-11 * std::max(1.0, std::abs(expected)),
          expr);
}
int main() {
    pc::Calculator c;
    math(c, "2+3*4", 14);
    math(c, "(2+3)*4", 20);
    math(c, "2^3^2", 512);
    math(c, "-2^2", -4);
    math(c, "(-2)^2", 4);
    math(c, "2^-2", .25);
    math(c, "1.25e2/5", 25);
    math(c, "sin(pi/2)", 1);
    math(c, "sqrt(9)+abs(-2)", 5);
    math(c, "ln(e)+log(100)", 3);
    math(c, "floor(1.9)+ceil(1.1)", 3);
    pc::Environment env;
    env.degrees = true;
    math(c, "sin(30)", .5, env);
    math(c, "asin(.5)", 30, env);
    env.x = 3;
    env.variables[0] = 7;
    env.ans = 4;
    math(c, "x^2+A+ans", 20, env);
    check(c.evaluate("1/0").error == pc::MathError::DivideByZero, "divide zero");
    check(!c.evaluate("sqrt(-1)"), "domain");
    check(!c.evaluate("2+"), "trailing operator");
    check(!c.evaluate("(1+2"), "missing parenthesis");
    check(!c.evaluate("2 3"), "trailing token");
    check(!c.evaluate("system(1)"), "unknown function");
    check(!c.evaluate("nan"), "not a number literal");
    check(!c.evaluate("exp(10000)"), "overflow");
    check(c.evaluate(std::string(257, '1')).error == pc::MathError::TooLong, "bounded length");
    check(c.evaluate(std::string(60, '(') + "1" + std::string(60, ')')).error ==
              pc::MathError::TooDeep,
          "bounded recursion");
    // Algebraic consistency over a deterministic range, not just canned examples.
    for (int i = -100; i <= 100; ++i) {
        env.x = i / 10.;
        math(c, "x*x-(x+1)*(x-1)", 1, env);
    }
    pc::Keyboard keys;
    std::array<bool, 49> raw{};
    pc::KeyEvent e;
    keys.update(raw, 0);
    raw[4] = true;
    keys.update(raw, 1);
    raw[4] = false;
    keys.update(raw, 5);
    raw[4] = true;
    keys.update(raw, 10);
    keys.update(raw, 29);
    check(!keys.pop(e), "bounce rejected");
    keys.update(raw, 30);
    check(keys.pop(e) && e.key == 4 && e.type == pc::KeyType::Press, "debounced press");
    keys.update(raw, 530);
    check(keys.pop(e) && e.type == pc::KeyType::Repeat, "repeat deadline");
    keys.update(raw, 730);
    bool longer = false;
    while (keys.pop(e))
        longer |= e.type == pc::KeyType::Long;
    check(longer, "long press");
    raw[4] = false;
    keys.update(raw, 731);
    keys.update(raw, 751);
    check(keys.pop(e) && e.type == pc::KeyType::Release, "release");
    check(!keys.update(raw, 700), "monotonic clock");
    for (int i = 0; i < 49; ++i) {
        pc::Keyboard k;
        raw.fill(false);
        raw[i] = true;
        k.update(raw, 0);
        k.update(raw, 20);
        check(k.pop(e) && e.key == i, "49 physical key identities");
    }
    pc::Keyboard combos;
    raw.fill(false);
    raw[7] = raw[30] = true;
    combos.update(raw, 0);
    combos.update(raw, 20);
    bool shifted = false;
    while (combos.pop(e))
        if (e.key == 30)
            shifted = e.shift;
    check(shifted, "modifier combination");
    pc::Keyboard queue;
    raw.fill(true);
    queue.update(raw, 0);
    for (uint64_t t = 20; t < 4000; t += 80)
        queue.update(raw, t);
    check(queue.overflowed(), "bounded queue overflow signalled");
    pc::Framebuffer f;
    check(!f.allocate(800, 480, 100), "allocation budget rejection");
    check(!f.allocate(-1, 480), "invalid dimensions");
    check(f.allocate(800, 480), "RGB565 allocation");
    f.clear(0);
    f.rect(-4, -4, 8, 8, 123);
    check(f.at(0, 0) == 123 && f.at(4, 4) == 0, "rect clipping");
    f.pixel(-1, -1, 999);
    f.line(-10000, 100, 10000, 100, 88);
    check(f.at(0, 100) == 88 && f.at(799, 100) == 88, "line bounded");
    f.text(0, 0, "pi π sqrt √", 65535);
    check(!f.allocate(40000, 40000), "overflow dimensions");
    check(f.width() == 800, "failed allocation preserves old buffer");
    pc::Framebuffer back;
    check(back.allocate(800, 480, 768000), "second framebuffer / double buffer storage");
    pc::UnqualifiedPanel panel;
    check(panel.present(f, 0, 0, 800, 480) == pc::Status::Blocked, "panel init not fabricated");
    check(panel.brightness(101) == pc::Status::Invalid, "brightness range");
    pc::Viewport v;
    auto graph = pc::sample_graph(c, "x^2", {}, v);
    check(graph.count == 800 && graph.errors == 0, "quadratic samples");
    graph = pc::sample_graph(c, "sin(x)", {}, v);
    check(graph.errors == 0, "sin samples");
    graph = pc::sample_graph(c, "1/x", {}, v, 801);
    check(!graph.points[400].join, "asymptote not bridged");
    graph = pc::sample_graph(c, "1/x", {}, v, 799);
    check(graph.errors == 1, "undefined exact zero sample");
    check(v.zoom(2) && v.xmax == 5, "zoom");
    check(v.pan(1, 2) && v.xmin == -4, "pan");
    check(!v.zoom(0) && !v.pan(std::numeric_limits<double>::infinity(), 0), "invalid viewport");
    pc::Application app(true);
    check(app.command("calc 2+2") == pc::Status::Ok && app.result() == "4", "calculator app");
    check(app.command("calc 1/0") == pc::Status::Invalid && app.result().empty(),
          "error clears old result");
    check(app.history_count() == 1, "errors not history");
    for (int i = 0; i < 50; ++i)
        app.command("calc 1");
    check(app.history_count() == 32, "history bounded");
    check(!app.set_variable(-1, 2) && !app.set_variable(0, INFINITY), "variable guard");
    check(!app.set_expression(std::string(257, 'x')), "entry bounded");
    check(app.command("graph x^2") == pc::Status::Ok && app.page() == pc::Page::Graph &&
              app.expression() == "x^2",
          "graph transition");
    app.render(f);
    check(app.command("settings") == pc::Status::Ok, "settings transition");
    app.command("degrees");
    check(app.degrees(), "angle settings");
    app.command("keyboard");
    app.key({48, pc::KeyType::Release});
    app.render(f);
    app.command("diagnostics");
    app.render(f);
    check(app.json().find("\"battery_mv\":null") != std::string::npos,
          "unavailable battery honest");
    check(app.command("charge") == pc::Status::Blocked, "no charge enable");
    check(app.command("bogus") == pc::Status::Invalid, "invalid command");
    pc::Application edit;
    edit.set_expression("12");
    edit.key({24, pc::KeyType::Press});
    edit.key({45, pc::KeyType::Press});
    check(edit.expression() == "1.2", "cursor insertion");
    edit.command("keyboard");
    for (int i = 0; i < 49; ++i) {
        edit.key({i, pc::KeyType::Press});
        check(edit.page() == pc::Page::Keyboard, "key diagnostic never edits or navigates");
    }
    edit.command("calc 3");
    edit.command("exam");
    check(edit.history_count() == 0 && edit.expression().empty() && edit.result().empty(),
          "restricted entry clears session data");
    check(edit.json().find("\"restricted\":true") != std::string::npos,
          "restricted policy indicated");
    check(edit.set_keymap(0, {"9", "8", "A"}) && !edit.set_keymap(49, {"9", "8", "A"}),
          "configurable keymap bounds");
    pc::PowerManager target;
    check(target.transition(pc::PowerState::Shutdown) == pc::Status::Blocked &&
              target.state() == pc::PowerState::Active,
          "unqualified hardware shutdown denied");
    pc::PowerManager sim(true);
    check(sim.transition(pc::PowerState::Idle) == pc::Status::Ok &&
              sim.transition(pc::PowerState::Active) == pc::Status::Ok,
          "simulated idle/wake");
    check(sim.transition(pc::PowerState::Shutdown) == pc::Status::Ok &&
              sim.transition(pc::PowerState::Active) == pc::Status::Blocked,
          "shutdown terminal");
    check(!sim.charging_enabled(), "charging always disabled");
    pc::UnavailableStore store;
    pc::ExamPolicy exam;
    check(exam.boot(store) == pc::Status::Unavailable && exam.restricted() &&
              !exam.stored_data_allowed(),
          "unknown persistent mode fails closed");
    check(exam.enter(store) == pc::Status::Unavailable && exam.restricted(),
          "commit failure remains restricted");
    check(exam.exit_request() == pc::Status::Blocked, "no unauthorised exit");
    verify_first_unit_commissioning();
    verify_exam_indicator_policy();
    pc::Connectivity connection;
    check(connection.send(pc::MessageClass::Radio, "hello", true) == pc::Status::Blocked,
          "exam blocks radio API");
    check(connection.send(pc::MessageClass::Compute, "job", false) == pc::Status::Blocked,
          "no speculative offload");
    check(connection.send(pc::MessageClass::SystemControl, "hello", false) ==
              pc::Status::Unavailable,
          "no invented C6 transport");
    pc::Camera camera;
    check(camera.activate(pc::CameraPosition::Deployed, true) == pc::Status::Blocked,
          "exam blocks camera");
    check(camera.activate(pc::CameraPosition::Unknown, false) == pc::Status::Blocked,
          "unknown camera position");
    run_phase11_tests();
    run_phase12_tests();
    run_phase13_tests();
    run_phase14_tests();
    run_phase27_tests();
    run_phase27_media_tests();
    run_phase27_photo_ui_tests();
    run_phase27_gallery_tests();
    run_phase27_jpeg_tests();
    run_phase27_image_ui_tests();
    run_phase27_nor_tests();
    run_peripheral_bench_tests();
    run_phase29_cg100_tests();
    run_phase31_tests();
    run_phase32_tests();
    run_phase33_motion_tests();
    run_phase34_theme_tests();
    std::cout << "PASS " << count << " assertions; native host only; no hardware results\n";
    return 0;
}
