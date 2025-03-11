FROM python:3.12-slim


RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        wkhtmltopdf \
        && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get install -y python3-tk

# environment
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

CMD ["python", "main.py"]