#!/usr/bin/env bash
set -euo pipefail

CERT_DIR="${1:-certs}"
CERT_FILE="${CERT_DIR}/server.crt"
KEY_FILE="${CERT_DIR}/server.key"

mkdir -p "${CERT_DIR}"

if [[ -s "${CERT_FILE}" && -s "${KEY_FILE}" ]]; then
  echo "Certs already exist at ${CERT_DIR}"
  exit 0
fi

openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout "${KEY_FILE}" \
  -out "${CERT_FILE}" \
  -days 365 \
  -subj "/C=US/ST=NA/L=NA/O=IAP/OU=Chat/CN=localhost"

echo "Generated ${CERT_FILE} and ${KEY_FILE}"
