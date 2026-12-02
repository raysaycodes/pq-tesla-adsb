# TODO: build pinned liboqs, then install the package and run the Django API.
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e .
