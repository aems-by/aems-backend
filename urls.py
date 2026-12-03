from enum import Enum


class URLs(Enum):
    # auth
    auth_prefix = "/api/auth"
    auth_tags = ["auth"]
    authenticate = "/authenticate"
    login = "/login"
    logout = "/logout"
    first_login = "/first_login"
    reset_password = "/reset_password"
    verify_email_code = "/verify_email_code"
    resend_verification_code = "/resend_verification_code"

    # webauthn (вход и привязка ключа — Face ID / Touch ID / passkey)
    webauthn_register_options = "/webauthn/register/options"
    webauthn_register_verify = "/webauthn/register/verify"
    webauthn_credentials = "/webauthn/credentials"
    webauthn_credential_delete = "/webauthn/credential/delete"
    webauthn_login_options = "/webauthn/login/options"
    webauthn_login_verify = "/webauthn/login/verify"

    # event
    event_prefix = "/api/event"
    event_tags = ["event"]
    get_event_by_id = "/event/get_by_id"
    event = "/event"
    get_event_with_nominations = "/events_with_nominations"
    get_events_related_to_date = "/get_events_related_to_date"
    get_event_with_nominations_by_owner = "/events_with_nominations_by_owner"
    get_event_teams_not_related = "/get_event_teams_not_related"
    get_event_with_nominations_by_judge_in_command = (
        "/events_with_nominations_by_judge_in_command"
    )
    get_event_with_nominations_and_team_participants = (
        "/get_event_with_nominations_and_team_participants"
    )
    get_event_with_team_participants = "/get_event_with_team_participants"
    get_all_events_judged_nominations = "/get_all_events_judged_nominations"
    update_logo = "/event_update_logo"
    update_rules = "/event_update_doc"
    delete_event = "/delete_event"
    upload_event_photos = "/upload_event_photos"
    get_event_photos = "/get_event_photos"
    delete_event_photos = "/delete_event_photos"

    # match
    match_prefix = "/api/match"
    match_tags = ["match"]
    get_group_matches = "/get_group_matches"
    get_bracket_matches = "/get_bracket_matches"
    get_swiss_matches = "/get_swiss_matches"
    set_group_match_result = "/set_group_match_result"
    set_group_match_result_in_bulk = "/set_group_match_result_in_bulk"
    set_swiss_match_result = "/set_swiss_match_result"
    set_swiss_match_result_in_bulk = "/set_swiss_match_result_in_bulk"
    set_bracket_match_result = "/set_bracket_match_result"
    set_bracket_match_result_in_bulk = "/set_bracket_match_result_in_bulk"
    get_tournament_status = "/get_tournament_status"
    get_playoff_results = "/get_playoff_results"
    get_swiss_results = "/get_swiss_results"
    get_group_results = "/get_group_results"

    # nomination
    nomination_prefix = "/api/nomination"
    nomination_tags = ["nomination"]
    nomination = "/nomination"
    get_nominations_related_to_event = "/get_nominations_related_to_event"
    get_nominations_not_related_to_event = "/get_nominations_not_related_to_event"
    get_nominations_related_to_event_starts_with = (
        "/get_nominations_related_to_event_starts_with"
    )
    get_nominations_not_related_to_event_starts_with = (
        "/get_nominations_not_related_to_event_starts_with"
    )

    # nomination_event
    nomination_event_prefix = "/api/nomination_event"
    nomination_event_tags = ["nomination_event"]
    nomination_event_pdf = "/nomination_event_pdf"
    nominations_event_participant_count = "/nominations_event_participant_count"
    nominations_events_teams_participants = "/nominations_events_teams_participants"
    teams_participants_by_nomination_event_id = "/team_participants_of_nomination_event"
    nomination_event_info_by_nomination_event_id = "/nomination_event_info"

    append_nomination_for_event_time = "/append_nomination_for_event_time"
    append_nomination_for_event_criteria = "/append_nomination_for_event_criteria"
    append_nomination_for_event_group = "/append_nomination_for_event_group"
    append_nomination_for_event_olympic = "/append_nomination_for_event_olympic"
    append_nomination_for_event_swiss = "/append_nomination_for_event_swiss"

    delete_nomination_from_event = "/delete_nomination_from_event"
    close_registration = "/close_registration"
    open_registration = "/open_registration"

    get_nomination_event_protocol = "/get_nomination_event_protocol"
    get_nomination_event_excel_protocol = "/get_nomination_event_excel_protocol"

    get_teams_participants_excel_by_nomination_event_id = "/get_teams_participants_excel_by_nomination_event_id"

    update_criteria_in_nomination = "/update_criteria"
    
    edit_number_of_race_rounds = "/edit_number_of_race_rounds"

    # nomination_event_judge
    nomination_evnet_judge = "/api/nomination_event_judge"
    nomination_event_judge_tags = ["nomination_event_judge"]
    nomination_event_judge = "/nomination_event_judge"
    check_if_user_is_judge = "/check_if_user_is_judge"

    # participant
    participant_prefix = "/api/participant"
    participant_tags = ["participant"]
    participant = "/participant"
    create_excel_participants = "/create_excel_participants"
    get_participant_stats = "/get_participant_stats"
    get_public_participant_card = "/public_card"
    get_participant_by_name = "/get_participant_by_name"
    get_participants_in_system = "/get_participants_in_system"
    get_participants_in_team = "/get_participants_in_team"
    email_verification = "/email_verification"
    get_is_verified = "/get_is_verified"
    # передача участника другому пользователю (одноразовый код + подтверждение)
    transfer_check = "/transfer_check"
    transfer_verify = "/transfer_verify"
    transfer_confirm = "/transfer_confirm"

    # public profile (публичные профили aems.by/{slug} — отдельная сущность)
    public_profile_prefix = "/api/public_profile"
    public_profile_tags = ["public_profile"]
    public_profile = "/"
    public_profile_item = "/{profile_id}"
    public_profile_by_slug = "/slug/{slug}"
    public_profile_photos = "/{profile_id}/photos"
    public_profile_update = "/{profile_id}"
    public_profile_delete = "/{profile_id}"
    # блок «Яндекс Музыка»: токен (только админ) и данные трека (публично)
    public_profile_yandex_token = "/{profile_id}/yandex_music/token"
    public_profile_yandex_track = "/{profile_id}/yandex_music/track"
    public_profile_yandex_cover = "/{profile_id}/yandex_music/cover"

    # race_round
    race_round_prefix = "/api/race_round"
    race_round_tags = ["race_round"]
    race_round = "/race_round"
    set_race_rounds_in_bulk = "/set_race_rounds_in_bulk"

    # team
    team_prefix = "/api/team"
    team_tags = ["team"]
    teams = "/teams"
    get_team_by_id = "/get_team_by_id"
    delete_event_team_not_related = "/delete_event_team_not_related"

    # team_participant
    team_participant_prefix = "/api/team_participant"
    team_participant_tags = ["team_participant"]
    team_participant = "/team_participant"
    participants_by_relation_to_nomination_event_team = (
        "/nomination_event_team_participants"
    )
    delete_team_participant = "/delete_team_participant"

    # team_nomination_event
    team_nomination_event_prefix = "/api/team_nomination_event"
    team_nomination_event_tags = ["team_nomination_event"]
    team_nomination_event = "/team_participant"

    # team_participant_nomination_event
    team_participant_nomination_event_prefix = "/api/team_participant_nomination_event"
    team_participant_nomination_event_tags = ["team_participant_nomination_event"]

    # tournament
    tournaments_prefix = "/api/tournaments"
    tournaments_tags = ["tournaments"]
    get_groups_of_tournament = "/get_groups_of_tournament"
    get_finish_time = "/get_finish_time"
    start_group_stage = "/start_group_stage"
    finish_group_stage = "/finish_group_stage"
    start_play_off_stage = "/start_play_off_stage"
    finish_play_off_stage = "/finish_play_off_stage"
    start_time_stage = "/start_time_stage"
    finish_time_stage = "/finish_time_stage"
    start_criteria_stage = "/start_criteria_stage"
    finish_criteria_stage = "/finish_criteria_state"
    start_swiss_stage = "/start_swiss_stage"
    finish_swiss_stage = "/finish_swiss_stage"
    get_best_race_round_results = "/race_round_best_result"

    # user
    user_prefix = "/api/user"
    user_tags = ["user"]
    profile = "/profile"
    user_data = "/user_data"
    users = "/users"
    create_admin = "/create_admin"  # удалён из роутера (security fix): используйте create_admin.py
    create_user = "/create_user"
    register = "/register"
    check_email = "/check_email"
    user_approve = "/user_approve"
    get_judges = "/judges"
    my_analytics = "/my_analytics"
    get_users_by_name = "/get_users_by_name"
    get_judges_full_names_by_name_part = "/get_judges_full_names_by_name_part"
    # IP текущего запроса — показывается пользователю в настройках
    my_ip = "/my_ip"
    delete_user_not_approved = "/delete_user_not_approved"
    block_user = "/block_user"
    unblock_user = "/unblock_user"
    change_user_role = "/change_role"

    # criteria
    criteria = "/api/criteria"
    criteria_tags = ["criteria"]

    create_criterias = "/create_criterias"
    get_nomination_event_criterias = "/get_nomination_event_criterias"
    get_criteria_results = "/get_criteria_results"
    set_criteria_result = "/set_criteria_result"
    set_criteria_result_in_bulk = "/set_criteria_result_in_bulk"

    # software
    software_prefix = "/api/software"
    software_tags = ["software"]
    software_update = "/update"

    # equipment
    equipment_prefix = "/api/equipment"
    equipment_tags = ["equipment"]
    equipment_update = "/equipment"

    # feedback
    feedback_prefix = "/api/feedback"
    feedback_tag = ["feedback"]
    send_feedback = "/send_feedback"

    # appeal (система обращений)
    appeal_prefix = "/api/appeal"
    appeal_tags = ["appeal"]
    create_appeal = "/create_appeal"
    get_appeal_events = "/events"
    get_appeals = "/appeals"
    get_appeal_by_id = "/appeal"
    reply_appeal = "/reply"
    close_appeal = "/close"

    # event_registration (мероприятие: форма регистрации + заявки)
    event_registration_prefix = "/api/event_registration"
    event_registration_tags = ["event_registration"]
    get_form_fields = "/form_fields"
    create_form_field = "/form_field"
    update_form_field = "/form_field"
    update_fields_order = "/fields_order"
    delete_form_field = "/form_field"
    create_registration = "/registration"
    get_registrations = "/registrations"
    update_registration_status = "/registration_status"
    delete_registration = "/registration"
    # публичная проверка статуса заявки (без входа) и список мероприятий
    # с открытой регистрацией — для страницы «Проверка регистрации»
    check_registration_status = "/check_status"
    public_registration_events = "/public_events"
    # отмена заявки самим участником (тот же ключ доступа, что и у
    # проверки статуса: почта, к которой привязана заявка)
    cancel_registration = "/cancel_registration"
    # выгрузка заявок в Excel (для организатора)
    export_registrations = "/export"

    # system notice
    system_notice_prefix = "/api/system_notice"
    system_notice_tag = ["system_notice"]
    send_user_registration_notice = "/send_user_registration_notice"
    resend_registration_notice = "/resend_registration_notice"
    send_participant_registration_notice = "/send_participant_registration_notice"
    send_judge_added_notice = "/send_judge_added_notice"
    send_password_changed_notice = "/send_password_changed_notice"
    send_reset_password_link = "/send_reset_password_link"
    send_verification_link = "/send_verification_link"
    send_certificates = "/send_certificates"
    send_general_mail = "/send_general_mail"
    send_nomination_event_registation = "/send_nomination_event_registation"

    # organizer
    organizer_prefix = "/api/organizer"
    organizer_tags = ["organizer"]
    organizer = "/organizer"
    get_organizers_in_system = "/get_organizers_in_system"
    get_organizers_related_to_event = "/get_organizers_related_to_event"
    get_organizers_not_related_to_event = "/get_organizers_not_related_to_event"
    get_organizers_related_to_event_starts_with = (
        "/get_organizers_related_to_event_starts_with"
    )
    get_organizers_not_related_to_event_starts_with = (
        "/get_organizers_not_related_to_event_starts_with"
    )
    get_organizers_in_system_starts_with = (
        "/get_organizers_in_system_starts_with"
    )

    # certificate
    certificate_prefix = "/api/certificate"
    certificate_tags = ["certificate"]
    get_all_participants_certificates = "/get_all_participants_certificates"
    get_event_participant_certifiactes = "/get_event_participant_certifiactes"
    get_event_nomination_participant = "/get_event_nomination_participant"
    get_certificate_by_id = "/get_certificate_by_id"
    get_certificate_pdf_by_id = "/get_certificate_pdf_by_id"
    create_certificate = "/create_certificate"
    create_certificate_for_each_participant = "/create_certificate_for_each_participant"
    get_certificate_in_pdf = "/get_certificate_in_pdf"
    # api key — персональный ключ пользователя (настройки, перевыпуск)
    api_key_prefix = "/api/api_key"
    api_key_tags = ["api_key"]
    get_api_key = "/key"
    regenerate_api_key = "/key/regenerate"

    # open api — открытые API по заголовку X-API-Key (документация: /api-docs)
    open_api_prefix = "/api/open"
    open_api_tags = ["open_api"]
    # служебное
    open_me = "/me"
    open_meta = "/meta"
    open_stats = "/stats"
    # мероприятия
    open_events = "/events"
    open_event_by_id = "/events/{event_id}"
    open_event_nominations = "/events/{event_id}/nominations"
    open_event_teams = "/events/{event_id}/teams"
    open_event_participants = "/events/{event_id}/participants"
    open_event_standings = "/events/{event_id}/standings"
    # заявки на регистрацию (событие без компетенций)
    open_event_registrations = "/events/{event_id}/registrations"
    open_registrations = "/registrations"
    open_registration_by_id = "/registrations/{registration_id}"
    open_registration_status = "/registrations/{registration_id}/status"
    # участники и сертификаты
    open_participants = "/participants"
    open_participant_by_id = "/participants/{participant_id}"
    open_participant_certificates = "/participants/{participant_id}/certificates"
    open_certificates = "/certificates"
    # вебхуки: управление подписками по API-ключу (для автоматизации)
    open_webhooks = "/webhooks"
    open_webhook_by_id = "/webhooks/{webhook_id}"
    open_webhook_rotate = "/webhooks/{webhook_id}/rotate"

    # webhooks — подписки пользователя на события портала
    webhook_prefix = "/api/webhook"
    webhook_tags = ["webhook"]
    webhook_list = "/webhooks"
    webhook_create = "/webhooks"
    webhook_item = "/webhooks/{webhook_id}"
    webhook_rotate = "/webhooks/{webhook_id}/rotate"
