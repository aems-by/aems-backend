import os

from jinja2 import Environment, FileSystemLoader
from config import get_settings
from db.models.nomination_event import NominationEvent
from urls import URLs

settings = get_settings()


class FeedbackManager:
    subject: str

    def __init__(self):
        self.__env = Environment(loader=FileSystemLoader(settings.template_loader))

    def form_user_feedback(
        self,
        name: str,
        surname: str,
        user_email: str,
        message: str
    ) -> str:
        self.subject = f"Обратная связь с сайта {settings.domain_url}"
        context = {
            'surname': surname,
            'name': name,
            'user_email': user_email,
            'message': message
        }

        return self.__render_template(settings.user_feedback_template, context)

    def form_user_registration_notice(
        self,
        user_email: str,
        account_link: str,
    ) -> str:
        self.subject = f"Регистрация на платформе {settings.domain_url}"
        context = {
            'user_email': user_email,
            'account_link': account_link,
            'domain_url': settings.domain_url,
            'first_login_with_token_url': settings.first_login_with_token_url
        }

        return self.__render_template(settings.registration_template, context)

    def form_participant_registration_notice(
        self,
        participant_email: str,
        user_full_name: str
    ):
        self.subject = f"Регистрация на платформе {settings.domain_url}"
        context = {
            'participant_email': participant_email,
            'user_full_name': user_full_name
        }

        return self.__render_template(settings.participant_registration_template, context)

    def form_judge_added_notice(
        self,
        judge_email: str,
        user_full_name: str,
        event_name: str,
        event_id: int
    ):
        self.subject = f"Вас добавили как организатора мероприятия {settings.domain_url}"
        context = {
            'judge_email': judge_email,
            'user_full_name': user_full_name,
            'event_name': event_name,
            'event_id': event_id,
            'domain_url': settings.domain_url,
            'events_url': settings.events_url
        }

        return self.__render_template(settings.judge_registration_template, context)

    def form_password_changed_notice(self, user_email: str):
        self.subject = f"Изменение пароля учётной записи {settings.domain_url}"
        context = {
            'user_email': user_email,
            'domain_url': settings.domain_url
        }

        return self.__render_template(settings.password_changed_notice_template, context)

    def form_reset_password_notice(self, token: str):
        self.subject = f"Сброс пароля учётной записи {settings.domain_url}"
        context = {
            'domain_url': settings.domain_url,
            'reset_link': URLs.reset_password.value + '/?reset_token=' + token
        }

        return self.__render_template(settings.reset_password_notice_template, context)

    def create_final_protocol(
            self,
            nomination_name: str,
            event_name: str,
            nomination_results: dict,
            date: str,
            nomination_event_type: str
    ) -> str:
        absolute_logo_path = os.path.abspath(settings.path_to_logo)
        context = {
            'event': event_name,
            'nomination': nomination_name,
            'date': date,
            'path_to_logo': absolute_logo_path,
            'headers': nomination_results.get("column", []),
            'nomination_event_type': nomination_event_type
        }

        html_content = self.__render_template(settings.protocol_template, context)

        for index, team_result in enumerate(nomination_results.get('team_data', []), start=1):
            participants = team_result.get('participants', [])
            team_name = team_result.get('team_data', {}).get('team_name', 'Неизвестная команда')
            total_score = team_result.get('final_score', 'Нет данных')
            stages = team_result.get('stages', [])
            row_class = 'row-light' if index % 2 == 0 else 'row-dark'

            # Формируем строку с участниками
            participants_str = "<br>".join([
                f"{p.get('second_name', '')} {p.get('first_name', '')} {p.get('third_name', '')}".strip()
                for p in participants
            ])

            # Генерируем строку таблицы
            html_content += f'''
            <tr class="{row_class}">
                <td>{index}</td>
                <td>{team_name}</td>
                <td class="participant">{participants_str}</td>
            '''

            for stage in stages:
                score = getattr(stage, 'result', 'Нет результата')
                html_content += f'<td>{score}</td>'

            html_content += f'<td>{total_score}</td></tr>'
        # Закрытие таблицы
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

    def __render_template(self, template: str, context: dict):
        template = self.__env.get_template(template)
        return template.render(context)


