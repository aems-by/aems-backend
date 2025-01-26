import requests
import ast

requests.request(
    url="http://localhost:8000/api/nomination_event/team_participants_of_nomination_event?related=false&event_id=16&nomination_id=94&team_id=8&kind=criteria",
    method="GET",
    headers={
        "host": "robin-zubronok.by",
        "x-forwarded-for": "37.45.136.100, 172.18.0.1",
        "x-real-ip": "172.18.0.1",
        "connection": "close",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
        "accept": "application/json",
        "accept-encoding": "gzip, br",
        "accept-language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "cdn-loop": "cloudflare; loops=1",
        "cf-connecting-ip": "37.45.136.100",
        "cf-ipcountry": "BY",
        "cf-ray": "9052d81c0db4727c-HAM",
        "cf-visitor": '{"scheme":"https"}',
        "cf-warp-tag-id": "79aacf33-b070-46a8-bcf0-7cead13ac1e3",
        "cookie": '_ym_uid=1735567903654582387; _ym_d=1735567903; _ym_isad=1; Authorization="Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3Mzc4Mzg5ODIsIm1pbGxpc2Vjb25kcyI6Njc0fQ.layqzS8beLz4csr_y0nH3SYNYYZ8Iuf48exAUZxfh2k"',
        "referer": "http://127.0.0.1:9000/events/16/registration",
        "sec-ch-ua": '"Not A(Brand";v="8", "Chromium";v="132", "Google Chrome";v="132"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-forwarded-proto": "https",
    },
    params="related=false&event_id=16&nomination_id=94&team_id=8&kind=criteria",
    json={"logging": True},
)
