---
name: radar-coletor
description: >-
  Use when editing the Python collector (scripts/atualizar_radar.py), monitored
  sources or companies, data/instituicoes.json, strict filters (graduação only,
  Porto Alegre vs remote, Direito Penal, labor-law side), scoring (por_que), or
  generated feeds in docs/data/.
---

# Radar — Coletor, Filtros e Dados

Leia [fontes-e-esquema.md](./references/fontes-e-esquema.md) apenas se precisar do mapa detalhado de fontes ou do contrato JSON.

## Onde alterar cada coisa
- **Adicionar empresa grande (Gupy):** incluir subdomínio em `GUPY_CAREER_SUBDOMAINS`, termo em `EMPRESAS_GRANDES_TERMOS` (se necessário) e entrada em `data/instituicoes.json` com `"empresa_grande": true` e `"destaques_verificados": []` (só preencha se houver prêmio/dado verificado real).
- **Ajustar filtros de nível/área:** editar `TERMOS_POS_RESIDENCIA` e `eh_estagio_direito` (nunca bloquear "pós-graduação" no corpo de benefícios — apenas em título, setor, `job_type` e `requisitos`).
- **Ajustar filtro geográfico:** `passa_criterio_geografico` (POA aceita tudo; demais cidades somente Remoto real sem falso-remoto).
- **Ajustar lado trabalhista:** `detectar_lado_trabalhista` retorna `None` se o anúncio não confirmar o polo (ou se não for órgão julgador).
- **Ajustar notas 0–10:** `calcular_score` deve sempre atualizar simultaneamente o valor numérico e a frase correspondente em `por_que` (`aprendizado`, `crescimento`, `efetivacao`).
- **Reputação/Glassdoor:** manter `reputacao = None` quando não houver Glassdoor acessível nem prêmios/relatos relevantes; nunca preencher `glassdoor_url` com busca genérica.

## Armadilhas conhecidas
- **Gupy:** APIs REST antigas retornam 404; usar `__NEXT_DATA__` em `portal.gupy.io`, `<slug>.gupy.io/` e `/jobs/<id>`. Datas `year >= 2030` são banco de talentos (`prazo_iso = None`).
- **DPE-RS:** `canonical_url` deve preservar query tokens sem `=` (ex.: `logincandidato.aspx?<token>`) para não colapsar editais distintos na deduplicação.
- **Texto completo:** `coletar_gupy` e `coletar_remotar` passam `_texto_completo` (consumido em `enriquecer_vaga`) para detectar polo trabalhista sem perder evidência fora do resumo.
- **WAF/403:** nunca tentar burlar TRT4 ou Vagas.com.br; manter apenas em `fontes_referencia_fixas()`.

## Validação obrigatória
```bash
./.agents/scripts/validar.sh --collect
```
