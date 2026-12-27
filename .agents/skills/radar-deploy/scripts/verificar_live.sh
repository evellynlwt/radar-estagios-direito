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
curl -fsS -m 15 "${BASE_URL}/data/widget.json?t=$(date +%s)" | python3 - <<'EOF'
import json, sys
w = json.load(sys.stdin)
print(
    f"vagas={w['total_ativas']} inst={w.get('total_instituicoes')} "
    f"penal={w.get('total_penal')} grandes={w.get('total_empresas_grandes')} "
    f"top_count={len(w.get('top_vagas', []))}"
)
for i, it in enumerate(w.get("top_vagas", [])[:3], 1):
    print(f"  {i}. {it['instituicao']} (qtd={it.get('qtd_vagas',1)}, nota={it['nota']}, penal={it['destaque_penal']}, grande={it['destaque_empresa_grande']})")
EOF
