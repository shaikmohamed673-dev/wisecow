FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PATH="/usr/games:${PATH}" \
    PORT=4499 \
    RSPFILE=/tmp/wisecow-response

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash cowsay fortune-mod netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/wisecow
COPY app/wisecow.sh /usr/local/bin/wisecow
RUN chmod 0555 /usr/local/bin/wisecow

USER 10001:10001
EXPOSE 4499
ENTRYPOINT ["/usr/local/bin/wisecow"]
