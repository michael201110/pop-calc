#ifdef __EMSCRIPTEN__
#include "pc/ui.hpp"
#include "pc/math_layout.hpp"
#include "pc/ui_draw.hpp"
#include <algorithm>

namespace pc {
namespace {
constexpr const char *items[] = {"Ask a question", "Solve step by step", "Explain last calculation",
                                 "Scan a question", "Practice a topic", "Conversation history"};
constexpr const char *modes[] = {"Hint", "Steps", "Answer"};
constexpr size_t max_input = 360, max_answer = 3600;

std::vector<std::string> wrap(std::string_view text) {
    std::vector<std::string> lines;
    while (!text.empty()) {
        auto n = std::min(text.find('\n'), text.size());
        auto len = std::min<size_t>(n, 120);
        while (len && ui::measure(text.substr(0,len)) > 774) --len;
        if (len < n) {
            auto space = text.substr(0,len).rfind(' ');
            if (space != text.npos && space) len = space;
        }
        lines.emplace_back(text.substr(0,len));
        text.remove_prefix(len);
        if (!text.empty() && (text.front() == ' ' || text.front() == '\n')) text.remove_prefix(1);
    }
    return lines;
}
}

Status Application::tutor_command(std::string_view cmd) {
    if (exam_page_blocked(Page::Tutor)) return Status::Blocked;
    auto &t = tutor_;
    if (cmd == "tutor") {
        clear_photo_preview();
        page_ = Page::Tutor;
        modal_open_ = false;
        t.view = Tutor::Menu;
        t.pending = false;
        t.note.clear();
        return Status::Ok;
    }
    if (page_ != Page::Tutor) return Status::Blocked;
    cmd.remove_prefix(6);
    if (t.view == Tutor::Edit && (cmd.substr(0,5) == "type " || cmd.substr(0,4) == "set ")) {
        if (cmd.substr(0,4) == "set ") t.draft.clear();
        for (char c : cmd.substr(cmd.find(' ')+1))
            if (c >= 32 && c <= 126 && t.draft.size() < max_input) t.draft += c;
        t.note.clear();
        return Status::Ok;
    }
    if (!t.pending) return Status::Blocked;
    const auto prefix = std::to_string(t.request) + " ";
    if (cmd.substr(0,prefix.size()) != prefix) return Status::Blocked;
    cmd.remove_prefix(prefix.size());
    if (cmd.substr(0,5) == "part ") {
        t.answer.append(cmd.substr(5, max_answer - t.answer.size()));
    } else if (cmd == "done" && !t.answer.empty()) {
        t.pending = false;
        if (t.turns.size() == 6) t.turns.erase(t.turns.begin());
        t.turns.push_back({t.draft,t.answer});
        t.selected = int(t.turns.size()) - 1;
    } else {
        t.pending = false;
        t.view = Tutor::Edit;
        t.note = std::string(cmd.substr(0,80));
    }
    return Status::Ok;
}

void Application::tutor_key(std::string_view a) {
    auto &t = tutor_;
    bool ok = a == ":OK" || a == ":EQUALS";
    int delta = a == ":UP" ? -1 : a == ":DOWN" ? 1 : 0;
    t.note.clear();
    if (a == ":BACK" || a == ":CLEAR") {
        if (t.pending) { t.pending = false; t.view = Tutor::Edit; t.note = "Cancelled"; }
        else if (t.view == Tutor::Menu) page_ = Page::Apps;
        else if (t.view == Tutor::Edit && a == ":CLEAR") t.draft.clear();
        else { t.view = Tutor::Menu; t.note.clear(); }
        return;
    }
    if (t.view == Tutor::Menu) {
        t.item = (t.item + delta + 6) % 6;
        if (a.size() == 1 && a[0] >= '1' && a[0] <= '6') { t.item = a[0]-'1'; ok = true; }
        if (!ok) return;
        if (t.item == 5) {
            if (t.turns.empty()) { t.note = "No conversations yet"; return; }
            t.selected = int(t.turns.size())-1;
            t.view = Tutor::History;
            return;
        }
        t.context.clear();
        t.draft.clear();
        t.mode = t.item == 4 ? 0 : 1;
        if (t.item == 2) {
            if (!history_count_) { t.note = "Evaluate a calculation first"; return; }
            const auto &h = history_[history_count_-1];
            t.draft = h.expression + " = " + h.result;
            if (t.draft.size() > max_input) { t.note = "Calculation too long"; return; }
        } else if (t.item == 3) t.draft = "Read and explain the attached problem.";
        t.view = Tutor::Edit;
    } else if (t.view == Tutor::History) {
        t.selected = std::clamp(t.selected + delta,0,int(t.turns.size())-1);
        if (!ok) return;
        t.draft = t.turns[t.selected].question;
        t.answer = t.turns[t.selected].answer;
        t.check.clear();
        t.scroll = 0;
        t.view = Tutor::Reply;
    } else if (t.view == Tutor::Reply) {
        t.scroll = std::clamp(t.scroll + delta + (a == ":PAGEDOWN" ? 7 : a == ":PAGEUP" ? -7 : 0),0,int(t.answer.size()));
        if (ok && !t.pending) {
            t.context = t.draft + "\n" + t.answer;
            t.item = 0;
            t.draft.clear();
            t.view = Tutor::Edit;
        }
    } else if (a == ":LEFT" || a == ":RIGHT") {
        t.mode = (t.mode + (a == ":LEFT" ? 2 : 1)) % 3;
    } else if (ok) {
        if (t.draft.find_first_not_of(' ') == std::string::npos) { t.note = "Enter a question"; return; }
        t.check.clear();
        if (t.item <= 1 && t.draft.find_first_not_of("0123456789. +-*/^()") == std::string::npos) {
            auto value = calc_.evaluate(t.draft,env_);
            if (value && t.mode != 0) t.check = "Calculator result   " + format_number(value.value, precision_);
        }
        t.answer.clear();
        t.note.clear();
        t.scroll = 0;
        ++t.request;
        t.pending = true;
        t.view = Tutor::Reply;
    } else if (a == ":DELETE") {
        if (!t.draft.empty()) t.draft.pop_back();
    } else {
        if (a == ":FRACTION") a = "/";
        if (!a.empty() && a.front() != ':' && t.draft.size()+a.size() <= max_input) t.draft += a;
    }
}

void Application::render_tutor(Framebuffer &f) {
    using namespace ui;
    auto &t = tutor_;
    std::string hint;
    if (t.view == Tutor::Menu || t.view == Tutor::History) {
        bool menu = t.view == Tutor::Menu;
        int count = menu ? 6 : int(t.turns.size());
        for (int i=0; i<count; ++i) {
            std::string name = menu ? items[i] : t.turns[i].question;
            if (name.size()>46) name = name.substr(0,43)+"...";
            option_row(f,24,94+i*55,806,51,i+1,name,"",i==(menu?t.item:t.selected),true);
        }
        hint = menu ? "1-6   Choose   /   OK   Open   /   BACK   Home" : "Up/down   Select   /   OK   Read   /   BACK   Menu";
    } else if (t.view == Tutor::Edit) {
        label(f,30,99,t.context.empty()?items[t.item]:"Follow-up",blue(),Heading);
        label(f,647,99,std::string("<  ")+modes[t.mode]+"  >",accent(),Body);
        rounded_rect(f,22,145,810,224,16,panel());
        auto lines = wrap(t.draft.empty() ? (t.item==4 ? "Enter a topic or skill..." : "Type your question...") : t.draft+"|");
        int y=161;
        for (size_t i=lines.size()>6 ? lines.size()-6 : 0; i<lines.size(); ++i,y+=33)
            label(f,38,y,lines[i],t.draft.empty()?muted():ink());
        label(f,30,388,t.item==3 ? "Choose a photo in the preview before sending." :
              "Left/right   Hint, Steps or Answer",muted());
        hint = "OK   Send to Puter   /   AC   Clear   /   BACK   Menu";
    } else {
        label(f,30,97,t.draft,blue(),Body,785);
        auto lines = wrap(t.answer);
        t.scroll = std::clamp(t.scroll,0,std::max(0,int(lines.size())-7));
        for (int i=0;i<7 && i+t.scroll<int(lines.size());++i) {
            auto &line = lines[t.scroll+i];
            int y=144+i*35;
            Expression math;
            if (line.size()<80 && line.find_first_of("^/(")!=line.npos && math.parse(line)) {
                MathLayout layout(math);
                auto box = layout.measure(1);
                if (box.ascent+box.descent<=34 && box.width<770) {
                    layout.draw(f,34,y+box.ascent,1,ink());
                    continue;
                }
            }
            label(f,34,y,line,ink());
        }
        label(f,30,394,t.pending ? "Receiving..." : t.check.empty() ? "AI reply - check the reasoning" : t.check,accent());
        label(f,680,394,std::to_string(std::min(t.scroll+7,int(lines.size())))+" / "+std::to_string(lines.size()),muted());
        hint = t.pending ? "Up/down   Scroll   /   AC   Cancel" : "Up/down   Scroll   /   OK   Follow up   /   BACK   Menu";
    }
    f.rect(22,431,810,1,divider());
    label(f,26,444,t.note.empty()?hint:t.note,t.note.empty()?muted():warning_ink(),Body,804);
}
} // namespace pc
#endif
