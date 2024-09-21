class FeedbackManager:
    def __init__(self):
        self.__sender = "Отправитель"
        self.__user_message = "Сообщение"
        self.user_feedback = "Обратная связь с сайта championships.by"

    def form_user_feedback(
        self,
        name: str,
        surname: str,
        user_email: str,
        message: str
    ) -> str:
        return f"""
        <html>
            <body>
                <b>{self.__sender}</b>: {surname} {name}, {user_email}<br><br>
                <b>{self.__user_message}</b>:<br>
                {message}
            </body>
        </html>
        """
