(() => {
  "use strict";

  const STORAGE_KEY = "radar_direito_prefs_v1";
  const THEME_KEY = "radar_direito_theme_v1";
  const MAX_COMPARE = 4;

  const state = {
    meta: null,
    vagas: [],
    tab: "todas",
    geo: "todos",
    natureza: "todos",
    nivel: "todos",
    search: "",
    sort: "nota",
    favorites: new Set(),
    discarded: new Set(),
    compare: [],
  };

  // --- Helpers ---
  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function norm(str) {
    return String(str ?? "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => {
      el.hidden = true;
    }, 2600);
  }

  // --- Persistência local ---
  function loadPrefs() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed.favorites)) state.favorites = new Set(parsed.favorites);
      if (Array.isArray(parsed.discarded)) state.discarded = new Set(parsed.discarded);
    } catch {
      // Silencia se storage estiver bloqueado
    }
  }

  function savePrefs() {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          favorites: [...state.favorites],
          discarded: [...state.discarded],
        })
      );
    } catch {
      // Silencia se storage estiver bloqueado
    }
  }

  // --- Tema Auto / Claro / Escuro ---
  function applyTheme(mode) {
    const root = document.documentElement;
    if (mode === "light" || mode === "dark") {
      root.setAttribute("data-theme", mode);
    } else {
      root.removeAttribute("data-theme");
      mode = "auto";
    }
    try {
      localStorage.setItem(THEME_KEY, mode);
    } catch {}
    const labels = { auto: "Auto", light: "Claro", dark: "Escuro" };
    const icons = { auto: "◐", light: "☀", dark: "☾" };
    $("theme-label").textContent = labels[mode];
    $("theme-icon").textContent = icons[mode];
  }

  function cycleTheme() {
    const current = localStorage.getItem(THEME_KEY) || "auto";
    const next = current === "auto" ? "light" : current === "light" ? "dark" : "auto";
    applyTheme(next);
  }

  // --- Filtros e ordenação ---
  function getFilteredVagas() {
    const q = norm(state.search.trim());
    return state.vagas
      .filter((v) => {
        const isFav = state.favorites.has(v.id);
        const isDisc = state.discarded.has(v.id);

        if (state.tab === "descartadas") return isDisc;
        if (isDisc) return false;
        if (state.tab === "favoritas" && !isFav) return false;
        if (state.tab === "novas" && !v.nova_hoje) return false;

        if (state.geo === "poa" && v.escopo_geo !== "Porto Alegre") return false;
        if (state.geo === "remoto" && v.modalidade !== "Remoto") return false;
        if (state.natureza !== "todos" && v.instituicao?.natureza !== state.natureza) return false;
        if (state.nivel !== "todos" && v.nivel !== state.nivel) return false;

        if (q) {
          const hay = norm(
            [
              v.titulo,
              v.instituicao?.nome,
              v.area,
              v.localizacao,
              v.modalidade,
              v.requisitos?.resumo,
              v.descricao_resumo,
            ].join(" ")
          );
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (state.sort === "novas") {
          const diffNew = (b.nova_hoje ? 1 : 0) - (a.nova_hoje ? 1 : 0);
          if (diffNew !== 0) return diffNew;
          return (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0);
        }
        if (state.sort === "prazo") {
          const pa = a.prazo_iso || "9999-12-31";
          const pb = b.prazo_iso || "9999-12-31";
          if (pa !== pb) return pa.localeCompare(pb);
          return (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0);
        }
        if (state.sort === "bolsa") {
          const va = a.remuneracao?.valor_num ?? -1;
          const vb = b.remuneracao?.valor_num ?? -1;
          if (vb !== va) return vb - va;
          return (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0);
        }
        return (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0);
      });
  }

  function badgeTipo(tipo, labelFato = "Fato", labelEst = "Estimativa") {
    if (tipo === "fato") return `<span class="badge badge-fact">${labelFato}</span>`;
    return `<span class="badge badge-est">${labelEst}</span>`;
  }

  function updateSummaryAndCounts() {
    const ativas = state.vagas.filter((v) => !state.discarded.has(v.id));
    const novas = ativas.filter((v) => v.nova_hoje);
    const favs = ativas.filter((v) => state.favorites.has(v.id));
    const discs = state.vagas.filter((v) => state.discarded.has(v.id));
    const poa = ativas.filter((v) => v.escopo_geo === "Porto Alegre");
    const rem = ativas.filter((v) => v.modalidade === "Remoto");

    $("stat-total").textContent = ativas.length;
    $("stat-new").textContent = novas.length;
    $("stat-poa").textContent = poa.length;
    $("stat-remote").textContent = rem.length;

    $("count-todas").textContent = ativas.length;
    $("count-novas").textContent = novas.length;
    $("count-favoritas").textContent = favs.length;
    $("count-descartadas").textContent = discs.length;

    if (state.meta) {
      $("last-updated").textContent = `Última coleta: ${state.meta.atualizado_br} • ${state.meta.total_publicas ?? 0} públicas e ${state.meta.total_privadas ?? 0} privadas`;
    }
  }

  function renderCompareTray() {
    const tray = $("compare-tray");
    const count = state.compare.length;
    tray.hidden = count === 0;
    $("compare-count").textContent = count;
    $("btn-open-compare").disabled = count < 2;
  }

  function renderJobs() {
    const grid = $("jobs-grid");
    const list = getFilteredVagas();
    updateSummaryAndCounts();
    renderCompareTray();

    if (list.length === 0) {
      const msgs = {
        favoritas: ["Nenhuma vaga favoritada ainda", "Toque no coração em qualquer oportunidade para salvar aqui."],
        descartadas: ["Nenhuma vaga descartada", "Vagas descartadas ficam guardadas aqui caso queira restaurar depois."],
        novas: ["Nenhuma vaga nova com esses filtros", "Tente limpar os filtros ou abrir a aba Todas."],
      };
      const [h, p] = msgs[state.tab] || ["Nenhuma vaga encontrada", "Ajuste a busca ou os filtros acima para ver mais oportunidades."];
      grid.innerHTML = `<div class="empty-state"><h3>${esc(h)}</h3><p>${esc(p)}</p></div>`;
      return;
    }

    grid.innerHTML = list
      .map((v) => {
        const isFav = state.favorites.has(v.id);
        const isDisc = state.discarded.has(v.id);
        const inComp = state.compare.includes(v.id);
        const sc = v.score || { nota_geral: 0, aprendizado: 0, crescimento: 0, efetivacao: 0 };
        const natBadge = v.instituicao?.natureza === "Pública" ? "badge-pub" : "badge-priv";
        const bolsaTxt = v.remuneracao?.texto || "A confirmar";
        const bolsaCurta = bolsaTxt.length > 52 ? bolsaTxt.slice(0, 50) + "…" : bolsaTxt;

        return `
          <article class="job-card" data-id="${esc(v.id)}">
            <div class="job-card-head">
              <div>
                <p class="job-inst">${esc(v.instituicao?.nome)}</p>
                <h2 class="job-title">${esc(v.titulo)}</h2>
              </div>
              <div class="score-pill" title="Estimativa: ${esc(sc.formula || '')}">
                <strong>${Number(sc.nota_geral).toFixed(1)}</strong>
                <span>/ 10</span>
              </div>
            </div>

            <div class="badge-row">
              ${v.nova_hoje ? `<span class="badge badge-new">NOVA</span>` : ""}
              <span class="badge ${natBadge}">${esc(v.instituicao?.natureza || "Privada")}</span>
              <span class="badge badge-neutral">${esc(v.modalidade)}</span>
              <span class="badge badge-neutral">${esc(v.nivel === "Pós-Graduação / Residência" ? "Pós / Res." : "Graduação")}</span>
            </div>

            <div class="job-facts">
              <div class="fact-line">
                <span><strong>Local:</strong> ${esc(v.localizacao)}</span>
              </div>
              <div class="fact-line">
                <span><strong>Bolsa:</strong> ${esc(bolsaCurta)}</span>
                ${badgeTipo(v.remuneracao?.tipo, "Fato", "Est.")}
              </div>
              <div class="fact-line">
                <span><strong>Prazo:</strong> ${esc(v.prazo_label || "Não informado")}</span>
              </div>
            </div>

            <div class="mini-bars" aria-label="Subnotas estimadas de 0 a 10">
              <div>
                <div class="mini-bar-label"><span>Aprend.</span><strong>${Number(sc.aprendizado).toFixed(1)}</strong></div>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, sc.aprendizado * 10)}%"></div></div>
              </div>
              <div>
                <div class="mini-bar-label"><span>Cresc.</span><strong>${Number(sc.crescimento).toFixed(1)}</strong></div>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, sc.crescimento * 10)}%"></div></div>
              </div>
              <div>
                <div class="mini-bar-label"><span>Efetiv.</span><strong>${Number(sc.efetivacao).toFixed(1)}</strong></div>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, sc.efetivacao * 10)}%"></div></div>
              </div>
            </div>

            <div class="job-actions">
              <button type="button" class="btn btn-soft btn-sm" data-action="detail" data-id="${esc(v.id)}">Ver ficha completa</button>
              <div class="icon-actions">
                <button type="button" class="icon-btn ${isFav ? "is-active" : ""}" data-action="fav" data-id="${esc(v.id)}" title="${isFav ? "Remover favorito" : "Favoritar"}" aria-label="${isFav ? "Remover favorito" : "Favoritar"}">${isFav ? "♥" : "♡"}</button>
                <button type="button" class="icon-btn ${inComp ? "is-active" : ""}" data-action="compare" data-id="${esc(v.id)}" title="${inComp ? "Remover da comparação" : "Adicionar ao comparador"}" aria-label="Comparar">⇄</button>
                <button type="button" class="icon-btn" data-action="discard" data-id="${esc(v.id)}" title="${isDisc ? "Restaurar vaga" : "Descartar vaga"}" aria-label="${isDisc ? "Restaurar vaga" : "Descartar vaga"}">${isDisc ? "↺" : "✕"}</button>
              </div>
            </div>
          </article>
        `;
      })
      .join("");
  }

  // --- Modal de Detalhes ---
  function openDetail(id) {
    const v = state.vagas.find((x) => x.id === id);
    if (!v) return;
    const sc = v.score || {};
    const rep = v.reputacao || {};
    const isFav = state.favorites.has(v.id);

    $("detail-eyebrow").textContent = `${v.instituicao?.nome} • ${v.instituicao?.natureza} • ${v.modalidade}`;
    $("detail-title").textContent = v.titulo;

    const benefHtml =
      v.beneficios?.itens?.length > 0
        ? `<ul class="detail-list">${v.beneficios.itens.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`
        : `<p>${esc(v.beneficios?.observacao || "Não informado na vaga.")}</p>`;

    const reqHtml =
      v.requisitos?.lista?.length > 0
        ? `<ul class="detail-list">${v.requisitos.lista.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`
        : `<p>${esc(v.requisitos?.resumo || "Cursando Direito.")}</p>`;

    const attrHtml =
      v.pratica?.atribuicoes_vaga?.length > 0
        ? `<ul class="detail-list">${v.pratica.atribuicoes_vaga.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>`
        : `<p>A descrição oficial não detalhou tarefas em tópicos.</p>`;

    const rotinaHtml =
      v.pratica?.exemplos_rotina?.length > 0
        ? `<ul class="detail-list">${v.pratica.exemplos_rotina.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`
        : "";

    const gdIndicadores = rep.glassdoor_indicadores
      ? `<div class="badge-row" style="margin:6px 0">${Object.entries(rep.glassdoor_indicadores)
          .map(([k, val]) => `<span class="badge badge-neutral">${esc(k.replaceAll("_", " "))}: ${esc(val)}</span>`)
          .join("")}</div>`
      : "";

    const relatosHtml =
      rep.relatos_funcionarios?.length > 0
        ? rep.relatos_funcionarios
            .map(
              (rel) => `
                <div class="quote-box">
                  <p>“${esc(rel.texto)}”</p>
                  <small>${esc(rel.autor)} ${rel.url ? `— <a href="${esc(rel.url)}" target="_blank" rel="noopener">ver fonte</a>` : ""}</small>
                </div>`
            )
            .join("")
        : "";

    const fontesHtml = [
      ...(v.fontes || []).map((f) => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nome)}</a></li>`),
      ...(rep.fontes || []).map((f) => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.titulo || f.nome)}</a></li>`),
    ].join("");

    $("detail-body").innerHTML = `
      <section class="detail-section">
        <h3>1. Dados principais</h3>
        <div class="kv-grid">
          <div class="kv-item">
            <div class="kv-label"><span>Remuneração</span>${badgeTipo(v.remuneracao?.tipo)}</div>
            <div class="kv-val">${esc(v.remuneracao?.texto || "A confirmar")}</div>
            ${v.remuneracao?.observacao ? `<p style="margin:4px 0 0;font-size:.75rem">${esc(v.remuneracao.observacao)}</p>` : ""}
          </div>
          <div class="kv-item">
            <div class="kv-label"><span>Horários / Jornada</span>${badgeTipo(v.horario?.tipo)}</div>
            <div class="kv-val">${esc(v.horario?.texto || "A confirmar")}</div>
          </div>
          <div class="kv-item">
            <div class="kv-label"><span>Local &amp; Modalidade</span>${badgeTipo("fato")}</div>
            <div class="kv-val">${esc(v.localizacao)} &middot; ${esc(v.modalidade)}</div>
          </div>
          <div class="kv-item">
            <div class="kv-label"><span>Prazo de inscrição</span>${badgeTipo(v.prazo_iso ? "fato" : "estimativa", "Fato", "Verificar")}</div>
            <div class="kv-val">${esc(v.prazo_label || "Enquanto aberta")}</div>
          </div>
        </div>
        <div style="margin-top:12px">
          <p><strong>Benefícios</strong> ${badgeTipo(v.beneficios?.tipo)}</p>
          ${benefHtml}
        </div>
        <div style="margin-top:10px">
          <p><strong>Requisitos</strong> ${badgeTipo(v.requisitos?.tipo)}</p>
          ${reqHtml}
        </div>
      </section>

      <section class="detail-section">
        <h3>2. Reputação, Glassdoor e relatos ${rep.glassdoor_disponivel ? badgeTipo("fato", "Fonte verificada") : badgeTipo("estimativa", "Consulta direta")}</h3>
        ${rep.glassdoor_nota ? `<p><strong>Nota Glassdoor registrada:</strong> ${Number(rep.glassdoor_nota).toFixed(1)} / 5,0</p>` : ""}
        <p>${esc(rep.glassdoor_resumo || "Sem dados automatizados do Glassdoor.")}</p>
        ${gdIndicadores}
        ${rep.destaques_verificados?.length ? `<ul class="detail-list">${rep.destaques_verificados.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : ""}
        ${relatosHtml}
        ${rep.glassdoor_url ? `<p style="margin-top:10px"><a class="btn btn-ghost btn-sm" href="${esc(rep.glassdoor_url)}" target="_blank" rel="noopener">Abrir avaliações no Glassdoor / Fonte &nearr;</a></p>` : ""}
      </section>

      <section class="detail-section">
        <h3>3. O que você fará na prática</h3>
        <p><strong>Atribuições divulgadas na vaga</strong> ${v.pratica?.atribuicoes_tipo === "fato" ? badgeTipo("fato") : badgeTipo("estimativa", "Fato", "Não detalhado")}</p>
        ${attrHtml}
        <p style="margin-top:10px"><strong>Exemplos típicos da rotina (${esc(v.area || "Direito")})</strong> ${badgeTipo("estimativa")}</p>
        ${rotinaHtml}
      </section>

      <section class="detail-section">
        <h3>4. Potencial de aprendizado, crescimento e efetivação ${badgeTipo("estimativa")}</h3>
        <p><strong>Nota geral: ${Number(sc.nota_geral).toFixed(1)} / 10</strong> &middot; Fórmula: ${esc(sc.formula)}</p>
        <div class="score-breakdown">
          <div>
            <div class="score-row-label"><span>Aprendizado (peso 40%)</span><strong>${Number(sc.aprendizado).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.aprendizado * 10}%"></div></div>
          </div>
          <div>
            <div class="score-row-label"><span>Crescimento (peso 30%)</span><strong>${Number(sc.crescimento).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.crescimento * 10}%"></div></div>
          </div>
          <div>
            <div class="score-row-label"><span>Efetivação (peso 30%)</span><strong>${Number(sc.efetivacao).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.efetivacao * 10}%"></div></div>
          </div>
        </div>
        <p style="margin-top:10px">${esc(sc.justificativa || "")}</p>
      </section>

      <section class="detail-section">
        <h3>5. Links da vaga e das pesquisas</h3>
        <ul class="detail-list">${fontesHtml}</ul>
      </section>
    `;

    $("detail-footer").innerHTML = `
      <button type="button" class="btn btn-ghost btn-sm" id="detail-fav-btn">${isFav ? "♥ Favoritada" : "♡ Favoritar"}</button>
      <a href="${esc(v.link_candidatura)}" target="_blank" rel="noopener" class="btn btn-primary">Ir para candidatura &nearr;</a>
    `;
    $("detail-fav-btn").addEventListener("click", () => {
      toggleFav(v.id);
      openDetail(v.id);
    });

    $("detail-body").scrollTop = 0;
    $("modal-detail").showModal();
  }

  // --- Comparador ---
  function openCompare() {
    const selected = state.compare
      .map((id) => state.vagas.find((v) => v.id === id))
      .filter(Boolean);
    if (selected.length < 2) {
      showToast("Selecione pelo menos 2 vagas para comparar.");
      return;
    }

    const maxNota = Math.max(...selected.map((v) => v.score?.nota_geral ?? 0));
    const maxApr = Math.max(...selected.map((v) => v.score?.aprendizado ?? 0));
    const maxCresc = Math.max(...selected.map((v) => v.score?.crescimento ?? 0));
    const maxEfet = Math.max(...selected.map((v) => v.score?.efetivacao ?? 0));
    const maxBolsa = Math.max(...selected.map((v) => v.remuneracao?.valor_num ?? -1));

    const headerCols = selected
      .map(
        (v) => `<th><strong>${esc(v.instituicao?.nome)}</strong><div style="font-weight:500;font-size:.78rem;color:var(--text-muted);margin-top:2px">${esc(v.titulo)}</div></th>`
      )
      .join("");

    const row = (label, fn) => `<tr><th>${label}</th>${selected.map(fn).join("")}</tr>`;

    $("compare-body").innerHTML = `
      <div class="compare-scroll">
        <table class="compare-table">
          <thead><tr><th>Critério</th>${headerCols}</tr></thead>
          <tbody>
            ${row("Nota Geral (0–10)", (v) => `<td class="${v.score?.nota_geral === maxNota ? "best-cell" : ""}">${Number(v.score?.nota_geral).toFixed(1)} / 10</td>`)}
            ${row("Aprendizado", (v) => `<td class="${v.score?.aprendizado === maxApr ? "best-cell" : ""}">${Number(v.score?.aprendizado).toFixed(1)} / 10</td>`)}
            ${row("Crescimento", (v) => `<td class="${v.score?.crescimento === maxCresc ? "best-cell" : ""}">${Number(v.score?.crescimento).toFixed(1)} / 10</td>`)}
            ${row("Efetivação", (v) => `<td class="${v.score?.efetivacao === maxEfet ? "best-cell" : ""}">${Number(v.score?.efetivacao).toFixed(1)} / 10</td>`)}
            ${row("Natureza / Nível", (v) => `<td>${esc(v.instituicao?.natureza)} &middot; ${esc(v.nivel)}</td>`)}
            ${row("Local / Modalidade", (v) => `<td>${esc(v.localizacao)} (${esc(v.modalidade)})</td>`)}
            ${row("Remuneração", (v) => {
              const best = maxBolsa > 0 && v.remuneracao?.valor_num === maxBolsa;
              return `<td class="${best ? "best-cell" : ""}">${esc(v.remuneracao?.texto || "A confirmar")}<br>${badgeTipo(v.remuneracao?.tipo, "Fato", "Est.")}</td>`;
            })}
            ${row("Jornada", (v) => `<td>${esc(v.horario?.texto || "A confirmar")}</td>`)}
            ${row("Benefícios", (v) => `<td>${esc((v.beneficios?.itens || []).join(", ") || "Não detalhados")}</td>`)}
            ${row("Prazo", (v) => `<td>${esc(v.prazo_label || "Aberta")}</td>`)}
            ${row("Candidatura", (v) => `<td><a class="btn btn-primary btn-sm" href="${esc(v.link_candidatura)}" target="_blank" rel="noopener">Abrir vaga &nearr;</a></td>`)}
          </tbody>
        </table>
      </div>
    `;
    $("modal-compare").showModal();
  }

  // --- Preview do Widget iPhone ---
  function renderWidgetPreview() {
    const ativas = state.vagas.filter((v) => !state.discarded.has(v.id));
    const novas = ativas.filter((v) => v.nova_hoje).length;
    const top = [...ativas]
      .sort((a, b) => (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0))
      .slice(0, 3);

    $("preview-new-pill").textContent = novas > 0 ? `+${novas} novas` : `${ativas.length} ativas`;
    $("preview-meta").textContent = state.meta ? `Atualizado ${state.meta.atualizado_br.slice(0, 5)}` : "Atualizado diariamente";
    $("preview-list").innerHTML = top
      .map(
        (v) => `
          <div class="w-row">
            <div class="w-row-main">
              <div class="w-row-title">${v.nova_hoje ? "● " : ""}${esc(v.instituicao?.nome)}</div>
              <div class="w-row-sub">${esc(v.modalidade)} &middot; ${esc((v.remuneracao?.texto || "").replace(/\(.*\)/, "").trim().slice(0, 26))}</div>
            </div>
            <div class="w-row-score">${Number(v.score?.nota_geral).toFixed(1)}</div>
          </div>`
      )
      .join("");
  }

  // --- Modal Fontes & Metodologia ---
  function openSources() {
    const fontes = state.meta?.fontes || [];
    $("sources-body").innerHTML = `
      <div class="detail-section">
        <h3>Metodologia Fato vs. Estimativa</h3>
        <p>${esc(state.meta?.formula_score || "")}</p>
        <p><strong>${badgeTipo("fato")}</strong> Informação publicada diretamente no anúncio, edital oficial ou Portal da Transparência. <strong>${badgeTipo("estimativa")}</strong> Referência de mercado ou síntese qualitativa usada quando a vaga omite um dado.</p>
      </div>
      <div class="detail-section">
        <h3>Status das fontes nesta coleta</h3>
        <div class="sources-list">
          ${fontes
            .map(
              (f) => `
                <div class="source-item">
                  <div class="source-item-head">
                    <a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nome)} &nearr;</a>
                    <span class="badge ${f.status === "ok" ? "badge-fact" : "badge-neutral"}">${esc(f.status)} &middot; ${f.aprovadas ?? 0} aprovadas</span>
                  </div>
                  <p>${esc(f.observacao || "")}</p>
                </div>`
            )
            .join("")}
        </div>
      </div>
    `;
    $("modal-sources").showModal();
  }

  // --- Ações ---
  function toggleFav(id) {
    if (state.favorites.has(id)) {
      state.favorites.delete(id);
      showToast("Removida dos favoritos");
    } else {
      state.favorites.add(id);
      showToast("Adicionada aos favoritos ♥");
    }
    savePrefs();
    renderJobs();
  }

  function toggleDiscard(id) {
    if (state.discarded.has(id)) {
      state.discarded.delete(id);
      showToast("Vaga restaurada");
    } else {
      state.discarded.add(id);
      state.favorites.delete(id);
      state.compare = state.compare.filter((x) => x !== id);
      showToast("Vaga descartada");
    }
    savePrefs();
    renderJobs();
  }

  function toggleCompare(id) {
    if (state.compare.includes(id)) {
      state.compare = state.compare.filter((x) => x !== id);
    } else {
      if (state.compare.length >= MAX_COMPARE) {
        showToast(`Limite de ${MAX_COMPARE} vagas no comparador.`);
        return;
      }
      state.compare.push(id);
    }
    renderJobs();
  }

  // --- Exportar / Importar ---
  function exportPrefs() {
    const blob = new Blob(
      [
        JSON.stringify(
          {
            exportado_em: new Date().toISOString(),
            favorites: [...state.favorites],
            discarded: [...state.discarded],
          },
          null,
          2
        ),
      ],
      { type: "application/json" }
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "radar-direito-preferencias.json";
    a.click();
    URL.revokeObjectURL(a.href);
    showToast("Preferências exportadas");
  }

  function importPrefs(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(String(reader.result));
        if (Array.isArray(data.favorites)) state.favorites = new Set(data.favorites);
        if (Array.isArray(data.discarded)) state.discarded = new Set(data.discarded);
        savePrefs();
        renderJobs();
        showToast("Preferências importadas com sucesso");
      } catch {
        showToast("Arquivo JSON inválido");
      }
    };
    reader.readAsText(file);
  }

  // --- Listeners ---
  function bindEvents() {
    $("btn-theme-toggle").addEventListener("click", cycleTheme);
    $("btn-sources").addEventListener("click", openSources);
    $("btn-iphone-setup").addEventListener("click", () => {
      const base = location.href.replace(/[#?].*$/, "").replace(/[^/]*$/, "");
      $("nota-url-input").value = new URL("data/nota-diaria.txt", base).href;
      renderWidgetPreview();
      $("modal-iphone").showModal();
    });

    $("btn-toggle-preview-theme").addEventListener("click", (e) => {
      const box = $("widget-preview");
      const dark = box.classList.toggle("is-dark");
      box.classList.toggle("is-light", !dark);
      e.currentTarget.textContent = dark ? "Ver no claro" : "Ver no escuro";
    });

    $("btn-copy-widget").addEventListener("click", async () => {
      try {
        const res = await fetch("./ios/radar-direito-widget.js");
        const code = await res.text();
        await navigator.clipboard.writeText(code);
        showToast("Código do widget copiado! Cole no Scriptable.");
      } catch {
        showToast("Não foi possível copiar — abra o arquivo .js ao lado.");
      }
    });

    $("btn-copy-nota-url").addEventListener("click", async () => {
      const inp = $("nota-url-input");
      try {
        await navigator.clipboard.writeText(inp.value);
        showToast("URL da nota diária copiada!");
      } catch {
        inp.select();
        showToast("Selecione e copie o link manualmente.");
      }
    });

    $("btn-export").addEventListener("click", exportPrefs);
    $("input-import").addEventListener("change", (e) => importPrefs(e.target.files?.[0]));

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        state.tab = btn.dataset.tab;
        renderJobs();
      });
    });

    document.querySelectorAll(".filter-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const group = chip.dataset.filter;
        document.querySelectorAll(`.filter-chip[data-filter="${group}"]`).forEach((c) => c.classList.remove("is-selected"));
        chip.classList.add("is-selected");
        state[group] = chip.dataset.value;
        renderJobs();
      });
    });

    $("search-input").addEventListener("input", (e) => {
      state.search = e.target.value;
      renderJobs();
    });

    $("sort-select").addEventListener("change", (e) => {
      state.sort = e.target.value;
      renderJobs();
    });

    $("jobs-grid").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-action]");
      if (!btn) return;
      const { action, id } = btn.dataset;
      if (action === "detail") openDetail(id);
      else if (action === "fav") toggleFav(id);
      else if (action === "compare") toggleCompare(id);
      else if (action === "discard") toggleDiscard(id);
    });

    $("btn-open-compare").addEventListener("click", openCompare);
    $("btn-clear-compare").addEventListener("click", () => {
      state.compare = [];
      renderJobs();
    });

    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => $(btn.dataset.close)?.close());
    });

    document.querySelectorAll("dialog.modal").forEach((dlg) => {
      dlg.addEventListener("click", (e) => {
        if (e.target === dlg) dlg.close();
      });
    });
  }

  // --- Bootstrap ---
  async function init() {
    loadPrefs();
    applyTheme(localStorage.getItem(THEME_KEY) || "auto");
    bindEvents();

    try {
      const res = await fetch(`./data/vagas.json?v=${Date.now()}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.meta = data.meta || null;
      state.vagas = Array.isArray(data.vagas) ? data.vagas : [];
      renderJobs();
    } catch (err) {
      $("jobs-grid").innerHTML = `<div class="empty-state"><h3>Não foi possível carregar as vagas</h3><p>Verifique sua conexão ou tente recarregar a página. (${esc(err.message)})</p></div>`;
      $("last-updated").textContent = "Falha ao carregar dados.";
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
