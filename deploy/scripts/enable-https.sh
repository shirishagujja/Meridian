#!/bin/bash
# Runs ON THE EC2 HOST, after DNS for your domain already points at the
# Elastic IP (verify with `dig +short yourdomain.com` before running this —
# certbot's HTTP-01 challenge will fail otherwise).
#
# Usage: ./enable-https.sh meridian.example.com you@example.com

set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <domain> <email-for-cert-expiry-notices>" >&2
  exit 1
fi
DOMAIN="$1"
EMAIL="$2"

cd /opt/meridian

echo "Requesting a certificate for $DOMAIN via the HTTP-01 webroot challenge..."
docker run --rm \
  -v meridian_certbot_www:/var/www/certbot \
  -v meridian_certbot_certs:/etc/letsencrypt \
  certbot/certbot certonly \
  --webroot --webroot-path /var/www/certbot \
  --non-interactive --agree-tos --email "$EMAIL" \
  -d "$DOMAIN"

echo "Certificate obtained. Switching nginx to the HTTPS config..."
DOMAIN="$DOMAIN" envsubst '${DOMAIN}' < deploy/nginx/nginx-ssl.conf.template > deploy/nginx/nginx.conf

docker compose -f deploy/docker-compose.prod.yml restart nginx

echo "Done. https://$DOMAIN should now serve a browser-trusted certificate."
echo
echo "Add a renewal cron job (certbot certs expire every 90 days):"
echo "  0 4 * * 1 docker run --rm -v meridian_certbot_www:/var/www/certbot -v meridian_certbot_certs:/etc/letsencrypt certbot/certbot renew --webroot --webroot-path /var/www/certbot --quiet && docker compose -f /opt/meridian/deploy/docker-compose.prod.yml restart nginx"
