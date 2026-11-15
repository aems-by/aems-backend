import json
from random import randint

import httpx
from httpx import Cookies
from sqlalchemy import func

from db.models.participant import Participant
from main import app
from .config import TestClient, db

client = TestClient(app)


class MacrosHandler:
    def __init__(self, client_: httpx.Client):
        self.client = client_
        self.event_data = {"name": "string", "date": "2024-06-25"}
        self.user_data = {"email": "info@b-cloud.xyz", "password": "7689462"}
        self.nomination_data = {"name": "string", "type": "olympic"}

        self.participant_id = 0
        self.__participant_count = 12
        self.__group_count = 4
        self.__group_matches_ids = []

    def __get_participant_data(self, participant_id):
        return {
            "email": f"participant{participant_id}@mail.ru",
            "first_name": f"participant{participant_id}",
            "second_name": f"participant{participant_id}",
            "third_name": f"participant{participant_id}",
            "region": f"participant{participant_id}",
            "birth_date": "2024-06-26",
            "educational_institution": f"participant{participant_id}",
            "additional_educational_institution": f"participant{participant_id}",
            "supervisor_first_name": f"participant{participant_id}",
            "supervisor_second_name": f"participant{participant_id}",
            "supervisor_third_name": f"participant{participant_id}",
        }

    def __get_nomination_event_data(self):
        return {
            "event_id": self.__get_event_id_by_name(),
            "nomination_id": self.__get_nomination_id_by_name(),
        }

    def __get_append_team_participant_data(self, i):
        return {
            "nomination_event": {
                "event_id": self.__get_event_id_by_name(),
                "nomination_id": self.__get_nomination_id_by_name(),
                "type": self.nomination_data["type"],
            },
            "team_id": i,
            "team_participants": [
                {
                    "participant_id": i,
                    "softwares": [{"name": "string"}],
                    "equipments": [{"name": "string"}],
                }
            ],
        }

    def __get_event_id_by_name(self):
        response = self.client.get(
            url="http://127.0.0.1:8000/api/event/event?offset=0&limit=10",
            cookies=self.cookie,
        )
        events = [json.loads(item) for item in response.text.strip("][").split(", ")]
        event = list(filter(lambda x: x["name"] == self.event_data["name"], events))[0]
        return event["id"]

    def __get_nomination_id_by_name(self):
        response = self.client.get(
            url="http://127.0.0.1:8000/api/event/event?offset=0&limit=10",
            cookies=self.cookie,
        )
        nominations = [
            json.loads(item) for item in response.text.strip("][").split(", ")
        ]
        nomination = list(
            filter(lambda x: x["name"] == self.nomination_data["name"], nominations)
        )[0]
        return nomination["id"]

    def create_admin(self):
        # Эндпоинт /api/user/create_admin удалён (security fix).
        # Админ создаётся напрямую в БД (идемпотентно), как в create_admin.py.
        print("create admin :: ", end="")
        from db.schemas.user.user_create import UserCreateSchema
        from db.crud.user.user import create_user_db
        from db.models.user import User

        existing = db.query(User).filter(User.email == self.user_data["email"]).first()
        if existing:
            print("ALREADY EXISTS")
            return
        admin = UserCreateSchema(
            email=self.user_data["email"],
            password=self.user_data["password"],
            first_name="Akira",
            second_name="Akira",
            third_name="Akira",
            phone="+375(77)777-77-77",
            educational_institution=None,
            region="Akira",
            role="admin",
            is_approved=True,
        )
        create_user_db(db, admin)
        print("CREATED")

    def login(self):
        print("login :: ", end="")
        response = self.client.post(
            url="http://127.0.0.1:8000/api/auth/login", json=self.user_data
        )
        token = response.cookies.get("token")
        cookie = Cookies()
        cookie.set(name="token", value=token, domain="127.0.0.1", path="/")
        self.cookie = cookie
        print(response.text)

    def create_event(self):
        print("create event :: ", end="")
        response = self.client.post(
            url="http://127.0.0.1:8000/api/event/event",
            json=self.event_data,
            cookies=self.cookie,
        )
        print(response.text)

    def append_nomination(self):
        print("append nomination :: ", end="")
        event_id = self.__get_event_id_by_name()
        response = self.client.post(
            url="http://127.0.0.1:8000/api/nomination_event/append_nomination_for_event",
            json={
                "event_id": event_id,
                "nomination_name": self.nomination_data["name"],
                "type": self.nomination_data["type"],
            },
            cookies=self.cookie,
        )
        print(response.text)

    def create_participants(self):
        print("create participants :: ")
        last_id = db.query(func.max(Participant.id)).scalar()
        self.participant_id = last_id if last_id else 0 + 1
        for i in range(
            self.participant_id, self.participant_id + self.__participant_count
        ):
            response = client.post(
                url="http://127.0.0.1:8000/api/participant/participant",
                json=self.__get_participant_data(i),
            )
            print(i, response.text)

    def append_team_participants_to_nomination_event(self):
        print("team participant append to event nomination :: ", end="")
        for i in range(
            self.participant_id, self.participant_id + self.__participant_count
        ):
            response = client.post(
                url="http://127.0.0.1:8000/api/team_participant_nomination_event/team_participant",
                json=self.__get_append_team_participant_data(i),
            )
            print(response.text)

    def start_group_stage(self):
        print("start group stage :: ", end="")
        response = client.post(
            url="http://127.0.0.1:8000/api/tournaments/start_group_stage",
            json={
                "nomination_event": self.__get_nomination_event_data(),
                "group_count": self.__group_count,
            },
        )
        print(response.text)

    def get_group_matches(self):
        print("get group matches :: ")
        event_id = self.__get_event_id_by_name()
        nomination_id = self.__get_nomination_id_by_name()
        response = self.client.get(
            url=f"http://127.0.0.1:8000/api/match/get_group_matches?event_id={event_id}&nomination_id={nomination_id}"
        )
        # print(response.text)
        for i, item in enumerate(response.json()):
            [
                self.__group_matches_ids.append(match["match_id"])
                for match in item["matches"]
            ]
        print(self.__group_matches_ids)

    def set_group_matches_result(self):
        print("set group matches results :: ")
        for match_id in self.__group_matches_ids:
            response = self.client.post(
                url="http://127.0.0.1:8000/api/match/set_group_match_result",
                json={
                    "nomination_event": self.__get_nomination_event_data(),
                    "match_id": match_id,
                    "team1_score": randint(0, 3),
                    "team2_score": randint(0, 3),
                },
            )
            print(response.text)

    def finish_group_stage(self):
        print("finish group stage :: ", end="")
        response = self.client.post(
            url="http://127.0.0.1:8000/api/tournaments/finish_group_stage",
            json=self.__get_nomination_event_data(),
        )
        print(response.text)


def test_group_stage():
    macros_handler = MacrosHandler(client)
    macros_handler.create_admin()
    macros_handler.login()
    macros_handler.create_event()
    macros_handler.append_nomination()
    macros_handler.create_participants()
    macros_handler.append_team_participants_to_nomination_event()
    macros_handler.start_group_stage()
    macros_handler.get_group_matches()
    macros_handler.set_group_matches_result()
    macros_handler.finish_group_stage()
    assert 200 != 200
