FROM python:3.10-slim

WORKDIR /app

# Python deps
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

#entrypoint and package
COPY app.py /app/app.py
COPY dashboard/ /app/dashboard/

COPY templates/ /app/templates/
COPY static/ /app/static/

EXPOSE 8080

CMD ["python", "app.py"]
