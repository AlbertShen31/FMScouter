# Graph Report - FMScouter  (2026-12-16)

## Corpus Check
- 139 files · ~335,906 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 11, .fmf 4, .mdc 2)

## Summary
- 3732 nodes · 11101 edges · 133 communities (121 shown, 12 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 70 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d7e0df29`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- stats_page.py
- stats_scorer.py
- json
- Settings Page / Uploads Page
- stats_player_pane.py
- Player Archetypes
- Export Library / Profile Libraries
- Schedule Roster
- Role Scores Page / Role Scoring Engine
- squad_finance.py
- ensure_loaded
- Formations Service
- clicked
- normalize_career_id
- Player Table UI / Division Tiers
- Squad Finance Page
- role_meta
- Scouting Shell (17)
- Profile Libraries / Profiles Page
- Career Import
- profiles_page.py
- Staff Scores Page
- _depth_chart_player_row
- Stats Compare Modal
- Any
- Profile Libraries (25)
- Multi-Year UI
- normalize
- Uploads Page
- Upload Cache / Role Scoring Engine
- Tests: Role Scores
- role_scorer.py
- refresh_profiles_table
- _build_depth_chart
- Agent Guidance Docs / Project README
- Stats Detail Fitting
- Role Config Page
- role_scores_page.py
- Player Table UI / Scouting Shell
- Player Modal
- Formulas Page
- Fmsave Export / Test Fmsave Identity
- Fmsave Export / Test Fmsave Pick Dialog
- Division Catalog / Division Tiers
- Export Sources
- Profile Libraries / Test Player Profiles
- _build_club_divisions
- Multi Year / Role Scoring Engine
- _sort_profile_rows
- ui_settings.py
- Stats Threshold Packs
- stats_availability.py
- parse_stats_export_with_meta
- Compute Progress
- _passes_filters
- Load Fmsave Frames (55)
- _build_rows
- Nation Flags
- careers.py
- dash
- Tests: Careers
- Role Scores Page / Role Scoring Engine
- Stats Detail Transform
- Stats Scoring Engine / Test Player Stats
- refresh_table
- Scouting Shell / Profiles Page
- Run Coverage
- Save Export Page
- Personality Ranges
- test_fmsave_export_opts.py
- Unknown Divisions
- Personality Tiers
- dash_bootstrap_components
- Division Tiers
- Any
- _focus_slot
- Tests: Multi Year
- _compute_multi_year_pack
- Fmsave Export / Test Fmsave Season Columns
- Depth Chart Drag
- Player Filters
- Role Scores View Cache
- Any
- role_config.py
- cr_preview_stage_or_assign
- pathlib
- Audit Column Usage
- band_metric
- mutate_config
- nation_cell
- normalize_pct_basis
- Tests (91)
- Run Romania Tier Pipeline
- Tests (93)
- Test Player Stats / Stats Scoring Engine
- Tests: Export Delete
- Attr Columns
- player_detail.py
- classify_eligibility
- _set_piece_panel
- test_export_player_count.py
- Profile Libraries / Stats Scoring Engine
- Dependabot
- Load Fmsave Frames (103)
- _top_setpiece_entries
- contract_covers_season
- Tests: Fmsave Limited Tracking
- player_row_key
- implied_percentile_ceiling
- Architecture Docs
- phases.py
- Player Table UI (113)
- matchday_statement
- types
- minutes_status
- active_library_id
- Agent Guidance Docs (123)
- Requirements
- _role_table_styles
- _visible_shortlist_cols
- shortlist_show_finance
- commit_staging_to_slot
- _track_player_load_progress
- foot_color
- list_backups

## God Nodes (most connected - your core abstractions)
1. `normalize()` - 138 edges
2. `render_shortlist()` - 72 edges
3. `build_player_modal_body()` - 49 edges
4. `metric_defs()` - 45 edges
5. `role_meta()` - 44 edges
6. `help_icon()` - 42 edges
7. `_safe_id()` - 39 edges
8. `player_row_key()` - 34 edges
9. `get_file()` - 34 edges
10. `_depth_chart_player_row()` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Formations` --semantically_similar_to--> `Formation Hybrid Slots`  [INFERRED] [semantically similar]
  AGENTS.md → docs/ARCHITECTURE.md
- `Limited Tracking` --semantically_similar_to--> `stats_availability Category`  [INFERRED] [semantically similar]
  AGENTS.md → docs/column-usage.md
- `Profile Libraries` --semantically_similar_to--> `Profile Packs Storage`  [INFERRED] [semantically similar]
  AGENTS.md → data/profiles/README.md
- `Role Scores` --semantically_similar_to--> `Scored / Hybrid / Displayed Roles`  [INFERRED] [semantically similar]
  AGENTS.md → docs/ARCHITECTURE.md
- `Uploads / Cache` --semantically_similar_to--> `Upload Precompute Cache`  [INFERRED] [semantically similar]
  AGENTS.md → data/uploads/README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Modal Performance Hot Path Pages** — agents_profiles_depth, agents_role_scores, agents_player_stats, agents_modal_performance, agents_uploads_cache [EXTRACTED 1.00]
- **Scouting Shell Shared Page Prefixes** — docs_architecture_scouting_shell, agents_role_scores, agents_player_stats [EXTRACTED 1.00]
- **Limited Tracking Detection Flow** — agents_limited_tracking, agents_probe_metrics, agents_engine_detail_tiers, docs_column_usage_stats_availability_category [INFERRED 0.85]

## Communities (133 total, 12 thin omitted)

### Community 0 - "stats_page.py"
Cohesion: 0.07
Nodes (34): finance_sort_key(), name_sort_text(), _apply_detail_level_drop(), _banding_settings_and_limited(), _category_items(), _cell_number(), _coerce_sort_by(), _column_sort_key() (+26 more)

### Community 1 - "stats_scorer.py"
Cohesion: 0.07
Nodes (29): adaptive_metric_bound_maps(), adaptive_metric_p0(), adaptive_metric_p100(), adaptive_metric_p100_map(), benchmarks(), category_average_band(), category_label(), default_minutes_required() (+21 more)

### Community 2 - "json"
Cohesion: 0.14
Nodes (28): add_staging_item(), add_staging_ref(), clear_staging(), delete_staging_item(), ensure_slot_file_id(), _legacy_snapshot_path(), load_snapshot(), _new_file_id() (+20 more)

### Community 3 - "Settings Page / Uploads Page"
Cohesion: 0.08
Nodes (46): _app_filters_panel(), _badge_color_row(), _badge_colors_from_state(), _badge_values_for(), _card_header(), _category_options(), clear_full_detail_divisions(), _color_row() (+38 more)

### Community 4 - "stats_player_pane.py"
Cohesion: 0.12
Nodes (26): build_player_modal_body(), resolve_division_highlight(), _bars_figure(), _chart_layout(), _eval_groups_for_player(), _group_switcher(), _limited_tracking_note(), _metric_entry() (+18 more)

### Community 5 - "Player Archetypes"
Cohesion: 0.09
Nodes (27): archetype_defs(), archetype_filter_categories(), archetype_filter_options(), archetype_map_from_players(), archetypes_by_filter_category(), _data(), default_tier_ceilings(), default_tier_floors() (+19 more)

### Community 6 - "Export Library / Profile Libraries"
Cohesion: 0.09
Nodes (38): _cohort_player(), _configured_years_for_file(), edit_modal(), add_latest_year_to_pack(), _backfill_index_player_counts(), configured_years(), delete_file(), ensure_dirs() (+30 more)

### Community 7 - "Schedule Roster"
Cohesion: 0.06
Nodes (49): clear_result_selection(), _draw_buttons(), filter_opponents(), gate_opponent_draw(), _meta(), persist_result_selection(), _pick_row(), _pick_text() (+41 more)

### Community 8 - "Role Scores Page / Role Scoring Engine"
Cohesion: 0.06
Nodes (48): colored_group_abbr(), as_list(), add_all_filtered_roles(), add_combo(), _changed_or_skip(), clear_on_role_mode_change(), clear_roles(), _clicked() (+40 more)

### Community 9 - "squad_finance.py"
Cohesion: 0.11
Nodes (20): finance_sort_number(), extract_finance_fields(), detect_salary_period(), finance_row(), format_money(), format_salary_for_period(), format_signed_money(), is_gk_player() (+12 more)

### Community 10 - "ensure_loaded"
Cohesion: 0.17
Nodes (21): _atomic_write(), create_pack(), ensure_loaded(), load_pack(), _migrate_legacy(), _pack_label(), pack_options(), _pack_path() (+13 more)

### Community 11 - "Formations Service"
Cohesion: 0.08
Nodes (42): _by_index(), _collect_slots(), _draft(), filter_slot_roles(), _form_outputs(), handle_formations(), finish(), preview_slots() (+34 more)

### Community 12 - "clicked"
Cohesion: 0.08
Nodes (30): register_archetype_filter_callbacks(), _render_archetype_pct_basis_switch(), _set_archetype_pct_basis(), _toggle_archetype_filter(), register_archetype_group_callbacks(), register_modal_section_callbacks(), _switch_modal_extra_section(), clicked() (+22 more)

### Community 13 - "normalize_career_id"
Cohesion: 0.12
Nodes (19): _activate_career(), initial_active_career_store(), refresh_nav_career_options(), set_active_career_from_nav(), sync_nav_career_value_from_store(), _ui_select_value(), _career_shell(), cr_delete_career() (+11 more)

### Community 14 - "Player Table UI / Division Tiers"
Cohesion: 0.09
Nodes (21): avg_rating_identity_style(), avg_rating_rgb(), division_highlight_styles(), division_identity_style(), _division_stripe_images(), identity_data_styles(), _identity_pill_chrome(), _injury_detail() (+13 more)

### Community 15 - "Squad Finance Page"
Cohesion: 0.09
Nodes (37): parsed_historical_players(), parsed_players(), _category_fields(), _club_has_values(), _club_payload(), _club_values(), _collapsible(), _empty_statement() (+29 more)

### Community 16 - "role_meta"
Cohesion: 0.08
Nodes (29): _depth_id_column(), _role_column_meta(), _column_tone_map(), _depth_id_column(), _depth_panel(), _role_column_full_names(), phase_label(), canonical_role_ref() (+21 more)

### Community 17 - "Scouting Shell (17)"
Cohesion: 0.09
Nodes (28): _normalize_secondary(), pack_parsed(), players_for_session_store(), register_library_select_callbacks(), _has_players(), _wire_clear(), _sync_clear_enabled(), _wire_load() (+20 more)

### Community 18 - "Profile Libraries / Profiles Page"
Cohesion: 0.11
Nodes (31): persist_pf_formation(), backup_library(), _backup_path(), build_library_backup_payload(), create_library(), _default_pack_payload(), _depth_undo_path(), _ensure_backups_dir() (+23 more)

### Community 19 - "Career Import"
Cohesion: 0.14
Nodes (24): classify_import(), _coerce_number(), commit_import(), extract_players_from_csv(), extract_players_from_fm(), infer_schedule_from_bounds(), normalize_schedule(), _parse_date() (+16 more)

### Community 20 - "profiles_page.py"
Cohesion: 0.05
Nodes (58): clear_depth_compare_order_on_rev(), _depth_checked_profile_ids(), _depth_pct_basis_switcher(), _depth_rank_value(), _depth_stats_view_options(), _depth_stats_view_switcher(), _enrich_player_multi_year(), _entry_has_multi_year() (+50 more)

### Community 21 - "Staff Scores Page"
Cohesion: 0.06
Nodes (52): _attr_groups(), _attr_input(), _breakdown(), clear_attrs(), _coverage_label(), _filter_staff_rows(), _fmt_contrib_value(), _fmt_score() (+44 more)

### Community 22 - "_depth_chart_player_row"
Cohesion: 0.07
Nodes (29): injury_icon_element(), _apply_profile_division(), _attach_year_maps_from_entry(), _blank(), _by_year_metric_count(), _depth_banding_for_entry(), _depth_category_cells(), _depth_chart_player_row() (+21 more)

### Community 23 - "Stats Compare Modal"
Cohesion: 0.06
Nodes (45): _enrich_stats_player(), resolve_stats_player_for_file(), _align_metric_lists(), _bars_figure_compare(), compare_control_state(), _compare_delta_tie(), compare_eval_groups(), compare_group_switcher() (+37 more)

### Community 24 - "Any"
Cohesion: 0.10
Nodes (23): is_fully_eligible(), _attach_multi_year_row_fields(), build_role_row_snapshot(), _clean_cell(), _clean_snapshot_dict(), _column_to_role_id(), expand_role_profile_rows(), _index_by_player_name() (+15 more)

### Community 25 - "Profile Libraries (25)"
Cohesion: 0.13
Nodes (26): clear_slot_excluded(), delete_profile_with_slot_cleanup(), _entry_foot_row(), _export_pending_handled_on_slots(), _formation_slot_foot_reqs(), get_profile(), get_slot_excluded_at(), get_slot_order_ids() (+18 more)

### Community 26 - "Multi-Year UI"
Cohesion: 0.07
Nodes (29): by_year_section(), _fmt_num(), _growth_tone_colors(), _lookup_map_score(), _metric_label(), pct_basis_switcher(), _resolve_combo_meta(), _role_display_label() (+21 more)

### Community 27 - "normalize"
Cohesion: 0.07
Nodes (33): default_page_size_value(), page_size_select_data(), _score_markdown(), apply_ui_settings(), sync_rs_page_size_from_settings(), _refresh_ui_settings(), sync_page_size_choices(), apply_stats_settings() (+25 more)

### Community 28 - "Uploads Page"
Cohesion: 0.09
Nodes (37): _any_files(), _cache_status_cell(), confirm_bulk_delete(), _delete_preview_body(), delete_saved(), download_view(), _files_caption(), _files_table() (+29 more)

### Community 29 - "Upload Cache / Role Scoring Engine"
Cohesion: 0.16
Nodes (17): _cache_fingerprint(), _cache_path(), cached_role_rows(), cached_stats_percentiles(), delete_cache(), ensure_cache_dir(), _invalidate_cache_lru(), invalidate_signature_cache() (+9 more)

### Community 30 - "Tests: Role Scores"
Cohesion: 0.11
Nodes (15): score_player_role(), calculate_score(), _all_attr_codes(), _attr_lists(), _divisor(), _independent_score(), _mixed_attrs(), _pack_roles() (+7 more)

### Community 31 - "role_scorer.py"
Cohesion: 0.06
Nodes (46): sync_table_sort(), apply_personality_tier(), apply_set_piece_scores(), attr_count(), best_pos_group(), build_partial_adjacency(), coerce_foot_strength(), default_partial_adjacency() (+38 more)

### Community 32 - "refresh_profiles_table"
Cohesion: 0.06
Nodes (34): empty_depth_card_stats(), apply_depth_chart_drag(), _build_formation_xi_chart(), _build_role_table_rows(), _coerce_sort_by(), _default_sort_by(), _depth_stats_file_caches(), _display_from_cached_rows() (+26 more)

### Community 33 - "_build_depth_chart"
Cohesion: 0.05
Nodes (35): slot_foot_req_icons(), _best_slot_by_player_key(), _build_depth_chart(), _build_setpiece_chart(), _depth_chart_col_headers(), _depth_chart_empty_hint(), _depth_chart_grid_style(), _depth_chart_metric_track() (+27 more)

### Community 34 - "Agent Guidance Docs / Project README"
Cohesion: 0.06
Nodes (36): Engine Detail Tiers, FMScouter, Formations, Limited Tracking, Player Identity (Unique ID), Player Stats, Probe Metrics, Profile Libraries (+28 more)

### Community 35 - "Stats Detail Fitting"
Cohesion: 0.09
Nodes (26): _percentile_cell(), append_delta_html(), cell_number(), compare_name_key(), delta_html(), players_lookup(), score_display(), strip_cell_text() (+18 more)

### Community 36 - "Role Config Page"
Cohesion: 0.15
Nodes (22): attr_grid(), _all_roles(), _attr_pills(), _attr_row(), _attributes(), _badge(), _bar(), _group_buttons() (+14 more)

### Community 37 - "role_scores_page.py"
Cohesion: 0.04
Nodes (74): status_markdown(), find_parsed_player(), apply_division_limited_flag(), division_tooltip_entry(), feet_cell(), feet_sort_key(), finance_display(), injury_cell() (+66 more)

### Community 38 - "Player Table UI / Scouting Shell"
Cohesion: 0.10
Nodes (26): archetype_filter_control(), player_modal(), band_legend(), _center_non_identity_css(), _feet_css(), player_data_table(), style_cell(), style_cell_conditional() (+18 more)

### Community 39 - "Player Modal"
Cohesion: 0.10
Nodes (25): stats_player_for_pct_basis(), _archetype_chip_elements(), _archetype_empty_placeholder(), _archetype_group_buttons(), _archetype_group_switcher(), _archetypes_section_frame(), _as_field_rows(), _current_season_player() (+17 more)

### Community 40 - "Formulas Page"
Cohesion: 0.12
Nodes (22): role(), _accordion(), _adjusted_formula_line(), _bullets(), _detail_levels_config(), _detail_transform_coeff_block(), _faq_item(), _faq_panel() (+14 more)

### Community 41 - "Fmsave Export / Test Fmsave Identity"
Cohesion: 0.07
Nodes (33): _attribute_columns(), _best_pos(), _clause_kind_name(), _combine_positions(), flush_run(), competition_name_map(), _expires(), _finance_columns() (+25 more)

### Community 42 - "Fmsave Export / Test Fmsave Pick Dialog"
Cohesion: 0.08
Nodes (20): cr_browse_fm(), _default_path_hint(), load_schedule(), default_fm26_games_dir(), default_fm_games_dir(), default_fm_games_dirs(), default_save_path(), _dialog_initial_dir() (+12 more)

### Community 43 - "Division Catalog / Division Tiers"
Cohesion: 0.08
Nodes (22): apply_division_tier(), classify_division(), collapse_picker_divisions(), division_sort_key(), is_romanian_division(), romanian_division_names(), tier_sort_key(), collect_division_nation_pairs() (+14 more)

### Community 44 - "Export Sources"
Cohesion: 0.16
Nodes (11): sync_rs_source_legend(), export_source_legend(), merge_squad_and_scouting(), name_with_source_html(), normalize_export_source(), source_label(), _tag_row(), test_merge_prefers_squad_on_duplicate_keys() (+3 more)

### Community 45 - "Profile Libraries / Test Player Profiles"
Cohesion: 0.10
Nodes (23): auto_rank_depth_all(), auto_rank_depth_role(), auto_rank_all_roles_by_score(), auto_rank_role_by_score(), auto_rank_slot_by_score(), compact_depth_ranks(), delete_profile(), _entry_role() (+15 more)

### Community 46 - "_build_club_divisions"
Cohesion: 0.13
Nodes (12): _build_club_divisions(), _build_club_divisions_scoped(), _club_nation_id(), _club_slot0_team_id(), _is_cupish_competition_name(), _is_division_shaped(), _lookup_clubs_by_uid(), _pick_named_competition() (+4 more)

### Community 47 - "Multi Year / Role Scoring Engine"
Cohesion: 0.15
Nodes (21): _all_metric_ids(), attach_role_scores_by_year(), combined_role_scores(), _index_by_key(), list_without_growth_fields(), _merge_count(), _merge_per90(), _merge_percent() (+13 more)

### Community 48 - "_sort_profile_rows"
Cohesion: 0.22
Nodes (7): _cell_number(), _is_percentile_sort_column(), _profile_sort_key(), _sort_profile_rows(), pct_key(), _sort_role_rows(), _strip_cell()

### Community 49 - "ui_settings.py"
Cohesion: 0.05
Nodes (61): iter_modal_field_defs(), apply_preferred_theme_select(), handle_ui_settings(), preview_hist(), _save_settings_pack(), _set_piece_profiles_from_state(), active_id(), _active_id() (+53 more)

### Community 50 - "Stats Threshold Packs"
Cohesion: 0.20
Nodes (24): handle_thresh_packs(), active_id(), _active_id(), _builtin_pack(), builtin_thresholds(), clear_default_overrides(), create_pack(), has_default_overrides() (+16 more)

### Community 51 - "stats_availability.py"
Cohesion: 0.06
Nodes (32): analyze_division_availability(), apply_limited_tracking(), availability_config(), collect_limited_tracking_divisions(), _csv_value(), detect_limited_tracking(), _division_is_limited_tracking(), _division_key() (+24 more)

### Community 52 - "parse_stats_export_with_meta"
Cohesion: 0.11
Nodes (14): extract_injury_fields(), _present_csv_text(), sniff_delimiter(), unique_headers(), load_squad_finance(), classify_best_pos(), extract_set_piece_stats(), has_scorable_minutes() (+6 more)

### Community 53 - "Compute Progress"
Cohesion: 0.10
Nodes (25): upload_error(), cr_poll_progress(), _any_computable(), apply_roll_forward(), compute_all_saved(), compute_saved(), create_multi_year_pack(), recompute_after_multi_year_edit() (+17 more)

### Community 54 - "_passes_filters"
Cohesion: 0.19
Nodes (11): _club_search_text(), _filters_active(), normalize_height_bounds(), parse_height_select(), _passes_filters(), _player_in_pos_groups(), _player(), test_normalize_height_bounds_full_range_is_inactive() (+3 more)

### Community 55 - "Load Fmsave Frames (55)"
Cohesion: 0.11
Nodes (16): generate(), resolve_year_csv(), ClubCompetitionInfo, export_names_path(), main(), names_export_frame(), nation_label(), nation_mask() (+8 more)

### Community 56 - "_build_rows"
Cohesion: 0.07
Nodes (27): identity_header_name(), identity_header_tooltips(), _profile_identity_columns(), _role_table_columns(), apply_salary_period_select(), _avg_category_columns(), _avg_header_name(), _band_group_cat() (+19 more)

### Community 57 - "Nation Flags"
Cohesion: 0.15
Nodes (15): flag_icon_src(), _iso_to_flag(), iter_nation_flags(), nation_flag_emoji(), nation_flag_emojis(), nation_flag_html(), nation_iso2(), _nation_iso2() (+7 more)

### Community 58 - "careers.py"
Cohesion: 0.14
Nodes (30): cr_create_career(), cr_rename_career(), _career_dir(), career_options(), career_root(), career_select_options(), delete_career(), _ensure_root() (+22 more)

### Community 59 - "dash"
Cohesion: 0.11
Nodes (12): sync_mantine_theme(), toggle_theme(), navbar_active_career_control(), section_card_header(), _effective_marked_keys(), _library_label(), _profiles_stats_eligible(), register_role_profile_save_callbacks() (+4 more)

### Community 60 - "Tests: Careers"
Cohesion: 0.13
Nodes (25): apply_season_schedule(), import_csv_to_career(), create_career(), get_season(), get_season_schedule(), list_seasons(), list_staging(), _normalize_season_schedule() (+17 more)

### Community 61 - "Role Scores Page / Role Scoring Engine"
Cohesion: 0.10
Nodes (13): _position_eligibility_for_role(), _band_cut_kwargs(), _band_floor_value(), _combined_band_counts(), _depth_card_stats(), _second_highest_band_floor(), sync_auto_min_score(), apply_combos() (+5 more)

### Community 62 - "Stats Detail Transform"
Cohesion: 0.14
Nodes (18): apply_detail_level_to_threshold_tree(), apply_transform(), benchmark_reference_level(), _config(), default_export_level(), detail_level_options(), engine_detail_level_for_division(), engine_detail_level_for_player() (+10 more)

### Community 63 - "Stats Scoring Engine / Test Player Stats"
Cohesion: 0.14
Nodes (14): pick(), _first_parsed(), _goals_from_xg_overperformance(), _is_per90_alias(), _minutes_for_per90(), parse_number(), _per90_from_total(), _pick_goals_per90() (+6 more)

### Community 64 - "refresh_table"
Cohesion: 0.08
Nodes (39): finance_tooltip_entry(), parsed_scouting_players(), _normalize_player_view(), sync_pf_minutes_from_settings(), _archetype_match_keys(), _build_stats_compare_body(), _clicked(), _default_threshold_tree() (+31 more)

### Community 65 - "Scouting Shell / Profiles Page"
Cohesion: 0.15
Nodes (7): append_ordered_keys(), merge_ordered_keys(), register_marks_callbacks(), _clear_marks_on_upload(), _select_all_visible(), _sync_marks(), select_all_profiles()

### Community 66 - "Run Coverage"
Cohesion: 0.16
Nodes (14): file_rows(), format_markdown(), format_text(), _load_coverage(), main(), _package_of(), package_rows(), _require_dev_deps() (+6 more)

### Community 67 - "Save Export Page"
Cohesion: 0.22
Nodes (16): _batch_status_children(), _filters_payload(), _is_staff_kind(), _match_count_children(), _parse_nation_ids(), _preload_status_children(), _resolve_save_paths(), _staff_filters_payload() (+8 more)

### Community 68 - "Personality Ranges"
Cohesion: 0.17
Nodes (13): _as_range(), _data(), estimate_hidden_ranges(), format_range(), intersect_ranges(), _lerp_rgb(), _lookup(), _norm_key() (+5 more)

### Community 69 - "test_fmsave_export_opts.py"
Cohesion: 0.11
Nodes (14): count_matching_staff(), _export_ready_players(), export_staff_csv(), _normalize_staff_scope(), _preload_cache_key(), prepare_filters(), _staff_include(), _take_preloaded_export_players() (+6 more)

### Community 70 - "Unknown Divisions"
Cohesion: 0.18
Nodes (13): _blank(), _entry_key(), flush_unknown_divisions(), _load_file(), _merge(), record_unknown_division(), _utc_now(), _isolate() (+5 more)

### Community 71 - "Personality Tiers"
Cohesion: 0.15
Nodes (11): player_personality_section(), attr_help(), classify_personality(), _data(), _norm_key(), personality_tier_style(), _personality_to_tier(), tier_defs() (+3 more)

### Community 72 - "dash_bootstrap_components"
Cohesion: 0.11
Nodes (22): help_card_header(), help_icon(), profile_save_panel(), job_busy_overlay(), cr_clear_fm_on_csv(), layout(), _merge_seasons_with_staging(), _seasons_table() (+14 more)

### Community 73 - "Division Tiers"
Cohesion: 0.19
Nodes (7): division_matches_full_detail(), _fold(), picker_canonical_division(), picker_group_member_divisions(), _picker_groups_for_nation(), _PickerDivisionGroup, _nation_abbr_lookup()

### Community 74 - "Any"
Cohesion: 0.14
Nodes (19): _format_money(), _is_unhireable_board_job(), _players_for_club(), _preload_public_meta(), preload_save_players(), preload_save_staff(), _scope_player_list(), _staff_ability_cells() (+11 more)

### Community 75 - "_focus_slot"
Cohesion: 0.13
Nodes (14): _build_profile_modal_body(), _depth_metric_ids(), _focus_slot(), open_profile_compare(), open_profile_modal(), open_profile_modal_from_depth(), _profile_stats_group(), _profiles_for_compare() (+6 more)

### Community 76 - "Tests: Multi Year"
Cohesion: 0.18
Nodes (11): newest_year_key(), overlay_player_pct_basis(), presence_status(), _player(), test_combined_role_scores_renormalize_per_role(), test_growth_fields_and_pack_signature(), test_merge_per90_is_minutes_and_weight_weighted(), test_merge_year_maps_presence_and_stats() (+3 more)

### Community 77 - "_compute_multi_year_pack"
Cohesion: 0.13
Nodes (19): pack_signature_bits(), stamp_high_archetypes(), default_partial_eligibility_rules(), nation_counts_for_limited_divisions(), year_weights(), load_tree(), cache_status_light(), _canonical_json() (+11 more)

### Community 78 - "Fmsave Export / Test Fmsave Season Columns"
Cohesion: 0.12
Nodes (14): _column_order(), export_moneyball_csv(), _normalize_scope(), _num(), _pct(), _pick_history_row(), _pick_season_row(), _season_columns() (+6 more)

### Community 79 - "Depth Chart Drag"
Cohesion: 0.16
Nodes (14): collectIds(), commitInsert(), endDrag(), ensureDropLine(), ensureEndZone(), ensureTipEl(), hideDropLine(), hideTip() (+6 more)

### Community 80 - "Player Filters"
Cohesion: 0.16
Nodes (8): archetype_filter_buttons(), category_controls(), footedness_controls(), player_filters(), player_filters_host(), _pos_button(), pos_cards(), _render_archetype_filter_buttons()

### Community 81 - "Role Scores View Cache"
Cohesion: 0.19
Nodes (12): clear_markdown(), get(), payload_has_scores(), project_role_rows(), put_rows(), rows_from_payload(), _touch(), _reset() (+4 more)

### Community 82 - "Any"
Cohesion: 0.10
Nodes (15): _as_float(), club_sustainability(), division_change_amounts(), player_wage_after_division(), player_wage_for_year(), player_wage_outlook(), projected_annual_fees(), projected_annual_wages() (+7 more)

### Community 83 - "role_config.py"
Cohesion: 0.16
Nodes (14): _apply_lists(), _apply_overlay(), _apply_roles(), _attr_lists(), attr_tier(), clear_role(), is_modified(), migrate_group_ids() (+6 more)

### Community 84 - "cr_preview_stage_or_assign"
Cohesion: 0.17
Nodes (12): decode_upload(), cr_preview_stage_or_assign(), _assign_staging(), _csv_items(), _fail(), _finish_file(), _mark_file(), _peek_one() (+4 more)

### Community 85 - "pathlib"
Cohesion: 0.16
Nodes (9): clear_preload_cache(), count_matching_players(), setup_function(), _seed_cache(), setup_function(), _snap(), test_count_matching_players_no_managed_club(), test_count_matching_players_requires_preload() (+1 more)

### Community 86 - "Audit Column Usage"
Cohesion: 0.21
Nodes (11): Intentionally Unused Columns, _build_entries(), add(), ColumnEntry, _index_by_csv(), _load_combined_columns(), main(), _markdown() (+3 more)

### Community 87 - "band_metric"
Cohesion: 0.18
Nodes (7): band_metric(), format_metric_display(), _metric_bound_lookup(), resolve_thresholds(), storage_category(), TestBandEveryMetric, TestDisplayHelpers

### Community 88 - "mutate_config"
Cohesion: 0.21
Nodes (11): _clicked(), mutate_config(), on_pack_change(), pick_role(), set_group(), set_new_mode(), set_paint(), set_phase() (+3 more)

### Community 89 - "nation_cell"
Cohesion: 0.17
Nodes (7): _blank_nation(), nation_cell(), nation_fields(), nation_flag_nodes(), nation_flags_text(), nation_tooltip_entry(), nation_tooltip_text()

### Community 90 - "normalize_pct_basis"
Cohesion: 0.23
Nodes (8): hydrate_st_page_persist(), _persist_include_incomplete(), save_st_page_persist(), set_stats_modal_pct_basis(), _st_persist_has_state(), normalize_pct_basis(), normalize_value_mode(), stats_for_value_mode()

### Community 91 - "Tests (91)"
Cohesion: 0.15
Nodes (12): concurrency, cancel-in-progress, group, jobs, unit-tests, name, on, pull_request (+4 more)

### Community 92 - "Run Romania Tier Pipeline"
Cohesion: 0.33
Nodes (4): main(), parse_args(), resolve_path(), run_step()

### Community 93 - "Tests (93)"
Cohesion: 0.17
Nodes (12): if, name, run, uses, with, steps, cache, cache-dependency-path (+4 more)

### Community 94 - "Test Player Stats / Stats Scoring Engine"
Cohesion: 0.18
Nodes (4): estimate_percentile(), _lerp_rgb(), percentile_color(), TestPercentileMath

### Community 95 - "Tests: Export Delete"
Cohesion: 0.42
Nodes (9): delete_files(), _pack(), _patch_uploads(), _single(), test_delete_files_empty_or_unknown(), test_delete_files_removes_selected_csvs(), test_delete_files_selected_pack_and_source_does_not_double_count(), test_preview_and_delete_cascade_referencing_pack() (+1 more)

### Community 96 - "Attr Columns"
Cohesion: 0.24
Nodes (3): attr_column(), attr_group_columns(), attr_row()

### Community 97 - "player_detail.py"
Cohesion: 0.10
Nodes (23): player_supports_pct_basis(), _format_minutes_identity(), _merge_stats_identity(), _metrics_values(), _normalize_eval_group(), _player_attr_row(), player_attributes(), player_is_gk() (+15 more)

### Community 98 - "classify_eligibility"
Cohesion: 0.23
Nodes (9): _has_stats_columns(), classify_eligibility(), _has_aliases(), _has_fees(), _has_player_info(), _has_salary(), _has_transfer_value(), _header_bases() (+1 more)

### Community 99 - "_set_piece_panel"
Cohesion: 0.20
Nodes (8): _field_label(), _help_icon(), _hybrid_roles_panel(), _no_match_placeholder(), _phase_legend(), _set_piece_check_label(), _set_piece_panel(), set_piece_hint()

### Community 100 - "test_export_player_count.py"
Cohesion: 0.12
Nodes (13): count_csv_players(), csv_player_keys(), player_count_of(), player_count_phrase(), player_count_suffix(), select_options(), test_count_csv_players_empty(), test_count_csv_players_skips_blank_and_nameless() (+5 more)

### Community 101 - "Profile Libraries / Stats Scoring Engine"
Cohesion: 0.43
Nodes (5): stats_group_for_role_column(), refresh_profile_percentiles(), _apply(), _apply_embedded_only(), _stats_for()

### Community 102 - "Dependabot"
Cohesion: 0.29
Nodes (6): interval, updates, directory, package-ecosystem, schedule, version

### Community 103 - "Load Fmsave Frames (103)"
Cohesion: 0.38
Nodes (3): _as_int(), build_club_competition_info(), _pick_named_competition_entry()

### Community 104 - "_top_setpiece_entries"
Cohesion: 0.20
Nodes (5): _entry_strong_feet(), _filter_setpiece_squad_entries(), _resolve_setpiece_formation_id(), _top_setpiece_entries(), _entry_looks_like_gk()

### Community 105 - "contract_covers_season"
Cohesion: 0.29
Nodes (5): _as_expires_date(), contract_covers_season(), parse_contract_expires(), season_end_date(), test_contract_expires_and_season_coverage()

### Community 106 - "Tests: Fmsave Limited Tracking"
Cohesion: 0.33
Nodes (4): is_fmsave_export(), test_is_fmsave_export_by_filename(), test_is_fmsave_export_by_tag(), test_list_limited_tracking_skips_fmsave()

### Community 107 - "player_row_key"
Cohesion: 0.27
Nodes (6): _row_with_growth(), growth_fields_of(), player_row_key(), growth_fields_by_player_key(), _absorb(), growth_fields_for_player()

### Community 108 - "implied_percentile_ceiling"
Cohesion: 0.22
Nodes (4): implied_percentile_ceiling(), implied_percentile_floor(), xg_prevented_p100(), TestAdaptiveBounds

### Community 111 - "Architecture Docs"
Cohesion: 0.40
Nodes (4): Role Eligibility (is_eligible), Group Schema Migration, Partial Position Eligibility, Position Groups

### Community 112 - "phases.py"
Cohesion: 0.25
Nodes (6): phase_is_gk(), phase_matches(), pretty_role_name(), role_sort_key(), is_gk_role(), role_cfg()

### Community 114 - "matchday_statement"
Cohesion: 0.25
Nodes (5): default_matchday_keys(), _index_by_key(), matchday_statement(), restore_matchday_keys(), test_load_squad_finance_and_matchday_statement()

### Community 116 - "minutes_status"
Cohesion: 0.40
Nodes (4): _depth_mins_cell(), _minutes_cell(), minutes_color(), minutes_status()

### Community 122 - "active_library_id"
Cohesion: 0.16
Nodes (17): _refresh_library_options(), create_profile_library(), delete_profile_library(), _load_depth_undo(), restore_profile_library(), switch_profile_library(), exists(), active_library_id() (+9 more)

### Community 126 - "_role_table_styles"
Cohesion: 0.40
Nodes (4): _pf_col_box(), _role_metric_styles(), _role_table_styles(), _table_header_styles()

### Community 127 - "_visible_shortlist_cols"
Cohesion: 0.33
Nodes (4): _table_role_columns(), _visible_shortlist_cols(), expand_view_role_columns(), set_piece_columns()

### Community 128 - "shortlist_show_finance"
Cohesion: 0.40
Nodes (4): persist_st_show_finance(), _squad_has_shortlist_finance(), sync_st_show_finance_controls(), shortlist_show_finance()

### Community 129 - "commit_staging_to_slot"
Cohesion: 0.40
Nodes (4): auto_assign_staged(), commit_staging_to_slot(), get_staging_item(), slot_occupied()

### Community 130 - "_track_player_load_progress"
Cohesion: 0.33
Nodes (3): _progress_step(), _track_player_load_progress(), build_player_records()

### Community 131 - "foot_color"
Cohesion: 0.50
Nodes (3): foot_color(), footprint_svg(), _side()

### Community 132 - "list_backups"
Cohesion: 0.50
Nodes (3): backup_profile_library(), backup_options(), list_backups()

## Knowledge Gaps
- **18 isolated node(s):** `Group Schema Migration`, `Partial Position Eligibility`, `Active Career`, `fmsave Dependency`, `Engine Detail Tiers` (+13 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1070 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `metric_defs()` connect `stats_scorer.py` to `stats_page.py`, `Settings Page / Uploads Page`, `stats_player_pane.py`, `Player Archetypes`, `Player Table UI / Division Tiers`, `profiles_page.py`, `_depth_chart_player_row`, `Multi-Year UI`, `_build_depth_chart`, `Stats Detail Fitting`, `Formulas Page`, `Multi Year / Role Scoring Engine`, `Stats Threshold Packs`, `parse_stats_export_with_meta`, `_build_rows`, `Stats Scoring Engine / Test Player Stats`, `Player Filters`, `Audit Column Usage`, `band_metric`, `player_detail.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **What connects `Group Schema Migration`, `Partial Position Eligibility`, `Active Career` to the rest of the system?**
  _18 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `stats_page.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07137254901960784 - nodes in this community are weakly interconnected._
- **Why does `_projection_figure()` connect `Squad Finance Page` to `stats_player_pane.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `stats_scorer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07062146892655367 - nodes in this community are weakly interconnected._
- **Why does `Column & Metric Usage Reference` connect `Agent Guidance Docs / Project README` to `Audit Column Usage`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.1362126245847176 - nodes in this community are weakly interconnected._