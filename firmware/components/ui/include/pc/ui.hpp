#pragma once
#include "pc/advanced.hpp"
#include "pc/calculator.hpp"
#include "pc/display.hpp"
#include "pc/expression.hpp"
#include "pc/graph.hpp"
#include "pc/input.hpp"
#include "pc/power.hpp"
#include "pc/photos.hpp"
#include "pc/jpeg_preview.hpp"
#include <array>
#include <string>
namespace pc {
enum class Page {
    Home,
    Graph,
    Settings,
    Keyboard,
    Diagnostics,
    Apps,
    History,
    Functions,
    Equations,
    Matrices,
    Statistics,
    Tools,
    Variables,
    Camera,
    Photos,
    Table
};
struct HistoryEntry {
    std::string expression, result;
};
class Application {
    friend class Runtime;
    Calculator calc_;
    Environment env_;
    std::string expr_, result_, message_;
    std::size_t cursor_ = 0;
    std::size_t anchor_ = 0, history_selected_ = 0;
    int app_selected_ = 0, precision_ = 12, function_selected_ = 0;
    bool exact_mode_ = false;
    NumberFormat number_format_ = NumberFormat::General;
    Expression ast_;
    std::string ast_source_;
    double evaluation_ms_ = 0;
    std::array<HistoryEntry, 32> history_{};
    std::size_t history_count_ = 0;
    Page page_ = Page::Home;
    bool shift_ = false, alpha_ = false, restricted_ = true;
    bool exam_guard_ = false;
    bool exam_requested_ = false;
    bool exam_confirmed_ = false;
    bool exam_armed_ = false;
    bool exam_led_healthy_ = false;
    static constexpr int settings_count_ = 7;
    static constexpr int exam_setting_ = settings_count_ - 1;
    bool exam_command_blocked(std::string_view) const;
    int last_key_ = -1;
    KeyType last_type_ = KeyType::Release;
    std::array<KeyDefinition, 49> keymap_ = default_keymap();
    Viewport viewport_;
    std::string function_ = "sin(x)";
    std::array<std::string, 4> functions_{{"sin(x)", "", "", ""}};
    std::array<bool, 4> visible_{{true, true, true, true}};
    std::array<GraphData, 4> graph_cache_{};
    bool graph_dirty_ = true, grid_ = true;
    bool async_graph_=false, graph_samples_ready_=true;
    std::string graph_note_="Sampling / input remains active";
    int graph_selected_ = 0;
    double trace_x_ = 0;
    double table_start_ = -10, table_step_ = 2;
    int table_rows_ = 11, table_offset_ = 0;
    bool table_spec_set_ = false;
    void cycle_angle(int delta);
    void sync_table_from_viewport();
    std::string tool_output_, tool_conditions_;
    Matrix matrix_{2, 2};
    Matrix matrix_operand_{2,2};
    QuadraticResult equation_result_;
    int solution_selected_=0;
    int matrix_cell_ = 0;
    std::array<double, 256> stats_data_{};
    unsigned stats_count_ = 0;
    double frame_ms_ = 0;
    PowerManager power_;
    Board board_;
    Page tools_origin_ = Page::Home;
    int tool_selected_ = 0, tool_field_ = -1, settings_selected_ = 0, variable_selected_ = 0;
    std::array<std::string, 4> tool_fields_{};
    std::string tool_entry_, pending_job_, function_query_;
    bool store_pending_ = false, clear_pending_ = false, trace_mode_ = false;
    PhotoCatalog photo_catalog_{};
    PhotoCapacity photo_capacity_{};
    std::size_t photo_selected_ = 0;
    uint32_t photo_delete_id_ = 0;
    bool photo_delete_pending_ = false, photo_busy_ = false;
    std::shared_ptr<const JpegPreview> photo_preview_;
    uint32_t photo_preview_id_ = 0;
    bool photo_viewing_ = false;
    std::string photo_status_ = "UNAVAILABLE", camera_status_ = "UNAVAILABLE";
    int camera_selected_ = 0;
    std::array<std::string, 26> exact_variables_{};
    struct EditState { std::string source; std::size_t cursor = 0, anchor = 0; };
    std::array<EditState, 16> undo_{}, redo_{};
    unsigned undo_count_ = 0, redo_count_ = 0;
    void remember_edit();
    bool context_key(const std::string &);
    void render_context(Framebuffer &);
    Result evaluate(std::string_view) const;
    std::string exact_source(std::string_view) const;
    void store_answer(int);

  public:
    explicit Application(bool simulation = false) : restricted_(!simulation), power_(simulation) {}
    bool set_expression(std::string_view);
    bool insert(std::string_view);
    Result calculate();
    void key(const KeyEvent &);
    Status command(std::string_view);
    void render(Framebuffer &);
    std::string json() const;
    bool set_keymap(int, const KeyDefinition &);
    bool set_variable(int, double);
    // UI-owner publication only; Runtime checks catalog identity and job epoch.
    bool set_photo_preview(std::shared_ptr<const JpegPreview>, uint32_t id);
    void clear_photo_preview() {photo_preview_.reset();photo_preview_id_=0;photo_viewing_=false;}
    void set_page(Page p) {
        if (p != Page::Photos) clear_photo_preview();
        page_ = p;
    }
    Page page() const { return page_; }
    const std::string &expression() const { return expr_; }
    const std::string &result() const { return result_; }
    const std::string &message() const { return message_; }
    std::size_t history_count() const { return history_count_; }
    bool degrees() const { return env_.degrees; }
    bool gradian() const { return env_.gradian; }
    const Viewport &viewport() const { return viewport_; }
    bool exact_mode() const { return exact_mode_; }
    bool edit(std::string_view action);
    std::string session() const;
    bool restore_session(std::string_view);
    std::string take_job() { auto s = pending_job_; pending_job_.clear(); return s; }
    void complete_job(const Application &);
    void background_graphs(bool enabled) {async_graph_=enabled;}
};
} // namespace pc
