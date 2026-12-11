FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY bot.py db.py ./
VOLUME /data
ENV DB_PATH=/data/bot.db
CMD ["python", "bot.py"]
