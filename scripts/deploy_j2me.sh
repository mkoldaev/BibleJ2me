#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REMOTE_HOST="${DEPLOY_HOST:-kolda}"
REMOTE_DIR="/var/www/theholybible.site/j2me"

if [ ! -f "$ROOT_DIR/dist/catalog.json" ]; then
  echo "Сначала выполните сборку: python3 scripts/build_all.py && python3 scripts/generate_docs.py"
  exit 1
fi

ssh "$REMOTE_HOST" "mkdir -p '$REMOTE_DIR'"
echo "Синхронизация J2ME (110 языков) на $REMOTE_HOST:$REMOTE_DIR ..."
rsync -az --delete --stats \
  "$ROOT_DIR/dist/" \
  "$REMOTE_HOST:$REMOTE_DIR/"

echo "Проверка доступности и MIME-типов ..."
curl -fsSI "https://theholybible.site/j2me/" | head -n 6
curl -fsSI "https://theholybible.site/j2me/simple.html" | head -n 6
curl -fsSI "https://theholybible.site/j2me/ru/ru-ot.jad" | head -n 6
curl -fsSI "https://theholybible.site/j2me/ru/ru-ot.jar" | head -n 6
echo "Деплой J2ME завершён!"
