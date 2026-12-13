# Graph Report - FM24  (2026-12-12)

## Corpus Check
- 155 files · ~351,913 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 11, .fmf 4, .mdc 2)

## Summary
- 3890 nodes · 11549 edges · 126 communities (110 shown, 16 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 72 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Player Stats Page
- Stats Scoring Engine / Test Player Stats
- Careers Service
- Settings Page / Uploads Page
- Player Detail Panels
- Player Archetypes
- Export Library / Profile Libraries
- Schedule Roster
- Role Scores Page / Role Scoring Engine
- Squad Finance Scoring
- Role Config Service
- Formations Service
- Profiles Page / Player Modal
- Careers Page
- Player Table UI / Division Tiers
- Squad Finance Page
- Role Scoring Engine / Role Scores Page
- Scouting Shell (17)
- Profile Libraries / Profiles Page
- Career Import
- Profiles Page / Role Scoring Engine
- Staff Scores Page
- Profiles Page / Player Table UI
- Stats Compare Modal
- Profile Libraries / Role Scoring Engine
- Profile Libraries (25)
- Multi-Year UI
- UI Settings / Player Modal
- Uploads Page
- Upload Cache / Role Scoring Engine
- Tests: Role Scores
- Role Scoring Engine (31)
- Profiles Page (32)
- Profiles Page (33)
- Agent Guidance Docs / Project README
- Stats Detail Fitting
- Role Config Page
- Role Scores Page / Player Table UI
- Player Table UI / Scouting Shell
- Player Modal
- Formulas Page
- Fmsave Export / Test Fmsave Identity
- Fmsave Export / Test Fmsave Pick Dialog
- Division Catalog / Division Tiers
- Export Sources
- Profile Libraries / Test Player Profiles
- Fmsave Export / Test Fmsave Export Opts
- Multi Year / Role Scoring Engine
- Profiles Page (48)
- UI Settings / Settings Page
- Stats Threshold Packs
- Stats Availability (51)
- Staff Export
- Compute Progress
- Fmsave Export / Test Fmsave Filters
- Load Fmsave Frames (55)
- Profiles Page (56)
- Nation Flags
- Role Scores Page / Player Filters
- Field Scope Editor
- Tests: Careers
- Role Scores Page / Role Scoring Engine
- Stats Detail Transform
- Stats Scoring Engine / Test Player Stats
- Profiles Page / Player Detail Panels
- Scouting Shell / Profiles Page
- Run Coverage
- Save Export Page
- Personality Ranges
- Fmsave Export / Test Fmsave Export Opts
- Unknown Divisions
- Personality Tiers
- Export Library / Uploads Page
- Division Tiers
- Fmsave Export / Test Staff Export
- Profiles Page (75)
- Tests: Multi Year
- Upload Cache / Role Scoring Engine
- Fmsave Export / Test Fmsave Season Columns
- Depth Chart Drag
- Player Filters
- Role Scores View Cache
- Role Scores Page / Role Scoring Engine
- UI Settings (83)
- Test Player Stats / Stats Availability
- Tests: Fmsave Preload Count
- Audit Column Usage
- Profile Save
- Role Scores Page (88)
- Fmsave Export / Test Staff Export
- Role Scores Page / Player Table UI
- Tests (91)
- Run Romania Tier Pipeline
- Tests (93)
- Test Player Stats / Stats Scoring Engine
- Tests: Export Delete
- Attr Columns
- UI Settings (97)
- Stats Availability (98)
- Test Player Stats / Stats Scoring Engine
- Tests: Export Player Count
- Profile Libraries / Stats Scoring Engine
- Dependabot
- Load Fmsave Frames (103)
- Fmsave Export / Load Fmsave Frames
- Division Catalog / UI Settings
- Tests: Fmsave Limited Tracking
- Multi Year / Role Scoring Engine
- Generate Romania Tier Reports
- Architecture Docs
- Role Scoring Engine / Role Scores Page
- Player Table UI (113)
- Role Scores Page (114)
- Settings Page / UI Settings
- UI Settings (116)
- Profile Libraries (122)
- Agent Guidance Docs (123)
- Requirements

## God Nodes (most connected - your core abstractions)
1. `normalize()` - 146 edges
2. `render_shortlist()` - 72 edges
3. `build_player_modal_body()` - 50 edges
4. `metric_defs()` - 48 edges
5. `help_icon()` - 47 edges
6. `role_meta()` - 45 edges
7. `_safe_id()` - 45 edges
8. `get_file()` - 36 edges
9. `player_row_key()` - 35 edges
10. `_depth_chart_player_row()` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Role Scores` --semantically_similar_to--> `Scored / Hybrid / Displayed Roles`  [INFERRED] [semantically similar]
  AGENTS.md → docs/ARCHITECTURE.md
- `Formations` --semantically_similar_to--> `Formation Hybrid Slots`  [INFERRED] [semantically similar]
  AGENTS.md → docs/ARCHITECTURE.md
- `Uploads / Cache` --semantically_similar_to--> `Upload Precompute Cache`  [INFERRED] [semantically similar]
  AGENTS.md → data/uploads/README.md
- `Limited Tracking` --semantically_similar_to--> `stats_availability Category`  [INFERRED] [semantically similar]
  AGENTS.md → docs/column-usage.md
- `Profile Libraries` --semantically_similar_to--> `Profile Packs Storage`  [INFERRED] [semantically similar]
  AGENTS.md → data/profiles/README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Modal Performance Hot Path Pages** — agents_profiles_depth, agents_role_scores, agents_player_stats, agents_modal_performance, agents_uploads_cache [EXTRACTED 1.00]
- **Scouting Shell Shared Page Prefixes** — docs_architecture_scouting_shell, agents_role_scores, agents_player_stats [EXTRACTED 1.00]
- **Limited Tracking Detection Flow** — agents_limited_tracking, agents_probe_metrics, agents_engine_detail_tiers, docs_column_usage_stats_availability_category [INFERRED 0.85]

## Communities (126 total, 16 thin omitted)

### Community 0 - "Player Stats Page"
Cohesion: 0.03
Nodes (106): parsed_scouting_players(), _depth_banding_for_entry(), _score_markdown(), _apply_detail_level_drop(), apply_stats_settings(), _avg_category_columns(), _avg_header_name(), _band_group_cat() (+98 more)

### Community 1 - "Stats Scoring Engine / Test Player Stats"
Cohesion: 0.04
Nodes (57): _player_metric_sections(), _metric_entry(), _depth_category_cells(), adaptive_metric_bound_maps(), adaptive_metric_p0(), adaptive_metric_p0_map(), adaptive_metric_p100(), adaptive_metric_p100_map() (+49 more)

### Community 2 - "Careers Service"
Cohesion: 0.09
Nodes (68): add_staging_from_file(), add_staging_item(), add_staging_ref(), _career_dir(), career_options(), career_root(), clear_staging(), delete_career() (+60 more)

### Community 3 - "Settings Page / Uploads Page"
Cohesion: 0.06
Nodes (67): help_icon(), profile_save_panel(), job_busy_overlay(), _card_header(), _card_header(), layout(), layout(), _app_filters_panel() (+59 more)

### Community 4 - "Player Detail Panels"
Cohesion: 0.06
Nodes (55): attr_grid(), player_supports_pct_basis(), stats_player_for_pct_basis(), build_player_modal_body(), cache_status_badge(), _enrich_stats_player(), _format_minutes_identity(), _merge_stats_identity() (+47 more)

### Community 5 - "Player Archetypes"
Cohesion: 0.06
Nodes (45): player_archetypes_section(), _enrich_stats_player(), hydrate_st_page_persist(), _persist_include_incomplete(), save_st_page_persist(), set_stats_modal_pct_basis(), _st_persist_has_state(), normalize_pct_basis() (+37 more)

### Community 6 - "Export Library / Profile Libraries"
Cohesion: 0.06
Nodes (51): _cohort_player(), _any_files(), _has_stats_columns(), add_latest_year_to_pack(), _backfill_index_player_counts(), classify_eligibility(), csv_player_keys(), delete_file() (+43 more)

### Community 7 - "Schedule Roster"
Cohesion: 0.06
Nodes (51): clear_result_selection(), _draw_buttons(), filter_opponents(), gate_opponent_draw(), load_schedule(), _meta(), persist_result_selection(), _pick_row() (+43 more)

### Community 8 - "Role Scores Page / Role Scoring Engine"
Cohesion: 0.06
Nodes (59): style_table(), add_all_filtered_roles(), add_combo(), _as_list(), clear_on_role_mode_change(), clear_roles(), _clicked(), _colored_group_abbr() (+51 more)

### Community 9 - "Squad Finance Scoring"
Cohesion: 0.05
Nodes (40): finance_sort_number(), extract_finance_fields(), _as_expires_date(), _as_float(), club_sustainability(), contract_covers_season(), default_matchday_keys(), detect_salary_period() (+32 more)

### Community 10 - "Role Config Service"
Cohesion: 0.07
Nodes (51): mutate_config(), on_pack_change(), active_pack_id(), _apply_lists(), _apply_overlay(), _apply_roles(), _atomic_write(), _attr_lists() (+43 more)

### Community 11 - "Formations Service"
Cohesion: 0.07
Nodes (50): _by_index(), _collect_slots(), _draft(), filter_slot_roles(), _form_outputs(), handle_formations(), finish(), layout() (+42 more)

### Community 12 - "Profiles Page / Player Modal"
Cohesion: 0.05
Nodes (54): register_archetype_group_callbacks(), _switch_archetype_group(), register_modal_section_callbacks(), _switch_modal_extra_section(), clicked(), register_pos_foot_callbacks(), _set_foot(), _set_pos() (+46 more)

### Community 13 - "Careers Page"
Cohesion: 0.06
Nodes (44): _activate_career(), initial_active_career_store(), navbar_active_career_control(), refresh_nav_career_options(), set_active_career_from_nav(), sync_nav_career_value_from_store(), _ui_select_value(), decode_upload() (+36 more)

### Community 14 - "Player Table UI / Division Tiers"
Cohesion: 0.05
Nodes (34): avg_rating_identity_style(), avg_rating_rgb(), _blank_nation(), _center_non_identity_css(), division_highlight_styles(), division_identity_style(), _division_stripe_images(), _feet_css() (+26 more)

### Community 15 - "Squad Finance Page"
Cohesion: 0.08
Nodes (40): parsed_historical_players(), _category_fields(), _club_has_values(), _club_payload(), _club_values(), _collapsible(), _empty_statement(), _field_label() (+32 more)

### Community 16 - "Role Scoring Engine / Role Scores Page"
Cohesion: 0.06
Nodes (34): _role_part_lookup_keys(), _column_tone_map(), _labels(), _role_column_full_names(), phase_label(), phase_tone(), canonical_role_ref(), _code_uses() (+26 more)

### Community 17 - "Scouting Shell (17)"
Cohesion: 0.08
Nodes (30): hist_block(), _normalize_secondary(), pack_parsed(), players_for_session_store(), register_hist_toggle(), register_library_select_callbacks(), _has_players(), _wire_clear() (+22 more)

### Community 18 - "Profile Libraries / Profiles Page"
Cohesion: 0.09
Nodes (40): _refresh_library_options(), backup_profile_library(), create_profile_library(), delete_profile_library(), restore_profile_library(), switch_profile_library(), active_library_id(), backup_library() (+32 more)

### Community 19 - "Career Import"
Cohesion: 0.12
Nodes (30): apply_season_schedule(), auto_assign_staged(), classify_import(), _coerce_number(), commit_import(), commit_staging_to_slot(), extract_players_from_csv(), extract_players_from_fm() (+22 more)

### Community 20 - "Profiles Page / Role Scoring Engine"
Cohesion: 0.06
Nodes (37): _band_legend(), _build_setpiece_chart(), _by_year_metric_count(), _colored_group_abbr(), _depth_stats_view_options(), _depth_stats_view_switcher(), _entry_setpiece_score(), _entry_strong_feet() (+29 more)

### Community 21 - "Staff Scores Page"
Cohesion: 0.08
Nodes (38): _attr_groups(), _attr_input(), _breakdown(), clear_attrs(), _coverage_label(), _filter_staff_rows(), _fmt_contrib_value(), _fmt_score() (+30 more)

### Community 22 - "Profiles Page / Player Table UI"
Cohesion: 0.06
Nodes (31): feet_cell(), foot_color(), footprint_svg(), injury_icon_element(), nation_flag_nodes(), slot_foot_req_icons(), _side(), _apply_profile_division() (+23 more)

### Community 23 - "Stats Compare Modal"
Cohesion: 0.09
Nodes (38): _align_metric_lists(), _bars_figure_compare(), compare_control_state(), _compare_delta_tie(), compare_eval_groups(), compare_group_switcher(), _compare_header(), _compare_overall_banner() (+30 more)

### Community 24 - "Profile Libraries / Role Scoring Engine"
Cohesion: 0.07
Nodes (31): has_bucket_role_refs(), is_fully_eligible(), _attach_multi_year_row_fields(), build_role_row_snapshot(), _clean_cell(), _clean_snapshot_dict(), _entry_looks_like_gk(), expand_role_profile_rows() (+23 more)

### Community 25 - "Profile Libraries (25)"
Cohesion: 0.10
Nodes (32): clear_slot_excluded(), delete_profile_with_slot_cleanup(), _entry_foot_row(), _export_pending_handled_on_slots(), _export_staging_path(), _formation_slot_foot_reqs(), get_profile(), get_slot_excluded_at() (+24 more)

### Community 26 - "Multi-Year UI"
Cohesion: 0.09
Nodes (24): by_year_section(), _fmt_num(), _growth_tone_colors(), _lookup_map_score(), _metric_label(), pct_basis_switcher(), _resolve_combo_meta(), _role_display_label() (+16 more)

### Community 27 - "UI Settings / Player Modal"
Cohesion: 0.06
Nodes (33): iter_modal_field_defs(), sync_page_size_choices(), _as_float(), band_text_color(), _clamp_attr_threshold(), _clamp_score(), css_vars(), depth_undo_max() (+25 more)

### Community 28 - "Uploads Page"
Cohesion: 0.12
Nodes (37): upload_error(), _any_computable(), apply_roll_forward(), compute_all_saved(), compute_saved(), confirm_bulk_delete(), create_multi_year_pack(), _delete_preview_body() (+29 more)

### Community 29 - "Upload Cache / Role Scoring Engine"
Cohesion: 0.11
Nodes (29): default_partial_eligibility_rules(), _cache_fingerprint(), _cache_path(), cache_status(), cache_status_light(), cached_high_archetypes(), cached_role_rows(), cached_stats_percentiles() (+21 more)

### Community 30 - "Tests: Role Scores"
Cohesion: 0.10
Nodes (19): apply_set_piece_scores(), _resolve_tier_weights(), score_player_role(), set_piece_divisor(), set_piece_formula(), calculate_score(), _all_attr_codes(), _attr_lists() (+11 more)

### Community 31 - "Role Scoring Engine (31)"
Cohesion: 0.09
Nodes (30): attr_count(), coerce_foot_strength(), combo_id(), _default_partial_adjacency(), extract_attrs(), extract_injury_fields(), extract_record_fields(), foot_filter_help() (+22 more)

### Community 32 - "Profiles Page (32)"
Cohesion: 0.07
Nodes (23): _best_slot_by_player_key(), _build_formation_xi_chart(), _build_formation_xi_table_rows(), _empty_depth_card_stats(), _ensure_profile_percentiles(), _entry_player_key(), _formation_starter_slot_maps(), _formation_xi_entry() (+15 more)

### Community 33 - "Profiles Page (33)"
Cohesion: 0.07
Nodes (26): _build_depth_chart(), _depth_chart_col_headers(), _depth_chart_empty_hint(), _depth_chart_grid_style(), _depth_chart_metric_track(), _depth_chart_role_tone(), _depth_compare_button(), _depth_compare_fallback() (+18 more)

### Community 34 - "Agent Guidance Docs / Project README"
Cohesion: 0.06
Nodes (36): Engine Detail Tiers, FMScouter, Formations, Limited Tracking, Player Identity (Unique ID), Player Stats, Probe Metrics, Profile Libraries (+28 more)

### Community 35 - "Stats Detail Fitting"
Cohesion: 0.09
Nodes (25): append_delta_html(), cell_number(), compare_name_key(), delta_html(), players_lookup(), score_display(), strip_cell_text(), wrap_cell_with_delta() (+17 more)

### Community 36 - "Role Config Page"
Cohesion: 0.11
Nodes (32): _all_roles(), _attr_pills(), _attr_row(), _attributes(), _badge(), _bar(), _clicked(), _group_buttons() (+24 more)

### Community 37 - "Role Scores Page / Player Table UI"
Cohesion: 0.07
Nodes (28): division_tooltip_entry(), _archetype_match_keys(), _build_role_modal_body(), _combo_columns_by_label(), _find_player_in_exports(), _find_scored_row(), _hybrid_only_roles(), _inject_multi_year_status_col() (+20 more)

### Community 38 - "Player Table UI / Scouting Shell"
Cohesion: 0.10
Nodes (27): archetype_filter_control(), player_modal(), page_size_select_data(), player_data_table(), style_cell(), style_cell_conditional(), style_header(), style_header_conditional() (+19 more)

### Community 39 - "Player Modal"
Cohesion: 0.11
Nodes (22): _archetype_chip_elements(), _archetype_empty_placeholder(), _archetype_group_buttons(), _archetype_group_switcher(), _archetypes_section_frame(), _as_field_rows(), _current_season_player(), _identity_row_items() (+14 more)

### Community 40 - "Formulas Page"
Cohesion: 0.12
Nodes (22): role(), _accordion(), _adjusted_formula_line(), _bullets(), _detail_levels_config(), _detail_transform_coeff_block(), _faq_item(), _faq_panel() (+14 more)

### Community 41 - "Fmsave Export / Test Fmsave Identity"
Cohesion: 0.09
Nodes (22): _best_pos(), _combine_positions(), flush_run(), _format_club_display(), _format_foot(), _format_height_cm(), format_height_inches(), _format_side_letters() (+14 more)

### Community 42 - "Fmsave Export / Test Fmsave Pick Dialog"
Cohesion: 0.09
Nodes (19): _default_path_hint(), default_fm26_games_dir(), default_fm_games_dir(), default_fm_games_dirs(), default_save_path(), _dialog_initial_dir(), _expires(), _export_filename() (+11 more)

### Community 43 - "Division Catalog / Division Tiers"
Cohesion: 0.10
Nodes (18): classify_division(), division_sort_key(), romanian_division_names(), tier_sort_key(), collect_division_nation_pairs(), add(), collect_division_nations(), default_full_detail_divisions() (+10 more)

### Community 44 - "Export Sources"
Cohesion: 0.09
Nodes (20): status_markdown(), apply_division_limited_flag(), _attach_division_style_fields(), _payload_rows(), sync_rs_source_legend(), toggle_multi_year_status_filter(), rescore_browse(), _display_blank() (+12 more)

### Community 45 - "Profile Libraries / Test Player Profiles"
Cohesion: 0.11
Nodes (22): auto_rank_all_roles_by_score(), auto_rank_role_by_score(), auto_rank_slot_by_score(), compact_depth_ranks(), delete_profile(), _entry_role(), _index_path(), list_role_profiles() (+14 more)

### Community 46 - "Fmsave Export / Test Fmsave Export Opts"
Cohesion: 0.09
Nodes (18): _build_club_divisions(), _build_club_divisions_scoped(), clear_preload_cache(), _club_nation_id(), _club_slot0_team_id(), _is_cupish_competition_name(), _is_division_shaped(), _lookup_clubs_by_uid() (+10 more)

### Community 47 - "Multi Year / Role Scoring Engine"
Cohesion: 0.17
Nodes (21): _all_metric_ids(), attach_role_scores_by_year(), combined_role_scores(), _index_by_key(), _merge_count(), _merge_per90(), _merge_percent(), merge_player_bundle() (+13 more)

### Community 48 - "Profiles Page (48)"
Cohesion: 0.08
Nodes (20): apply_depth_chart_drag(), _build_role_table_rows(), _cell_number(), _coerce_sort_by(), _default_sort_by(), _display_from_cached_rows(), _filter_role_rows(), _is_percentile_sort_column() (+12 more)

### Community 49 - "UI Settings / Settings Page"
Cohesion: 0.12
Nodes (25): apply_preferred_theme_select(), handle_ui_settings(), _save_settings_pack(), active_id(), _active_id(), clear_default_overrides(), create_pack(), _default_settings() (+17 more)

### Community 50 - "Stats Threshold Packs"
Cohesion: 0.20
Nodes (24): handle_thresh_packs(), active_id(), _active_id(), _builtin_pack(), builtin_thresholds(), clear_default_overrides(), create_pack(), has_default_overrides() (+16 more)

### Community 51 - "Stats Availability (51)"
Cohesion: 0.12
Nodes (19): availability_config(), _csv_value(), _division_is_limited_tracking(), _has_basic_tracking(), _league_probe_avgs(), _league_probe_max_avg(), _league_probes_almost_all_near_zero(), _meets_almost_all() (+11 more)

### Community 52 - "Staff Export"
Cohesion: 0.15
Nodes (17): pick(), scored_csv(), sniff_delimiter(), unique_headers(), load_squad_finance(), _has_name_column(), has_staff_attribute_columns(), _header_bases() (+9 more)

### Community 53 - "Compute Progress"
Cohesion: 0.13
Nodes (15): _assign_staging(), begin(), end(), reset(), snapshot(), tick(), ui_props(), update() (+7 more)

### Community 54 - "Fmsave Export / Test Fmsave Filters"
Cohesion: 0.11
Nodes (19): _club_search_text(), count_matching_staff(), export_staff_csv(), _filters_active(), normalize_height_bounds(), _normalize_staff_scope(), parse_height_select(), _passes_filters() (+11 more)

### Community 55 - "Load Fmsave Frames (55)"
Cohesion: 0.15
Nodes (13): ClubCompetitionInfo, drop_duplicate_players(), export_names_path(), main(), names_export_frame(), nation_label(), nation_mask(), player_nation_ids() (+5 more)

### Community 56 - "Profiles Page (56)"
Cohesion: 0.08
Nodes (19): _depth_chart_role_title_label(), _depth_rank_value(), _empty_slot_table_row(), _entry_to_role_table_row(), _growth_fields_from_row(), _pct_header_name(), _pct_markdown(), _position_eligibility_for_role() (+11 more)

### Community 57 - "Nation Flags"
Cohesion: 0.15
Nodes (15): flag_icon_src(), _iso_to_flag(), iter_nation_flags(), nation_flag_emoji(), nation_flag_emojis(), nation_flag_html(), nation_iso2(), _nation_iso2() (+7 more)

### Community 58 - "Role Scores Page / Player Filters"
Cohesion: 0.12
Nodes (19): archetype_filter_buttons(), register_archetype_filter_callbacks(), _render_archetype_filter_buttons(), _render_archetype_pct_basis_switch(), _set_archetype_pct_basis(), _toggle_archetype_filter(), default_page_size_value(), _changed_or_skip() (+11 more)

### Community 59 - "Field Scope Editor"
Cohesion: 0.09
Nodes (8): sync_mantine_theme(), toggle_theme(), _field_id_from_spec(), move_in_order(), scope_table(), scopes_from_state(), pack_picker_bar(), section_card_header()

### Community 60 - "Tests: Careers"
Cohesion: 0.17
Nodes (19): import_csv_to_career(), create_career(), get_season(), list_staging(), career_root(), test_batch_csv_imports_mid_and_end(), test_csv_import_mid_end_replace(), test_manual_slot_override() (+11 more)

### Community 61 - "Role Scores Page / Role Scoring Engine"
Cohesion: 0.10
Nodes (15): _band_cut_kwargs(), _band_floor_value(), _combined_band_counts(), _depth_card_stats(), _depth_panel(), _empty_depth_card_stats(), _role_match_level(), _second_highest_band_floor() (+7 more)

### Community 62 - "Stats Detail Transform"
Cohesion: 0.20
Nodes (14): apply_detail_level_to_threshold_tree(), apply_transform(), benchmark_reference_level(), _config(), default_export_level(), detail_level_options(), inverse_transform(), metric_value_for_display() (+6 more)

### Community 63 - "Stats Scoring Engine / Test Player Stats"
Cohesion: 0.14
Nodes (12): _first_parsed(), _goals_from_xg_overperformance(), _is_per90_alias(), _minutes_for_per90(), parse_number(), _per90_from_total(), _pick_goals_per90(), _pick_metric_raw() (+4 more)

### Community 64 - "Profiles Page / Player Detail Panels"
Cohesion: 0.11
Nodes (14): find_parsed_player(), find_parsed_player_by_key(), resolve_stats_player_for_file(), _attach_year_maps_from_entry(), _depth_ovr_cell(), _depth_percentile_cells(), _from_row(), _prefer_richer_by_year() (+6 more)

### Community 65 - "Scouting Shell / Profiles Page"
Cohesion: 0.11
Nodes (16): append_ordered_keys(), as_list(), merge_ordered_keys(), register_marks_callbacks(), _clear_marks_on_upload(), _select_all_visible(), _sync_marks(), _depth_checked_profile_ids() (+8 more)

### Community 66 - "Run Coverage"
Cohesion: 0.16
Nodes (14): file_rows(), format_markdown(), format_text(), _load_coverage(), main(), _package_of(), package_rows(), _require_dev_deps() (+6 more)

### Community 67 - "Save Export Page"
Cohesion: 0.20
Nodes (18): _as_list(), _batch_status_children(), _filters_payload(), _fm_paths_label(), _is_staff_kind(), _match_count_children(), _parse_nation_ids(), _preload_status_children() (+10 more)

### Community 68 - "Personality Ranges"
Cohesion: 0.15
Nodes (14): _as_range(), attr_help_text(), _data(), estimate_hidden_ranges(), format_range(), intersect_ranges(), _lerp_rgb(), _lookup() (+6 more)

### Community 69 - "Fmsave Export / Test Fmsave Export Opts"
Cohesion: 0.11
Nodes (14): competition_name_map(), _export_ready_players(), get_preloaded_save(), _normalize_scope(), _players_for_club(), _preload_cache_key(), _preload_public_meta(), preload_save_players() (+6 more)

### Community 70 - "Unknown Divisions"
Cohesion: 0.19
Nodes (13): _blank(), _entry_key(), flush_unknown_divisions(), _load_file(), _merge(), record_unknown_division(), _utc_now(), _isolate() (+5 more)

### Community 71 - "Personality Tiers"
Cohesion: 0.15
Nodes (12): player_personality_section(), attr_help(), apply_personality_tier(), classify_personality(), _data(), _norm_key(), personality_tier_style(), _personality_to_tier() (+4 more)

### Community 72 - "Export Library / Uploads Page"
Cohesion: 0.12
Nodes (15): _configured_years_for_file(), _configured_years_for_payload(), _cache_status_cell(), _files_table(), _kind_cell(), _limited_count_cell(), _limited_tooltip(), _players_cell() (+7 more)

### Community 73 - "Division Tiers"
Cohesion: 0.15
Nodes (9): collapse_picker_divisions(), division_matches_full_detail(), _fold(), is_romanian_division(), picker_canonical_division(), picker_group_member_divisions(), _picker_groups_for_nation(), _PickerDivisionGroup (+1 more)

### Community 74 - "Fmsave Export / Test Staff Export"
Cohesion: 0.18
Nodes (18): _attribute_columns(), _clause_kind_name(), _finance_columns(), _format_money(), _num(), _pct(), _player_filter_snapshot(), _player_row() (+10 more)

### Community 75 - "Profiles Page (75)"
Cohesion: 0.15
Nodes (12): _build_profile_modal_body(), _depth_role_key(), _enrich_player_multi_year(), _focus_roles(), _focus_slot(), open_profile_modal(), open_profile_modal_from_depth(), _profile_depth_card() (+4 more)

### Community 76 - "Tests: Multi Year"
Cohesion: 0.14
Nodes (13): _newest_year_key(), list_without_growth_fields(), newest_year_key(), presence_status(), without_growth_fields(), _player(), test_combined_role_scores_renormalize_per_role(), test_growth_fields_and_pack_signature() (+5 more)

### Community 77 - "Upload Cache / Role Scoring Engine"
Cohesion: 0.15
Nodes (13): pack_signature_bits(), archetype_map_from_players(), build_partial_adjacency(), default_partial_adjacency(), score_players(), nation_counts_for_limited_divisions(), year_weights(), load_tree() (+5 more)

### Community 78 - "Fmsave Export / Test Fmsave Season Columns"
Cohesion: 0.12
Nodes (12): _column_order(), export_moneyball_csv(), _pick_history_row(), _pick_season_row(), _progress_step(), _season_has_minutes(), _track_player_load_progress(), build_player_records() (+4 more)

### Community 79 - "Depth Chart Drag"
Cohesion: 0.16
Nodes (14): collectIds(), commitInsert(), endDrag(), ensureDropLine(), ensureEndZone(), ensureTipEl(), hideDropLine(), hideTip() (+6 more)

### Community 80 - "Player Filters"
Cohesion: 0.16
Nodes (7): category_controls(), footedness_controls(), player_filters(), player_filters_host(), _pos_button(), pos_cards(), foot_filter_hints()

### Community 81 - "Role Scores View Cache"
Cohesion: 0.20
Nodes (11): clear_markdown(), get(), payload_has_scores(), project_role_rows(), put_rows(), _touch(), _reset(), test_clear_markdown() (+3 more)

### Community 82 - "Role Scores Page / Role Scoring Engine"
Cohesion: 0.11
Nodes (11): _column_display_name(), _column_full_name(), _column_header_abbr(), _header_tooltips(), _is_hybrid_column(), _strip_phase_suffix(), _table_columns(), _resolve_set_piece_profiles() (+3 more)

### Community 83 - "UI Settings (83)"
Cohesion: 0.14
Nodes (14): _default_modal_identity_fields(), default_stats_thresholds(), _looks_normalized(), modal_extra_fields(), modal_identity_scope_values(), _normalize_column_list(), normalize_modal_identity_fields(), _normalize_scope() (+6 more)

### Community 84 - "Test Player Stats / Stats Availability"
Cohesion: 0.22
Nodes (5): analyze_division_availability(), collect_limited_tracking_divisions(), detect_limited_tracking(), _outfield_limited_row(), TestLimitedTracking

### Community 85 - "Tests: Fmsave Preload Count"
Cohesion: 0.15
Nodes (7): count_matching_players(), test_identity_columns_leave_injury_blank(), _seed_cache(), _snap(), test_count_matching_players_no_managed_club(), test_count_matching_players_requires_preload(), test_count_matching_players_scope_and_filters()

### Community 86 - "Audit Column Usage"
Cohesion: 0.21
Nodes (11): Intentionally Unused Columns, _build_entries(), add(), ColumnEntry, _index_by_csv(), _load_combined_columns(), main(), _markdown() (+3 more)

### Community 87 - "Profile Save"
Cohesion: 0.25
Nodes (13): _effective_marked_keys(), _library_label(), _profiles_stats_eligible(), register_profile_save_callbacks(), _preview_marked(), _save_marked(), register_role_profile_save_callbacks(), _preview_marked() (+5 more)

### Community 88 - "Role Scores Page (88)"
Cohesion: 0.15
Nodes (10): _cached_table_chrome(), _header_phase_colors(), _is_dark(), _score_column_styles(), _score_column_tone(), _score_header_css(), _score_header_styles(), _score_styles() (+2 more)

### Community 89 - "Fmsave Export / Test Staff Export"
Cohesion: 0.18
Nodes (8): _is_unhireable_board_job(), _staff_job_raw(), _staff_passes_filters(), _staff_person_is_hireable(), test_board_jobs_are_unhireable(), test_board_only_candidates_excluded(), test_classify_eligibility_staff_not_role_scores(), test_parse_possession_authority_aliases()

### Community 90 - "Role Scores Page / Player Table UI"
Cohesion: 0.19
Nodes (9): feet_sort_key(), finance_sort_key(), name_sort_text(), _cell_number(), _column_sort_key(), _min_score_sort_key(), _normalize_min_score_quantifier(), _reorder_built_rows() (+1 more)

### Community 91 - "Tests (91)"
Cohesion: 0.15
Nodes (12): concurrency, cancel-in-progress, group, jobs, unit-tests, name, on, pull_request (+4 more)

### Community 92 - "Run Romania Tier Pipeline"
Cohesion: 0.26
Nodes (5): parse_args(), main(), parse_args(), resolve_path(), run_step()

### Community 93 - "Tests (93)"
Cohesion: 0.17
Nodes (12): if, name, run, uses, with, steps, cache, cache-dependency-path (+4 more)

### Community 95 - "Tests: Export Delete"
Cohesion: 0.42
Nodes (9): delete_files(), _pack(), _patch_uploads(), _single(), test_delete_files_empty_or_unknown(), test_delete_files_removes_selected_csvs(), test_delete_files_selected_pack_and_source_does_not_double_count(), test_preview_and_delete_cascade_referencing_pack() (+1 more)

### Community 96 - "Attr Columns"
Cohesion: 0.24
Nodes (3): attr_column(), attr_group_columns(), attr_row()

### Community 97 - "UI Settings (97)"
Cohesion: 0.18
Nodes (7): archetype_tier_ceilings(), archetype_tier_floors(), modal_identity_fields(), personality_tier_colors(), set_piece_profiles(), tier_badge_colors(), tier_weights()

### Community 98 - "Stats Availability (98)"
Cohesion: 0.24
Nodes (6): apply_limited_tracking(), _division_key(), _effective_unavailable(), has_limited_tracking(), limited_tracking_tooltip(), unavailable_stats()

### Community 99 - "Test Player Stats / Stats Scoring Engine"
Cohesion: 0.38
Nodes (3): parse_stats_export(), _csv(), TestParseStatsExport

### Community 100 - "Tests: Export Player Count"
Cohesion: 0.27
Nodes (7): count_csv_players(), _n_players_from_payload(), test_count_csv_players_empty(), test_count_csv_players_skips_blank_and_nameless(), test_count_csv_players_uses_player_column_and_semicolon(), test_n_players_from_payload_prefers_role_then_stats(), test_player_count_of_prefers_entry_then_cache()

### Community 101 - "Profile Libraries / Stats Scoring Engine"
Cohesion: 0.31
Nodes (6): stats_group_for_role_column(), refresh_goalkeeper_percentiles(), refresh_profile_percentiles(), _apply(), _apply_embedded_only(), _stats_for()

### Community 102 - "Dependabot"
Cohesion: 0.29
Nodes (6): interval, updates, directory, package-ecosystem, schedule, version

### Community 103 - "Load Fmsave Frames (103)"
Cohesion: 0.38
Nodes (3): _as_int(), build_club_competition_info(), _pick_named_competition_entry()

### Community 104 - "Fmsave Export / Load Fmsave Frames"
Cohesion: 0.29
Nodes (4): nation_name_map(), nation_filter_options(), nation_name_map(), test_nation_name_map_includes_known_ids()

### Community 105 - "Division Catalog / UI Settings"
Cohesion: 0.29
Nodes (4): decode_division_option_value(), division_option_values_for_saved(), division_values_from_options(), normalize_stats_full_detail_divisions()

### Community 106 - "Tests: Fmsave Limited Tracking"
Cohesion: 0.33
Nodes (4): is_fmsave_export(), test_is_fmsave_export_by_filename(), test_is_fmsave_export_by_tag(), test_list_limited_tracking_skips_fmsave()

### Community 107 - "Multi Year / Role Scoring Engine"
Cohesion: 0.33
Nodes (4): _row_with_growth(), growth_fields_of(), player_row_key(), _absorb()

### Community 111 - "Architecture Docs"
Cohesion: 0.40
Nodes (4): Role Eligibility (is_eligible), Group Schema Migration, Partial Position Eligibility, Position Groups

### Community 112 - "Role Scoring Engine / Role Scores Page"
Cohesion: 0.40
Nodes (3): _row_pos_groups(), matches_pos_card(), player_pos_groups()

### Community 115 - "Settings Page / UI Settings"
Cohesion: 0.67
Nodes (3): apply_salary_period_select(), normalize_salary_period(), set_salary_period()

## Knowledge Gaps
- **18 isolated node(s):** `Probe Metrics`, `Engine Detail Tiers`, `Active Career`, `Player Identity (Unique ID)`, `Python 3.12 Requirement` (+13 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1127 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `help_icon()` connect `Settings Page / Uploads Page` to `Player Stats Page`, `Profiles Page (33)`, `Save Export Page`, `Role Config Page`, `Player Table UI / Scouting Shell`, `Role Scores Page / Role Scoring Engine`, `Formations Service`, `Profiles Page / Player Modal`, `Careers Page`, `Squad Finance Page`, `Player Filters`, `Scouting Shell (17)`, `Profiles Page / Role Scoring Engine`, `Staff Scores Page`, `Profile Save`, `Uploads Page`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **What connects `Probe Metrics`, `Engine Detail Tiers`, `Active Career` to the rest of the system?**
  _18 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Player Stats Page` be split into smaller, more focused modules?**
  _Cohesion score 0.03078556263269639 - nodes in this community are weakly interconnected._
- **Why does `metric_defs()` connect `Stats Scoring Engine / Test Player Stats` to `Player Stats Page`, `Profiles Page (33)`, `Settings Page / Uploads Page`, `Player Detail Panels`, `Role Scores Page / Player Filters`, `Player Archetypes`, `Stats Detail Fitting`, `Formulas Page`, `Player Table UI / Division Tiers`, `Multi Year / Role Scoring Engine`, `Player Filters`, `Stats Threshold Packs`, `Profiles Page / Role Scoring Engine`, `Staff Export`, `Audit Column Usage`, `Multi-Year UI`, `Stats Scoring Engine / Test Player Stats`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Stats Scoring Engine / Test Player Stats` be split into smaller, more focused modules?**
  _Cohesion score 0.03795451253078372 - nodes in this community are weakly interconnected._
- **Why does `normalize()` connect `Player Stats Page` to `Settings Page / Uploads Page`, `Player Detail Panels`, `Player Archetypes`, `Role Scores Page / Role Scoring Engine`, `Profiles Page / Player Modal`, `Profiles Page / Role Scoring Engine`, `Profiles Page / Player Table UI`, `Stats Compare Modal`, `UI Settings / Player Modal`, `Profiles Page (32)`, `Profiles Page (33)`, `Role Scores Page / Player Table UI`, `Player Table UI / Scouting Shell`, `Player Modal`, `Division Catalog / Division Tiers`, `Profiles Page (48)`, `UI Settings / Settings Page`, `Stats Threshold Packs`, `Profiles Page (56)`, `Role Scores Page / Player Filters`, `Role Scores Page / Role Scoring Engine`, `Stats Detail Transform`, `Profiles Page (75)`, `UI Settings (83)`, `Role Scores Page (88)`, `UI Settings (97)`, `Division Catalog / UI Settings`, `Settings Page / UI Settings`, `UI Settings (116)`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Careers Service` be split into smaller, more focused modules?**
  _Cohesion score 0.09022907900888266 - nodes in this community are weakly interconnected._