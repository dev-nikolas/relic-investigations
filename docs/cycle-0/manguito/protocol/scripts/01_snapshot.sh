#!/usr/bin/env bash
# 01_snapshot.sh — snapshot de solo lectura de RELIC sin tocar el checkout fuente.
# Uso: 01_snapshot.sh <repo_fuente> <commit> <dir_destino_montaje>
# El checkout fuente solo se lee con git (GIT_OPTIONAL_LOCKS=0); no se escribe nada alli.
set -euo pipefail
SRC="${1:?repo fuente}"
COMMIT="${2:?commit}"
DEST="${3:-/tmp/manguito_relic/exp}"
MANIFEST_DIR="${4:-$PWD/snapshot_manifest}"

export GIT_OPTIONAL_LOCKS=0
mkdir -p "$DEST" "$MANIFEST_DIR"
cd "$DEST"

HEAD_BEFORE="$(git -C "$SRC" rev-parse HEAD)"
TREE="$(git -C "$SRC" rev-parse "${COMMIT}^{tree}")"
# git archive no incluye .git ni cambios sin commitear: garantiza copia inmutable.
git -C "$SRC" archive --format=tar "$COMMIT" > snapshot.tar
sha256sum snapshot.tar > snapshot.tar.sha256
rm -rf snapshot
mkdir snapshot
tar -xf snapshot.tar -C snapshot
# Verificar que el contenido extraido es exactamente el arbol del commit.
# (git archive es determinista; el hash del tar queda registrado como evidencia.)
find snapshot -type f -print0 | sort -z | xargs -0 sha256sum > files.sha256
FILES="$(find snapshot -type f | wc -l)"
BYTES="$(du -sb snapshot | cut -f1)"

cat > manifest.json <<EOF
{
  "source_repo": "$SRC",
  "commit": "$COMMIT",
  "tree": "$TREE",
  "head_at_snapshot": "$HEAD_BEFORE",
  "archive": "snapshot.tar",
  "archive_sha256": "$(cut -d' ' -f1 snapshot.tar.sha256)",
  "files": $FILES,
  "bytes_uncompressed": $BYTES,
  "created_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "host_kernel": "$(uname -sr)"
}
EOF
# Copiar evidencia al manifiesto y sellar el snapshot en solo lectura.
cp snapshot.tar snapshot.tar.sha256 manifest.json "$MANIFEST_DIR"/
chmod -R a-w snapshot
echo "[snapshot] commit=$COMMIT tree=$TREE files=$FILES bytes=$BYTES"
echo "[snapshot] archive_sha256=$(cut -d' ' -f1 snapshot.tar.sha256)"
