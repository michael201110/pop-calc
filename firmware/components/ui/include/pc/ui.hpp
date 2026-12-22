#pragma once
#include "pc/advanced.hpp"
#include "pc/calculator.hpp"
#include "pc/display.hpp"
#include "pc/expression.hpp"
#include "pc/graph.hpp"
#include "pc/geometry.hpp"
#include "pc/input.hpp"
#include "pc/power.hpp"
#include "pc/photos.hpp"
#include "pc/jpeg_preview.hpp"
#include "pc/pylite.hpp"
#include <array>
#include <string>
#include <vector>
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
    Table,
    Distribution,
    Spreadsheet,
    Dyna,
    Conic,
    Graph3D,
    Recursion,
    NumIneq,
    Python,
    BaseN,
    Financial,
    Geometry,
    Database,
    ProbSim,
    ECon5,
    ExamMode,
    GetStarted,
    FormatMenu,
    Converter,
    Help,
    Vector,
    CellFormat,
    Tutor
};
struct HistoryEntry {
    std::string expression, result;
};
class Application {
    friend class Runtime;
    Calculator calc_;
#ifdef __EMSCRIPTEN__
    struct Tutor {
        enum View { Menu, Edit, Reply, History } view = Menu;
        struct Turn { std::string question, answer; };
        std::vector<Turn> turns;
        std::string draft, answer, note, context, check;
        int item = 0, mode = 1, scroll = 0, selected = 0;
        bool pending = false;
        unsigned request = 0;
    } tutor_;
    void tutor_key(std::string_view);
    Status tutor_command(std::string_view);
    void render_tutor(Framebuffer &);
#endif
    Environment env_;
    std::string expr_, result_, message_;
    std::size_t cursor_ = 0;
    std::size_t anchor_ = 0, history_selected_ = 0;
    int app_selected_ = 0, precision_ = 12, function_selected_ = 0;
    // Catalog History (Pin): recent inserts and pinned functions (RAM-only).
    static constexpr int kCatalogHistoryMax = 10;
    std::array<int, kCatalogHistoryMax> catalog_history_{};
    int catalog_history_count_ = 0;
    uint32_t catalog_pins_ = 0;
    int catalog_view_ = 0, catalog_history_sel_ = 0;
    void catalog_record_use(int index);
    int catalog_history_at(int slot) const;
    int catalog_history_count() const;
    bool exact_mode_ = false;
    // Host/model simulation only: battery mV (-1 = unavailable) and charging flag.
    int sim_battery_mv_ = -1;
    bool sim_charging_ = false;
    NumberFormat number_format_ = NumberFormat::General;
    Expression ast_;
    std::string ast_source_;
    double evaluation_ms_ = 0;
    std::array<HistoryEntry, 32> history_{};
    std::size_t history_count_ = 0;
    Page page_ = Page::Home;
    bool shift_ = false, alpha_ = false, alpha_locked_ = false, restricted_ = true;
    bool exam_guard_ = false;
    bool exam_requested_ = false;
    bool exam_confirmed_ = false;
    bool exam_armed_ = false;
    bool exam_led_healthy_ = false;
    static constexpr int appearance_setting_ = 16;
    static constexpr int settings_count_ = 18;
    static constexpr int exam_setting_ = 17;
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
    int table_list_ = 0; // 0 = range/custom, 1..26 = statistics list domain
    static constexpr int kTableCustomMax = 64;
    std::vector<double> table_custom_x_{};
    bool table_custom_on_ = false;
    bool table_spec_set_ = false;
    int table_row_limit() const;
    double table_x_value(int effectiveRow) const;
    void table_materialize_rows();
    void cycle_angle(int delta);
    void sync_table_from_viewport();
    std::string tool_output_, tool_conditions_;
    Matrix matrix_{2, 2};
    Matrix matrix_operand_{2,2};
    QuadraticResult equation_result_;
    int solution_selected_=0;
    int matrix_cell_ = 0;
    double frame_ms_ = 0;
    PowerManager power_;
    Board board_;
    Page tools_origin_ = Page::Home;
    int tool_selected_ = 0, tool_field_ = -1, settings_selected_ = 0, variable_selected_ = 0;
    std::array<std::string, 6> tool_fields_{};
    std::string tool_entry_, pending_job_, function_query_, clipboard_;
    bool store_pending_ = false, clear_pending_ = false, trace_mode_ = false, overwrite_ = false;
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
    // CG100-style shell, tabs, popups and extended apps. All bounded POD/std::array
    // state so worker snapshots (Application copy) remain safe and self-contained.
    int app_page_ = 0;
    // Presentation-only coordinates, supplied by Runtime. Selection itself is immediate.
    int launcher_focus_x_ = -1, launcher_focus_y_ = -1;
    Page modal_background_ = Page::Home;
    bool modal_open_ = false;
    int graph_tab_ = 1;              // 0 Function, 1 Graph (Table = Page::Table)
    int graph_type_ = 0;             // legacy linear/inequality template selector
    std::array<uint16_t, 4> graph_colors_{{0x001f, 0xf800, 0x03e0, 0xf81f}};
    // Extended 20-slot mixed Graph & Table editor (types: 0 Y=,1 r=,2 X=,3 Param,
    // 4 Y<,5 Y>,6 Y<=,7 Y>=,8 X<,9 X>,10 X<=,11 X>=).
    std::array<std::string, 16> graph_more_expr_{};
    std::array<bool, 16> graph_more_visible_{};
    std::array<uint8_t, 20> graph_slot_types_{};
    std::array<uint8_t, 20> graph_dom_on_{};
    std::array<double, 20> graph_dom_lo_{}, graph_dom_hi_{};
    std::array<uint8_t, 20> graph_param_var_{}; // 0 = none, 1..26 = A..Z
    std::array<uint8_t, 20> graph_param_count_{};
    std::array<std::array<double, 4>, 20> graph_param_vals_{};
    std::array<uint8_t, 20> graph_styles_{}; // 0 solid, 1 dash, 2 dot, 3 thick
    std::array<uint16_t, 20> graph_color_override_{}; // 0 = default palette
    bool graph_link_ = false;
    int graph_active_window_ = 0; // 0 graph, 1 table in split view
    std::string &graph_expr_ref(int slot);
    const std::string &graph_expr_ref(int slot) const;
    bool graph_visible_at(int slot) const;
    void graph_set_visible(int slot, bool value);
    uint8_t graph_type_at(int slot) const;
    void graph_set_type(int slot, uint8_t type);
    uint16_t graph_color_at(int slot) const;
    bool graph_apply_suffix(int slot, std::string &expression);
    struct GraphSketch {
        uint8_t kind = 0; // 0 point,1 line,2 circle,3 vline,4 hline,5 text
        std::array<double, 4> v{};
        std::string text;
    };
    std::array<GraphSketch, 12> graph_sketches_{};
    int graph_sketch_count_ = 0;
    bool graph_split_ = false;
    int graph_ineq_mode_ = 0; // 0 union, 1 intersection
    std::string graph_solve_result_;
    int home_history_selected_ = -1;
    bool home_history_browse_ = false;
    int format_view_ = 0;            // Auto, Decimal, Mixed, Improper, DMS, ENG, Reverse ENG
    int format_menu_selected_ = 0;
    bool show_option_numbers_ = true;
    bool format_key_menu_ = false;
    int complex_mode_ = 0;           // 0 Real, 1 a+bi, 2 polar
    std::string language_ = "EN";
    std::string country_ = "International";
    int brightness_ = 70, auto_power_off_ = 10, backlight_ = 30, battery_type_ = 0;
    bool dark_theme_ = true;
    std::string capture_format_ = "G4P";
    bool wizard_done_ = false, wizard_active_ = false;
    int wizard_step_ = 0, wizard_selected_ = 0;
    int sheet_tab_ = 0;
    // Equation app: mode 0 Simultaneous, 1 Polynomial, 2 Solver.
    // Tabs: 0 Type, 1 Unknowns/Degree/Setup, 2 Editor (or Solver Result), 3 Result.
    int eq_mode_ = 2, eq_tab_ = 0, eq_selected_ = 0, eq_dim_ = 2;
    char eq_var_ = 'X';
    double eq_lo_ = -10, eq_hi_ = 10, eq_guess_ = 1;
    std::array<double, 42> eq_coeff_{};
    Status solve_equations();
    std::array<double, 3> vct_a_{{1, 0, 0}}, vct_b_{{0, 1, 0}};
    std::string vector_result_;
    int vector_selected_ = 0, vector_field_ = 0;
    // Statistics multi-list + 2-var setup
    int stats_tab_ = 0, stats_list_ = 0, stats_setup_type_ = 0, stats_field_ = 0;
    int stats_row_ = 0;
    int matrix_tab_ = 0;
    int memory_tab_ = 0;
    int storage_selected_ = 0, memory_group_selected_ = 0;
    std::string storage_message_;
    // Bounded virtual storage memory (root/folder file names, kinds, text data).
    struct StoredFile {
        std::string name, kind, content;
    };
    static constexpr int kStorageMaxFiles = 12;
    static constexpr std::size_t kStorageContentBudget = 10000;
    static constexpr std::size_t kStorageFileMax = 6144;
    std::array<StoredFile, kStorageMaxFiles> storage_files_{};
    int storage_count_ = 0;
    bool storage_put(const std::string &name, const std::string &kind, const std::string &content);
    int storage_find(const std::string &name) const;
    bool storage_delete(const std::string &name);
    int storage_used_bytes() const;
    std::string make_backup_payload() const;
    int base_selected_ = 0;
    static constexpr int kStatsListCount = 26;
    static constexpr int kStatsExtraLists = kStatsListCount - 1;
    static constexpr int kStatsListMax = 999;
    static constexpr unsigned kStatsTotalValueBudget = 2048;
    using StatsList = std::vector<double>;
    std::array<std::array<StatsList, kStatsListCount>, 6> stats_files_{};
    int stats_list_file_ = 0, stats_graph_type_ = 0, stats_reg_model_ = 0, stats_graph_setup_ = 0;
    int stats_x_list_ = 0, stats_y_list_ = 1;
    std::array<uint8_t, 3> stats_graph_setups_{{0, 0, 0}};
    std::array<std::array<std::string, kStatsListCount>, 6> stats_subnames_{};
    std::array<std::array<uint8_t, kStatsListCount>, 6> stats_list_colors_{};
    static int stats_page_for_list(int index) { return index < 24 ? index / 6 : 4; }
    static int stats_page_start(int page) { return page <= 0 ? 0 : page >= 4 ? 24 : page * 6; }
    StatsList &stats_list_mut(int listIndex);
    const StatsList &stats_list_ref(int listIndex) const;
    const double *stats_list_data(int listIndex) const;
    unsigned stats_list_size(int listIndex) const;
    double stats_list_value(int listIndex, unsigned row) const;
    unsigned stats_total_values() const;
    bool stats_list_append(int listIndex, double value);
    bool stats_list_set_values(int listIndex, const double *values, unsigned count);
    bool stats_list_clear_index(int listIndex);
    bool stats_list_transfer(int src, int dst, bool move);
    bool stats_list_swap(int a, int b);
    void stats_list_select(int listIndex);
    std::string stats_serialize_lists(int file = -1) const;
    bool stats_deserialize_lists(std::string_view data, int file = -1);
    void stats_switch_file(int file);
    void stats_set_graph_type(int type);
    void stats_select_graph_setup(int setup);
    // Distribution app
    int dist_kind_ = 0, dist_tab_ = 0, dist_selected_ = 0, dist_tail_ = 0;
    std::array<double, 4> dist_params_{{0, 1, 0, 0}};
    double dist_x_ = 0;
    int dist_source_ = 0, dist_first_ = 0; // zero selects scalar input, 1..26 selects a statistics list
    double dist_upper_ = 1;
    Status distribution_page();
    std::string dist_result_;
    // Spreadsheet (sparse A1:Z999 grid, heap-backed and bounded to 4096 populated cells / 16 KiB text)
    struct SheetCell {
        int row = 0, col = 0;
        std::string raw;
        uint16_t style = 0; // fill[3:0] fg[7:4] align[9:8] numfmt[11:10]
    };
    static constexpr int kSheetRows = 999;
    static constexpr int kSheetCols = 26;
    static constexpr int kSheetMaxCells = 4096;
    static constexpr int kSheetClipMaxCells = 128;
    static constexpr std::size_t kSheetTextBudget = 16384;
    std::vector<SheetCell> sheet_cells_{};
    int sheet_cell_count_ = 0;
    int sheet_row_ = 0, sheet_col_ = 0;
    int sheet_sel_r1_ = 0, sheet_sel_c1_ = 0, sheet_sel_r2_ = 0, sheet_sel_c2_ = 0;
    bool sheet_edit_ = false;
    std::string sheet_entry_;
    std::string sheet_name_ = "SHEET";
    std::array<SheetCell, kSheetClipMaxCells> sheet_clip_cells_{};
    int sheet_clip_count_ = 0, sheet_clip_rows_ = 0, sheet_clip_cols_ = 0;
    int sheet_clip_row_ = -1, sheet_clip_col_ = 0;
    bool sheet_show_formula_ = false;
    bool sheet_auto_recalc_ = true;
    bool sheet_cursor_move_ = true;
    int cell_format_row_ = 0;
    int cell_format_fill_ = 0, cell_format_fg_ = 1, cell_format_align_ = 0, cell_format_num_ = 0;
    struct SheetCalcCache {
        int row = 0, col = 0;
        std::string text;
    };
    mutable std::vector<SheetCalcCache> sheet_calc_cache_{};
    std::string sheet_csv_;
    int sheet_find(int row, int col) const;
    std::string sheet_raw_at(int row, int col) const;
    uint16_t sheet_style_at(int row, int col) const;
    std::size_t sheet_text_used() const;
    bool sheet_set_cell(int row, int col, const std::string &raw, uint16_t style);
    bool sheet_set_raw(int row, int col, const std::string &raw);
    bool sheet_set_style(int row, int col, uint16_t style);
    void sheet_clear_all();
    std::string sheet_eval_formula(int row, int col, int depth = 0) const;
    void sheet_recalc_all();
    void sheet_select_cell(int row, int col);
    bool sheet_set_range(int r1, int c1, int r2, int c2);
    std::string sheet_export_csv(char delim) const;
    bool sheet_import_csv(std::string_view csv, char delim);
    std::string sheet_serialize_native() const;
    bool sheet_load_native(std::string_view data);
    std::string sheet_serialize_session() const;
    bool sheet_deserialize_session(std::string_view data);
    std::size_t sheet_session_bytes() const;
    // Dyna Graph
    std::string dyna_expr_ = "A*sin(B*x+C)";
    std::array<double, 3> dyna_coeff_{{1, 1, 0}};
    int dyna_var_ = 1, dyna_tab_ = 0, dyna_selected_ = 0;
    double dyna_start_ = 1, dyna_end_ = 5, dyna_step_ = 0.5, dyna_current_ = 1;
    bool dyna_playing_ = false, dyna_loop_ = true;
    int dyna_speed_ = 1;
    // Conic Graphs
    int conic_type_ = 0, conic_tab_ = 0, conic_selected_ = 0;
    std::array<double, 4> conic_params_{{1, 1, 0, 0}};
    std::string conic_solve_;
    // 3D Graph
    std::string graph3d_expr_ = "sin(x)*cos(y)";
    std::array<double, 3> graph3d_rot_{{0.6, 0.5, 0}};
    int graph3d_tab_ = 1, graph3d_selected_ = 0, graph3d_template_ = 0;
    int graph3d_style_ = 0; // 0 wireframe, 1 shaded, 2 shaded+wire
    int graph3d_light_ = 0; // 0 studio, 1 headlight, 2 directional, 3 ambient, 4 rim
    bool graph3d_shadow_ = true;
    int graph3d_texture_ = 0; // 0 none, 1 checker, 2 stripes, 3 bands, 4 rings
    int graph3d_alpha_ = 100; // opacity percent 10..100
    bool graph3d_self_shadow_ = false; // ray-marched heightfield self-shadowing
    std::array<std::array<double, 6>, 64> graph3d_curve_segments_{};
    int graph3d_curve_count_ = 0;
    bool graph3d_auto_ = false;
    int graph3d_section_axis_ = 0; // 0 none, 1 z, 2 x, 3 y
    double graph3d_section_value_ = 0;
    bool graph3d_trace_on_ = false;
    double graph3d_trace_x_ = 0, graph3d_trace_y_ = 0;
    std::string graph3d_result_;
    // Recursion
    int rec_type_ = 0, rec_tab_ = 0, rec_selected_ = 0, rec_terms_ = 10;
    int rec_graph_mode_ = 0; // 0 points, 1 joined, 2 web/phase
    bool rec_sum_ = false;
    std::array<double, 4> rec_params_{{1, 1, 0, 0}};
    // Numeric inequality
    int ineq_degree_ = 2, ineq_relation_ = 0, ineq_tab_ = 0, ineq_selected_ = 0;
    std::array<double, 5> ineq_coeff_{{1, 0, -1, 0, 0}};
    std::string ineq_result_;
    // Python-lite app
    std::string py_script_ = "print(\"Hello from Python!\")\nx = 0\nfor i in range(5):\n    x += i\nprint(x)\nclear_screen()\nfor i in range(6):\n    draw_circle(96, 192, 18 + i*15, i + 1)\ndraw_string(54, 34, \"PyLite\", 2)";
    std::string py_output_, py_error_;
    std::vector<PyDrawCommand> py_draw_;
    int py_steps_ = 0;
    int py_tab_ = 0;
    // Base-N
    std::string base_entry_ = "0";
    uint32_t base_value_ = 0;
    int base_input_ = 10, base_tab_ = 0;
    std::string base_error_;
    // Financial
    int fin_mode_ = 0, fin_tab_ = 0, fin_selected_ = 0;
    std::array<double, 4> fin_params_{{1000, 5, 10, 12}};
    int fin_solve_field_ = -1, fin_table_page_ = 0;
    double fin_target_ = 0;
    std::string fin_result_;
    // Geometry
    int geom_shape_ = 0, geom_selected_ = 0;
    bool geom_measure_ = true;
    GeometryScene geom_scene_{};
    std::string geom_message_;
    double geom_cursor_x_ = 0, geom_cursor_y_ = 0;
    int geom_bg_mode_ = 0; // 0 grid, 1 off/blank, 2 image, 3 image + grid
    int geom_bg_tone_ = 0; // 0 light, 1 medium, 2 dark
    int geom_bg_w_ = 0, geom_bg_h_ = 0;
    std::array<uint8_t, 32 * 32> geom_bg_pixels_{};
    std::string geom_bg_name_;
    std::array<double, 4> geom_bg_crop_{{0, 0, 1, 1}}; // x0,y0,x1,y1 normalized
    int geom_bg_rot_ = 0; // quarter-turns clockwise 0..3
    double geom_bg_angle_ = 0; // additional arbitrary clockwise angle degrees (-360..360)
    double geom_bg_scale_x_ = 1, geom_bg_scale_y_ = 1; // independent zoom factors (0.125..8)
    double geom_bg_shear_x_ = 0, geom_bg_shear_y_ = 0; // shears (-1..1, det >= 0.25)
    double geom_bg_pan_x_ = 0, geom_bg_pan_y_ = 0; // normalized pan offsets (-1..1)
    bool geom_bg_flip_h_ = false, geom_bg_flip_v_ = false;
    bool geom_slider_on_ = false;
    double geom_slider_min_ = 0, geom_slider_max_ = 10, geom_slider_value_ = 0, geom_slider_step_ = 1;
    bool geom_anim_active_ = false;
    bool geom_anim_paused_ = false, geom_anim_loop_ = false;
    int geom_anim_speed_ = 1;
    int geom_anim_shape_ = -1, geom_anim_steps_ = 0, geom_anim_frame_ = 0;
    double geom_anim_dx_ = 0, geom_anim_dy_ = 0;
    static constexpr int kGeomTrackMax = 4;
    static constexpr int kGeomTrackKeys = 3;
    struct GeomKeyframe { int frame = 0; double dx = 0, dy = 0; };
    struct GeomAnimTrack {
        int shape = -1, keyCount = 0;
        std::array<GeomKeyframe, kGeomTrackKeys> keys{};
        double curDx = 0, curDy = 0;
        int easing = 0; // 0 linear, 1 ease-in, 2 ease-out, 3 ease-in-out, 4 step/hold
    };
    std::array<GeomAnimTrack, kGeomTrackMax> geom_tracks_{};
    int geom_track_count_ = 0, geom_track_sel_ = 0;
    void geom_timeline_reset();
    void geom_timeline_sync_legacy();
    void geom_track_eval(const GeomAnimTrack &track, int frame, double &dx, double &dy) const;
    bool geom_timeline_apply(int target);
    unsigned geom_measure_icon_mask() const;
    std::string geom_label_display(const GeoShape &shape) const;
    bool geom_import_background(std::string_view text);
    std::array<GeometryScene, 4> geom_undo_{};
    std::array<int, 4> geom_undo_sel_{};
    int geom_undo_count_ = 0;
    std::array<GeometryScene, 2> geom_redo_{};
    std::array<int, 2> geom_redo_sel_{};
    int geom_redo_count_ = 0;
    void geom_record_undo(const GeometryScene &prev, int prevSel);
    bool geom_undo_step();
    bool geom_redo_step();
    // Database
    int db_tab_ = 0, db_z_ = 1, db_selected_ = 0, db_const_sel_ = 0, db_scroll_ = 0, db_zoom_ = 0;
    bool db_bracket_ = true;
    std::string db_message_, db_search_, db_category_, db_series_;
    static constexpr int kDbMaxOverrides = 8;
    static constexpr int kDbDrawerMax = 12;
    struct DbOverride {
        int index = -1;
        double value = 0;
    };
    std::array<DbOverride, kDbMaxOverrides> db_weight_overrides_{}, db_const_overrides_{};
    int db_weight_override_count_ = 0, db_const_override_count_ = 0;
    std::array<int, kDbDrawerMax> db_drawer_{};
    int db_drawer_count_ = 0, db_drawer_sel_ = 0;
    double db_element_mass(int z) const;
    double db_constant_value(int index) const;
    bool db_set_element_mass(int z, double value);
    bool db_set_constant_value(int index, double value);
    void db_reset_element_mass(int z);
    void db_reset_constant_value(int index);
    bool db_drawer_contains(int item) const;
    bool db_drawer_add(int item);
    bool db_drawer_remove(int item);
    // Probability simulator
    int prob_type_ = 0, prob_tab_ = 0, prob_selected_ = 0, prob_trials_ = 20;
    std::array<double, 3> prob_params_{{0.5, 6, 10}};
    std::array<int, 12> prob_counts_{};
    std::string prob_message_;
    uint32_t rng_state_ = 0x12345678u, prob_seed_ = 0x12345678u;
    int prob_refresh_ = 1;
    // E-CON5 simulated data logger UI
    int econ_tab_ = 0, econ_mode_ = 0, econ_selected_ = 0, econ_count_ = 24;
    std::array<double, 48> econ_data_{};
    int econ_samples_ = 0;
    std::string econ_message_;
    // Exam Mode app
    int exam_mode_selected_ = 0;
    std::string exam_mode_ = "IB";
    // Unit converter
    int unit_tab_ = 0, unit_cat_ = 0, unit_from_ = 0, unit_to_ = 1, unit_field_ = 0;
    std::string unit_entry_ = "1";
    std::string unit_result_;
    int help_selected_ = 0;
    std::array<std::string, 26> exact_variables_{};
    struct EditState { std::string source; std::size_t cursor = 0, anchor = 0; };
    std::array<EditState, 16> undo_{}, redo_{};
    unsigned undo_count_ = 0, redo_count_ = 0;
    // Wall-clock animation scheduling (Dyna, 3D Graph, Geometry timeline).
    bool realtime_clock_init_ = false;
    uint64_t realtime_last_ms_ = 0;
    uint32_t realtime_accum_ms_ = 0;
    uint32_t realtime_ticks_ = 0;
    void remember_edit();
    bool context_key(const std::string &);
    void render_context(Framebuffer &);
    void render_overhauled(Framebuffer &, bool standby_frame=false);
    void render_scene(Framebuffer &, bool modal = false);
    void render_modal(Framebuffer &);
    void render_extra_page(Framebuffer &);
    void render_vector(Framebuffer &);
    void render_graph_panel(Framebuffer &, int x0, int y0, int w, int h, bool compact);
    void render_table_panel(Framebuffer &, int x0, int y0, int w, int h, bool compact);
    bool extra_key(const std::string &a, bool repeat, bool selecting);
    Status extra_command(std::string_view cmd);
    bool exam_page_blocked(Page p) const;
    std::string formatted_result() const;
    void open_modal(Page p);
    int option_digit_selected(int digit);
    Result evaluate(std::string_view) const;
    std::string sheet_formula_display(int row, int col, int depth = 0) const;
    std::string exact_source(std::string_view) const;
    void store_answer(int);

  public:
    explicit Application(bool simulation = false) : restricted_(!simulation), power_(simulation) {
        geo_template(geom_scene_, 0);
    }
    bool set_expression(std::string_view);
    bool insert(std::string_view);
    Result calculate();
    void key(const KeyEvent &);
    Status command(std::string_view);
    // Multimedia/animation clock, called by the runtime owner with monotonic ms.
    void advance_time(uint64_t now_ms);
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
const char *graph_type_label(int type);
int tool_count_for(Page p);
const char* tool_label_for(Page p, int index);
const char* tool_prompt_for(Page p, int index, int field);
const char* page_name(Page p);
const char* title_name(Page p);
} // namespace pc
