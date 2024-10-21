from jinja2 import Environment, FileSystemLoader
from config import get_settings
from db.models.nomination_event import NominationEvent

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
        self.subject = "Обратная связь с сайта championships.by"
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
        login: str,
        password: str
    ) -> str:
        self.subject = "Регистрация на платформе championships.by"
        context = {
            'user_email': user_email,
            'account_link': account_link,
            'login': login,
            'password': password
        }

        return self.__render_template(settings.registration_template, context)

    def form_participant_registration_notice(
        self,
        participant_email: str,
        user_full_name: str
    ):
        self.subject = "Регистрация на платформе championships.by"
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
        self.subject = "Вас добавили как организатора мероприятия championships.by"
        context = {
            'judge_email': judge_email,
            'user_full_name': user_full_name,
            'event_name': event_name,
            'event_id': event_id
        }

        return self.__render_template(settings.judge_registration_template, context)

    def create_final_protocol(
        self,
        nomination_name: str,
        event_name: str,
        nomination_event: type(NominationEvent),
        team_data: dict
    ) -> dict:

        context = {
            'event': event_name,
            'nomination': nomination_name,
            'headers': ''.join(f'<th>{criteria.name}</th>' for criteria in nomination_event.criterias)
        }

        html_content = self.__render_template(settings.protocol_template, context)

        for index, team_data in enumerate(team_data['team_data'], start=1):
            participants = team_data['participants']
            team_name = team_data['team_data']['team_name']
            total_score = team_data['total_score']
            row_class = 'row-light' if index % 2 == 0 else 'row-dark'

            html_content += f'''
            <tr class="{row_class}">
                <td rowspan="{len(participants) + 1}">{index}</td>
                <td rowspan="{len(participants) + 1}">{team_name}</td>
            '''
            for criteria in team_data['criterias']:
                html_content += f'<td>{criteria.score}</td>'

            html_content += f'''
                <td>{total_score}</td>
                </tr>
            '''

            for participant in participants:
                participant_name = f"{participant['first_name']} {participant['second_name']} {participant['third_name']}"
                html_content += f'''
                <tr class="{row_class}">
                    <td colspan="3" class="participant">{participant_name}</td>
                </tr>
                '''

        html_content += '''
            </tbody>
        </table>

        </body>
        </html>
        '''

        return html_content

    def __render_template(self, template: str, context: dict):
        template = self.__env.get_template(template)
        return template.render(context)
