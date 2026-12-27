# Radar de Estágios em Direito

Radar automático diário, **100% gratuito e sem consumo de tokens de IA**, para acompanhar estágios em Direito com atualização diária às **07h30 (horário de Brasília)** via GitHub Actions e interface web publicada no GitHub Pages.

- **Painel Web:** https://evellynlwt.github.io/radar-estagios-direito/
- **Feed do Widget (iOS Scriptable):** `docs/data/widget.json`
- **Resumo em texto (iOS Notas / Atalhos):** `docs/data/nota-diaria.txt`
- **Código do Widget Rosa (Scriptable):** `docs/ios/radar-direito-widget.js`

## Critérios de Busca
- **Porto Alegre/RS:** Presencial, Híbrido ou Remoto.
- **Região Metropolitana e demais localidades:** **Exclusivamente Remoto** (vagas com exigência presencial/híbrida fora de POA são descartadas).
- **Instituições:** Públicas e privadas, sem preferência.
- **Transparência:** Todo dado exibe claramente se é **Fato** (publicado em página oficial/edital/Portal da Transparência) ou **Estimativa** (faixa de mercado / rotina típica / nota 0–10).

## Fontes Monitoradas
- **Gupy** (busca global + páginas de carreira de bancas/empresas em POA e remotas)
- **Remotar** (API JSON pública de vagas 100% remotas)
- **CIEE-RS** (painel oficial de Porto Alegre)
- **Defensoria Pública do RS (DPE-RS)** (editais oficiais em andamento em Porto Alegre)
- **TRF4 / Justiça Federal (POA)** e **MPRS (POA)** (monitoramento direto quando disponível)
- Links oficiais de referência: **TJRS**, **TRT4**, **PGE-RS** e **CIEE Processos Públicos**.

## Como colocar o Widget Rosa no iPhone (mínimo uso de bateria)
Toda a coleta roda na nuvem (GitHub Actions). O iPhone **não** executa buscas em segundo plano — apenas baixa um JSON leve (~3 KB) em janelas controladas pelo iOS.

1. Instale o app gratuito **Scriptable** na App Store.
2. Abra o Radar no Safari, toque em **Widget & Nota** → **Copiar código do widget** (ou abra [`docs/ios/radar-direito-widget.js`](docs/ios/radar-direito-widget.js)).
3. No Scriptable, toque em **+**, cole o código e salve como **Radar Direito**.
4. Na Tela de Início do iPhone, segure um espaço vazio → **+** → **Scriptable** → escolha o **tamanho médio** (penúltimo maior no iPhone) → segure o widget → **Editar Widget** → selecione **Radar Direito**.

*(O widget usa `Color.dynamic` para **tema automático claro/escuro** e paleta em **tons de rosa**.)*

## Como criar a Nota Diária automática no app Notas (opcional)
1. No app **Atalhos** → **Automação** → **+** → **Horário** (ex.: `07h45`, Diariamente, *Executar imediatamente*).
2. Adicione **Obter conteúdo de URL** apontando para:
   `https://evellynlwt.github.io/radar-estagios-direito/data/nota-diaria.txt`
3. Adicione **Criar Nota** (ou **Anexar à Nota**) com o resultado da URL.

## Executar localmente
```bash
python3 -m unittest discover -s tests -v
python3 scripts/atualizar_radar.py
python3 -m http.server 8765 -d docs
```
