# Radar de Estágios em Direito

Radar automático diário, **100% gratuito e sem consumo de tokens de IA**, com atualização diária às **14h00 (horário de Brasília)** via GitHub Actions e interface web publicada no GitHub Pages.

- **Painel Web:** https://evellynlwt.github.io/radar-estagios-direito/
- **Feed do Widget (iOS Scriptable):** `docs/data/widget.json`
- **Notificação curta diária (Atalhos / ntfy):** `docs/data/notificacao.txt`
- **Resumo completo em texto (iOS Notas):** `docs/data/nota-diaria.txt`
- **Widget + Lista Rolável (Scriptable):** `docs/ios/radar-direito-widget.js`

## Critérios e Destaques
- **Porto Alegre/RS:** Presencial, Híbrido ou Remoto.
- **Região Metropolitana e demais localidades:** **Exclusivamente Remoto**.
- **Somente Graduação em Direito:** não inclui vagas de pós-graduação nem residência jurídica.
- **Instituições:** Públicas e privadas, sem preferência.
- **Agrupamento por empresa:** vagas da mesma instituição (ex.: GrupoVillela, TozziniFreire, DPE-RS) aparecem agrupadas em um único cartão no painel web, na lista rolável do Scriptable, no widget e na nota diária.
- **Somente dados confirmados:** exibe apenas informações publicadas nos anúncios/editais oficiais (omitindo campos não informados, sem selos *Fato*/*Estimativa*).
- **Nota 0–10 explicada por critério:** detalha o motivo de cada subnota (*Aprendizado*, *Crescimento* e *Efetivação*) na ficha de cada vaga.
- **Reputação e Glassdoor apenas quando relevante:** a seção só aparece quando há dados de Glassdoor acessíveis, prêmios ou relatos verificados — sem links genéricos de busca nem avisos vazios.
- **★ Direito Penal em destaque:** busca reforçada e selo visual específico (sem falsos positivos em editais cíveis multiárea).
- **Direito Trabalhista (Empregador vs. Empregado):** indica se a atuação é pelo polo patronal (*Empregador / Reclamada*), polo do trabalhador (*Empregado / Reclamante*) ou órgão julgador (*TRT4*) apenas quando confirmado no anúncio/edital.
- **★ Empresas Grandes monitoradas:** inclui páginas oficiais de **Grupo RBS**, **Coca-Cola (Company, Andina, Solar e link FEMSA)**, **SBT / Grupo Silvio Santos**, **Globo**, **Lojas Renner**, **Ambev**, **Grupo Boticário**, **Itaú Unibanco**, **Panvel**, **Hospital Moinhos de Vento**, **Unimed POA**, **SLC Agrícola**, **Zenvia**, **Ipiranga**, **Vivo**, **Localiza&Co**, **Randoncorp**, **WEG**, **Mondelez**, **Vibra**, **CAPEMISA**, **Sicredi** e **Banrisul**.

## Widget Rosa + Lista Rolável no Scriptable (iPhone)
- **Tema automático claro/escuro** em tons de rosa (`Color.dynamic`), otimizado para o **tamanho Médio** (penúltimo maior no iPhone) e também **Grande**, agrupando empresas com múltiplas vagas.
- **Deslizar para cima e para baixo no app Scriptable:** abra o script (ou toque em **Ver todas ↕** / em uma empresa agrupada no widget) para navegar por uma **lista vertical rolável (`UITable`)** agrupada por empresa, com filtros rápidos e ficha limpa ao tocar em cada vaga.
- **Deslizar direto na Tela de Início (Smart Stack):** empilhe 2 ou 3 widgets do mesmo script usando o campo `Parameter` com `1`, `2`, `3` (páginas) ou `penal` / `grandes` / `remoto`.

## Notificação Diária às 14h10 no iPhone (sem app extra)
1. Abra **Atalhos** → **Automação** → **+** → **Horário** (`14:10`, *Diariamente*, *Executar imediatamente*).
2. Ação 1: **Obter conteúdo de URL** → `https://evellynlwt.github.io/radar-estagios-direito/data/notificacao.txt`
3. Ação 2: **Mostrar Notificação** com o conteúdo da URL.

*(Opcional: para push instantâneo direto do GitHub Actions assim que a coleta terminar às 14h00, adicione o secret `NTFY_TOPIC` nas configurações do repositório.)*

## Nota Automática Diária no app Notas (opcional)
Use a mesma automação (14h10) com `https://evellynlwt.github.io/radar-estagios-direito/data/nota-diaria.txt` → **Criar Nota**.

## Executar localmente
```bash
python3 -m unittest discover -s tests -v
python3 scripts/atualizar_radar.py
python3 -m http.server 8766 -d docs
```
