FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt /app/painel/requirements.txt
RUN pip install --no-cache-dir -r /app/painel/requirements.txt
COPY . /app/painel

RUN useradd --system --no-create-home painel
USER painel
EXPOSE 8050
CMD ["gunicorn", "--bind", "0.0.0.0:8050", "--workers", "2", "--timeout", "120", "painel.app:server"]
