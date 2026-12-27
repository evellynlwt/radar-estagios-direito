#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ "${1:-}" == "--collect" ]]; then
  echo "[1/4] Executando coletor..."
  python3 scripts/atualizar_radar.py
else
  echo "[1/4] Coleta ignorada (use --collect para atualizar docs/data/)"
fi

echo "[2/4] Testes unitários..."
python3 -m unittest discover -s tests -v

echo "[3/4] Checagem de sintaxe JS (PWA + Scriptable)..."
node --check docs/app.js
node --input-type=module --check < docs/ios/radar-direito-widget.js

echo "[4/4] Auditoria estrita de dados (docs/data/)..."
python3 - <<'EOF'
import json
import re
import sys
from pathlib import Path

vagas_path = Path("docs/data/vagas.json")
widget_path = Path("docs/data/widget.json")
nota_path = Path("docs/data/nota-diaria.txt")
notif_path = Path("docs/data/notificacao.txt")

for p in (vagas_path, widget_path, nota_path, notif_path):
    assert p.exists(), f"Arquivo ausente: {p}"

vagas_data = json.loads(vagas_path.read_text(encoding="utf-8"))
widget_data = json.loads(widget_path.read_text(encoding="utf-8"))
nota = nota_path.read_text(encoding="utf-8")
notif = notif_path.read_text(encoding="utf-8")
vagas = vagas_data["vagas"]

errors = []
pos_pat = re.compile(r"\b(pos[- ]graduac|pos[- ]graduand|residencia juridica|residente juridic|mestrado|doutorado)\b", re.I)
forbidden_pat = re.compile(r"(estimativ|n[aã]o informad|a confirmar|\best\.)", re.I)

def strip_accents_simple(s: str) -> str:
    return (
        s.lower()
        .replace("ó", "o").replace("ô", "o").replace("á", "a").replace("ã", "a")
        .replace("é", "e").replace("ê", "e").replace("í", "i").replace("ç", "c")
    )

for v in vagas:
    vid = v.get("id", "?")
    if v.get("nivel") != "Graduação":
        errors.append(f"{vid}: nivel={v.get('nivel')} (esperado Graduação)")
    if pos_pat.search(strip_accents_simple(v.get("titulo", ""))):
        errors.append(f"{vid}: título indica pós/residência: {v.get('titulo')}")

    sc = v.get("score") or {}
    if "tipo" in sc:
        errors.append(f"{vid}: score.tipo não permitido")
    pq = sc.get("por_que") or {}
    for k in ("aprendizado", "crescimento", "efetivacao"):
        if not (pq.get(k) or "").strip():
            errors.append(f"{vid}: score.por_que.{k} vazio")

    for field in ("remuneracao", "beneficios", "horario", "requisitos"):
        if "tipo" in (v.get(field) or {}):
            errors.append(f"{vid}: {field}.tipo não permitido")
    if "exemplos_rotina" in (v.get("pratica") or {}):
        errors.append(f"{vid}: pratica.exemplos_rotina não permitido")
    lt = v.get("lado_trabalhista")
    if isinstance(lt, dict) and "tipo" in lt:
        errors.append(f"{vid}: lado_trabalhista.tipo não permitido")

    rep = v.get("reputacao")
    if rep is not None:
        gd_ok = bool(rep.get("glassdoor_disponivel") or rep.get("glassdoor_nota"))
        if not gd_ok and rep.get("glassdoor_url"):
            errors.append(f"{vid}: glassdoor_url preenchido sem Glassdoor acessível")
        has_rel = any([
            rep.get("glassdoor_nota"),
            rep.get("glassdoor_resumo"),
            rep.get("glassdoor_indicadores"),
            rep.get("destaques_verificados"),
            rep.get("relatos_funcionarios"),
        ])
        if not has_rel:
            errors.append(f"{vid}: reputacao presente porém sem conteúdo relevante")

    check_fields = {
        "remuneracao.texto": (v.get("remuneracao") or {}).get("texto") or "",
        "horario.texto": (v.get("horario") or {}).get("texto") or "",
        "reputacao.glassdoor_resumo": (rep or {}).get("glassdoor_resumo") or "",
        "score.justificativa": sc.get("justificativa") or "",
        "prazo_label": v.get("prazo_label") or "",
        "requisitos.resumo": (v.get("requisitos") or {}).get("resumo") or "",
    }
    for fname, val in check_fields.items():
        if forbidden_pat.search(val):
            errors.append(f"{vid}: texto proibido em {fname}: {val!r}")

w_size = widget_path.stat().st_size
if w_size >= 20000:
    errors.append(f"widget.json acima de 20 KB: {w_size} bytes")
top = widget_data.get("top_vagas") or []
insts = [x.get("instituicao") for x in top]
if len(set(insts)) != len(insts):
    errors.append("widget.json contém instituições duplicadas em top_vagas")
if widget_data.get("total_instituicoes") != len({v["instituicao"]["nome"] for v in vagas}):
    errors.append("widget.json total_instituicoes inconsistente com vagas.json")
w_raw = widget_path.read_text(encoding="utf-8")
for bad in ("a confirmar", "~r$", "estimativa", "estim."):
    if bad in w_raw.lower():
        errors.append(f"widget.json contém '{bad}'")

for bad in ("ESTIM.", "Estimativa", "estimativa", "FATO", "Fato", "A confirmar"):
    if bad in nota:
        errors.append(f"nota-diaria.txt contém '{bad}'")
    if bad in notif:
        errors.append(f"notificacao.txt contém '{bad}'")

if not (20 <= len(notif.strip()) <= 400):
    errors.append(f"notificacao.txt fora do limite (20..400): {len(notif.strip())} chars")

if errors:
    print("FALHAS NA AUDITORIA:")
    for e in errors:
        print("  -", e)
    sys.exit(1)

com_rep = sum(1 for v in vagas if v.get("reputacao") is not None)
sem_rep = len(vagas) - com_rep
m = vagas_data["meta"]
print(
    f"OK! {m['total_ativas']} vagas em {m['total_instituicoes']} instituições | "
    f"POA={m['total_poa']} Remoto={m['total_remoto']} Penal={m['total_penal']} "
    f"Grandes={m['total_empresas_grandes']} Trab={m['total_trabalhista']} | "
    f"Reputação: {com_rep} com / {sem_rep} sem | widget={w_size}B notif={len(notif.strip())}c"
)
EOF
