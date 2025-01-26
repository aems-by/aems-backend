import requests
import ast

requests.request(
    url="http://localhost:8000/",
    method="GET",
    headers={
        "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept": "application/json",
        "connection": "keep-alive",
        "host": "localhost:8000",
        "sec-ch-ua-platform": '"Linux"',
        "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-fetch-site": "same-origin",
        "sec-fetch-mode": "cors",
        "sec-fetch-dest": "empty",
        "referer": "http://localhost:8000/docs",
        "accept-language": "en,ru;q=0.9",
        "cookie": "_pk_id.1.1fff=f828ce405853e0d7.1731509020.; ajs_anonymous_id=f7737c40-ddb8-4846-bbd2-ccaa63b30745; ajs_user_id=8bbd5864-0e11-4532-bcfc-8c3456e50d63; csrftoken=yvvjuEbCH1RADNPbVsfLw9y4NUv59w7t; crisp-client%2Fsession%2Fb099e87d-1f53-4ce4-8da6-4164fe140a41=session_34ac7a54-89e1-42d8-89d4-8706d19302f4; amplitude_id_3dd6eb54c31bbe836484089c8c85716c=eyJkZXZpY2VJZCI6ImY5NTk0OTA2LTkzMTMtNGM5Yy1hYmExLWM4OWE5ZWJiYTU0Y1IiLCJ1c2VySWQiOiI4YmJkNTg2NC0wZTExLTQ1MzItYmNmYy04YzM0NTZlNTBkNjMiLCJvcHRPdXQiOmZhbHNlLCJzZXNzaW9uSWQiOjE3MzYxNzI5NTM5NzIsImxhc3RFdmVudFRpbWUiOjE3MzYxNzM4NzkxOTMsImV2ZW50SWQiOjgzLCJpZGVudGlmeUlkIjo0OSwic2VxdWVuY2VOdW1iZXIiOjEzMn0=; _gorilla_csrf=MTczNzI5MzY5MHxJa0V2VlVaM1RIb3habFZqZDFsS2EyTlhUMlJGWVZvcmVXeEhlWEpRYlZOcFJ6YzRSMkpZZG5BdlNrVTlJZ289fC6gPshes3tze_YfEVl_PsDakc_37hvSu-MXeDcewRw6; portainer_api_key=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MSwidXNlcm5hbWUiOiJhZG1pbiIsInJvbGUiOjEsInNjb3BlIjoiZGVmYXVsdCIsImZvcmNlQ2hhbmdlUGFzc3dvcmQiOmZhbHNlLCJleHAiOjE3MzczMjI0OTYsImp0aSI6ImU5NjZlMGQyLWE0YWQtNDhkOS04ZWViLTc2OTQ2NTk3ZGZkZSIsImlhdCI6MTczNzI5MzY5Nn0.GeBKdRQOBWdOI9uouGB-tA_1AntZ8avDD43ETqGvYzo",
        "content-length": "2",
        "content-type": "application/json",
    },
    params={},
    json={},
)
