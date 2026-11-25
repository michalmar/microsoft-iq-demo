FROM python:3.12-slim
ENV PYTHONNOUSERSITE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OTEL_SDK_DISABLED=true
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY __init__.py handler.py state.py table_state.py hosted.py transport.py main.py ./extensions/hlidac/
USER 10001:10001
EXPOSE 8088
CMD ["python", "-m", "extensions.hlidac.main"]
