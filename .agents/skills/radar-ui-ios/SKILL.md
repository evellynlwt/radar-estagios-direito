---
name: radar-ui-ios
description: >-
  Use when modifying the web PWA in docs/ (index.html, styles.css, app.js) or
  the iPhone Scriptable widget and scrollable UITable app in
  docs/ios/radar-direito-widget.js.
---

# Radar — Interface Web PWA & Scriptable iOS

Leia `docs/AGENTS.md` (carregado automaticamente ao editar `docs/`) para os invariantes de estilo.

## Arquitetura de `docs/app.js`
- `getFilteredVagas()` → `groupVagasByCompany()` → `renderSingleCard()` (1 vaga) ou `renderGroupCard()` (2+ vagas, expand/collapse via `state.expandedGroups`).
- `openDetail(id)`: inclui `.company-switcher` para navegar entre vagas da mesma empresa, seção de Reputação/Glassdoor estritamente condicional (`hasRepSection` / `hasGlassdoor`), `GD_LABELS` acentuado e `score.por_que` abaixo de cada barra.
- `openCompare()`: exibe `"—"` para campos ausentes e `title` com `score.por_que` nas subnotas.
- `renderWidgetPreview()`: agrupa por empresa e exibe badge `.w-mini-count` fora do texto truncado.

## Scriptable (`docs/ios/radar-direito-widget.js`)
- `montarWidget()`: widget Médio (principal), Grande e Small; toca em empresa agrupada (`qtd_vagas > 1`) ou `Ver todas ↕` → abre `RUN_SCRIPT_URL`.
- `abrirListaRolavel()`: `UITable` agrupada por empresa; `mostrarDetalhesVaga(v)` exibe `sc.por_que`, omite campos vazios e só adiciona botão Glassdoor se `temGlassdoor`.
- Smart Stack via `args.widgetParameter`: `1`..`5`, `penal`, `grandes`, `remoto`.

## Preview local e QA
1. Subir servidor: `python3 -m http.server 8767 -d docs` (`IsDaemon: true`).
2. Testar no navegador em Desktop (`1280x800`) e Mobile (`390x844`): zero erros JS, zero overflow horizontal, cards agrupados, reputação omitida onde não há dados e motivos por nota visíveis.
3. **Sempre encerrar** o servidor local após o QA.

## Validação obrigatória
```bash
./.agents/scripts/validar.sh
```
