FROM python:3.13-slim
WORKDIR /app
RUN useradd --system --uid 10001 app
COPY client.py exporter.py ./
USER 10001
ENV PYTHONUNBUFFERED=1 PORT=9800
EXPOSE 9800
CMD ["python", "exporter.py"]
