import os

from jinja2 import Environment, FileSystemLoader
from config import get_settings
from db.models.nomination_event import NominationEvent
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from urls import URLs

settings = get_settings()


class FeedbackManager:
    subject: str

    def __init__(self):
        self.__env = Environment(loader=FileSystemLoader(settings.template_loader))

    def form_user_feedback(
        self, name: str, surname: str, user_email: str, message: str
    ) -> str:
        self.subject = f"Обратная связь с сайта {settings.domain_url}"
        context = {
            "surname": surname,
            "name": name,
            "user_email": user_email,
            "message": message,
        }

        return self.__render_template(settings.user_feedback_template, context)

    def form_user_registration_notice(
        self,
        user_email: str,
        account_link: str,
    ) -> str:
        self.subject = f"Регистрация на платформе {settings.domain_url}"
        context = {
            "user_email": user_email,
            "account_link": account_link,
            "domain_url": settings.domain_url,
            "first_login_with_token_url": settings.first_login_with_token_url,
        }

        return self.__render_template(settings.registration_template, context)

    def form_participant_registration_notice(
        self, participant_email: str, user_full_name: str, token: str
    ):
        self.subject = f"Регистрация на платформе {settings.domain_url}"
        context = {
            "participant_email": participant_email,
            "user_full_name": user_full_name,
            "domain_url": settings.domain_url,
            "verification_link": URLs.email_verification.value + "/?verification_token=" + token,
        }

        return self.__render_template(
            settings.participant_registration_template, context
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
            f"Вас добавили как организатора мероприятия {settings.domain_url}"
        )
        context = {
            'judge_email': judge_email,
            'user_full_name': user_full_name,
            'event_name': event_name,
            'event_id': event_id,
            'nomination_name': nomination_name,
            'domain_url': settings.domain_url,
            'events_url': settings.events_url
        }

        return self.__render_template(settings.judge_registration_template, context)

    def form_password_changed_notice(self, user_email: str):
        self.subject = f"Изменение пароля учётной записи {settings.domain_url}"
        context = {"user_email": user_email, "domain_url": settings.domain_url}

        return self.__render_template(
            settings.password_changed_notice_template, context
        )

    def form_reset_password_notice(self, token: str):
        self.subject = f"Сброс пароля учётной записи {settings.domain_url}"
        context = {
            "domain_url": settings.domain_url,
            "reset_link": URLs.reset_password.value + "/?reset_token=" + token,
        }

        return self.__render_template(settings.reset_password_notice_template, context)


    def form_verification_notice(self, token: str):
        self.subject = f"Верификация почты {settings.domain_url}"
        context = {
            "domain_url": settings.domain_url,
            "verification_link": URLs.email_verification.value + "/?verification_token=" + token,
        }
        print(f'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa:{settings.verification_notice_template}')
        return self.__render_template(settings.verification_notice_template, context)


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
        absolute_logo_path = os.path.abspath(settings.path_to_logo)
        context = {
            'event': event_name,
            'nomination': nomination_name,
            'date': date,
            'path_to_logo': absolute_logo_path,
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

                                participants_str = "<br>".join([f"{p.second_name} {p.first_name} {p.third_name}".strip()
                                                                for p in team["participants"]])

                                context['teams_groups'].append({'name': team["name"], 'participants': participants_str})

        if "groups_matches" in nomination_results:
            for group in nomination_results["groups_matches"]:
                matches = group.matches

                for match in matches:
                    team1_name = match.team1["name"]
                    team2_name = match.team2["name"]
                    team1_score = match.team1_score
                    team2_score = match.team2_score

                    context['groups_matches'].append({
                        "team1_name": team1_name,
                        "team2_name": team2_name,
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

                            participants_str = "<br>".join([f"{p.second_name} {p.first_name} {p.third_name}".strip()
                                                            for p in team["participants"]])

                            context['teams_bracket'].append({'name': team["name"], 'participants': participants_str})

            for match in nomination_results["bracket_matches"]:
                team1_name = match.team1["name"] if match.team1 else "—"
                team2_name = match.team2["name"] if match.team2 else "—"
                team1_score = match.team1_score if match.team1 else "—"
                team2_score = match.team2_score if match.team2 else "—"

                context['bracket_matches'].append({
                    "team1_name": team1_name,
                    "team2_name": team2_name,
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
        absolute_logo_path = os.path.abspath(settings.path_to_logo)
        context = {
            'event': event_name,
            'nomination': nomination_name,
            'date': date,
            'path_to_logo': absolute_logo_path,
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
                f"{p.get('second_name', '')} {p.get('first_name', '')} {p.get('third_name', '')}".strip()
                for p in participants
            ])

            html_content += f'''
            <tr>
                <td>{index}</td>
                <td>{team_name}</td>
                <td class="participant">{participants_str}</td>
            '''

            for stage in stages:
                score = dict(stage).get('score') or dict(stage).get('result')
                score = score if score is not None else 0
                html_content += f'<td>{score}</td>'

            html_content += f'<td>{total_score}</td></tr>'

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
