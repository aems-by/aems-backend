from db.models.requests import Request
import requests
import ast

def generate_request(request_log: Request, exception_message) -> str:
    headers_list = ast.literal_eval(request_log.headers)
    headers_list = [(x[0].decode(), x[1].decode()) for x in headers_list]
    headers_dict = {key: value for key, value in headers_list}
    headers_dict["no_logging"] = "True"

    body_raw = ""
    try:
        body_dict = ast.literal_eval(body_raw)
    except Exception as e:
        body_dict = {}

    url = request_log.url
    url = url.replace("chmpionship.by/backend", "localhost:8000")
    query_params = request_log.query_params
    data = body_dict
    # requests.request(url=url, method=request_log.method, headers=headers_dict, params=query_params, json=data)

    code = f"""
import requests
import ast

requests.request(
    url="{url}", 
    method="{request_log.method}", 
    headers={headers_dict}, 
    params="{query_params}", 
    json={data}
)
exception_message = "{exception_message}"

    """

    with open(
        f"generated_code/code/request_{request_log.id}_{request_log.timestamp}.py", "w"
    ) as file:
        file.write(code)
    return f"generated_code/code/request_{request_log.id}_{request_log.timestamp}.py"

