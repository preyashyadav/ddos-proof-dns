FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy entry + package
COPY server.py /app/server.py
COPY user_service/ /app/user_service/
COPY conf/ /app/conf/
COPY zones/ /app/zones/
COPY entrypoint.sh /app/entrypoint.sh

EXPOSE 8080

CMD ["python", "server.py"]
