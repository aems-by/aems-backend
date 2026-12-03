import os
import re
import base64
import html as html_mod
import mimetypes

from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema

from jinja2 import Environment, FileSystemLoader, select_autoescape
from config import get_settings
from db.models.nomination_event import NominationEvent
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from urls import URLs

import datetime
import locale
from db.models.organizer import Organizer
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from PIL import Image
from tkinter import Canvas
from textwrap import wrap
from babel.dates import format_date

settings = get_settings()

_SCHEME_RE = re.compile(r"^(?:https?://)+", re.IGNORECASE)


def _absolute_url(url: str) -> str:
    """Нормализует абсолютный URL: ровно один https://, без дублей протокола.

    Относительный путь (начинается с '/') дополняется до domain_url.
    """
    url = (url or "").strip()
    if not url:
        return url
    if url.startswith("/"):
        return _absolute_url(settings.domain_url).rstrip("/") + url
    return "https://" + _SCHEME_RE.sub("", url)


def _join_url(base: str, *parts: str) -> str:
    """Склеивает базовый URL и части пути без двойных слэшей."""
    result = _absolute_url(base).rstrip("/")
    for part in parts:
        result += "/" + str(part).lstrip("/")
    return result


def _logo_data_uri() -> str:
    """Логотип как data:URI для PDF (wkhtmltopdf без enable-local-file-access).

    Если файл недоступен — возвращается пустая строка, PDF собирается
    без логотипа, но не падает.
    """
    try:
        path = os.path.abspath(settings.path_to_logo)
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return ""
    mime = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


