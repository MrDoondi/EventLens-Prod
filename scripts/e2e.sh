#!/usr/bin/env bash
# EventLens_Final smoke E2E against a running local compose stack.
# Usage (from EventLens_Final): make e2e
set -euo pipefail

API_URL="${API_URL:-http://localhost:8000}"
WEB_URL="${WEB_URL:-http://localhost:3000}"

echo "==> health"
curl -sf --max-time 10 "${API_URL}/health" | grep -q '"status":"ok"'

echo "==> ready"
curl -sf --max-time 10 "${API_URL}/ready" | grep -q '"status":"ready"'

echo "==> meta/face"
FACE_JSON="$(curl -sf --max-time 10 "${API_URL}/meta/face")"
echo "${FACE_JSON}" | grep -q '"provider"'

echo "==> request_id header"
HDR="$(curl -sf -D - -o /dev/null --max-time 10 "${API_URL}/health")"
echo "${HDR}" | grep -qi 'x-request-id:'

echo "==> CORS preflight (web origin)"
ORIGIN="${CORS_ORIGIN:-http://localhost:3000}"
CORS_HDR="$(curl -sf -D - -o /dev/null --max-time 10 \
  -X OPTIONS "${API_URL}/health" \
  -H "Origin: ${ORIGIN}" \
  -H "Access-Control-Request-Method: GET")"
echo "${CORS_HDR}" | grep -qi 'access-control-allow-origin'

echo "==> register + login"
EMAIL="e2e-$(date +%s)@example.com"
REGISTER="$(curl -sf --max-time 30 -X POST "${API_URL}/auth/register" \
  -H 'Content-Type: application/json' \
  -d "{\"organization_name\":\"E2E Studio\",\"full_name\":\"E2E Owner\",\"email\":\"${EMAIL}\",\"password\":\"SecurePass123!\"}")"
echo "${REGISTER}" | grep -q 'access_token'

LOGIN="$(curl -sf --max-time 30 -X POST "${API_URL}/auth/login" \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"${EMAIL}\",\"password\":\"SecurePass123!\"}")"
TOKEN="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])' <<<"${LOGIN}")"

echo "==> create event"
NOW="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
END="$(date -u -v+1d +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -d '+1 day' +%Y-%m-%dT%H:%M:%SZ)"
EVENT="$(curl -sf --max-time 30 -X POST "${API_URL}/events" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H 'Content-Type: application/json' \
  -d "{\"title\":\"E2E Event\",\"event_type\":\"other\",\"start_date\":\"${NOW}\",\"end_date\":\"${END}\",\"is_public\":true}")"
EVENT_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<<"${EVENT}")"

echo "==> create gallery"
GALLERY="$(curl -sf --max-time 30 -X POST "${API_URL}/events/${EVENT_ID}/galleries" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{"title":"E2E Gallery","is_public":true}')"
GALLERY_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<<"${GALLERY}")"

echo "==> public gallery"
curl -sf --max-time 10 "${API_URL}/public/galleries/${GALLERY_ID}" | grep -q 'E2E Gallery'

echo "==> web login page"
curl -sf --max-time 15 -o /dev/null -w "%{http_code}" "${WEB_URL}/login" | grep -Eq '200|307|308'

echo "E2E OK"
