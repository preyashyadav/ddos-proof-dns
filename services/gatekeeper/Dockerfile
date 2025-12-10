FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app.py /app/app.py
COPY gatekeeper/ /app/gatekeeper/

EXPOSE 53/udp
EXPOSE 53/tcp
EXPOSE 8081

CMD ["python", "app.py"]
