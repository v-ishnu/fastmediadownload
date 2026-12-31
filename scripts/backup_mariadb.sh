#!/usr/bin/env bash
set -euo pipefail

# Consistent, encrypted MariaDB 10.11.19 logical backup utility.
# Supports both native VPS (mariadb-dump via 0600 defaults file) and local Docker mode.
# Never exposes database or encryption passwords in process arguments or logs.

BACKUP_DIR="${BACKUP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/backups/mariadb}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_NAME="${DB_NAME:-fastmediadownload}"
DB_USER="${DB_USER:-}"
DB_PASSWORD="${DB_PASSWORD:-}"
BACKUP_ENCRYPTION_KEY="${BACKUP_ENCRYPTION_KEY:-}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
DOCKER_CONTAINER="${MARIADB_DOCKER_CONTAINER:-}"

if [[ -z "${DB_USER}" || -z "${DB_PASSWORD}" ]]; then
  echo "ERROR: DB_USER and DB_PASSWORD must be set in environment." >&2
  exit 1
fi
if [[ -z "${BACKUP_ENCRYPTION_KEY}" ]]; then
  echo "ERROR: BACKUP_ENCRYPTION_KEY must be set in environment for AES-256 encryption." >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/${DB_NAME}_${TS}.sql.gz.enc"
SUM_FILE="${OUT_FILE}.sha256"

TMP_DEFAULTS="$(mktemp)"
chmod 600 "${TMP_DEFAULTS}"
cleanup() {
  rm -f "${TMP_DEFAULTS}"
}
trap cleanup EXIT

cat > "${TMP_DEFAULTS}" <<EOF
[client]
user=${DB_USER}
password=${DB_PASSWORD}
host=${DB_HOST}
port=${DB_PORT}
EOF

export BACKUP_ENCRYPTION_KEY

if [[ -n "${DOCKER_CONTAINER}" ]]; then
  docker exec -i "${DOCKER_CONTAINER}" sh -c \
    'TMP=$(mktemp); chmod 600 "$TMP"; cat > "$TMP"; mariadb-dump --defaults-extra-file="$TMP" --single-transaction --routines --triggers --events --databases "$1"; RC=$?; rm -f "$TMP"; exit $RC' \
    _ "${DB_NAME}" < <(cat <<EOF
[client]
user=${DB_USER}
password=${DB_PASSWORD}
host=127.0.0.1
port=3306
EOF
) | gzip -9 | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_ENCRYPTION_KEY -out "${OUT_FILE}"
else
  mariadb-dump \
    --defaults-extra-file="${TMP_DEFAULTS}" \
    --single-transaction \
    --routines \
    --triggers \
    --events \
    --databases "${DB_NAME}" \
    | gzip -9 \
    | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_ENCRYPTION_KEY -out "${OUT_FILE}"
fi

chmod 600 "${OUT_FILE}"

if [[ ! -s "${OUT_FILE}" ]]; then
  echo "ERROR: Backup file is missing or empty: ${OUT_FILE}" >&2
  rm -f "${OUT_FILE}"
  exit 1
fi

shasum -a 256 "${OUT_FILE}" > "${SUM_FILE}" 2>/dev/null || sha256sum "${OUT_FILE}" > "${SUM_FILE}"
chmod 600 "${SUM_FILE}"

# Retention pruning: never delete the only remaining valid backup!
TOTAL_BACKUPS=$(find "${BACKUP_DIR}" -maxdepth 1 -name "${DB_NAME}_*.sql.gz.enc" -type f | wc -l | tr -d ' ')
if [[ "${TOTAL_BACKUPS}" -gt 1 ]]; then
  find "${BACKUP_DIR}" -maxdepth 1 -name "${DB_NAME}_*.sql.gz.enc" -type f -mtime "+${RETENTION_DAYS}" | while read -r old_file; do
    REMAINING=$(find "${BACKUP_DIR}" -maxdepth 1 -name "${DB_NAME}_*.sql.gz.enc" -type f | wc -l | tr -d ' ')
    if [[ "${REMAINING}" -gt 1 ]]; then
      rm -f "${old_file}" "${old_file}.sha256"
    fi
  done
fi

SIZE=$(wc -c < "${OUT_FILE}" | tr -d ' ')
echo "MARIADB_BACKUP_OK file=${OUT_FILE} size_bytes=${SIZE} checksum=${SUM_FILE}"
