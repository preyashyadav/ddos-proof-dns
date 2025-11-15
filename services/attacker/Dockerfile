FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY run_attack.py /app/run_attack.py
CMD ["python", "run_attack.py"]
