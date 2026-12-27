---
name: radar-deploy
description: >-
  Use when committing, pushing, triggering the GitHub Actions workflow,
  checking GitHub Pages deployment, or verifying the 6 live endpoints of Radar
  de Estágios em Direito.
---

# Radar — Deploy & Verificação ao Vivo

## Checklist de publicação
1. Sincronizar com commits automáticos do Actions:
   ```bash
   git pull --rebase origin main
   ```
2. Validar antes de publicar:
   ```bash
   ./.agents/scripts/validar.sh
   ```
3. Commitar e enviar para `main` (evitar incluir arquivos temporários):
   ```bash
   git status --short
   git push origin main
   ```
4. Disparar execução na nuvem e aguardar sucesso:
   ```bash
   gh workflow run atualizar-radar.yml -R evellynlwt/radar-estagios-direito --ref main
   gh run list -R evellynlwt/radar-estagios-direito --limit 3
   gh run watch <run-id> -R evellynlwt/radar-estagios-direito --exit-status
   ```
5. Verificar os 6 endpoints ao vivo após o Pages atualizar:
   ```bash
   ./.agents/skills/radar-deploy/scripts/verificar_live.sh
   ```

## Agendamento & Notificações
- Cron diário: `0 17 * * *` UTC (**14h00 BRT**).
- iPhone Atalhos (14h10): `Obter conteúdo de URL` (`.../data/notificacao.txt`) → `Mostrar Notificação`.
- Push instantâneo opcional: secret `NTFY_TOPIC` no repositório aciona `ntfy.sh` automaticamente ao fim do workflow.
