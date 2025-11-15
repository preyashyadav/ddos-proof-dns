FROM python:3.10-slim
WORKDIR /app
COPY requirements-gatekeeper.txt /app/
RUN pip install -r requirements-gatekeeper.txt
COPY app.py /app/app.py
CMD ["python","-u","app.py"]
