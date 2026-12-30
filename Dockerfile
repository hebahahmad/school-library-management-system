FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m library && mkdir /app/data && chown library:library /app/data
COPY app.py database.py auth.py analytics.py demo.py manage.py ./
USER library
ENV LIBRARY_DB_PATH=/app/data/library.sqlite3
EXPOSE 8501
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501"]
