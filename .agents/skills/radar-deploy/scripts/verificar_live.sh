#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-https://evellynlwt.github.io/radar-estagios-direito}"
BASE_URL="${BASE_URL%/}"

ENDPOINTS=(
  "/"
  "/data/vagas.json"
  "/data/widget.json"
  "/data/notificacao.txt"
  "/data/nota-diaria.txt"
  "/ios/radar-direito-widget.js"
)

FAILED=0
for path in "${ENDPOINTS[@]}"; do
  code="$(curl -sS -o /dev/null -w '%{http_code}' -m 15 "${BASE_URL}${path}?t=$(date +%s)")"
  echo "HTTP ${code} ${path}"
  if [[ "$code" != "200" ]]; then
    FAILED=1
  fi
done

if [[ "$FAILED" -ne 0 ]]; then
  echo "ERRO: um ou mais endpoints não retornaram HTTP 200."
  exit 1
fi

echo "--- LIVE NOTIFICACAO ---"
curl -fsS -m 15 "${BASE_URL}/data/notificacao.txt?t=$(date +%s)"
echo "--- LIVE WIDGET SUMMARY ---"
WIDGET_JSON="$(curl -fsS -m 15 "${BASE_URL}/data/widget.json?t=$(date +%s)")"
python3 - <<'EOF' "$WIDGET_JSON"
import json, sys
w = json.loads(sys.argv[1])
print(
    "vagas=%s inst=%s penal=%s grandes=%s top_count=%s"
    % (
        w["total_ativas"],
        w.get("total_instituicoes"),
        w.get("total_penal"),
        w.get("total_empresas_grandes"),
        len(w.get("top_vagas", [])),
    )
)
for i, it in enumerate(w.get("top_vagas", [])[:3], 1):
    print(
        "  %d. %s (qtd=%s, nota=%s, penal=%s, grande=%s)"
        % (i, it["instituicao"], it.get("qtd_vagas", 1), it["nota"], it["destaque_penal"], it["destaque_empresa_grande"])
    )
EOF
