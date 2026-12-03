FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir flask
COPY server.py .
COPY templates/ templates/
ENV PORT=7860
EXPOSE 7860
CMD ["python", "server.py"]
