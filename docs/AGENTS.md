# Regras de `docs/` (Painel Web & Scriptable iOS)

- **Stack:** HTML/CSS/JS vanilla sem build step. Preservar paleta **Editorial Rose** com tema automático (`prefers-color-scheme`) e override `Auto/Claro/Escuro`.
- **Layout & acessibilidade:** manter `[hidden] { display: none !important; }`, zero overflow horizontal em `390px`, cards agrupados sem caixas aninhadas pesadas e reset de scroll ao abrir modais.
- **Reputação e notas:** mapear `glassdoor_indicadores` via `GD_LABELS` acentuado; renderizar seção de Reputação apenas quando `v.reputacao` tiver dados reais relevantes (botão Glassdoor somente se `glassdoor_disponivel || glassdoor_nota`); exibir `score.por_que` logo abaixo de cada barra de subnota.
- **Scriptable (`docs/ios/radar-direito-widget.js`):** usar `Color.dynamic`, manter `args.widgetParameter` (`1..5`, `penal`, `grandes`, `remoto`), lista `UITable` agrupada por empresa e índices de `choice` no `Alert.presentSheet()` sincronizados com `temGlassdoor`.
- **Checagem rápida:** `node --check docs/app.js && node --input-type=module --check < docs/ios/radar-direito-widget.js` (já incluído em `./.agents/scripts/validar.sh`).
