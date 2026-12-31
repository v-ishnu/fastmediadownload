#!/usr/bin/env bash
set -euo pipefail

# Verified MariaDB restore utility.
# - Verifies SHA-256 checksum before decrypting.
# - Requires explicit --target-db and --confirm-target <db> to prevent accidental overwrites.
# - Refuses to restore directly into 'fastmediadownload' unless --allow-production-overwrite is set.

BACKUP_FILE=""
TARGET_DB=""
CONFIRM_TARGET=""
ALLOW_PROD=0
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-}"
DB_PASSWORD="${DB_PASSWORD:-}"
BACKUP_ENCRYPTION_KEY="${BACKUP_ENCRYPTION_KEY:-}"
DOCKER_CONTAINER="${MARIADB_DOCKER_CONTAINER:-}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --file) BACKUP_FILE="$2"; shift 2 ;;
    --target-db) TARGET_DB="$2"; shift 2 ;;
    --confirm-target) CONFIRM_TARGET="$2"; shift 2 ;;
    --allow-production-overwrite) ALLOW_PROD=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "${BACKUP_FILE}" || -z "${TARGET_DB}" || -z "${CONFIRM_TARGET}" ]]; then
  echo "Usage: $0 --file <backup.sql.gz.enc> --target-db <db> --confirm-target <db> [--allow-production-overwrite]" >&2
  exit 1
fi
if [[ "${TARGET_DB}" != "${CONFIRM_TARGET}" ]]; then
  echo "ERROR: --confirm-target (${CONFIRM_TARGET}) does not match --target-db (${TARGET_DB})." >&2
  exit 1
fi
if [[ "${TARGET_DB}" == "fastmediadownload" && "${ALLOW_PROD}" -ne 1 ]]; then
  echo "ERROR: Refusing to restore into 'fastmediadownload' without --allow-production-overwrite." >&2
  exit 1
fi
if [[ -z "${BACKUP_ENCRYPTION_KEY}" || -z "${DB_USER}" || -z "${DB_PASSWORD}" ]]; then
  echo "ERROR: DB_USER, DB_PASSWORD, and BACKUP_ENCRYPTION_KEY must be set in environment." >&2
  exit 1
fi
if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "ERROR: Backup file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

SUM_FILE="${BACKUP_FILE}.sha256"
if [[ -f "${SUM_FILE}" ]]; then
  (shasum -a 256 -c "${SUM_FILE}" 2>/dev/null || sha256sum -c "${SUM_FILE}") >/dev/null
  echo "CHECKSUM_OK file=${BACKUP_FILE}"
else
  echo "ERROR: Missing checksum file: ${SUM_FILE}" >&2
  exit 1
fi

TMP_SQL="$(mktemp)"
chmod 600 "${TMP_SQL}"
TMP_DEFAULTS="$(mktemp)"
chmod 600 "${TMP_DEFAULTS}"
cleanup() {
  rm -f "${TMP_SQL}" "${TMP_DEFAULTS}"
}
trap cleanup EXIT

export BACKUP_ENCRYPTION_KEY
openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_ENCRYPTION_KEY -in "${BACKUP_FILE}" | gunzip > "${TMP_SQL}"

# Rewrite USE / CREATE DATABASE statements to target the explicit isolated database
# (avoids silently touching the source database name inside --databases dumps).
sed -i.bak \
  -e "s/^CREATE DATABASE .*;/CREATE DATABASE IF NOT EXISTS \`${TARGET_DB}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;/" \
  -e "s/^USE .*;/USE \`${TARGET_DB}\`;/" \
  "${TMP_SQL}"
rm -f "${TMP_SQL}.bak"

if [[ -n "${DOCKER_CONTAINER}" ]]; then
  docker exec -i "${DOCKER_CONTAINER}" mariadb -u "${DB_USER}" -p"${DB_PASSWORD}" < "${TMP_SQL}"
  docker exec "${DOCKER_CONTAINER}" mariadb -u "${DB_USER}" -p"${DB_PASSWORD}" -e "
    SELECT TABLE_NAME, TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_SCHEMA='${TARGET_DB}' ORDER BY TABLE_NAME;
    SELECT version_num FROM \`${TARGET_DB}\`.alembic_version;
    SELECT COUNT(*) AS features_cnt FROM \`${TARGET_DB}\`.features;
    SELECT COUNT(*) AS feature_audits_cnt FROM \`${TARGET_DB}\`.feature_audit_logs;
    SELECT COUNT(*) AS cms_pages_cnt FROM \`${TARGET_DB}\`.cms_pages;
  "
else
  cat > "${TMP_DEFAULTS}" <<EOF
[client]
user=${DB_USER}
password=${DB_PASSWORD}
host=${DB_HOST}
port=${DB_PORT}
EOF
  mariadb --defaults-extra-file="${TMP_DEFAULTS}" < "${TMP_SQL}"
  mariadb --defaults-extra-file="${TMP_DEFAULTS}" -e "
    SELECT version_num FROM \`${TARGET_DB}\`.alembic_version;
    SELECT COUNT(*) AS features_cnt FROM \`${TARGET_DB}\`.features;
    SELECT COUNT(*) AS feature_audits_cnt FROM \`${TARGET_DB}\`.feature_audit_logs;
    SELECT COUNT(*) AS cms_pages_cnt FROM \`${TARGET_DB}\`.cms_pages;
  "
fi

echo "MARIADB_RESTORE_OK target_db=${TARGET_DB}"
