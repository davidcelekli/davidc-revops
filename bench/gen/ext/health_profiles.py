"""What each cohort 3 company would put in a health score: pricing, product, the inputs its business really has.

Read by health_options.py. A dimension the renewals skill has no value for stays "" (a pallet pool is not a marketplace,
a town hall is not mid-market): the method says a dimension that is not stated never rules a signal out.

  pricing   seat, usage, hybrid, services-heavy, marketplace or ""
  product   application, api, data, infrastructure or ""
  columns   which of logins / seats the company can count at all ("ls", "l", "s", "")
  links     systems its customers connect (key_integrations); steps: what "live" means there (success_milestones)
  own       three signals of its own: (name, healthier when, scale). scale None = the profile does not mention the signal,
            so the method ranks it by percentile and takes higher as healthier
"""
from collections import namedtuple

Fit = namedtuple("Fit", "pricing product columns links steps own")


def fit(pricing, product, columns, links, steps, *own):
    return Fit(pricing, product, columns, links.split(), steps.split(), [(n, d, s) for n, d, s in own])


H, L = "higher", "lower"
FITS = {
    "korvanta": fit("", "", "", "", "", ("season_order_vs_plan", H, "share"), ("credit_line_used", L, "share"), ("agronomist_visits", H, None)),
    "agrisolvy": fit("hybrid", "application", "ls", "", "first_block_flown spray_map_exported whole_farm_mapped",
                     ("hectares_analysed", H, "trend"), ("drone_days_grounded", L, "share"), ("field_days_attended", H, None)),
    "medrovik": fit("", "", "s", "", "", ("pumps_certified_in_date", H, "share"), ("repair_days_open", L, "score"), ("ward_training_hours", H, None)),
    "otavelle": fit("hybrid", "", "ls", "", "first_fitting_done tuning_training_done reorder_set_up",
                    ("remote_tuning_sessions", H, "trend"), ("devices_returned", L, "share"), ("tip_boxes_ordered", H, None)),
    "civarno": fit("seat", "application", "ls", "gis_layer finance_ledger payment_portal", "permit_types_loaded inspectors_trained portal_open",
                   ("permits_issued_online", H, "share"), ("council_review_score", H, "score"), ("clerk_training_hours", H, None)),
    "byrovand": fit("services-heavy", "", "", "", "scanning_rules_agreed pilot_boxes_indexed first_registry_live",
                    ("boxes_delivered_vs_plan", H, "share"), ("reindexing_rate", L, "share"), ("call_offs_placed", H, None)),
    "tenderlox": fit("", "infrastructure", "s", "", "", ("radios_keyed_in_date", H, "share"), ("link_plan_quality", H, "score"), ("exercise_days", H, None)),
    "skolvente": fit("seat", "application", "ls", "pupil_register municipal_login", "timetable_published parents_invited",
                     ("parents_signed_in", H, "share"), ("timetable_errors", L, "score"), ("substitute_plans", H, None)),
    "tutoriqa": fit("hybrid", "application", "ls", "campus_login gradebook", "",
                    ("exams_finished", H, "trend"), ("tutor_answer_rating", H, "score"), ("teachers_invited", H, None)),
    "fraxolog": fit("seat", "application", "ls", "load_board carrier_portal accounting_export", "",
                    ("loads_booked_in_app", H, "share"), ("empty_mile_alerts_ignored", L, "share"), ("carriers_onboarded", H, None)),
    "portalune": fit("usage", "data", "l", "", "", ("ports_queried", H, "trend"), ("stale_feed_share", L, "share"), ("analyst_exports", H, None)),
    "haulbrix": fit("", "", "", "", "", ("crates_returned_on_time", H, "share"), ("lost_crate_dispute_share", L, "share"), ("collection_bookings", H, None)),
    "gridovar": fit("services-heavy", "", "", "", "site_accepted operators_trained first_capacity_test",
                    ("battery_availability", H, "share"), ("alarm_response_score", H, "score"), ("plant_visits", H, None)),
    "voltumi": fit("usage", "api", "l", "chiller_controller meter_feed", "", ("megawatt_hours_managed", H, "trend"),
                   ("manual_override_share", L, "share"), ("sites_connected", H, None)),
    "solanque": fit("", "", "", "", "panels_fitted grid_meter_connected app_paired",
                    ("output_vs_forecast", H, "share"), ("cleaning_overdue_share", L, "share"), ("referrals_made", H, None)),
    "hotelvyn": fit("seat", "application", "ls", "booking_engine door_locks accounting_export", "", ("rooms_cleaned_in_app", H, "share"),
                    ("double_bookings", L, "score"), ("guest_messages_sent", H, None)),
    "tavolzi": fit("hybrid", "application", "s", "kitchen_screen delivery_orders", "", ("card_payments", H, "trend"),
                   ("refund_share", L, "share"), ("gift_cards_sold", H, None)),
    "spotvelde": fit("", "", "", "", "", ("airtime_booked_vs_agreement", H, "share"), ("spots_rejected", L, "share"), ("campaign_briefs", H, None)),
    "podrelle": fit("marketplace", "application", "l", "", "", ("bookings_repeated", H, "share"), ("host_declines", L, "share"), ("shows_followed", H, None)),
    "crewmundo": fit("services-heavy", "", "", "", "site_induction_done shift_rota_agreed first_month_billed",
                     ("shifts_filled", H, "share"), ("worker_no_shows", L, "share"), ("branch_reviews", H, None)),
    "shiftaloe": fit("marketplace", "application", "l", "", "", ("shifts_claimed_in_a_day", H, "share"), ("late_cancellations", L, "share"),
                     ("nurses_favourited", H, None)),
    "lexumbra": fit("services-heavy", "", "", "", "coding_manual_signed pilot_matter_reviewed", ("review_accuracy", H, "share"),
                    ("rework_share", L, "share"), ("matters_opened", H, None)),
    "clausarium": fit("hybrid", "application", "ls", "contract_archive word_plugin", "", ("reviews_accepted", H, "share"),
                      ("playbook_coverage", H, "score"), ("clauses_saved", H, None)),
    "betonrix": fit("services-heavy", "", "", "", "drawings_signed first_pour_passed", ("pours_on_schedule", H, "share"),
                    ("crane_waiting_share", L, "share"), ("site_walks", H, None)),
    "scaffoldine": fit("seat", "application", "ls", "accounting_package payroll_export", "", ("drawings_opened_on_site", H, "share"),
                       ("plans_out_of_date", L, "share"), ("subcontractors_invited", H, None)),
    "trialvane": fit("services-heavy", "", "", "", "protocol_loaded nurses_cleared first_visit_done", ("visits_in_window", H, "share"),
                     ("protocol_deviations", L, "score"), ("sponsor_calls", H, None)),
    "vialtrop": fit("", "", "s", "", "lane_validated staff_trained", ("boxes_back_on_time", H, "share"), ("temperature_excursions", L, "score"),
                    ("routes_added", H, None)),
    "tradozzle": fit("marketplace", "", "l", "", "", ("listings_with_photos", H, "share"), ("buyer_no_reply_share", L, "share"), ("machines_relisted", H, None)),
    "tokenwharf": fit("usage", "api", "l", "", "", ("models_routed", H, "trend"), ("failed_request_share", L, "share"), ("fallback_rules", H, None)),
    "voxumi": fit("usage", "api", "l", "call_recorder subtitle_editor", "", ("audio_hours", H, "trend"), ("word_error_share", L, "share"),
                  ("custom_words_added", H, None)),
    "semvektra": fit("usage", "api", "l", "vector_store search_service", "", ("embedding_calls", H, "trend"), ("reindex_lag", L, "score"),
                     ("corpora_added", H, None)),
    "synthellor": fit("seat", "data", "ls", "", "sample_approved first_model_trained", ("variants_accepted", H, "share"),
                      ("label_fault_share", L, "share"), ("scenes_requested", H, None)),
    "firmadello": fit("usage", "data", "l", "crm_sync risk_engine", "", ("records_matched", H, "share"), ("stale_record_share", L, "share"),
                      ("lists_enriched", H, None)),
    "nebuvia": fit("hybrid", "data", "ls", "crop_planner claims_system", "", ("forecast_calls", H, "trend"), ("probe_outage_share", L, "share"),
                   ("alerts_configured", H, None)),
    "locksmara": fit("hybrid", "infrastructure", "s", "residents_app property_system", "", ("doors_online", H, "share"), ("lockout_calls", L, "score"),
                     ("visitor_passes", H, None)),
    "kioskara": fit("hybrid", "infrastructure", "s", "stock_system", "", ("freezers_restocked_on_time", H, "share"), ("sensor_faults", L, "score"),
                    ("items_per_visit", H, None)),
    "kafferino": fit("", "", "", "", "lease_signed barista_course_passed opening_day", ("beans_bought_vs_plan", H, "share"),
                     ("hygiene_findings", L, "score"), ("menu_trials", H, None)),
    "mopsworth": fit("", "", "", "", "", ("jobs_booked_centrally", H, "share"), ("complaint_share", L, "share"), ("crew_courses", H, None)),
    "notarille": fit("", "application", "l", "calendar_sync letting_portal", "", ("envelopes_completed", H, "share"), ("failed_card_share", L, "share"),
                     ("templates_made", H, None)),
    "pixelorne": fit("hybrid", "application", "ls", "shop_connector", "", ("photos_published", H, "share"), ("edits_undone", L, "share"), ("presets_saved", H, None)),
    "quillfen": fit("", "", "", "", "", ("instruments_in_date", H, "share"), ("repeat_failures", L, "share"), ("visits_kept", H, None)),
    "grantolio": fit("seat", "application", "ls", "", "first_draft_sent first_grant_won", ("drafts_submitted", H, "share"), ("drafts_abandoned", L, "share"),
                     ("funders_saved", H, None)),
    "satellune": fit("services-heavy", "infrastructure", "", "", "licence_granted antenna_aligned first_pass_tracked", ("passes_completed", H, "share"),
                     ("downlink_errors", L, "score"), ("operators_certified", H, None)),
    "amalgora": fit("seat", "application", "ls", "payroll_link bank_feed", "", ("month_end_closed_on_time", H, "share"), ("duplicate_logins", L, "share"),
                    ("reports_scheduled", H, None)),
    "pawmetrik": fit("seat", "application", "ls", "insurer_claims lab_results", "", ("claims_sent_online", H, "share"), ("missed_reminders", L, "share"),
                     ("owners_on_app", H, None)),
    "underwrixa": fit("hybrid", "application", "ls", "policy_system broker_inbox", "backtest_passed first_line_live", ("cases_straight_through", H, "share"),
                      ("referral_overrides", L, "share"), ("rules_tuned", H, None)),
    "helpdrona": fit("usage", "application", "l", "help_desk order_system", "", ("tickets_resolved_alone", H, "share"), ("resolution_disputes", L, "share"),
                     ("articles_added", H, None)),
    "mainfrost": fit("usage", "infrastructure", "l", "", "", ("partitions_monitored", H, "share"), ("alert_noise", L, "score"), ("runbooks_linked", H, None)),
    "orbisuite": fit("seat", "application", "ls", "hr_module supply_module", "", ("processes_automated", H, "share"), ("support_cases_reopened", L, "share"),
                     ("admins_certified", H, None)),
    "telquora": fit("usage", "infrastructure", "l", "meter_platform billing_feed", "", ("devices_reporting", H, "share"), ("devices_unreconciled", L, "share"),
                    ("sims_activated", H, None)),
}
OTHER = fit("", "", "", "", "", ("orders_vs_plan", H, "share"), ("open_complaints", L, "share"), ("review_meetings", H, None))
MOTION = {"plg": "plg", "sales_led": "sales-led", "hybrid": "hybrid"}
SEGMENT = {"smb": "smb", "consumer_like_smb": "smb", "mid_market": "mid-market", "enterprise": "enterprise"}  # public bodies and vendors: not stated
