#include "pc/runtime.hpp"
#include "pc/work.hpp"
#include <cmath>
#include <memory>
#include <thread>
extern void check(bool,const char *);
namespace {
struct MemoryStore final:pc::SessionStore {
    std::string slots[2];bool fail=false,torn=false;
    pc::Status read(unsigned i,std::string &s) override {s=slots[i];return s.empty()?pc::Status::Unavailable:pc::Status::Ok;}
    pc::Status write(unsigned i,std::string_view s) override {if(fail)return pc::Status::IoError;slots[i]=s.substr(0,torn?s.size()/2:s.size());return pc::Status::Ok;}
};
struct Keys {
    explicit Keys(pc::Runtime &r):runtime(r){}
    pc::Runtime &runtime;pc::Keyboard keyboard;std::array<bool,49> raw{};uint64_t time=0;
    void drain() {pc::KeyEvent e;while(keyboard.pop(e))runtime.key(e);}
    void tap(int sw) {raw[sw-1]=true;keyboard.update(raw,time+=25);keyboard.update(raw,time+=25);drain();raw[sw-1]=false;keyboard.update(raw,++time);keyboard.update(raw,time+=25);drain();}
    void tools() {tap(12);}
    void app(int index) {tap(8);tap(1);for(int i=0;i<index/12;++i)tap(7);for(int i=0;i<index%12;++i)tap(29);tap(27);}
};
bool same(const pc::Framebuffer &a,const pc::Framebuffer &b) {
    if(a.width()!=b.width()||a.height()!=b.height())return false;
    for(int y=0;y<a.height();++y)for(int x=0;x<a.width();++x)if(a.at(x,y)!=b.at(x,y))return false;
    return true;
}
}
void run_phase13_tests() {
    pc::Runtime alpha_input(true);Keys alpha_keys{alpha_input};alpha_keys.tap(9);alpha_keys.tap(30);
    check(alpha_input.application().expression()=="M","physical ALPHA selects the printed alternate on the next key");
    alpha_keys.tap(31);
    check(alpha_input.application().expression()=="M8","plain ALPHA clears after one key");
    alpha_keys.tap(8);alpha_keys.tap(9);alpha_keys.tap(30);alpha_keys.tap(31);
    check(alpha_input.application().expression()=="M8MN","SHIFT then ALPHA latches multiple letters");
    alpha_keys.tap(33);
    check(alpha_input.application().expression()=="M8M","delete works while A-LOCK is active");
    alpha_keys.tap(8);alpha_keys.tap(9);alpha_keys.tap(31);
    check(alpha_input.application().expression()=="M8M8","SHIFT then ALPHA unlocks");
    alpha_keys.tap(8);alpha_keys.tap(9);alpha_keys.tap(9);alpha_keys.tap(31);
    check(alpha_input.application().expression()=="M8M88","plain ALPHA exits A-LOCK");
    MemoryStore store;pc::SessionJournal journal(store);
    std::string payload;
    check(journal.load(payload)==pc::Status::Unavailable,"missing storage is recoverable");
    check(journal.save("first")==pc::Status::Ok,"first generation committed and verified");
    check(journal.save("second")==pc::Status::Ok,"second generation committed");
    store.torn=true;
    check(journal.save("third")==pc::Status::IoError,"torn write detected");
    pc::SessionJournal recovered(store);
    check(recovered.load(payload)==pc::Status::Ok && payload=="second","torn generation falls back");
    store.torn=false;store.fail=true;
    check(recovered.save("full")==pc::Status::IoError,"full storage failure reported");
    store.fail=false;
    check(recovered.save(std::string(32768,'x'))==pc::Status::Invalid,"storage size bound");
    store.slots[0]="corrupt";store.slots[1]="corrupt";
    check(recovered.load(payload)==pc::Status::Invalid,"corrupt storage safe startup");

    pc::Application source(true);
    source.command("calc 1/3");source.command("store ans B");source.command("degrees");source.command("precision 7");source.command("format engineering");
    source.command("function 2 x^2");source.command("show 2 0");
    for(int i=0;i<40;++i)source.command("calc "+std::to_string(i));
    auto bytes=source.session();pc::Application restored(true);
    check(restored.restore_session(bytes),"full session schema roundtrip");
    check(restored.history_count()==32 && restored.degrees(),"bounded history settings restored");
    restored.command("calc B");restored.command("exact");
    check(restored.result()=="1/3","exact rational variable survives serialization and recall");
    restored.command("calc B+B");restored.command("store ans C");restored.command("calc C");
    check(restored.result()=="2/3","exact variable arithmetic and secondary storage");
    restored.command("calc sqrt(2)");restored.command("store ans D");
    pc::Application radical(true);check(radical.restore_session(restored.session()),"symbolic constant session validated");
    radical.command("calc D");check(radical.result()=="sqrt(2)","exact radical variable preserved");
    auto before=restored.session();
    check(!restored.restore_session(bytes.substr(0,bytes.size()/2)) && restored.session()==before,"incomplete payload leaves live state intact");
    check(!restored.restore_session("SESSION 99 0 0 12 0 0"),"future schema rejected explicitly");
    check(!restored.restore_session(std::string(33000,'x')),"oversized session rejected");
    pc::Application purge(true);purge.set_expression("SECRET");purge.command("equations");purge.command("tools");purge.key({26,pc::KeyType::Press});purge.command("exam");
    check(purge.json().find("SECRET")==std::string::npos,"restricted transition purges new tool field buffers");
    pc::Application restricted;
    check(!restricted.restore_session(bytes) && restricted.session().empty(),"restricted mode blocks session restore and disclosure");

    pc::Runtime scientific(true);Keys keys{scientific};
    keys.tap(20);keys.tap(45);keys.tap(24);keys.tap(43);keys.tap(40);keys.tap(27);
    check(scientific.application().result()=="1","A scientific input entirely via physical scanner");
    keys.tap(48);check(scientific.application().exact_mode(),"A representation toggle by key");
    keys.tap(34);keys.tap(26);keys.tap(27);
    check(scientific.application().page()==pc::Page::Home && scientific.application().expression()=="sin(0)+1","A history reuse by key");

    pc::Runtime fraction(true);Keys f{fraction};f.tap(14);f.tap(41);f.tap(28);
    f.tap(15);f.tap(35);f.tap(24);f.tap(27);
    check(fraction.application().result()=="1","B fraction nested root input");
    f.tools();for(int i=0;i<4;++i)f.tap(28);f.tap(27);
    check(fraction.application().page()==pc::Page::Home,"B leave nested group tool");
    auto edited_fraction=fraction.application().expression();
    fraction.command("edit undo");check(fraction.application().expression()!=edited_fraction,"undo restores previous source");
    fraction.command("edit redo");check(fraction.application().expression()==edited_fraction,"redo restores edited source");

    pc::Runtime graph(true);Keys g{graph};g.app(4);g.tap(13);g.tap(16);g.tap(41);g.tap(27);g.tap(8);g.tap(10);g.tap(34);g.tap(20);g.tap(13);g.tap(24);g.tap(27);g.tap(48);g.tap(25);g.tap(8);g.tap(26);
    check(graph.application().page()==pc::Page::Graph && graph.json().find("sin(x)")!=std::string::npos,"C two graph functions through keys");
    g.tools();g.tap(27);g.tap(45);g.tap(27);g.tap(29);
    check(graph.json().find("x=")!=std::string::npos,"C trace coordinate visible through keypad");g.tap(1);g.tap(40);
    check(graph.application().page()==pc::Page::Home,"C return to calculation");

    pc::Runtime variables(true);Keys v{variables};v.tap(40);v.tap(39);v.tap(42);v.tap(27);v.tools();v.tap(28);v.tap(27);v.tap(28);v.tap(8);v.tap(10);v.tap(27);
    check(variables.json().find("\"exact\":\"1/3\"")!=std::string::npos,"D keypad stores selected exact variable");
    v.tap(1);v.tap(4);v.tap(29);v.tap(28);v.tap(29);
    check(variables.application().degrees(),"D settings keyboard changes angle");
    MemoryStore session_store;pc::SessionJournal session_journal(session_store);pc::Runtime persisted(true,&session_journal);
    persisted.start();persisted.application().restore_session(variables.application().session());
    check(persisted.save()==pc::Status::Ok,"D session persisted");pc::Runtime restart(true,&session_journal);
    check(restart.start()==pc::Status::Ok && restart.application().degrees() && restart.application().history_count()==1,"D restart restores history settings variables");

    pc::Runtime jobs(true);Keys j{jobs};
    check(jobs.submit("integral 0 1 sin(100000*x)"),"E bounded worker queue accepts operation");
    check(!jobs.submit("diff x^2"),"E second simultaneous job rejected");
    j.tap(39);j.tap(34);
    check(!jobs.work_once() && jobs.json().find("cancelled")!=std::string::npos,"E physical AC cancels queued work");
    check(jobs.application().expression().empty(),"E cancellation leaves editable state intact");
    check(jobs.submit("diff x^2"),"worker accepts next job after cancel");
    jobs.command("expr 99");jobs.work_once();
    check(jobs.json().find("discarded stale result")!=std::string::npos && jobs.application().expression()=="99","stale worker result cannot overwrite newer input");
    std::atomic<bool> cancelled{true};pc::work_cancellation=&cancelled;
    auto integral=pc::numerical_integral("sin(100000*x)",0,1);pc::work_cancellation=nullptr;
    check(!integral.ok && integral.evaluations==0,"active quadrature cancellation checkpoint stops work");
    check(jobs.submit("diff x^2"),"worker reusable after stale result");
    std::thread worker([&]{jobs.work_once();});worker.join();
    check(jobs.json().find("(2)*x")!=std::string::npos,"worker publishes valid result");

    pc::Runtime matrix_ui(true);Keys mk{matrix_ui};mk.app(23);mk.tools();mk.tap(27);mk.tap(42);mk.tap(27);mk.tap(42);mk.tap(27);
    check(matrix_ui.json().find("matrix_rows\":3")!=std::string::npos,"matrix dimensions by keypad form");
    mk.tap(40);mk.tap(27);mk.tap(29);mk.tap(34);mk.tap(41);mk.tap(27);
    check(matrix_ui.json().find("matrix_values\":[1,2,")!=std::string::npos,"matrix navigation and cell editing by keypad");
    matrix_ui.command("matrix new 2 2");matrix_ui.command("matrix set 1 1 2");matrix_ui.command("matrix set 2 2 2");matrix_ui.command("matrix save operand");
    check(matrix_ui.command("matrix multiply")==pc::Status::Ok && matrix_ui.json().find("matrix_values\":[4,0,0,4]")!=std::string::npos,"matrix operand multiplication integrated");
    pc::Runtime equation_ui(true);Keys ek{equation_ui};ek.app(9);ek.tools();for(int i=0;i<8;++i)ek.tap(28);ek.tap(27);
    ek.tap(40);ek.tap(27);ek.tap(44);ek.tap(42);ek.tap(27);ek.tap(41);ek.tap(27);
    check(equation_ui.work_once(),"equation coefficient form queues shared worker");
    check(equation_ui.json().find("X2")!=std::string::npos,"quadratic roots available through keypad");
    check(equation_ui.command("solution next")==pc::Status::Ok && equation_ui.command("solution store E")==pc::Status::Ok,"select and store real equation solution");
    pc::ExpressionEditor radical_edit;radical_edit.replace("root(8,3)");radical_edit.cursor=7;
    check(radical_edit.slot(true) && radical_edit.source.substr(std::min(radical_edit.cursor,radical_edit.anchor),std::max(radical_edit.cursor,radical_edit.anchor)-std::min(radical_edit.cursor,radical_edit.anchor))=="3","root argument navigation");
    check(jobs.command("expr "+std::string(257,'1'))==pc::Status::Invalid,"F oversized expression rejected");
    check(jobs.command("calc 2+2")==pc::Status::Ok && jobs.application().result()=="4","F calculator usable after resource rejection");
    pc::Framebuffer denied;check(!denied.allocate(1280,720,1000),"framebuffer memory budget rejected");
    jobs.command("keyboard");jobs.key({0,pc::KeyType::Long});
    check(jobs.application().page()==pc::Page::Home,"diagnostics exits using long physical HOME");

    for(auto size: {std::pair<int,int>{800,480},{1024,600},{1280,720}}) {
        pc::Runtime renderer(true);pc::Framebuffer incremental,reference;
        check(incremental.allocate(size.first,size.second,1843200) && reference.allocate(size.first,size.second,1843200),"rendering buffers within explicit budget");
        renderer.render(incremental);renderer.application().render(reference);check(same(incremental,reference),"initial full rendering matches reference");
        check(!renderer.render(incremental),"unchanged screen skips raster update");
        for(const auto *cmd:{"calc 1/3+1/6","expr (2)/(sqrt(4))","edit left","edit back","edit undo","exact","history","settings","graph x^2","pan 1 0","home","sleep","wake"}) {
            renderer.command(cmd);renderer.render(incremental);renderer.application().render(reference);
            check(same(incremental,reference),"incremental output equals full reference at every resolution");
        }
        for(const auto *page:{"apps","history","functions","settings","matrices","tools","equations","tools","variables"}) {
            renderer.command(page);renderer.render(incremental);renderer.application().render(reference);
            check(same(incremental,reference),"context initial rendering matches full reference");
            for(int key:{27,28,26,39,4}) {
                renderer.key({key,pc::KeyType::Press});renderer.render(incremental);renderer.application().render(reference);
                check(same(incremental,reference),"context navigation dirty state matches full reference");
            }
        }
    }
}
