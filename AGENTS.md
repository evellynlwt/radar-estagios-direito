# Radar de Estágios em Direito — Regras do Projeto

## Mapa rápido
- `scripts/atualizar_radar.py` — coletor diário (Python 3.12 stdlib pura, sem dependências).
- `data/instituicoes.json` — base curada (aliases, porte, reputação verificada, `empresa_grande`, `score_base`).
- `tests/test_radar.py` — testes unitários das regras de negócio.
- `docs/` — painel PWA vanilla (`index.html`, `styles.css`, `app.js`) e `docs/ios/radar-direito-widget.js` (Scriptable).
- `docs/data/` — artefatos gerados: `vagas.json`, `widget.json`, `nota-diaria.txt`, `notificacao.txt`.
- `.github/workflows/atualizar-radar.yml` — coleta diária às 14h00 BRT (`0 17 * * *` UTC) + push opcional `ntfy.sh`.

## Invariantes (não quebrar)
1. **Escopo:** somente **Graduação em Direito** (rejeitar Pós-Graduação, Residência Jurídica, Mestrado/Doutorado); Porto Alegre (Presencial/Híbrido/Remoto), demais cidades/RMPOA (**exclusivamente Remoto**); públicas e privadas.
2. **Apenas dados confirmados:** omitir bolsa, horário, benefícios, lado trabalhista e atribuições quando não publicados; **zero** selos ou textos `"Fato"`, `"Estimativa"`, `"Est."`, `"A confirmar"`, `"Não informado"`.
3. **Agrupamento por empresa:** agrupar vagas da mesma instituição no painel web, `widget.json`, Scriptable (`UITable`) e `nota-diaria.txt`.
4. **Destaques:** Direito Penal (sem falso positivo em editais cíveis multiárea), Empresas Grandes e Lado Trabalhista (somente quando confirmado no texto da vaga ou tribunal).
5. **Notas 0–10:** `40% Aprendizado + 30% Crescimento + 30% Efetivação`, sempre com `score.por_que` explicando cada critério (`aprendizado`, `crescimento`, `efetivacao`).
6. **Reputação/Glassdoor:** nunca inventar nota; definir `reputacao = None` se não houver Glassdoor acessível nem prêmios/relatos relevantes; nunca gerar links genéricos de busca no Glassdoor.
7. **Custo zero e segurança:** zero tokens de IA na coleta diária; tema automático claro/escuro em tons de rosa; nunca burlar WAF/HTTP 403/CAPTCHAs.
8. **Git:** rode `git pull --rebase origin main` antes de commitar/pushar (o Actions commita dados automaticamente em `main`).

## Validação
- Tudo em 1 comando: `./.agents/scripts/validar.sh` (adicione `--collect` para reexecutar a coleta antes).

## Skills sob demanda
- `radar-coletor` — fontes, filtros, instituições, pontuação e saídas em `docs/data/`.
- `radar-ui-ios` — painel web PWA (`docs/`) e widget/lista rolável Scriptable iOS.
- `radar-deploy` — release, GitHub Actions, GitHub Pages e verificação ao vivo.
