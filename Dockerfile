# Debian 13 « Trixie » — PyVISA + PyVISA-py + PyVISA-proxy (client).
# Aucun pilote NI-VISA dans l’image : le matériel est vu via PyVISA-proxy sur Windows (NI-VISA local).

FROM debian:trixie

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        python3 \
        python3-pip \
        python3-venv \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY visa_serial_session.py .

ENTRYPOINT ["python", "visa_serial_session.py"]
CMD ["--help"]
