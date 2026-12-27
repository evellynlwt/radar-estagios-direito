(() => {
  "use strict";

  const STORAGE_KEY = "radar_direito_prefs_v1";
  const THEME_KEY = "radar_direito_theme_v1";
  const MAX_COMPARE = 4;
  const DEFAULT_GROUP_VISIBLE = 3;

  const state = {
    meta: null,
    vagas: [],
    tab: "todas",
    destaque: "todos",
    geo: "todos",
    natureza: "todos",
    search: "",
    sort: "destaques",
    favorites: new Set(),
    discarded: new Set(),
    compare: [],
    expandedGroups: new Set(),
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

  function shortText(txt, max = 46) {
    const s = String(txt || "").trim();
    return s.length > max ? s.slice(0, max - 1).trimEnd() + "…" : s;
  }

  function shortBolsa(txt) {
    if (!txt) return "";
    if (norm(txt).includes("tabela oficial")) return "Tabela oficial";
    const s = String(txt).trim();
    if (s.length <= 30) return s;
    const m = s.match(/R\$\s*[\d.,]+(?:\s*a\s*R\$\s*[\d.,]+)?(?:\/mês|\/hora|\/h)?/i);
    return m ? m[0] : shortText(s, 30);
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
    } catch {}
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
    } catch {}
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

  // --- Agrupamento, filtros e ordenação ---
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

        if (state.destaque === "penal" && !v.destaque_penal) return false;
        if (state.destaque === "grandes" && !v.destaque_empresa_grande) return false;
        if (state.destaque === "empregador" && norm(v.lado_trabalhista?.lado_curto) !== "empregador") return false;
        if (state.destaque === "empregado" && norm(v.lado_trabalhista?.lado_curto) !== "empregado") return false;

        if (state.geo === "poa" && v.escopo_geo !== "Porto Alegre") return false;
        if (state.geo === "remoto" && v.modalidade !== "Remoto") return false;
        if (state.natureza !== "todos" && v.instituicao?.natureza !== state.natureza) return false;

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
              v.lado_trabalhista?.lado,
              (v.destaques || []).join(" "),
            ].join(" ")
          );
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (state.sort === "destaques") {
          const scoreDest = (x) => (x.destaque_penal ? 2 : 0) + (x.destaque_empresa_grande ? 1 : 0);
          const dd = scoreDest(b) - scoreDest(a);
          if (dd !== 0) return dd;
          return (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0);
        }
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

  function groupVagasByCompany(list) {
    const map = new Map();
    for (const v of list) {
      const name = v.instituicao?.nome || "Instituição";
      if (!map.has(name)) {
        map.set(name, { name, vagas: [] });
      }
      map.get(name).vagas.push(v);
    }
    return [...map.values()];
  }

  function updateSummaryAndCounts() {
    const ativas = state.vagas.filter((v) => !state.discarded.has(v.id));
    const novas = ativas.filter((v) => v.nova_hoje);
    const favs = ativas.filter((v) => state.favorites.has(v.id));
    const discs = state.vagas.filter((v) => state.discarded.has(v.id));
    const poa = ativas.filter((v) => v.escopo_geo === "Porto Alegre");
    const rem = ativas.filter((v) => v.modalidade === "Remoto");
    const penais = ativas.filter((v) => v.destaque_penal);
    const grandes = ativas.filter((v) => v.destaque_empresa_grande);
    const instCount = new Set(ativas.map((v) => v.instituicao?.nome || "Instituição")).size;
    const instWord = instCount === 1 ? "instituição" : "instituições";

    $("stat-total").textContent = ativas.length;
    $("stat-new").textContent = novas.length;
    $("stat-poa").textContent = poa.length;
    $("stat-remote").textContent = rem.length;

    $("count-todas").textContent = ativas.length;
    $("count-novas").textContent = novas.length;
    $("count-favoritas").textContent = favs.length;
    $("count-descartadas").textContent = discs.length;

    $("chip-count-penal").textContent = penais.length ? `(${penais.length})` : "";
    $("chip-count-grandes").textContent = grandes.length ? `(${grandes.length})` : "";

    if (state.meta) {
      $("last-updated").textContent =
        `Última coleta: ${state.meta.atualizado_br} • ${ativas.length} vagas em ${instCount} ${instWord} • ${penais.length} em Direito Penal • ${grandes.length} em Empresas Grandes • Atualiza às 14h00 (BRT)`;
    }
  }

  function renderCompareTray() {
    const tray = $("compare-tray");
    const count = state.compare.length;
    tray.hidden = count === 0;
    $("compare-count").textContent = count;
    $("btn-open-compare").disabled = count < 2;
  }

  function renderSingleCard(v) {
    const isFav = state.favorites.has(v.id);
    const isDisc = state.discarded.has(v.id);
    const inComp = state.compare.includes(v.id);
    const sc = v.score || { nota_geral: 0, aprendizado: 0, crescimento: 0, efetivacao: 0 };
    const natBadge = v.instituicao?.natureza === "Pública" ? "badge-pub" : "badge-priv";
    const cardClasses = [
      "job-card",
      v.destaque_penal ? "is-penal" : "",
      v.destaque_empresa_grande ? "is-grande" : "",
    ].filter(Boolean).join(" ");

    const factLines = [];
    if (v.lado_trabalhista?.lado_curto) {
      factLines.push(`<div class="fact-line"><span><strong>Lado trabalhista:</strong> ${esc(v.lado_trabalhista.lado_curto)}</span></div>`);
    }
    if (v.localizacao) {
      factLines.push(`<div class="fact-line"><span><strong>Local:</strong> ${esc(v.localizacao)}</span></div>`);
    }
    if (v.remuneracao?.texto) {
      factLines.push(`<div class="fact-line"><span><strong>Bolsa:</strong> ${esc(shortText(v.remuneracao.texto, 52))}</span></div>`);
    }
    if (v.horario?.texto) {
      factLines.push(`<div class="fact-line"><span><strong>Jornada:</strong> ${esc(shortText(v.horario.texto, 46))}</span></div>`);
    }
    if (v.prazo_label) {
      factLines.push(`<div class="fact-line"><span><strong>Prazo:</strong> ${esc(v.prazo_label)}</span></div>`);
    }

    return `
      <article class="${cardClasses}" data-id="${esc(v.id)}">
        <div class="job-card-head">
          <div>
            <p class="job-inst">${esc(v.instituicao?.nome)}</p>
            <h2 class="job-title">${esc(v.titulo)}</h2>
          </div>
          <div class="score-pill" title="${esc(sc.formula || "")}">
            <strong>${Number(sc.nota_geral).toFixed(1)}</strong>
            <span>/ 10</span>
          </div>
        </div>

        <div class="badge-row">
          ${v.destaque_penal ? `<span class="badge badge-penal">&#9733; Direito Penal</span>` : ""}
          ${v.destaque_empresa_grande ? `<span class="badge badge-grande">&#9733; Empresa Grande</span>` : ""}
          ${v.nova_hoje ? `<span class="badge badge-new">NOVA</span>` : ""}
          <span class="badge ${natBadge}">${esc(v.instituicao?.natureza || "Privada")}</span>
          <span class="badge badge-neutral">${esc(v.modalidade)}</span>
        </div>

        ${factLines.length ? `<div class="job-facts">${factLines.join("")}</div>` : ""}

        <div class="mini-bars" aria-label="Subnotas de 0 a 10">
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
  }

  function renderGroupCard(group) {
    const vagas = group.vagas;
    const first = vagas[0];
    const hasPenal = vagas.some((v) => v.destaque_penal);
    const hasGrande = vagas.some((v) => v.destaque_empresa_grande);
    const hasNova = vagas.some((v) => v.nova_hoje);
    const natureza = first.instituicao?.natureza || "Privada";
    const natBadge = natureza === "Pública" ? "badge-pub" : "badge-priv";
    const maxScore = Math.max(...vagas.map((v) => v.score?.nota_geral ?? 0));
    const mods = [...new Set(vagas.map((v) => v.modalidade).filter(Boolean))];
    const locs = [...new Set(vagas.map((v) => v.localizacao).filter(Boolean))];
    const mixedMods = mods.length > 1;
    const gdNota = vagas.find((v) => v.reputacao?.glassdoor_nota)?.reputacao?.glassdoor_nota;

    const cardClasses = [
      "job-card",
      "job-group-card",
      hasPenal ? "is-penal" : "",
      hasGrande ? "is-grande" : "",
    ].filter(Boolean).join(" ");

    const sharedFacts = [];
    if (locs.length === 1) {
      sharedFacts.push(`<span><strong>Local:</strong> ${esc(locs[0])}</span>`);
    }
    if (gdNota) {
      sharedFacts.push(`<span><strong>Glassdoor:</strong> ${Number(gdNota).toFixed(1).replace(".", ",")}/5</span>`);
    }

    const isExpanded = state.expandedGroups.has(group.name);
    const visible = isExpanded ? vagas : vagas.slice(0, DEFAULT_GROUP_VISIBLE);
    const remaining = vagas.length - visible.length;

    const rowsHtml = visible
      .map((v) => {
        const isFav = state.favorites.has(v.id);
        const isDisc = state.discarded.has(v.id);
        const inComp = state.compare.includes(v.id);
        const roleBadges = [];
        if (v.destaque_penal) roleBadges.push(`<span class="badge badge-penal">&#9733; Penal</span>`);
        if (v.lado_trabalhista?.lado_curto) {
          roleBadges.push(`<span class="badge badge-neutral">Trab.: ${esc(v.lado_trabalhista.lado_curto)}</span>`);
        }
        if (v.nova_hoje && !hasNova) {
          roleBadges.push(`<span class="badge badge-new">NOVA</span>`);
        }

        const metaParts = [];
        if (mixedMods && v.modalidade) metaParts.push(v.modalidade);
        if (v.remuneracao?.texto) metaParts.push(shortBolsa(v.remuneracao.texto));
        if (v.horario?.texto) metaParts.push(shortText(v.horario.texto, 26));
        if (v.prazo_label) metaParts.push(v.prazo_label.startsWith("Fluxo") ? "Fluxo contínuo" : `Prazo ${v.prazo_label}`);
        metaParts.push(`${Number(v.score?.nota_geral ?? 0).toFixed(1)}/10`);

        return `
          <div class="group-role-row">
            <button type="button" class="group-role-btn" data-action="detail" data-id="${esc(v.id)}">
              <span class="group-role-title">${esc(v.titulo)}</span>
              ${roleBadges.length ? `<span class="group-role-badges">${roleBadges.join("")}</span>` : ""}
              <span class="group-role-meta">${esc(metaParts.join(" · "))}</span>
            </button>
            <div class="group-role-actions">
              <button type="button" class="icon-btn icon-btn-sm ${isFav ? "is-active" : ""}" data-action="fav" data-id="${esc(v.id)}" title="${isFav ? "Remover favorito" : "Favoritar"}" aria-label="${isFav ? "Remover favorito" : "Favoritar"}">${isFav ? "♥" : "♡"}</button>
              <button type="button" class="icon-btn icon-btn-sm ${inComp ? "is-active" : ""}" data-action="compare" data-id="${esc(v.id)}" title="${inComp ? "Remover da comparação" : "Adicionar ao comparador"}" aria-label="Comparar">⇄</button>
              <button type="button" class="icon-btn icon-btn-sm" data-action="discard" data-id="${esc(v.id)}" title="${isDisc ? "Restaurar vaga" : "Descartar vaga"}" aria-label="${isDisc ? "Restaurar vaga" : "Descartar vaga"}">${isDisc ? "↺" : "✕"}</button>
            </div>
          </div>
        `;
      })
      .join("");

    const toggleHtml =
      vagas.length > DEFAULT_GROUP_VISIBLE
        ? `<button type="button" class="btn-expand-group" data-action="toggle-group" data-group="${esc(group.name)}">${
            isExpanded
              ? "Recolher vagas &#9652;"
              : `Ver mais ${remaining} ${remaining === 1 ? "vaga" : "vagas"} &#9662;`
          }</button>`
        : "";

    return `
      <article class="${cardClasses}" data-company="${esc(group.name)}">
        <div class="job-group-head">
          <div class="job-group-title-wrap">
            <div class="job-group-title-row">
              <h2 class="job-group-title">${esc(group.name)}</h2>
              <span class="badge badge-count">${vagas.length} vagas</span>
            </div>
          </div>
          <div class="score-pill" title="Maior nota entre as vagas desta instituição">
            <strong>${Number(maxScore).toFixed(1)}</strong>
            <span>/ 10</span>
          </div>
        </div>

        <div class="badge-row">
          ${hasPenal ? `<span class="badge badge-penal">&#9733; Direito Penal</span>` : ""}
          ${hasGrande ? `<span class="badge badge-grande">&#9733; Empresa Grande</span>` : ""}
          ${hasNova ? `<span class="badge badge-new">NOVA</span>` : ""}
          <span class="badge ${natBadge}">${esc(natureza)}</span>
          ${mods.map((m) => `<span class="badge badge-neutral">${esc(m)}</span>`).join("")}
        </div>

        ${sharedFacts.length ? `<div class="group-shared-facts">${sharedFacts.join("")}</div>` : ""}

        <div class="group-roles">${rowsHtml}</div>
        ${toggleHtml}
      </article>
    `;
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

    const groups = groupVagasByCompany(list);
    grid.innerHTML = groups
      .map((g) => (g.vagas.length === 1 ? renderSingleCard(g.vagas[0]) : renderGroupCard(g)))
      .join("");
  }

  // --- Modal de Detalhes ---
  function openDetail(id) {
    const v = state.vagas.find((x) => x.id === id);
    if (!v) return;
    const sc = v.score || {};
    const rep = v.reputacao || {};
    const lt = v.lado_trabalhista;
    const isFav = state.favorites.has(v.id);

    $("detail-eyebrow").textContent = [v.instituicao?.nome, v.instituicao?.natureza, v.modalidade].filter(Boolean).join(" • ");
    $("detail-title").textContent = v.titulo;

    // Seletor de outras vagas da mesma empresa
    const companyName = v.instituicao?.nome;
    const siblings = state.vagas.filter(
      (x) => x.instituicao?.nome === companyName && (!state.discarded.has(x.id) || x.id === v.id)
    );
    const switcherHtml =
      siblings.length > 1
        ? `<div class="company-switcher">
            <p class="switcher-label">Vagas abertas em ${esc(companyName)} (${siblings.length})</p>
            <div class="switcher-pills">
              ${siblings
                .map(
                  (sib) => `<button type="button" class="switcher-pill ${sib.id === v.id ? "is-current" : ""}" data-switch-id="${esc(sib.id)}">${esc(shortText(sib.titulo, 48))}</button>`
                )
                .join("")}
            </div>
          </div>`
        : "";

    const destaquesHtml =
      v.destaque_penal || v.destaque_empresa_grande
        ? `<div class="badge-row">
            ${v.destaque_penal ? `<span class="badge badge-penal">&#9733; Direito Penal</span>` : ""}
            ${v.destaque_empresa_grande ? `<span class="badge badge-grande">&#9733; Empresa Grande</span>` : ""}
          </div>`
        : "";

    const kvItems = [];
    if (lt?.lado) {
      kvItems.push(
        `<div class="kv-item" style="grid-column: 1 / -1">
          <div class="kv-label"><span>Atuação Trabalhista</span></div>
          <div class="kv-val">${esc(lt.lado)}</div>
          ${lt.evidencia ? `<p class="kv-subnote">${esc(lt.evidencia)}</p>` : ""}
        </div>`
      );
    }
    if (v.remuneracao?.texto) {
      kvItems.push(
        `<div class="kv-item">
          <div class="kv-label"><span>Remuneração</span></div>
          <div class="kv-val">${esc(v.remuneracao.texto)}</div>
        </div>`
      );
    }
    if (v.horario?.texto) {
      kvItems.push(
        `<div class="kv-item">
          <div class="kv-label"><span>Horários / Jornada</span></div>
          <div class="kv-val">${esc(v.horario.texto)}</div>
        </div>`
      );
    }
    kvItems.push(
      `<div class="kv-item">
        <div class="kv-label"><span>Local &amp; Modalidade</span></div>
        <div class="kv-val">${esc(v.localizacao)} &middot; ${esc(v.modalidade)}</div>
      </div>`
    );
    if (v.prazo_label) {
      kvItems.push(
        `<div class="kv-item">
          <div class="kv-label"><span>Prazo de inscrição</span></div>
          <div class="kv-val">${esc(v.prazo_label)}</div>
        </div>`
      );
    }

    const benefHtml =
      v.beneficios?.itens?.length > 0
        ? `<div style="margin-top:12px">
            <p><strong>Benefícios</strong></p>
            <ul class="detail-list">${v.beneficios.itens.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>
          </div>`
        : "";

    const reqHtml =
      v.requisitos?.lista?.length > 0
        ? `<div style="margin-top:10px">
            <p><strong>Requisitos</strong></p>
            <ul class="detail-list">${v.requisitos.lista.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
          </div>`
        : v.requisitos?.resumo
          ? `<div style="margin-top:10px"><p><strong>Requisitos</strong></p><p>${esc(v.requisitos.resumo)}</p></div>`
          : "";

    const GD_LABELS = {
      diversidade_inclusao: "Diversidade & Inclusão",
      cultura_valores: "Cultura & Valores",
      remuneracao_beneficios: "Remuneração & Benefícios",
      qualidade_vida: "Qualidade de Vida",
      oportunidades_carreira: "Oportunidades de Carreira",
      alta_lideranca: "Alta Liderança",
      recomendacao: "Recomendação",
    };

    const gdIndicadores = rep.glassdoor_indicadores
      ? `<div class="badge-row" style="margin:6px 0">${Object.entries(rep.glassdoor_indicadores)
          .map(([k, val]) => `<span class="badge badge-neutral">${esc(GD_LABELS[k] || k.replaceAll("_", " "))}: ${esc(val)}</span>`)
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

    const hasGlassdoor = Boolean(rep.glassdoor_disponivel || rep.glassdoor_nota);
    const hasRepSection = Boolean(
      v.reputacao &&
        (rep.glassdoor_nota ||
          rep.glassdoor_resumo ||
          rep.glassdoor_indicadores ||
          rep.destaques_verificados?.length ||
          rep.relatos_funcionarios?.length)
    );

    const repSectionHtml = hasRepSection
      ? `<section class="detail-section">
          <h3>${hasGlassdoor ? "Reputação e Glassdoor" : "Reputação e destaques"}</h3>
          ${rep.glassdoor_nota ? `<p><strong>Nota Glassdoor:</strong> ${Number(rep.glassdoor_nota).toFixed(1).replace(".", ",")} / 5,0</p>` : ""}
          ${rep.glassdoor_resumo ? `<p>${esc(rep.glassdoor_resumo)}</p>` : ""}
          ${gdIndicadores}
          ${rep.destaques_verificados?.length ? `<ul class="detail-list">${rep.destaques_verificados.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : ""}
          ${relatosHtml}
          ${hasGlassdoor && rep.glassdoor_url ? `<p style="margin-top:10px"><a class="btn btn-ghost btn-sm" href="${esc(rep.glassdoor_url)}" target="_blank" rel="noopener">Consultar no Glassdoor / Fonte &nearr;</a></p>` : ""}
        </section>`
      : "";

    const attrList = v.pratica?.atribuicoes_vaga || [];
    const praticaSectionHtml =
      attrList.length > 0
        ? `<section class="detail-section">
            <h3>Na prática</h3>
            <ul class="detail-list">${attrList.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>
          </section>`
        : v.descricao_resumo
          ? `<section class="detail-section">
              <h3>Na prática</h3>
              <p>${esc(v.descricao_resumo)}</p>
            </section>`
          : "";

    const fontesItems = [
      ...(v.fontes || []).map((f) => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nome)}</a></li>`),
      ...(rep.fontes || []).map((f) => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.titulo || f.nome)}</a></li>`),
    ];
    const fontesSectionHtml = fontesItems.length
      ? `<section class="detail-section">
          <h3>Links da vaga e das pesquisas</h3>
          <ul class="detail-list">${fontesItems.join("")}</ul>
        </section>`
      : "";

    const pq = sc.por_que || null;

    $("detail-body").innerHTML = `
      ${switcherHtml}
      ${destaquesHtml}
      <section class="detail-section">
        <h3>Dados principais</h3>
        <div class="kv-grid">${kvItems.join("")}</div>
        ${benefHtml}
        ${reqHtml}
      </section>

      ${repSectionHtml}
      ${praticaSectionHtml}

      <section class="detail-section">
        <h3>Potencial de aprendizado, crescimento e efetivação</h3>
        <p><strong>Nota geral: ${Number(sc.nota_geral).toFixed(1)} / 10</strong> &middot; Fórmula: ${esc(sc.formula)}</p>
        <div class="score-breakdown">
          <div>
            <div class="score-row-label"><span>Aprendizado (peso 40%)</span><strong>${Number(sc.aprendizado).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.aprendizado * 10}%"></div></div>
            ${pq?.aprendizado ? `<p class="score-reason">${esc(pq.aprendizado)}</p>` : ""}
          </div>
          <div>
            <div class="score-row-label"><span>Crescimento (peso 30%)</span><strong>${Number(sc.crescimento).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.crescimento * 10}%"></div></div>
            ${pq?.crescimento ? `<p class="score-reason">${esc(pq.crescimento)}</p>` : ""}
          </div>
          <div>
            <div class="score-row-label"><span>Efetivação (peso 30%)</span><strong>${Number(sc.efetivacao).toFixed(1)} / 10</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${sc.efetivacao * 10}%"></div></div>
            ${pq?.efetivacao ? `<p class="score-reason">${esc(pq.efetivacao)}</p>` : ""}
          </div>
        </div>
        ${!pq && sc.justificativa ? `<p style="margin-top:10px">${esc(sc.justificativa)}</p>` : ""}
      </section>

      ${fontesSectionHtml}
    `;

    $("detail-body")
      .querySelectorAll("[data-switch-id]")
      .forEach((btn) => {
        btn.addEventListener("click", () => openDetail(btn.dataset.switchId));
      });

    $("detail-footer").innerHTML = `
      <button type="button" class="btn btn-ghost btn-sm" id="detail-fav-btn">${isFav ? "♥ Favoritada" : "♡ Favoritar"}</button>
      <a href="${esc(v.link_candidatura)}" target="_blank" rel="noopener" class="btn btn-primary">Ir para candidatura &nearr;</a>
    `;
    $("detail-fav-btn").addEventListener("click", () => {
      toggleFav(v.id);
      openDetail(v.id);
    });

    $("detail-body").scrollTop = 0;
    const dlg = $("modal-detail");
    if (!dlg.open) dlg.showModal();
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
            ${row("Destaques", (v) => `<td>${v.destaque_penal ? `<span class="badge badge-penal">★ Penal</span> ` : ""}${v.destaque_empresa_grande ? `<span class="badge badge-grande">★ Grande</span>` : (!v.destaque_penal ? "—" : "")}</td>`)}
            ${row("Lado Trabalhista", (v) => `<td>${v.lado_trabalhista?.lado_curto ? esc(v.lado_trabalhista.lado_curto) : "—"}</td>`)}
            ${row("Aprendizado", (v) => `<td class="${v.score?.aprendizado === maxApr ? "best-cell" : ""}" title="${esc(v.score?.por_que?.aprendizado || "")}">${Number(v.score?.aprendizado).toFixed(1)} / 10</td>`)}
            ${row("Crescimento", (v) => `<td class="${v.score?.crescimento === maxCresc ? "best-cell" : ""}" title="${esc(v.score?.por_que?.crescimento || "")}">${Number(v.score?.crescimento).toFixed(1)} / 10</td>`)}
            ${row("Efetivação", (v) => `<td class="${v.score?.efetivacao === maxEfet ? "best-cell" : ""}" title="${esc(v.score?.por_que?.efetivacao || "")}">${Number(v.score?.efetivacao).toFixed(1)} / 10</td>`)}
            ${row("Natureza", (v) => `<td>${esc(v.instituicao?.natureza)}</td>`)}
            ${row("Local / Modalidade", (v) => `<td>${esc(v.localizacao)} (${esc(v.modalidade)})</td>`)}
            ${row("Remuneração", (v) => {
              const best = maxBolsa > 0 && v.remuneracao?.valor_num === maxBolsa;
              return `<td class="${best ? "best-cell" : ""}">${v.remuneracao?.texto ? esc(v.remuneracao.texto) : "—"}</td>`;
            })}
            ${row("Jornada", (v) => `<td>${v.horario?.texto ? esc(v.horario.texto) : "—"}</td>`)}
            ${row("Benefícios", (v) => `<td>${v.beneficios?.itens?.length ? esc(v.beneficios.itens.join(", ")) : "—"}</td>`)}
            ${row("Prazo", (v) => `<td>${v.prazo_label ? esc(v.prazo_label) : "—"}</td>`)}
            ${row("Candidatura", (v) => `<td><a class="btn btn-primary btn-sm" href="${esc(v.link_candidatura)}" target="_blank" rel="noopener">Abrir vaga &nearr;</a></td>`)}
          </tbody>
        </table>
      </div>
    `;
    $("modal-compare").showModal();
  }

  // --- Preview do Widget iPhone (agrupado por empresa) ---
  function renderWidgetPreview() {
    const ativas = state.vagas.filter((v) => !state.discarded.has(v.id));
    const novas = ativas.filter((v) => v.nova_hoje).length;
    const grupos = groupVagasByCompany(ativas).map((g) => {
      const sorted = [...g.vagas].sort((a, b) => (b.score?.nota_geral ?? 0) - (a.score?.nota_geral ?? 0));
      const mods = [...new Set(g.vagas.map((v) => v.modalidade).filter(Boolean))];
      const modTxt = mods.length === 1 ? mods[0] : mods.map((m) => (m === "Presencial" ? "Pres." : m === "Híbrido" ? "Híb." : m)).join("/");
      return {
        name: g.name,
        vagas: g.vagas,
        maxScore: sorted[0]?.score?.nota_geral ?? 0,
        allBt: g.vagas.every((v) => v.banco_talentos),
        hasPenal: g.vagas.some((v) => v.destaque_penal),
        hasGrande: g.vagas.some((v) => v.destaque_empresa_grande),
        ladoTrab: g.vagas.find((v) => v.lado_trabalhista?.lado_curto)?.lado_trabalhista?.lado_curto || null,
        bolsa: g.vagas.find((v) => v.remuneracao?.texto)?.remuneracao?.texto || null,
        modTxt,
      };
    });

    grupos.sort((a, b) => (b.maxScore - a.maxScore));

    const picked = [];
    const seen = new Set();
    const add = (g) => {
      if (g && !seen.has(g.name)) {
        picked.push(g);
        seen.add(g.name);
      }
    };
    add(grupos.find((g) => !g.allBt) || grupos[0]);
    add(grupos.find((g) => g.hasPenal));
    add(grupos.find((g) => g.hasGrande));
    for (const g of grupos) {
      if (picked.length >= 3) break;
      add(g);
    }

    $("preview-new-pill").textContent = novas > 0 ? `+${novas} novas` : `${ativas.length} ativas`;
    $("preview-meta").textContent = state.meta ? `Atualizado ${state.meta.atualizado_br.slice(0, 5)} · 14h` : "Atualizado às 14h00";
    $("preview-list").innerHTML = picked
      .slice(0, 3)
      .map((g) => {
        const tags = [];
        if (g.hasPenal) tags.push(`<span class="w-mini-tag w-mini-penal">PENAL</span>`);
        if (g.hasGrande) tags.push(`<span class="w-mini-tag w-mini-grande">GRANDE</span>`);
        const qtyBadge = g.vagas.length > 1 ? `<span class="w-mini-tag w-mini-count">${g.vagas.length} vagas</span>` : "";
        const subParts = [g.modTxt, g.ladoTrab, shortBolsa(g.bolsa)].filter(Boolean);
        return `
          <div class="w-row">
            <div class="w-row-main">
              <div class="w-row-title">${tags.length ? `<span class="w-mini-tags">${tags.join("")}</span>` : ""}<span class="w-row-name">${esc(g.name)}</span>${qtyBadge}</div>
              <div class="w-row-sub">${esc(subParts.join(" · "))}</div>
            </div>
            <div class="w-row-score">${Number(g.maxScore).toFixed(1)}</div>
          </div>`;
      })
      .join("");
  }

  // --- Modal Fontes & Metodologia ---
  function openSources() {
    const fontes = state.meta?.fontes || [];
    $("sources-body").innerHTML = `
      <div class="detail-section">
        <h3>Como os dados são exibidos</h3>
        <p>${esc(state.meta?.formula_score || "")}</p>
        <p>O painel agrupa vagas da mesma instituição em um único cartão e exibe apenas informações confirmadas nos anúncios e editais oficiais. Quando um campo (como bolsa, horário, benefícios ou lado trabalhista) não consta na publicação, ele é omitido.</p>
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
    $("sources-body").scrollTop = 0;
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

  async function copyInput(id, okMsg) {
    const inp = $(id);
    try {
      await navigator.clipboard.writeText(inp.value);
      showToast(okMsg);
    } catch {
      inp.select();
      showToast("Selecione e copie o link manualmente.");
    }
  }

  // --- Listeners ---
  function bindEvents() {
    $("btn-theme-toggle").addEventListener("click", cycleTheme);
    $("btn-sources").addEventListener("click", openSources);
    $("btn-iphone-setup").addEventListener("click", () => {
      const base = location.href.replace(/[#?].*$/, "").replace(/[^/]*$/, "");
      $("nota-url-input").value = new URL("data/nota-diaria.txt", base).href;
      $("notif-url-input").value = new URL("data/notificacao.txt", base).href;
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
        showToast("Código copiado! Atualize no Scriptable.");
      } catch {
        showToast("Não foi possível copiar — abra o arquivo .js ao lado.");
      }
    });

    $("btn-copy-notif-url").addEventListener("click", () => copyInput("notif-url-input", "URL da notificação copiada!"));
    $("btn-copy-nota-url").addEventListener("click", () => copyInput("nota-url-input", "URL da nota diária copiada!"));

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
      const { action, id, group } = btn.dataset;
      if (action === "detail") openDetail(id);
      else if (action === "fav") toggleFav(id);
      else if (action === "compare") toggleCompare(id);
      else if (action === "discard") toggleDiscard(id);
      else if (action === "toggle-group" && group) {
        if (state.expandedGroups.has(group)) state.expandedGroups.delete(group);
        else state.expandedGroups.add(group);
        renderJobs();
      }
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
