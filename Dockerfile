FROM python:3.12-alpine

# enviroment
ENV APP_SECRET_KEY=

ENV JWT_TOKEN_SECRET=
ENV JWT_ALGORITHM=
ENV JWT_TOKEN_EXPIRATION_TIME_DAYS=

ENV PUBLIC_KEY=

ENV DB=
ENV DB_NAME=
ENV DB_USER=
ENV DB_PASSWORD=
ENV DB_HOST=

WORKDIR /src
COPY requirements.txt .
RUN pip3 install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/backend"]
