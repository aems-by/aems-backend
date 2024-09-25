from jinja2 import Environment, FileSystemLoader
from config import get_settings

settings = get_settings()


class FeedbackManager:
    subject: str

    def __init__(self):
        self.__sender = "Отправитель"
        self.__user_message = "Сообщение"
        self.__env = Environment(loader=FileSystemLoader(settings.template_loader))

    def form_user_feedback(
        self,
        name: str,
        surname: str,
        user_email: str,
        message: str
    ) -> str:
        self.subject = "Обратная связь с сайта championships.by"

        return f"""
        <html>
            <body>
                <b>{self.__sender}</b>: {surname} {name}, {user_email}<br><br>
                <b>{self.__user_message}</b>:<br>
                {message}
            </body>
        </html>
        """

    def form_registration_notice(self, user_email: str, account_link: str, login: str, password: str) -> str:
        self.subject = "Регистрация на платформе championships.by"
        context = {
            'user_email': user_email,
            'account_link': account_link,
            'login': login,
            'password': password
        }
        template = self.__env.get_template(settings.registration_template)

        return template.render(context)