class FeedbackManager:
    subject: str

    def __init__(self):
        # autoescape: всё, что подставляется в HTML-письмо/протокол
        # (имена, тексты обращений, сообщения пользователей), экранируется —
        # иначе пользовательский ввод попадал бы в письмо как разметка (XSS)
        self.__env = Environment(
            loader=FileSystemLoader(settings.template_loader),
            autoescape=select_autoescape(["html", "xml"]),
        )
        self.__certificate_template = "static/images/certificate_template.png"
        self.subject: str = ""

    @property
    def domain_url(self) -> str:
        """Абсолютный URL фронта/платформы: ровно один https://."""
        return _absolute_url(settings.domain_url)

    @property
    def domain_host(self) -> str:
        """Хост без протокола (для текста писем и тем: «aems.by»)."""
        return _SCHEME_RE.sub("", self.domain_url)


    def form_user_feedback(
        self, name: str, surname: str, user_email: str, message: str
    ) -> str:
        self.subject = f"Обратная связь с сайта {self.domain_host}"
        context = {
            "surname": surname,
            "name": name,
            "user_email": user_email,
            "message": message,
            "domain_url": self.domain_url,
        }

        return self.__render_template(settings.user_feedback_template, context)

    def form_user_registration_notice(
        self,
        user_email: str,
        account_link: str,
    ) -> str:
        self.subject = f"Регистрация на платформе {self.domain_host}"
        context = {
            "user_email": user_email,
            "first_login_url": self._first_login_url(account_link),
            "domain_url": self.domain_url,
        }

        return self.__render_template(settings.registration_template, context)

    # --- подтверждение почты и одобрение пользователя --------------------

    def form_email_verification_code(self, user_email: str, code: str) -> str:
        """Одноразовый код подтверждения почты при регистрации."""
        self.subject = f"Подтверждение электронной почты {self.domain_host}"
        context = {
            "user_email": user_email,
            "code": code,
            "valid_minutes": 15,
            "domain_url": self.domain_url,
        }
        return self.__render_template("email_verification_code_template.html", context)

    def form_participant_transfer_code(
        self, participant_name: str, recipient_email: str, code: str
    ) -> str:
        """Одноразовый код передачи участника другому пользователю."""
        self.subject = f"Передача участника {self.domain_host}"
        context = {
            "participant_name": participant_name,
            "recipient_email": recipient_email,
            "code": code,
            "valid_minutes": 15,
            "domain_url": self.domain_url,
        }
        return self.__render_template(
            "participant_transfer_code_template.html", context
        )

    def form_participant_transfer_notice(
        self, participant_name: str, sender_email: str
    ) -> str:
        """Уведомление получателя: участник передан ему."""
        self.subject = f"Вам передан участник {self.domain_host}"
        context = {
            "participant_name": participant_name,
            "sender_email": sender_email,
            "domain_url": self.domain_url,
        }
        return self.__render_template(
            "participant_transfer_notice_template.html", context
        )

    def form_user_approval_notice(self, user_email: str) -> str:
        """Уведомление: администратор подтвердил данные пользователя."""
        self.subject = f"Учётная запись подтверждена {self.domain_host}"
        context = {
            "user_email": user_email,
            "domain_url": self.domain_url,
            "login_url": _absolute_url(self.domain_url),
        }
        return self.__render_template("user_approval_notice_template.html", context)

    @staticmethod
    def _first_login_url(token: str) -> str:
        base = _absolute_url(settings.first_login_with_token_url)
        if not base:
            base = _join_url(settings.domain_url, "auth/first_login")
        if "token=" in base:
            return base + token
        sep = "&" if "?" in base else "?"
        return f"{base}{sep}token={token}"

    def form_participant_registration_notice(
        self, participant_email: str, user_full_name: str, token: str
    ):
        self.subject = f"Регистрация на платформе {self.domain_host}"
        verification_url = _join_url(
            settings.domain_url,
            URLs.email_verification.value + "/?verification_token=" + token,
        )
        context = {
            "participant_email": participant_email,
            "user_full_name": user_full_name,
            "domain_url": self.domain_url,
            "verification_url": verification_url,
        }

        return self.__render_template(
            settings.participant_registration_template, context
        )
    
    def form_nomination_event_registration_notice(
            self, participant_email: str, event: str, nomination:str
    ):
        self.subject = f"Вас добавили как участника мероприятия {self.domain_host}"
        context = {
            "participant_email": participant_email,
            "event": event,
            "nomination": nomination,
            "domain_url": self.domain_url,
        }

        return self.__render_template(
            settings.nomination_event_registration_template, context
        )

    def form_judge_added_notice(
        self,
        judge_email: str,
        user_full_name: str,
        event_name: str,
        event_id: int,
        nomination_name: str
    ):
        self.subject = (
            f"Вас добавили как организатора мероприятия {self.domain_host}"
        )
        event_url = _join_url(settings.events_url, str(event_id))
        context = {
            'judge_email': judge_email,
            'user_full_name': user_full_name,
            'event_name': event_name,
            'nomination_name': nomination_name,
            'domain_url': self.domain_url,
            'event_url': event_url,
        }

        return self.__render_template(settings.judge_registration_template, context)

    def form_password_changed_notice(self, user_email: str):
        self.subject = f"Изменение пароля учётной записи {self.domain_host}"
        context = {"user_email": user_email, "domain_url": self.domain_url}

        return self.__render_template(
            settings.password_changed_notice_template, context
        )

    def form_reset_password_notice(self, token: str):
        self.subject = f"Сброс пароля учётной записи {self.domain_host}"
        reset_url = _join_url(
            settings.domain_url,
            URLs.reset_password.value + "/?reset_token=" + token,
        )
        context = {
            "domain_url": self.domain_url,
            "reset_url": reset_url,
        }

        return self.__render_template(settings.reset_password_notice_template, context)
    
    def form_general_message(self, message_text: str):
        self.subject = f"Оповещение от {self.domain_host}"
        context = {
            "domain_url": self.domain_url,
            "path_to_logo": _logo_data_uri(),
            "message_text": message_text,
        }
        
        return self.__render_template(settings.general_msg_template, context)

    # --- системa обращений (appeal) -------------------------------------
    # Шаблоны заданы жёстко (без ключей .env), чтобы не менять конфиг на сервере.

    def form_appeal_notice(
        self,
        appeal_id: int,
        recipient_label: str,
        topic: str,
        full_name: str,
        phone: str,
        email: str,
        text: str,
        event_name: str | None = None,
    ) -> str:
        """Уведомление адресату обращения (администрации / организатору)."""
        self.subject = f"Новое обращение №{appeal_id} на {self.domain_host}"
        context = {
            "appeal_id": appeal_id,
            "recipient_label": recipient_label,
            "event_name": event_name,
            "topic": topic,
            "full_name": full_name,
            "phone": phone,
            "email": email,
            "text": text,
            "appeals_url": _join_url(self.domain_url, "appeals/manage"),
            "domain_url": self.domain_url,
        }
        return self.__render_template("appeal_new_template.html", context)

    def form_appeal_confirmation(
        self,
        appeal_id: int,
        full_name: str,
        email: str,
        topic: str,
        event_name: str | None = None,
    ) -> str:
        """Подтверждение автору, что обращение принято."""
        self.subject = f"Обращение №{appeal_id} принято на {self.domain_host}"
        context = {
            "appeal_id": appeal_id,
            "full_name": full_name,
            "email": email,
            "topic": topic,
            "event_name": event_name,
            "domain_url": self.domain_url,
        }
        return self.__render_template("appeal_confirmation_template.html", context)

    def form_appeal_answer(
        self,
        appeal_id: int,
        topic: str,
        answer: str,
        closed: bool = False,
    ) -> str:
        """Ответ автору обращения (или уведомление о закрытии)."""
        self.subject = (
            f"Обращение №{appeal_id} закрыто на {self.domain_host}"
            if closed
            else f"Ответ на обращение №{appeal_id} на {self.domain_host}"
        )
        context = {
            "appeal_id": appeal_id,
            "topic": topic,
            "answer": answer,
            "closed": closed,
            "domain_url": self.domain_url,
        }
        return self.__render_template("appeal_answer_template.html", context)

    def form_event_registration_received(
        self,
        event_name: str,
        full_name: str,
        email: str,
        auto: bool,
    ) -> str:
        """Подтверждение гостю о принятии заявки на мероприятие."""
        self.subject = (
            f"Регистрация на мероприятие «{event_name}» подтверждена"
            if auto
            else f"Заявка на мероприятие «{event_name}» принята"
        )
        context = {
            "event_name": event_name,
            "full_name": full_name,
            "email": email,
            "auto": auto,
            "event_url": _join_url(self.domain_url, "events"),
            "domain_url": self.domain_url,
        }
        return self.__render_template(
            "event_registration_received_template.html", context
        )

    def form_event_registration_status(
        self,
        event_name: str,
        full_name: str,
        email: str,
        confirmed: bool,
    ) -> str:
        """Уведомление гостю о решении организатора по заявке."""
        self.subject = (
            f"Регистрация на мероприятие «{event_name}» подтверждена"
            if confirmed
            else f"Заявка на мероприятие «{event_name}» отклонена"
        )
        context = {
            "event_name": event_name,
            "full_name": full_name,
            "email": email,
            "confirmed": confirmed,
            "event_url": _join_url(self.domain_url, "events"),
            "domain_url": self.domain_url,
        }
        return self.__render_template(
            "event_registration_status_template.html", context
        )

    def create_final_protocol(
            self,
            nomination_name: str,
            event_name: str,
            nomination_results: dict,
            date: str,
            nomination_event_type: str
    ) -> str:
        if nomination_event_type == NominationEventType.time or nomination_event_type == NominationEventType.criteria:
            return self.create_final_protocol_criteria_or_time(
                nomination_name, event_name, nomination_results, date, nomination_event_type
            )
        elif nomination_event_type == NominationEventType.group:
            return self.create_final_protocol_group(
                nomination_name, event_name, nomination_results, date
            )
        elif nomination_event_type == NominationEventType.olympic:
            return self.create_final_protocol_olympic(
                nomination_name, event_name, nomination_results, date
            )

    def create_final_protocol_group(
            self,
            nomination_name: str,
            event_name: str,
            nomination_results: dict,
            date: str,
    ) -> str:
        pass

    def create_final_protocol_olympic(
            self,
            nomination_name: str,
            event_name: str,
            nomination_results: dict,
            date: str,
    ) -> str:
        context = {
            'event': event_name,
            'nomination': nomination_name,
            'date': date,
            'path_to_logo': _logo_data_uri(),
            'img_stream_tournament_graph': nomination_results['img_stream_tournament_graph'],
            'teams_groups': [],
            'groups_matches': [],
            'teams_bracket': [],
            'bracket_matches': [],
        }

        if "groups_matches" in nomination_results:
            unique_teams = set()

            for group in nomination_results["groups_matches"]:
                matches = group.matches

                for match in matches:
                    for team_key in ['team1', 'team2']:
                        team = getattr(match, team_key, None)

                        if team:
                            team_identifier = (team["name"], tuple(
                                p.id for p in team["participants"]))
                            if team_identifier not in unique_teams:
                                unique_teams.add(team_identifier)

                                participants_str = "<br>".join([html_mod.escape(f"{p.second_name} {p.first_name} {p.third_name}".strip())
                                                                for p in team["participants"]])

                                context['teams_groups'].append({'name': html_mod.escape(team["name"]), 'participants': participants_str})

        if "groups_matches" in nomination_results:
            for group in nomination_results["groups_matches"]:
                matches = group.matches

                for match in matches:
                    team1_name = match.team1["name"]
                    team2_name = match.team2["name"]
                    team1_score = match.team1_score
                    team2_score = match.team2_score

                    context['groups_matches'].append({
                        "team1_name": html_mod.escape(str(team1_name)),
                        "team2_name": html_mod.escape(str(team2_name)),
                        "team1_score": team1_score,
                        "team2_score": team2_score
                    })

        if "bracket_matches" in nomination_results and nomination_results["bracket_matches"]:
            unique_teams = set()

            for match in nomination_results["bracket_matches"]:
                for team_key in ['team1', 'team2']:
                    team = getattr(match, team_key, None)

                    if team:
                        team_identifier = (team["name"], tuple(
                            p.id for p in team["participants"]))
                        if team_identifier not in unique_teams:
                            unique_teams.add(team_identifier)

                            participants_str = "<br>".join([html_mod.escape(f"{p.second_name} {p.first_name} {p.third_name}".strip())
                                                            for p in team["participants"]])

                            context['teams_bracket'].append({'name': html_mod.escape(team["name"]), 'participants': participants_str})

            for match in nomination_results["bracket_matches"]:
                team1_name = match.team1["name"] if match.team1 else "—"
                team2_name = match.team2["name"] if match.team2 else "—"
                team1_score = match.team1_score if match.team1 else "—"
                team2_score = match.team2_score if match.team2 else "—"

                context['bracket_matches'].append({
                    "team1_name": html_mod.escape(str(team1_name)),
                    "team2_name": html_mod.escape(str(team2_name)),
                    "team1_score": team1_score,
                    "team2_score": team2_score
                })

        if "playoff_results" in nomination_results and nomination_results["playoff_results"]:
            playoff_results = sorted(nomination_results["playoff_results"], key=lambda x: x.standing)

            teams_ranking = {result.team.team.name: result.standing for result in playoff_results}

            for team in context['teams_bracket']:
                team_name = team['name']
                if team_name in teams_ranking:
                    team['place'] = teams_ranking[team_name]
                else:
                    team['place'] = '—'

        sorted_teams = sorted(context['teams_bracket'], key=lambda x: x['place'])
        context['teams_bracket'] = sorted_teams

        html_content = self.__render_template("protocol_olympic_template.html", context)

        return html_content

    def create_final_protocol_criteria_or_time(
            self,
            nomination_name: str,
            event_name: str,
            nomination_results: dict,
            date: str,
            nomination_event_type: str
    ) -> str:
        context = {
            'event': event_name,
            'nomination': nomination_name,
            'date': date,
            'path_to_logo': _logo_data_uri(),
            'headers': nomination_results.get("column", []),
            'nomination_event_type': nomination_event_type
        }
        max_place = nomination_results['max_place']

        html_content = self.__render_template(settings.protocol_template, context)

        for index, nomination_results in enumerate(nomination_results['team_data'], start=max_place):
            participants = nomination_results['participants']
            team_name = nomination_results['team_data']['team_name']
            total_score = nomination_results['final_score']
            stages = nomination_results['stages']

            participants_str = "<br>".join([
                html_mod.escape(f"{p.get('second_name', '')} {p.get('first_name', '')} {p.get('third_name', '')}".strip())
                for p in participants
            ])
            team_name = html_mod.escape(str(team_name))

            html_content += f'''
            <tr>
                <td>{index}</td>
                <td>{team_name}</td>
                <td class="participant">{participants_str}</td>
            '''

            for stage in stages:
                score = dict(stage).get('score') or dict(stage).get('result')
                score = score if score is not None else 0
                html_content += f'<td>{html_mod.escape(str(score))}</td>'

            html_content += f'<td>{html_mod.escape(str(total_score))}</td></tr>'

        html_content += '''
            </tbody>
        </table>

        <div class="signature">
            <span>Судья   ________________ / _______________________________</span>
        </div>

        </body>
        </html>
        '''

        return html_content

    def create_certificate_pdf(
        self, output_path: str, certificate_info: GetCertificateInfoSchema
    ):
        self.subject = f"Сертификат за участие в событии"
        # все координаты взяты с фигмы: https://www.figma.com/design/YqFDp31dAOqhKh8dyvWwJU/championships?node-id=903-1176&t=MiwWlYtw3vjqaTbW-0
        # x = left + width / 2
        # y = page_height - top - block_height / 2 - font_size / 2

        width = 1920
        height = 1080
        pdfmetrics.registerFont(TTFont('Montserrat', 'static/fonts/Montserrat-Regular.ttf'))
        pdfmetrics.registerFont(TTFont('Montserrat-SemiBold', 'static/fonts/Montserrat-SemiBold.ttf'))
        pdfmetrics.registerFont(TTFont('Montserrat-Medium', 'static/fonts/Montserrat-Medium.ttf'))

        c = canvas.Canvas(output_path, pagesize=(width, height))

        # Фон-шаблон: если файла нет (например, на свежем деплое),
        # рисуем белый фон — PDF всё равно сформируется.
        try:
            background = ImageReader(self.__certificate_template)
            c.drawImage(background, 0, 0, width, height, mask='auto')
        except Exception:
            c.setFillColor(HexColor("#FFFFFF"))
            c.rect(0, 0, width, height, stroke=0, fill=1)

        c.setFillColor(HexColor("#3679FF"))
        
        self.__add_static_elements(width, height, c)
        self.__add_dynamic_elements(c, height, certificate_info)
        
        c.save()

    def __add_static_elements(self, width: int, height: int, c: Canvas):
        # блок "Автоматизированная система управления мероприятиями"
        c.setFont('Montserrat', 25)
        c.drawCentredString(387 + 1165 / 2, height - 6 - 89 / 2 - 25 / 2, "Автоматизированная система управления мероприятиями")

        # блок "подтверждает, что"
        c.setFont('Montserrat', 40)
        c.drawCentredString(378 + 1165 / 2, height - 286 - 89 / 2 - 40 / 2, "подтверждает, что")

        # принял(а) участие в
        c.drawCentredString(378 + 1165 / 2, height - 419 - 89 - 40 / 2, "принял(а) участие в")

        # компетенция
        c.drawCentredString(378 + 1165 / 2, height - 690 - 89 / 2, "Компетенция:")

        # организатор
        c.drawCentredString(378 + 1165 / 2, height - 840 - 89 / 2, "Организатор:")

        # блок "СЕРТИФИКАТ"
        c.setFont("Montserrat-SemiBold", 90)
        c.drawCentredString(336 + 1320 / 2, height - 107 - 196 / 2 - 90 / 2, "СЕРТИФИКАТ")

    def __add_dynamic_elements(self, c: Canvas, height: int, certificate_info: type(GetCertificateInfoSchema)):
        # id + дата
        try:
            locale.setlocale(locale.LC_ALL, 'ru_RU.UTF8')
        except locale.Error:
            locale.setlocale(locale.LC_ALL, 'C')
        
        month = ''
        startMonth = format_date(certificate_info.event_start_date, format="LLLL", locale='ru')
        month = startMonth[0].upper() + startMonth[1:]

        if certificate_info.event_end_date:
            endMonth = format_date(certificate_info.event_end_date, format="LLLL", locale='ru')
            month += f' - {endMonth[0].upper() + endMonth[1:]}'

        formatted_date = month + format_date(certificate_info.event_start_date, ', yyyy', locale='ru') #current_date.strftime('%B, %Y')

        c.setFont('Montserrat', 40)
        c.drawCentredString(387 + 1165 / 2, height - 237 - 89 / 2 - 40 / 2, f"№{certificate_info.id}")

        c.setFont('Montserrat', 30)
        c.drawCentredString(387 + 1165 / 2, height - 1074 + 30 / 2, f"{formatted_date}")

        # событие
        self.__draw_wrapped_text(
            c, f"«{certificate_info.event_name}»", 50, 378 + 1165 / 2, height - 540 - 89 / 2 - 65 / 2, 65, 'Montserrat-Medium', 35
        )

        # номинация
        self.__draw_wrapped_text(
            c, certificate_info.nomination_name, 60, 378 + 1165 / 2, height - 690 - 89 / 2 - 40, 40, 'Montserrat', 35
        )

        # организатор
        organizers_y = height - 840 - 89 / 2 - 65 / 2
        if certificate_info.organizers:
            for organizer in certificate_info.organizers:
                org_height, font_size = self.__draw_wrapped_text(
                    c, organizer, 60, 378 + 1165 / 2, organizers_y, 40, 'Montserrat', 25, 1
                )
                organizers_y -= org_height * font_size

        # имя
        c.setFont('Montserrat-SemiBold', 60)
        c.drawCentredString(300 + 1320 / 2, height - 256 - 246 / 2 - 60 / 2, certificate_info.participant_name)

        # учреждение образования
        c.setFont('Montserrat-SemiBold', 40)
        c.drawCentredString(378 + 1165 / 2, height - 419 - 89 / 4 - 40 / 2, certificate_info.participant_educational_institution)

    def __draw_wrapped_text(self, c, text, max_width, x, y, font_size, font_name, min_font_size=45, line_spacing=10):
        lines = wrap(text, width=max_width)

        for i, line in enumerate(lines):
            current_font_size = font_size
            while current_font_size > min_font_size:
                c.setFont(font_name, current_font_size)
                text_width = c.stringWidth(line, font_name, current_font_size)
                if text_width <= max_width:
                    break
                current_font_size -= 1

            c.drawCentredString(x, y - (i * (current_font_size + line_spacing)), line)
        
        return len(lines), current_font_size    

    def __render_template(self, template: str, context: dict):
        # domain_host — хост без протокола («aems.by») для текстовых вставок
        context.setdefault("domain_host", self.domain_host)
        template = self.__env.get_template(template)
        return template.render(context)
