#!/bin/bash
# HTTPS check: make a certificate for the local server, then measure the drawn updates over HTTPS.
# Usage: ./https_check.sh python|node|java|go     (after analysis/plan_https.py)
set -e
mkdir -p data/tls && cd data/tls
if [ ! -f trust.p12 ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=test authority" -keyout ca.key -out ca.pem 2>/dev/null
  openssl req -newkey rsa:2048 -nodes -subj "/CN=127.0.0.1" -keyout server.key -out server.csr 2>/dev/null
  printf "subjectAltName=IP:127.0.0.1,DNS:localhost\nbasicConstraints=CA:FALSE\n" > san.txt
  openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 30 -extfile san.txt -out server.pem 2>/dev/null
  cat /etc/ssl/certs/ca-certificates.crt ca.pem > bundle.pem
  docker run --rm --network none -v "$PWD:/tls" client-update-languages keytool -importcert -noprompt -alias test -file /tls/ca.pem \
    -keystore /tls/trust.p12 -storetype PKCS12 -storepass changeit
fi
cd ../..
python3 repeat_run.py "$1" "https_$1" 3
