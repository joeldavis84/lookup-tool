# This uses a builder because I wasn't otherwise able to find a way to get "whois" installed on RHEL10 UBI
FROM fedora:42 AS builder
RUN dnf install -y whois

FROM registry.access.redhat.com/ubi10/ubi:latest

USER 0

# Copy the whois binary and its specific library dependencies from the builder
COPY --from=builder /usr/bin/whois /usr/bin/whois
COPY --from=builder /lib64/libidn2.so.0* /lib64/
COPY --from=builder /lib64/libunistring.so.5* /lib64/

RUN dnf install -y python3.12 python3-pip && \
    dnf clean all

WORKDIR /app
RUN mkdir -p /app/data

COPY requirements.txt .
RUN pip-3.12 install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod -R 775 /app/data

USER 1001

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
