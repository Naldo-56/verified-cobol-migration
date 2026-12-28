# Ubuntu 24.04 ships GnuCOBOL 3.1.2 (the version the reference results were
# produced with) and Python 3.12.
FROM ubuntu:26.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REQUIRE_COBOL=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends gnucobol3 python3 python3-pip make \
 && rm -rf /var/lib/apt/lists/*

COPY requirements-dev.txt /tmp/requirements-dev.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/requirements-dev.txt

WORKDIR /app
COPY . /app

CMD ["make", "all"]
