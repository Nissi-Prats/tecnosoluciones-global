FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /tienda
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
COPY db/ ./db/
RUN useradd --system --uid 10001 --no-create-home tienda && mkdir /datos && chown tienda /datos
USER tienda
EXPOSE 5000
CMD ["gunicorn", "--chdir", "/tienda/app", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "3", "--timeout", "60", "--access-logfile", "-", "app:app"]
