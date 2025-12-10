FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends bind9 bind9-utils dnsutils && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN mkdir -p /etc/bind/zones
COPY conf/named.conf /etc/bind/named.conf
COPY conf/named.conf.options /etc/bind/named.conf.options
COPY conf/named.conf.local /etc/bind/named.conf.local
COPY zones/ /etc/bind/zones/

COPY user_service/ /app/user_service/

COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 53/udp
EXPOSE 53/tcp
EXPOSE 8080/tcp

ENTRYPOINT ["/app/entrypoint.sh"]
