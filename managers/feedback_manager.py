from jinja2 import Environment, FileSystemLoader
from config import get_settings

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

    def form_user_registration_notice(self, user_email: str, account_link: str, login: str, password: str) -> str:
        self.subject = "Регистрация на платформе championships.by"
        context = {
            'user_email': user_email,
            'account_link': account_link,
            'login': login,
            'password': password
        }

        return self.__render_template(settings.registration_template, context)

    def form_participant_registration_notice(self, participant_email: str, user_full_name: str):
        self.subject = "Регистрация на платформе championships.by"
        context = {
            'participant_email': participant_email,
            'user_full_name': user_full_name
        }

        return self.__render_template(settings.participant_registration_template, context)

    def form_judge_added_notice(self, judge_email: str, user_full_name: str, event_name: str, event_id: int):
        self.subject = "Вас добавили как организатора мероприятия championships.by"
        context = {
            'judge_email': judge_email,
            'user_full_name': user_full_name,
            'event_name': event_name,
            'event_id': event_id
        }

        return self.__render_template(settings.judge_registration_template, context)

    def __render_template(self, template: str, context: dict):
        template = self.__env.get_template(template)
        return template.render(context)
