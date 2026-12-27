# Fontes e Esquema de Dados

## Fontes ativas (sem chave de API, HTTP 200)
1. **Gupy Portal Global** (`portal.gupy.io/job-search/...`) + **44 páginas de carreira** (`<slug>.gupy.io/`, `ThreadPoolExecutor(max_workers=8)`) + detalhe `/jobs/<id>` via `<script id="__NEXT_DATA__">`.
2. **Remotar API pública** (`https://api.remotar.com.br/jobs?search=...&page=...`) — vagas 100% remotas.
3. **CIEE-RS POA** (`https://cieers.org.br/conjuntos/vagas?cidades=14`) — `__NEXT_DATA__` → `initialDataJobs.page.items`.
4. **DPE-RS** (`https://estagios.defensoria.rs.def.br/site`) — HTML SSR com `data-prazo-inscricao-de` e `data-prazo-inscricao`.
5. **TRF4** (`https://www.trf4.jus.br/estagioportoalegre`) — status de editais abertos.
6. **MPRS Comarca 96** (`https://www.mprs.mp.br/concursos/estagiario/comarcas/96/`) — página pesada (3,4 MB+), timeout 25s, monitora PDFs.

## Links apenas de referência (não coletar)
- TJRS (timeout externo), TRT4 (HTTP 403 WAF), PGE-RS, CIEE Processos Públicos, Coca-Cola FEMSA (`vagas.com.br`).

## Esquema resumido
- **`docs/data/vagas.json`**:
  - `meta`: `titulo`, `escopo`, `atualizado_em`, `atualizado_br`, `total_ativas`, `total_instituicoes`, `novas_hoje`, `total_poa`, `total_remoto`, `total_penal`, `total_empresas_grandes`, `total_trabalhista`, `formula_score`, `fontes`.
  - `vagas[]`: `id`, `titulo`, `instituicao` (`nome`, `natureza`, `segmento`, `porte`), `localizacao`, `modalidade`, `escopo_geo`, `nivel` (`"Graduação"`), `remuneracao` (`texto`, `valor_num`), `beneficios` (`itens`), `horario` (`texto`), `requisitos` (`resumo`, `lista`), `pratica` (`atribuicoes_vaga`), `reputacao` (`null` ou objeto com dados relevantes), `destaque_penal`, `destaque_empresa_grande`, `lado_trabalhista` (`null` ou `{lado, lado_curto, evidencia}`), `score` (`nota_geral`, `aprendizado`, `crescimento`, `efetivacao`, `formula`, `por_que`), `prazo_iso`, `prazo_label`, `link_candidatura`, `fontes`.
- **`docs/data/widget.json`** (< 20 KB): 1 item por instituição em `top_vagas[]` (máx. 15), com `qtd_vagas`, `nota`, `bolsa` (`null` se não confirmada), `destaque_penal`, `destaque_empresa_grande`, `lado_trabalhista`. Top 3 fixa melhor geral + Penal + Empresa Grande.
- **`docs/data/notificacao.txt`**: 20–400 chars, resumo para Atalhos iOS (14h10) e `ntfy.sh`.
- **`docs/data/nota-diaria.txt`**: resumo completo agrupado por empresa para app Notas.
