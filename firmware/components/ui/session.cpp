#include "pc/ui.hpp"
#include "pc/catalog_data.hpp"
#include "pc/database_data.hpp"
#include <cmath>
#include <memory>
#include <new>
#include "pc/fast_stream.hpp"
namespace pc {
namespace {
bool session_valid_name(std::string_view raw) {
    if(raw.empty()||raw.size()>32||raw.front()=='/'||raw.back()=='/')return false;
    if(raw.find("..")!=std::string_view::npos||raw.find("//")!=std::string_view::npos)return false;
    for(unsigned char c:raw) {
        if(c<32||c>126||c=='\\'||c==':'||c=='*'||c=='?'||c=='"'||c=='<'||c=='>'||c=='|')return false;
    }
    return true;
}
}
std::string Application::session() const {
    if(restricted_)return {};
    FastOut out;
    std::string bgHex;
    if(geom_bg_w_>0&&geom_bg_h_>0) {
        static const char hx[]="0123456789abcdef";
        bgHex.reserve(static_cast<std::size_t>(geom_bg_w_*geom_bg_h_*2));
        for(int y=0;y<geom_bg_h_;++y)
            for(int x=0;x<geom_bg_w_;++x) {
                const unsigned v=geom_bg_pixels_[static_cast<std::size_t>(y*32+x)];
                bgHex.push_back(hx[(v>>4)&15]);
                bgHex.push_back(hx[v&15]);
            }
    }
    out<<"SESSION 21 "<<(env_.gradian?2:env_.degrees?1:0)<<' '<<int(number_format_)<<' '<<precision_<<' '<<exact_mode_<<' '<<setprecision(17)<<env_.ans<<'\n';
    for(int i=0;i<26;++i)out<<env_.variables[i]<<' '<<quoted(exact_variables_[i])<<'\n';
    out<<history_count_<<'\n';
    for(std::size_t i=0;i<history_count_;++i)out<<quoted(history_[i].expression)<<' '<<quoted(history_[i].result)<<'\n';
    for(int i=0;i<4;++i)out<<quoted(functions_[i])<<' '<<visible_[i]<<'\n';
    out<<viewport_.xmin<<' '<<viewport_.xmax<<' '<<viewport_.ymin<<' '<<viewport_.ymax<<' '<<grid_<<'\n';
    for(auto &key:keymap_)out<<quoted(key.action)<<' '<<quoted(key.shifted)<<' '<<quoted(key.alpha)<<'\n';
    // v2: CG100-style shell settings and bounded app preferences.
    out<<format_view_<<' '<<format_key_menu_<<' '<<show_option_numbers_<<' '<<complex_mode_<<' '
       <<quoted(language_)<<' '<<quoted(country_)<<' '<<brightness_<<' '<<auto_power_off_<<' '
       <<backlight_<<' '<<battery_type_<<' '<<wizard_done_<<' '<<graph_type_<<' '<<eq_mode_<<' '<<eq_tab_<<' '
       <<stats_setup_type_<<' '<<stats_list_<<' '<<sheet_tab_<<' '<<geom_shape_<<' '<<db_z_<<' '<<fin_mode_<<' '
       <<prob_type_<<' '<<prob_trials_<<' '<<econ_mode_<<' '<<econ_count_<<' '<<exam_mode_selected_<<' '
       <<quoted(exam_mode_)<<' '<<quoted(dyna_expr_)<<' '<<quoted(graph3d_expr_)<<' '
       <<quoted(py_script_)<<' '<<quoted(vector_result_)<<'\n';
    // v3+: conic/recursion view state and bounded storage memory; v9 compact S4 sheet payload.
    out<<quoted(sheet_name_)<<' '<<conic_solve_.size()<<' '<<quoted(conic_solve_)<<' '
       <<rec_graph_mode_<<' '<<int(rec_sum_)<<' '<<memory_tab_<<' '<<storage_selected_<<' '
       <<memory_group_selected_<<' '<<storage_count_<<' '<<quoted(sheet_serialize_session());
    out<<' '<<conic_type_<<' '<<conic_tab_<<' '<<conic_selected_;
    for(double v:conic_params_)out<<' '<<v;
    out<<' '<<rec_type_<<' '<<rec_tab_<<' '<<rec_selected_<<' '<<rec_terms_
       <<' '<<rec_graph_mode_<<' '<<int(rec_sum_);
    for(double v:rec_params_)out<<' '<<v;
    out<<'\n';
    for(int i=0;i<storage_count_;++i)
        out<<quoted(storage_files_[i].name)<<' '<<quoted(storage_files_[i].kind)<<' '
           <<quoted(storage_files_[i].content)<<'\n';
    out<<quoted(geo_serialize(geom_scene_))<<'\n';
    // v4: statistics list files, sub-names/colours, Graph1-3 setups and sheet view mode.
    out<<stats_list_file_<<' '<<stats_graph_type_<<' '<<stats_graph_setup_<<' '
       <<int(stats_graph_setups_[0])<<' '<<int(stats_graph_setups_[1])<<' '<<int(stats_graph_setups_[2])<<' '
       <<(sheet_show_formula_?1:0)<<'\n';
    for(int i=0;i<6;++i) {
        const std::string data=stats_serialize_lists(i);
        out<<quoted(data)<<' ';
        for(int j=0;j<kStatsListCount;++j)
            out<<quoted(stats_subnames_[i][j])<<' '<<int(stats_list_colors_[i][j])<<' ';
        out<<'\n';
    }
    out<<graph3d_template_<<' '<<graph3d_rot_[0]<<' '<<graph3d_rot_[1]<<' '<<(graph3d_auto_?1:0)<<' '
       <<graph3d_section_axis_<<' '<<graph3d_section_value_<<' '<<(graph3d_trace_on_?1:0)<<' '
       <<graph3d_trace_x_<<' '<<graph3d_trace_y_<<' '<<quoted(graph3d_result_)<<' '
       <<geom_cursor_x_<<' '<<geom_cursor_y_<<' '<<stats_x_list_<<' '<<stats_y_list_<<' '
       <<(geom_slider_on_?1:0)<<' '<<geom_slider_min_<<' '<<geom_slider_max_<<' '
       <<geom_slider_value_<<' '<<geom_slider_step_<<' '
       <<(geom_anim_active_?1:0)<<' '<<geom_anim_shape_<<' '<<geom_anim_steps_<<' '
       <<geom_anim_frame_<<' '<<geom_anim_dx_<<' '<<geom_anim_dy_<<' '
       <<geom_bg_mode_<<' '<<geom_bg_tone_<<' '<<geom_bg_w_<<' '<<geom_bg_h_<<' '
       <<quoted(geom_bg_name_)<<' '<<quoted(bgHex)<<'\n';
    out<<graph3d_style_<<' '<<graph3d_curve_count_;
    if(graph3d_curve_count_>0) {
        out<<setprecision(8);
        for(int i=0;i<graph3d_curve_count_;++i)
            for(int k=0;k<6;++k) out<<' '<<graph3d_curve_segments_[static_cast<std::size_t>(i)][static_cast<std::size_t>(k)];
    }
    out<<' '<<(geom_anim_paused_?1:0)<<' '<<(geom_anim_loop_?1:0)<<' '<<geom_anim_speed_;
    out<<' '<<graph3d_light_<<' '<<(graph3d_shadow_?1:0);
    out<<' '<<(dyna_playing_?1:0)<<' '<<(dyna_loop_?1:0)<<' '<<dyna_speed_
       <<' '<<dyna_coeff_[0]<<' '<<dyna_coeff_[1]<<' '<<dyna_coeff_[2]
       <<' '<<dyna_start_<<' '<<dyna_end_<<' '<<dyna_step_<<' '<<dyna_current_<<' '<<dyna_var_<<' '<<dyna_tab_;
    out<<' '<<fin_params_[0]<<' '<<fin_params_[1]<<' '<<fin_params_[2]<<' '<<fin_params_[3]
       <<' '<<fin_solve_field_<<' '<<fin_target_<<' '<<fin_table_page_<<' '<<fin_tab_<<' '<<fin_selected_;
    out<<' '<<prob_params_[0]<<' '<<prob_params_[1]<<' '<<prob_params_[2]<<' '<<prob_seed_
       <<' '<<prob_refresh_<<' '<<rng_state_<<' '<<prob_tab_<<' '<<prob_selected_;
    out<<' '<<quoted(db_search_)<<' '<<db_tab_<<' '<<db_const_sel_<<' '<<db_drawer_sel_
       <<' '<<db_weight_override_count_;
    for(int i=0;i<db_weight_override_count_;++i)
        out<<' '<<db_weight_overrides_[static_cast<std::size_t>(i)].index<<' '
           <<db_weight_overrides_[static_cast<std::size_t>(i)].value;
    out<<' '<<db_const_override_count_;
    for(int i=0;i<db_const_override_count_;++i)
        out<<' '<<db_const_overrides_[static_cast<std::size_t>(i)].index<<' '
           <<db_const_overrides_[static_cast<std::size_t>(i)].value;
    out<<' '<<db_drawer_count_;
    for(int i=0;i<db_drawer_count_;++i) out<<' '<<db_drawer_[static_cast<std::size_t>(i)];
    out<<' '<<geom_bg_crop_[0]<<' '<<geom_bg_crop_[1]<<' '<<geom_bg_crop_[2]<<' '<<geom_bg_crop_[3]
       <<' '<<geom_bg_rot_<<' '<<(geom_bg_flip_h_?1:0)<<' '<<(geom_bg_flip_v_?1:0)
       <<' '<<geom_track_count_<<' '<<geom_track_sel_;
    for(int i=0;i<geom_track_count_;++i) {
        const auto &t=geom_tracks_[static_cast<std::size_t>(i)];
        out<<' '<<t.shape<<' '<<t.keyCount<<' '<<t.curDx<<' '<<t.curDy;
        for(int k=0;k<t.keyCount;++k)
            out<<' '<<t.keys[static_cast<std::size_t>(k)].frame<<' '
               <<t.keys[static_cast<std::size_t>(k)].dx<<' '<<t.keys[static_cast<std::size_t>(k)].dy;
    }
    out<<' '<<geom_bg_angle_<<' '<<geom_bg_scale_x_<<' '<<geom_bg_scale_y_<<' '
       <<geom_bg_shear_x_<<' '<<geom_bg_shear_y_<<' '<<geom_bg_pan_x_<<' '<<geom_bg_pan_y_
       <<' '<<graph3d_texture_<<' '<<graph3d_alpha_<<' '<<(graph3d_self_shadow_?1:0);
    for(int i=0;i<geom_track_count_;++i) out<<' '<<geom_tracks_[static_cast<std::size_t>(i)].easing;
    // v20: extended Graph slots/sketches, table rows, sheet flags, Database filter/series, Catalog history.
    out<<' '<<graph_tab_;
    for(int i=0;i<16;++i) out<<' '<<quoted(graph_more_expr_[static_cast<std::size_t>(i)])
                             <<' '<<(graph_more_visible_[static_cast<std::size_t>(i)]?1:0);
    for(int i=0;i<20;++i) {
        const std::size_t s=static_cast<std::size_t>(i);
        out<<' '<<int(graph_slot_types_[s])<<' '<<int(graph_styles_[s])<<' '<<unsigned(graph_color_override_[s])
           <<' '<<int(graph_dom_on_[s])<<' '<<graph_dom_lo_[s]<<' '<<graph_dom_hi_[s]
           <<' '<<int(graph_param_var_[s])<<' '<<int(graph_param_count_[s]);
        for(int k=0;k<4;++k) out<<' '<<graph_param_vals_[s][static_cast<std::size_t>(k)];
    }
    out<<' '<<(graph_split_?1:0)<<' '<<graph_ineq_mode_<<' '<<(graph_link_?1:0)<<' '<<graph_active_window_;
    out<<' '<<graph_sketch_count_;
    for(int i=0;i<graph_sketch_count_;++i) {
        const auto &sk=graph_sketches_[static_cast<std::size_t>(i)];
        out<<' '<<int(sk.kind);
        for(int k=0;k<4;++k) out<<' '<<sk.v[static_cast<std::size_t>(k)];
        out<<' '<<quoted(sk.text);
    }
    out<<' '<<quoted(graph_solve_result_);
    out<<' '<<table_list_<<' '<<(table_spec_set_?1:0)<<' '<<(table_custom_on_?1:0)<<' '<<int(table_custom_x_.size());
    for(double v:table_custom_x_) out<<' '<<v;
    out<<' '<<(sheet_auto_recalc_?1:0)<<' '<<(sheet_cursor_move_?1:0);
    out<<' '<<quoted(db_category_)<<' '<<quoted(db_series_);
    out<<' '<<catalog_view_<<' '<<catalog_history_sel_<<' '<<catalog_history_count_<<' '<<catalog_pins_;
    for(int i=0;i<catalog_history_count_;++i) out<<' '<<catalog_history_[static_cast<std::size_t>(i)];
    out<<' '<<(dark_theme_?1:0)<<'\n';
    return out.str();
}
bool Application::restore_session(std::string_view bytes) {
    if(restricted_ || bytes.size()>32000)return false;
    // Validate a complete candidate before changing live state. Never restore policy flags.
    std::unique_ptr<Application> next(new(std::nothrow) Application(*this));
    if(!next)return false;
    auto &n=*next;FastIn in{std::string(bytes)};std::string magic,tail;
    int version,degrees,format,exact;
    if(!(in>>magic>>version>>degrees>>format>>n.precision_>>exact>>n.env_.ans) || magic!="SESSION" || (version<1||version>21) || degrees<0 || degrees>2 || exact<0 || exact>1 || format<0 || format>2 || n.precision_<1 || n.precision_>17 || !std::isfinite(n.env_.ans))return false;
    n.env_.degrees=degrees==1;n.env_.gradian=degrees==2;n.number_format_=NumberFormat(format);n.exact_mode_=exact;
    for(int i=0;i<26;++i) {
        if(!(in>>n.env_.variables[i]>>quoted(n.exact_variables_[i])) || !std::isfinite(n.env_.variables[i]) || n.exact_variables_[i].size()>256)return false;
        if(!n.exact_variables_[i].empty()) {
            Expression e;if(!e.parse(n.exact_variables_[i]))return false;
            auto r=evaluate_exact(e);
            auto value=calc_.evaluate(n.exact_variables_[i]);
            if(!r.supported || r.text!=n.exact_variables_[i] || !value || value.value!=n.env_.variables[i])return false;
        }
    }
    if(!(in>>n.history_count_) || n.history_count_>32)return false;
    n.history_={};
    for(std::size_t i=0;i<n.history_count_;++i) {
        if(!(in>>quoted(n.history_[i].expression)>>quoted(n.history_[i].result)) || n.history_[i].expression.size()>256 || n.history_[i].result.size()>512)return false;
    }
    for(int i=0;i<4;++i) {
        int visible;
        if(!(in>>quoted(n.functions_[i])>>visible) || n.functions_[i].size()>256 || visible<0 || visible>1)return false;
        n.visible_[i]=visible;
    }
    int grid;
    if(!(in>>n.viewport_.xmin>>n.viewport_.xmax>>n.viewport_.ymin>>n.viewport_.ymax>>grid) || grid<0 || grid>1)return false;
    auto v=n.viewport_;
    if(!std::isfinite(v.xmin)||!std::isfinite(v.xmax)||!std::isfinite(v.ymin)||!std::isfinite(v.ymax)||v.xmin>=v.xmax||v.ymin>=v.ymax||v.xmax-v.xmin>1e6||v.ymax-v.ymin>1e6||std::abs(v.xmin)>1e9||std::abs(v.xmax)>1e9||std::abs(v.ymin)>1e9||std::abs(v.ymax)>1e9)return false;
    n.grid_=grid;
    // Migrate pre-CG100 factory keymaps to the compiled layout; keep genuinely custom maps.
    std::array<KeyDefinition, 49> restored_keys{};
    uint32_t key_hash = 2166136261u;
    for (int i = 0; i < 49; ++i) {
        if (!(in >> quoted(restored_keys[static_cast<std::size_t>(i)].action)
                 >> quoted(restored_keys[static_cast<std::size_t>(i)].shifted)
                 >> quoted(restored_keys[static_cast<std::size_t>(i)].alpha))) return false;
        for (const std::string *field : {&restored_keys[static_cast<std::size_t>(i)].action,
                                         &restored_keys[static_cast<std::size_t>(i)].shifted,
                                         &restored_keys[static_cast<std::size_t>(i)].alpha}) {
            for (unsigned char ch : *field) { key_hash ^= ch; key_hash *= 16777619u; }
            key_hash ^= 0x1fu; key_hash *= 16777619u;
        }
        key_hash ^= 0x1eu; key_hash *= 16777619u;
    }
    if (key_hash == 0x909cfed9u) {
        n.keymap_ = default_keymap();
    } else {
        for (int i = 0; i < 49; ++i)
            if (!n.set_keymap(i, restored_keys[static_cast<std::size_t>(i)])) return false;
    }
    if(version>=2) {
        if(!(in>>n.format_view_>>n.format_key_menu_>>n.show_option_numbers_>>n.complex_mode_
                >>quoted(n.language_)>>quoted(n.country_)
                >>n.brightness_>>n.auto_power_off_>>n.backlight_>>n.battery_type_
                >>n.wizard_done_>>n.graph_type_>>n.eq_mode_>>n.eq_tab_
                >>n.stats_setup_type_>>n.stats_list_>>n.sheet_tab_>>n.geom_shape_>>n.db_z_>>n.fin_mode_
                >>n.prob_type_>>n.prob_trials_>>n.econ_mode_>>n.econ_count_>>n.exam_mode_selected_
                >>quoted(n.exam_mode_)>>quoted(n.dyna_expr_)>>quoted(n.graph3d_expr_)
                >>quoted(n.py_script_)>>quoted(n.vector_result_))) return false;
        if(n.format_view_<0||n.format_view_>6||n.complex_mode_<0||n.complex_mode_>2||n.language_.size()>8||n.country_.size()>32||
           n.brightness_<10||n.brightness_>100||(n.auto_power_off_!=10&&n.auto_power_off_!=60)||
           (n.backlight_!=30&&n.backlight_!=60&&n.backlight_!=180)||n.battery_type_<0||n.battery_type_>1||
           n.eq_mode_<0||n.eq_mode_>2||n.eq_tab_<0||n.eq_tab_>3||n.stats_setup_type_<0||n.stats_setup_type_>1||
           n.stats_list_<0||n.stats_list_>(version>=6?kStatsListCount-1:5)||n.sheet_tab_<0||n.sheet_tab_>1||n.geom_shape_<0||n.geom_shape_>3||
           n.db_z_<1||n.db_z_>118||n.fin_mode_<0||n.fin_mode_>8||n.prob_type_<0||n.prob_type_>5||
           n.prob_trials_<1||n.prob_trials_>999||n.econ_mode_<0||n.econ_mode_>2||n.econ_count_<8||n.econ_count_>48||
           n.exam_mode_selected_<0||n.exam_mode_selected_>4||n.exam_mode_.size()>24||n.dyna_expr_.size()>128||
           n.graph3d_expr_.size()>256||n.py_script_.size()>8192||n.vector_result_.size()>256) return false;
    }
    n.sheet_clear_all();
    n.sheet_select_cell(0,0);
    n.sheet_name_="SHEET";
    n.sheet_csv_.clear();
    n.sheet_clip_count_=0;
    n.sheet_clip_rows_=0;
    n.sheet_clip_cols_=0;
    n.sheet_clip_row_=-1;
    n.sheet_clip_col_=0;
    n.sheet_edit_=false;
    n.sheet_entry_.clear();
    n.sheet_show_formula_=false;
    for(auto &file:n.stats_files_)
        for(auto &list:file) StatsList().swap(list);
    n.stats_row_=0;
    n.stats_list_file_=0;
    n.stats_graph_type_=0;
    n.stats_graph_setup_=0;
    n.stats_x_list_=0;
    n.stats_y_list_=1;
    n.stats_graph_setups_={0,0,0};
    n.stats_subnames_.fill({});
    n.stats_list_colors_.fill({});
    n.conic_solve_.clear();
    n.rec_graph_mode_=0;
    n.rec_sum_=false;
    n.storage_files_.fill({});
    n.storage_count_=0;
    n.storage_selected_=0;
    n.memory_group_selected_=0;
    n.storage_message_.clear();
    n.geom_message_.clear();
    n.geom_selected_=0;
    n.geom_cursor_x_=0; n.geom_cursor_y_=0;
    n.geom_bg_mode_=0; n.geom_bg_tone_=0;
    n.geom_bg_w_=0; n.geom_bg_h_=0;
    n.geom_bg_pixels_.fill(0);
    n.geom_bg_name_.clear();
    n.geom_bg_crop_={0,0,1,1}; n.geom_bg_rot_=0;
    n.geom_bg_angle_=0; n.geom_bg_scale_x_=1; n.geom_bg_scale_y_=1;
    n.geom_bg_shear_x_=0; n.geom_bg_shear_y_=0; n.geom_bg_pan_x_=0; n.geom_bg_pan_y_=0;
    n.geom_bg_flip_h_=false; n.geom_bg_flip_v_=false;
    n.geom_slider_on_=false;
    n.geom_slider_min_=0; n.geom_slider_max_=10; n.geom_slider_value_=0; n.geom_slider_step_=1;
    n.geom_timeline_reset();
    n.geom_undo_count_=0; n.geom_redo_count_=0;
    n.graph3d_template_=0; n.graph3d_rot_={0.6,0.5,0};
    n.graph3d_auto_=false;
    n.graph3d_section_axis_=0; n.graph3d_section_value_=0;
    n.graph3d_trace_on_=false; n.graph3d_trace_x_=0; n.graph3d_trace_y_=0;
    n.graph3d_result_.clear();
    n.graph3d_style_=0;
    n.graph3d_light_=0;
    n.graph3d_shadow_=true;
    n.graph3d_texture_=0;
    n.graph3d_alpha_=100;
    n.graph3d_self_shadow_=false;
    n.graph3d_curve_count_=0;
    n.graph3d_curve_segments_.fill({});
    n.dyna_playing_=false; n.dyna_loop_=true; n.dyna_speed_=1;
    n.dyna_coeff_={1,1,0}; n.dyna_start_=1; n.dyna_end_=5; n.dyna_step_=0.5;
    n.dyna_current_=1; n.dyna_var_=1; n.dyna_tab_=0; n.dyna_selected_=0;
    n.fin_tab_=0; n.fin_selected_=0;
    n.fin_params_={1000,5,10,12}; n.fin_solve_field_=-1; n.fin_target_=0; n.fin_table_page_=0;
    n.fin_result_.clear();
    n.prob_tab_=0; n.prob_selected_=0;
    n.prob_params_={0.5,6,10}; n.prob_seed_=0x12345678u; n.rng_state_=0x12345678u;
    n.prob_refresh_=1; n.prob_counts_.fill(0); n.prob_message_.clear();
    n.db_search_.clear(); n.db_tab_=0; n.db_const_sel_=0; n.db_drawer_sel_=0;
    n.db_selected_=0; n.db_scroll_=0;
    n.db_weight_override_count_=0; n.db_const_override_count_=0; n.db_drawer_count_=0;
    n.db_weight_overrides_.fill(DbOverride{}); n.db_const_overrides_.fill(DbOverride{});
    n.db_drawer_.fill(0);
    if(version<2) n.geom_shape_=0;
    geo_template(n.geom_scene_, n.geom_shape_);
    if(version>=3) {
        std::size_t conicSize=0;
        if(!(in>>quoted(n.sheet_name_)>>conicSize>>quoted(n.conic_solve_)>>
                n.rec_graph_mode_>>n.rec_sum_>>n.memory_tab_>>n.storage_selected_>>
                n.memory_group_selected_>>n.storage_count_)) return false;
        if(!session_valid_name(n.sheet_name_)||conicSize>2048||n.conic_solve_.size()>2048||
           n.rec_graph_mode_<0||n.rec_graph_mode_>2||n.memory_tab_<0||n.memory_tab_>2||
           n.storage_selected_<0||n.storage_selected_>kStorageMaxFiles-1||
           n.memory_group_selected_<0||n.memory_group_selected_>15||
           n.storage_count_<0||n.storage_count_>kStorageMaxFiles) return false;
        if(version>=9) {
            std::string sheetPayload;
            if(!(in>>quoted(sheetPayload))||sheetPayload.size()>30000||
               !n.sheet_deserialize_session(sheetPayload)) return false;
        } else if(version>=5) {
            int sheetCellCount=0;
            if(!(in>>sheetCellCount)||sheetCellCount<0||sheetCellCount>kSheetMaxCells) return false;
            for(int i=0;i<sheetCellCount;++i) {
                int r=0,c=0,st=0; std::string raw;
                if(!(in>>r>>c>>quoted(raw)>>st)||r<0||r>=kSheetRows||c<0||c>=kSheetCols||
                   raw.size()>128||st<0||st>4095||(raw.empty()&&st==0)) return false;
                if(n.sheet_find(r,c)>=0) return false;
                if(!n.sheet_set_cell(r,c,raw,static_cast<uint16_t>(st))) return false;
            }
        } else {
            // Legacy v3/v4 dense 12x8 sheet layout: 96 style words followed by non-empty raw cells.
            std::array<uint16_t,96> legacyStyles{};
            for(int i=0;i<96;++i) {
                int style=0;
                if(!(in>>style)||style<0||style>4095) return false;
                legacyStyles[static_cast<std::size_t>(i)]=static_cast<uint16_t>(style);
            }
            int sheetCellCount=0;
            if(!(in>>sheetCellCount)||sheetCellCount<0||sheetCellCount>96) return false;
            for(int i=0;i<sheetCellCount;++i) {
                int r=0,c=0; std::string raw;
                if(!(in>>r>>c>>quoted(raw))||r<0||r>=12||c<0||c>=8||raw.empty()||raw.size()>128) return false;
                if(n.sheet_find(r,c)>=0) return false;
                if(!n.sheet_set_cell(r,c,raw,legacyStyles[static_cast<std::size_t>(r*8+c)])) return false;
            }
            for(int idx=0;idx<96;++idx) {
                if(legacyStyles[static_cast<std::size_t>(idx)]==0) continue;
                const int r=idx/8,c=idx%8;
                if(n.sheet_find(r,c)<0 && !n.sheet_set_cell(r,c,"",legacyStyles[static_cast<std::size_t>(idx)]))
                    return false;
            }
        }
        if(!(in>>n.conic_type_>>n.conic_tab_>>n.conic_selected_)||n.conic_type_<0||n.conic_type_>3||
           n.conic_tab_<0||n.conic_tab_>2||n.conic_selected_<0||n.conic_selected_>4) return false;
        for(double &v:n.conic_params_)if(!(in>>v)||!std::isfinite(v))return false;
        if(!(in>>n.rec_type_>>n.rec_tab_>>n.rec_selected_>>n.rec_terms_>>n.rec_graph_mode_>>n.rec_sum_)||
           n.rec_type_<0||n.rec_type_>3||n.rec_tab_<0||n.rec_tab_>2||n.rec_selected_<0||n.rec_selected_>10||
           n.rec_terms_<1||n.rec_terms_>256||n.rec_graph_mode_<0||n.rec_graph_mode_>2) return false;
        for(double &v:n.rec_params_)if(!(in>>v)||!std::isfinite(v))return false;
        std::size_t total=0;
        for(int i=0;i<n.storage_count_;++i) {
            auto &f=n.storage_files_[static_cast<std::size_t>(i)];
            if(!(in>>quoted(f.name)>>quoted(f.kind)>>quoted(f.content))) return false;
            if(!session_valid_name(f.name)||f.name.size()>32||f.kind.empty()||f.kind.size()>8||
               f.content.size()>kStorageFileMax) return false;
            for(int j=0;j<i;++j) if(n.storage_files_[static_cast<std::size_t>(j)].name==f.name) return false;
            total+=f.content.size();
            if(total>kStorageContentBudget) return false;
        }
        if(n.storage_count_&&n.storage_selected_>=n.storage_count_) n.storage_selected_=n.storage_count_-1;
        std::string geoData;
        if(!(in>>quoted(geoData))||geoData.size()>6144||!geo_deserialize(geoData,n.geom_scene_)) return false;
    }
    if(version>=4) {
        int s0=0,s1=0,s2=0,showFormula=0;
        if(!(in>>n.stats_list_file_>>n.stats_graph_type_>>n.stats_graph_setup_>>s0>>s1>>s2>>showFormula)) return false;
        if(n.stats_list_file_<0||n.stats_list_file_>5||n.stats_graph_type_<0||n.stats_graph_type_>8||
           n.stats_graph_setup_<0||n.stats_graph_setup_>2||s0<0||s0>8||s1<0||s1>8||s2<0||s2>8||
           (showFormula!=0&&showFormula!=1)) return false;
        n.stats_graph_setups_={static_cast<uint8_t>(s0),static_cast<uint8_t>(s1),static_cast<uint8_t>(s2)};
        n.sheet_show_formula_=showFormula!=0;
        const int subCount = version >= 6 ? kStatsListCount : 6;
        for(int i=0;i<6;++i) {
            std::string file;
            if(!(in>>quoted(file))||file.size()>30000) return false;
            if(!file.empty()&&!n.stats_deserialize_lists(file,i)) return false;
            for(int j=0;j<subCount;++j) {
                std::string sub;int color=0;
                if(!(in>>quoted(sub)>>color)||sub.size()>16||color<0||color>9) return false;
                for(unsigned char c:sub)if(c<32||c>126)return false;
                n.stats_subnames_[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)]=sub;
                n.stats_list_colors_[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)]=static_cast<uint8_t>(color);
            }
        }
        int gAuto=0,gTrace=0;
        if(!(in>>n.graph3d_template_>>n.graph3d_rot_[0]>>n.graph3d_rot_[1]>>gAuto>>
             n.graph3d_section_axis_>>n.graph3d_section_value_>>gTrace>>
             n.graph3d_trace_x_>>n.graph3d_trace_y_>>quoted(n.graph3d_result_)>>
             n.geom_cursor_x_>>n.geom_cursor_y_)) return false;
        if(version>=6) {
            if(!(in>>n.stats_x_list_>>n.stats_y_list_)) return false;
        }
        int gSliderOn=0,gAnimActive=0;
        std::string gBgHex;
        if(version>=7) {
            if(!(in>>gSliderOn>>n.geom_slider_min_>>n.geom_slider_max_>>n.geom_slider_value_>>
                 n.geom_slider_step_>>gAnimActive>>n.geom_anim_shape_>>n.geom_anim_steps_>>
                 n.geom_anim_frame_>>n.geom_anim_dx_>>n.geom_anim_dy_>>
                 n.geom_bg_mode_>>n.geom_bg_tone_>>n.geom_bg_w_>>n.geom_bg_h_>>
                 quoted(n.geom_bg_name_)>>quoted(gBgHex))) return false;
        }
        if(n.graph3d_template_<0||n.graph3d_template_>5||
           !std::isfinite(n.graph3d_rot_[0])||!std::isfinite(n.graph3d_rot_[1])||
           std::abs(n.graph3d_rot_[0])>10||std::abs(n.graph3d_rot_[1])>2||
           (gAuto!=0&&gAuto!=1)||n.graph3d_section_axis_<0||n.graph3d_section_axis_>3||
           !std::isfinite(n.graph3d_section_value_)||std::abs(n.graph3d_section_value_)>100||
           (gTrace!=0&&gTrace!=1)||!std::isfinite(n.graph3d_trace_x_)||!std::isfinite(n.graph3d_trace_y_)||
           std::abs(n.graph3d_trace_x_)>100||std::abs(n.graph3d_trace_y_)>100||
           n.graph3d_result_.size()>256||!std::isfinite(n.geom_cursor_x_)||!std::isfinite(n.geom_cursor_y_)||
           std::abs(n.geom_cursor_x_)>5||std::abs(n.geom_cursor_y_)>3||
           n.stats_x_list_<0||n.stats_x_list_>=kStatsListCount||
           n.stats_y_list_<0||n.stats_y_list_>=kStatsListCount) return false;
        for(unsigned char c:n.graph3d_result_)if((c<32&&c!='\n')||c>126)return false;
        n.graph3d_auto_=gAuto!=0;n.graph3d_trace_on_=gTrace!=0;
        if(version>=7) {
            if((gSliderOn!=0&&gSliderOn!=1)||(gAnimActive!=0&&gAnimActive!=1)||
               !std::isfinite(n.geom_slider_min_)||!std::isfinite(n.geom_slider_max_)||
               !std::isfinite(n.geom_slider_value_)||!std::isfinite(n.geom_slider_step_)||
               n.geom_slider_min_>=n.geom_slider_max_||std::abs(n.geom_slider_min_)>1e6||
               std::abs(n.geom_slider_max_)>1e6||std::abs(n.geom_slider_value_)>1e6||
               n.geom_slider_step_<=0||n.geom_slider_step_>1e6||
               n.geom_anim_shape_<-1||n.geom_anim_shape_>=GeometryScene::kMaxShapes||
               n.geom_anim_steps_<0||n.geom_anim_steps_>64||n.geom_anim_frame_<0||
               n.geom_anim_frame_>n.geom_anim_steps_||!std::isfinite(n.geom_anim_dx_)||
               !std::isfinite(n.geom_anim_dy_)||std::abs(n.geom_anim_dx_)>1e6||std::abs(n.geom_anim_dy_)>1e6||
               n.geom_bg_mode_<0||n.geom_bg_mode_>3||n.geom_bg_tone_<0||n.geom_bg_tone_>2||
               n.geom_bg_w_<0||n.geom_bg_w_>32||n.geom_bg_h_<0||n.geom_bg_h_>32||
               n.geom_bg_name_.size()>32) return false;
            for(unsigned char c:n.geom_bg_name_)if(c<32||c>126)return false;
            if((n.geom_bg_mode_==2||n.geom_bg_mode_==3)&&(n.geom_bg_w_<=0||n.geom_bg_h_<=0)) return false;
            const int pixelCount=n.geom_bg_w_*n.geom_bg_h_;
            if(gBgHex.size()!=static_cast<std::size_t>(pixelCount*2)) return false;
            auto hexVal=[](char c)->int {
                if(c>='0'&&c<='9')return c-'0';
                if(c>='a'&&c<='f')return c-'a'+10;
                if(c>='A'&&c<='F')return c-'A'+10;
                return -1;
            };
            for(int y=0;y<n.geom_bg_h_;++y)
                for(int x=0;x<n.geom_bg_w_;++x) {
                    const std::size_t at=static_cast<std::size_t>((y*n.geom_bg_w_+x)*2);
                    const int hi=hexVal(gBgHex[at]),lo=hexVal(gBgHex[at+1]);
                    if(hi<0||lo<0)return false;
                    n.geom_bg_pixels_[static_cast<std::size_t>(y*32+x)]=static_cast<uint8_t>((hi<<4)|lo);
                }
            n.geom_slider_on_=gSliderOn!=0;
            n.geom_anim_active_=gAnimActive!=0;
            if(n.geom_anim_active_&&(n.geom_anim_shape_<0||n.geom_anim_steps_<=0))
                return false;
        }
        if(version>=8) {
            if(!(in>>n.graph3d_style_>>n.graph3d_curve_count_)) return false;
            if(n.graph3d_style_<0||n.graph3d_style_>2||n.graph3d_curve_count_<0||
               n.graph3d_curve_count_>static_cast<int>(n.graph3d_curve_segments_.size())) return false;
            for(int i=0;i<n.graph3d_curve_count_;++i)
                for(int k=0;k<6;++k) {
                    double v=0;
                    if(!(in>>v)||!std::isfinite(v)||std::abs(v)>1e6) return false;
                    n.graph3d_curve_segments_[static_cast<std::size_t>(i)][static_cast<std::size_t>(k)]=v;
                }
        }
        if(version>=10) {
            int animPaused=0,animLoop=0;
            if(!(in>>animPaused>>animLoop>>n.geom_anim_speed_)) return false;
            if((animPaused!=0&&animPaused!=1)||(animLoop!=0&&animLoop!=1)||
               n.geom_anim_speed_<1||n.geom_anim_speed_>8) return false;
            n.geom_anim_paused_=animPaused!=0;
            n.geom_anim_loop_=animLoop!=0;
        }
        if(version>=11) {
            int shadowOn=0;
            if(!(in>>n.graph3d_light_>>shadowOn)) return false;
            if(n.graph3d_light_<0||n.graph3d_light_>4||(shadowOn!=0&&shadowOn!=1)) return false;
            n.graph3d_shadow_=shadowOn!=0;
        }
        if(version>=12) {
            int dPlay=0,dLoop=0,dTab=0;
            if(!(in>>dPlay>>dLoop>>n.dyna_speed_>>n.dyna_coeff_[0]>>n.dyna_coeff_[1]>>n.dyna_coeff_[2]
                 >>n.dyna_start_>>n.dyna_end_>>n.dyna_step_>>n.dyna_current_>>n.dyna_var_>>dTab)) return false;
            if((dPlay!=0&&dPlay!=1)||(dLoop!=0&&dLoop!=1)||n.dyna_speed_<1||n.dyna_speed_>4||
               n.dyna_var_<0||n.dyna_var_>2||dTab<0||dTab>2) return false;
            for(double v:{n.dyna_coeff_[0],n.dyna_coeff_[1],n.dyna_coeff_[2],n.dyna_start_,n.dyna_end_,
                          n.dyna_step_,n.dyna_current_})
                if(!std::isfinite(v)||std::abs(v)>1e12) return false;
            if(!(n.dyna_step_>0)||n.dyna_end_<=n.dyna_start_) return false;
            n.dyna_playing_=dPlay!=0; n.dyna_loop_=dLoop!=0; n.dyna_tab_=dTab;
            int fSolve=0,fTab=0,fSel=0;
            if(!(in>>n.fin_params_[0]>>n.fin_params_[1]>>n.fin_params_[2]>>n.fin_params_[3]
                 >>fSolve>>n.fin_target_>>n.fin_table_page_>>fTab>>fSel)) return false;
            if(fSolve<-1||fSolve>3||fTab<0||fTab>3||fSel<0||fSel>7||n.fin_table_page_<0||
               n.fin_table_page_>9999||!std::isfinite(n.fin_target_)||std::abs(n.fin_target_)>1e12)
                return false;
            for(double v:n.fin_params_) if(!std::isfinite(v)||std::abs(v)>1e12) return false;
            n.fin_solve_field_=fSolve; n.fin_tab_=fTab; n.fin_selected_=fSel;
            int pTab=0,pSel=0;
            if(!(in>>n.prob_params_[0]>>n.prob_params_[1]>>n.prob_params_[2]>>n.prob_seed_
                 >>n.prob_refresh_>>n.rng_state_>>pTab>>pSel)) return false;
            if(!std::isfinite(n.prob_params_[0])||n.prob_params_[0]<0||n.prob_params_[0]>1||
               !std::isfinite(n.prob_params_[1])||n.prob_params_[1]<2||n.prob_params_[1]>12||
               !std::isfinite(n.prob_params_[2])||n.prob_params_[2]<2||n.prob_params_[2]>12||
               n.prob_refresh_<1||n.prob_refresh_>10||pTab<0||pTab>2||pSel<0||pSel>8) return false;
            n.prob_tab_=pTab; n.prob_selected_=pSel;
        }
        if(version>=13) {
            int wCount=0,cCount=0,drCount=0;
            if(!(in>>quoted(n.db_search_)>>n.db_tab_>>n.db_const_sel_>>n.db_drawer_sel_>>wCount))
                return false;
            if(n.db_search_.size()>32||n.db_tab_<0||n.db_tab_>2||
               n.db_const_sel_<0||n.db_const_sel_>=physical_constant_count()||
               wCount<0||wCount>kDbMaxOverrides) return false;
            for(unsigned char c:n.db_search_) if(c<32||c>126) return false;
            for(int i=0;i<wCount;++i) {
                int idx=0; double v=0;
                if(!(in>>idx>>v)||idx<1||idx>element_count()||!std::isfinite(v)||v<=0||std::abs(v)>1e9)
                    return false;
                for(int j=0;j<i;++j)
                    if(n.db_weight_overrides_[static_cast<std::size_t>(j)].index==idx) return false;
                n.db_weight_overrides_[static_cast<std::size_t>(n.db_weight_override_count_++)]={idx,v};
            }
            if(!(in>>cCount)||cCount<0||cCount>kDbMaxOverrides) return false;
            for(int i=0;i<cCount;++i) {
                int idx=0; double v=0;
                if(!(in>>idx>>v)||idx<0||idx>=physical_constant_count()||!std::isfinite(v)||std::abs(v)>1e200)
                    return false;
                for(int j=0;j<i;++j)
                    if(n.db_const_overrides_[static_cast<std::size_t>(j)].index==idx) return false;
                n.db_const_overrides_[static_cast<std::size_t>(n.db_const_override_count_++)]={idx,v};
            }
            if(!(in>>drCount)||drCount<0||drCount>kDbDrawerMax) return false;
            for(int i=0;i<drCount;++i) {
                int item=0;
                if(!(in>>item)) return false;
                const bool valid=(item>=2&&item<=236&&(item%2)==0)||
                                 (item>=1000&&item<1000+physical_constant_count());
                if(!valid) return false;
                for(int j=0;j<i;++j)
                    if(n.db_drawer_[static_cast<std::size_t>(j)]==item) return false;
                n.db_drawer_[static_cast<std::size_t>(n.db_drawer_count_++)]=item;
            }
            if(n.db_drawer_sel_<0||n.db_drawer_sel_>=(drCount>0?drCount:1)) return false;
        }
        if(version>=14) {
            int fh=0,fv=0;
            if(!(in>>n.geom_bg_crop_[0]>>n.geom_bg_crop_[1]>>n.geom_bg_crop_[2]>>n.geom_bg_crop_[3]
                 >>n.geom_bg_rot_>>fh>>fv>>n.geom_track_count_>>n.geom_track_sel_)) return false;
            const auto &c=n.geom_bg_crop_;
            if(!std::isfinite(c[0])||!std::isfinite(c[1])||!std::isfinite(c[2])||!std::isfinite(c[3])||
               c[0]<0||c[1]<0||c[2]>1||c[3]>1||c[0]>=c[2]||c[1]>=c[3]||
               n.geom_bg_rot_<0||n.geom_bg_rot_>3||(fh!=0&&fh!=1)||(fv!=0&&fv!=1)||
               n.geom_track_count_<0||n.geom_track_count_>kGeomTrackMax||
               n.geom_track_sel_<0||n.geom_track_sel_>=(n.geom_track_count_>0?n.geom_track_count_:1)||
               (n.geom_anim_active_&&n.geom_track_count_==0)) return false;
            n.geom_bg_flip_h_=fh!=0; n.geom_bg_flip_v_=fv!=0;
            for(int i=0;i<n.geom_track_count_;++i) {
                auto &t=n.geom_tracks_[static_cast<std::size_t>(i)];
                if(!(in>>t.shape>>t.keyCount>>t.curDx>>t.curDy)) return false;
                if(t.shape<0||t.shape>=GeometryScene::kMaxShapes||t.keyCount<1||t.keyCount>kGeomTrackKeys||
                   !std::isfinite(t.curDx)||!std::isfinite(t.curDy)||std::abs(t.curDx)>1e6||std::abs(t.curDy)>1e6||
                   n.geom_anim_steps_<=0) return false;
                int prev=-1;
                for(int k=0;k<t.keyCount;++k) {
                    auto &key=t.keys[static_cast<std::size_t>(k)];
                    if(!(in>>key.frame>>key.dx>>key.dy)||key.frame<0||key.frame>n.geom_anim_steps_||
                       key.frame<=prev||!std::isfinite(key.dx)||!std::isfinite(key.dy)||
                       std::abs(key.dx)>1e6||std::abs(key.dy)>1e6) return false;
                    prev=key.frame;
                }
            }
            if(version>=15) {
                if(!(in>>n.geom_bg_angle_)) return false;
                if(version>=16) {
                    if(!(in>>n.geom_bg_scale_x_>>n.geom_bg_scale_y_>>n.geom_bg_shear_x_>>
                         n.geom_bg_shear_y_>>n.geom_bg_pan_x_>>n.geom_bg_pan_y_)) return false;
                } else {
                    double s=1;
                    if(!(in>>s)||!std::isfinite(s)||s<0.125||s>8) return false;
                    n.geom_bg_scale_x_=s; n.geom_bg_scale_y_=s;
                }
                if(!std::isfinite(n.geom_bg_angle_)||n.geom_bg_angle_<-360||n.geom_bg_angle_>360||
                   !std::isfinite(n.geom_bg_scale_x_)||n.geom_bg_scale_x_<0.125||n.geom_bg_scale_x_>8||
                   !std::isfinite(n.geom_bg_scale_y_)||n.geom_bg_scale_y_<0.125||n.geom_bg_scale_y_>8||
                   !std::isfinite(n.geom_bg_shear_x_)||n.geom_bg_shear_x_<-1||n.geom_bg_shear_x_>1||
                   !std::isfinite(n.geom_bg_shear_y_)||n.geom_bg_shear_y_<-1||n.geom_bg_shear_y_>1||
                   1.0-n.geom_bg_shear_x_*n.geom_bg_shear_y_<0.25||
                   !std::isfinite(n.geom_bg_pan_x_)||n.geom_bg_pan_x_<-1||n.geom_bg_pan_x_>1||
                   !std::isfinite(n.geom_bg_pan_y_)||n.geom_bg_pan_y_<-1||n.geom_bg_pan_y_>1) return false;
                if(version>=17) {
                    if(!(in>>n.graph3d_texture_>>n.graph3d_alpha_)||
                       n.graph3d_texture_<0||n.graph3d_texture_>4||
                       n.graph3d_alpha_<10||n.graph3d_alpha_>100) return false;
                }
                if(version>=18) {
                    int selfShadow=0;
                    if(!(in>>selfShadow)||(selfShadow!=0&&selfShadow!=1)) return false;
                    n.graph3d_self_shadow_=selfShadow!=0;
                }
            }
            if(version>=19) {
                for(int i=0;i<n.geom_track_count_;++i) {
                    int easing=0;
                    if(!(in>>easing)||easing<0||easing>4) return false;
                    n.geom_tracks_[static_cast<std::size_t>(i)].easing=easing;
                }
            }
            if(version>=20) {
                if(!(in>>n.graph_tab_)||n.graph_tab_<0||n.graph_tab_>1) return false;
                for(int i=0;i<16;++i) {
                    int vis=0;
                    if(!(in>>quoted(n.graph_more_expr_[static_cast<std::size_t>(i)])>>vis)||
                       n.graph_more_expr_[static_cast<std::size_t>(i)].size()>256||(vis!=0&&vis!=1)) return false;
                    n.graph_more_visible_[static_cast<std::size_t>(i)]=vis!=0;
                }
                for(int i=0;i<20;++i) {
                    const std::size_t s=static_cast<std::size_t>(i);
                    int type=0,style=0,domOn=0,pvar=0,pcount=0;
                    unsigned color=0;
                    if(!(in>>type>>style>>color>>domOn>>n.graph_dom_lo_[s]>>n.graph_dom_hi_[s]>>pvar>>pcount)||
                       type<0||type>11||style<0||style>3||color>65535||(domOn!=0&&domOn!=1)||
                       pvar<0||pvar>26||pcount<0||pcount>4||
                       !std::isfinite(n.graph_dom_lo_[s])||!std::isfinite(n.graph_dom_hi_[s])||
                       std::abs(n.graph_dom_lo_[s])>1e9||std::abs(n.graph_dom_hi_[s])>1e9||
                       n.graph_dom_lo_[s]>n.graph_dom_hi_[s]) return false;
                    n.graph_slot_types_[s]=static_cast<uint8_t>(type);
                    n.graph_styles_[s]=static_cast<uint8_t>(style);
                    n.graph_color_override_[s]=static_cast<uint16_t>(color);
                    n.graph_dom_on_[s]=static_cast<uint8_t>(domOn);
                    n.graph_param_var_[s]=static_cast<uint8_t>(pvar);
                    n.graph_param_count_[s]=static_cast<uint8_t>(pcount);
                    for(int k=0;k<4;++k) {
                        double v=0;
                        if(!(in>>v)||!std::isfinite(v)||std::abs(v)>1e12) return false;
                        n.graph_param_vals_[s][static_cast<std::size_t>(k)]=v;
                    }
                }
                int split=0,link=0;
                if(!(in>>split>>n.graph_ineq_mode_>>link>>n.graph_active_window_)||
                   (split!=0&&split!=1)||(link!=0&&link!=1)||
                   n.graph_ineq_mode_<0||n.graph_ineq_mode_>1||n.graph_active_window_<0||n.graph_active_window_>1) return false;
                n.graph_split_=split!=0; n.graph_link_=link!=0;
                int skCount=0;
                if(!(in>>skCount)||skCount<0||skCount>12) return false;
                n.graph_sketch_count_=skCount;
                for(int i=0;i<skCount;++i) {
                    auto &sk=n.graph_sketches_[static_cast<std::size_t>(i)];
                    int kind=0;
                    if(!(in>>kind)) return false;
                    if(kind<0||kind>6) return false;
                    sk.kind=static_cast<uint8_t>(kind);
                    for(int k=0;k<4;++k) {
                        double v=0;
                        if(!(in>>v)||!std::isfinite(v)||std::abs(v)>1e9) return false;
                        sk.v[static_cast<std::size_t>(k)]=v;
                    }
                    if(!(in>>quoted(sk.text))||sk.text.size()>32) return false;
                }
                if(!(in>>quoted(n.graph_solve_result_))||n.graph_solve_result_.size()>2048) return false;
                int spec=0,customOn=0,customCount=0;
                if(!(in>>n.table_list_>>spec>>customOn>>customCount)||
                   n.table_list_<0||n.table_list_>26||(spec!=0&&spec!=1)||(customOn!=0&&customOn!=1)||
                   customCount<0||customCount>kTableCustomMax) return false;
                n.table_spec_set_=spec!=0; n.table_custom_on_=customOn!=0;
                n.table_custom_x_.clear();
                for(int i=0;i<customCount;++i) {
                    double v=0;
                    if(!(in>>v)||!std::isfinite(v)||std::abs(v)>1e12) return false;
                    n.table_custom_x_.push_back(v);
                }
                int sheetAuto=0,sheetCursor=0;
                if(!(in>>sheetAuto>>sheetCursor)||(sheetAuto!=0&&sheetAuto!=1)||(sheetCursor!=0&&sheetCursor!=1)) return false;
                n.sheet_auto_recalc_=sheetAuto!=0; n.sheet_cursor_move_=sheetCursor!=0;
                if(!(in>>quoted(n.db_category_)>>quoted(n.db_series_))||
                   n.db_category_.size()>32||n.db_series_.size()>32) return false;
                for(unsigned char c:n.db_category_) if(c<32||c>126) return false;
                for(unsigned char c:n.db_series_) if(c<32||c>126) return false;
                unsigned long long pins=0;
                if(!(in>>n.catalog_view_>>n.catalog_history_sel_>>n.catalog_history_count_>>pins)||
                   n.catalog_view_<0||n.catalog_view_>1||n.catalog_history_count_<0||n.catalog_history_count_>kCatalogHistoryMax||
                   pins>=(1ull<<catalog_count)) return false;
                if(n.catalog_history_sel_<0||n.catalog_history_sel_>=(n.catalog_history_count_>0?n.catalog_history_count_:1)) return false;
                n.catalog_pins_=static_cast<uint32_t>(pins);
                n.catalog_history_={};
                for(int i=0;i<n.catalog_history_count_;++i) {
                    int v=0;
                    if(!(in>>v)||v<0||v>=catalog_count) return false;
                    n.catalog_history_[static_cast<std::size_t>(i)]=v;
                }
            }
            if(n.geom_track_count_>0) n.geom_timeline_sync_legacy();
        } else if(n.geom_anim_shape_>=0&&n.geom_anim_steps_>0) {
            n.geom_track_count_=1;
            n.geom_track_sel_=0;
            auto &t=n.geom_tracks_[0];
            t.shape=n.geom_anim_shape_;
            t.keyCount=2;
            t.keys[0]=GeomKeyframe{0,0,0};
            t.keys[1]=GeomKeyframe{n.geom_anim_steps_,n.geom_anim_dx_,n.geom_anim_dy_};
            const double u=double(n.geom_anim_frame_)/double(n.geom_anim_steps_);
            t.curDx=n.geom_anim_dx_*u;
            t.curDy=n.geom_anim_dy_*u;
        }
    }
    n.dark_theme_=true;
    if(version>=21) {
        int dark=0;
        if(!(in>>dark) || dark<0 || dark>1)return false;
        n.dark_theme_=dark!=0;
    }
    if(in>>tail)return false;
    n.history_selected_=n.history_count_?n.history_count_-1:0;n.graph_dirty_=true;
    n.function_=n.functions_[n.graph_selected_];n.message_="Session restored";
    if(n.exam_mode_.empty())n.exam_mode_="IB";
    *this=std::move(n);return true;
}
} // namespace pc
