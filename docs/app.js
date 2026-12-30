(() => {
  "use strict";

  const STORAGE_KEY = "radar_direito_prefs_v1";
  const THEME_KEY = "radar_direito_theme_v1";
  const SYNC_KEY = "radar_direito_sync_v1";
  const SYNC_FILENAME = "radar-direito-sync.json";
  const MAX_COMPARE = 4;

  const RUIDO = [
    "para nós, a diversidade",
    "buscamos profissionais",
    "oferecemos treinamento",
    "venha fazer parte",
    "somos um escritório",
    "nossa cultura",
    "trabalhar conosco",
    "sobre nós",
    "requisitos:",
    "benefícios:",
    "etapas do processo",
    "se você não encontrou",
    "banco de talentos",
    "cadastre-se",
    "inscreva-se",
    "reforçamos que",
    "acreditamos na",
    "você atuará em",
    "suas responsabilidades",
  ];

  const state = {
    meta: null,
    vagas: [],
    tab: "todas",
    destaque: "todos",
    area: "todas",
    geo: "todos",
    natureza: "todos",
    search: "",
    sort: "nota",
    filtersOpen: false,
    favorites: new Set(),
    discarded: new Set(),
    itemPrefs: {},
    expandedDetails: new Set(),
    compare: [],
    sync: { token: "", gistId: "", lastSync: "", syncing: false, error: "" },
  };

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

  function dom(url) {
    try {
      return new URL(url).hostname.replace(/^www\./, "");
    } catch {
      return "link-da-vaga";
    }
  }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => {
      el.hidden = true;
    }, 2300);
  }

  // --- Preferências locais ---
  function rebuildSetsFromItemPrefs() {
    state.favorites = new Set();
    state.discarded = new Set();
    for (const [id, entry] of Object.entries(state.itemPrefs)) {
      if (entry && entry.fav) state.favorites.add(id);
      if (entry && entry.disc) state.discarded.add(id);
    }
  }

  function loadPrefs() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (parsed.items && typeof parsed.items === "object") {
        state.itemPrefs = parsed.items;
        rebuildSetsFromItemPrefs();
        return;
      }
      const now = Date.now();
      const items = {};
      if (Array.isArray(parsed.favorites)) {
        for (const id of parsed.favorites) items[id] = { ...(items[id] || {}), fav: true, ts: now };
      }
      if (Array.isArray(parsed.discarded)) {
        for (const id of parsed.discarded) items[id] = { ...(items[id] || {}), disc: true, ts: now };
      }
      state.itemPrefs = items;
      rebuildSetsFromItemPrefs();
    } catch {}
  }

  function savePrefs() {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          favorites: [...state.favorites],
          discarded: [...state.discarded],
          items: state.itemPrefs,
        })
      );
    } catch {}
  }

  function setItemPref(id, patch) {
    const prev = state.itemPrefs[id] || {};
    state.itemPrefs[id] = {
      fav: patch.fav !== undefined ? Boolean(patch.fav) : Boolean(prev.fav),
      disc: patch.disc !== undefined ? Boolean(patch.disc) : Boolean(prev.disc),
      ts: Date.now(),
    };
    rebuildSetsFromItemPrefs();
    savePrefs();
    schedulePushSync();
  }

  // --- Sincronização entre dispositivos (GitHub Gist privado) ---
  function loadSyncConfig() {
    try {
      const raw = localStorage.getItem(SYNC_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed.token) state.sync.token = parsed.token;
        if (parsed.gistId) state.sync.gistId = parsed.gistId;
        if (parsed.lastSync) state.sync.lastSync = parsed.lastSync;
      }
    } catch {}
  }

  function saveSyncConfig() {
    try {
      localStorage.setItem(
        SYNC_KEY,
        JSON.stringify({
          token: state.sync.token,
          gistId: state.sync.gistId,
          lastSync: state.sync.lastSync,
        })
      );
    } catch {}
  }

  function updateSyncButton() {
    const btn = $("sync-btn");
    const lbl = $("sync-label");
    if (!btn || !lbl) return;
    if (state.sync.syncing) {
      lbl.textContent = "Sync…";
      btn.classList.add("active");
    } else if (state.sync.token && state.sync.gistId) {
      lbl.textContent = "Sync ✓";
      btn.classList.add("active");
    } else {
      lbl.textContent = "Sync";
      btn.classList.remove("active");
    }
  }

  function mergeItems(localItems, remoteItems) {
    const merged = { ...(localItems || {}) };
    let localChanged = false;
    let remoteNeedsUpdate = false;

    for (const [id, rEntry] of Object.entries(remoteItems || {})) {
      const lEntry = merged[id];
      const rTs = Number(rEntry?.ts || 0);
      const lTs = Number(lEntry?.ts || 0);
      if (!lEntry || rTs > lTs) {
        merged[id] = { fav: Boolean(rEntry?.fav), disc: Boolean(rEntry?.disc), ts: rTs };
        localChanged = true;
      }
    }
    for (const [id, lEntry] of Object.entries(merged)) {
      const rEntry = (remoteItems || {})[id];
      if (!rEntry || Number(lEntry?.ts || 0) > Number(rEntry?.ts || 0)) {
        remoteNeedsUpdate = true;
      }
    }
    return { merged, localChanged, remoteNeedsUpdate };
  }

  async function syncWithGist({ pushIfLocalNewer = true, silent = false } = {}) {
    if (!state.sync.token) return false;
    state.sync.syncing = true;
    state.sync.error = "";
    updateSyncButton();

    const headers = {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${state.sync.token}`,
      "Content-Type": "application/json",
    };

    try {
      if (!state.sync.gistId) {
        const createRes = await fetch("https://api.github.com/gists", {
          method: "POST",
          headers,
          body: JSON.stringify({
            description: "Radar de Estágios em Direito — Sincronização",
            public: false,
            files: {
              [SYNC_FILENAME]: {
                content: JSON.stringify({ items: state.itemPrefs, updatedAt: new Date().toISOString() }, null, 2),
              },
            },
          }),
        });
        if (!createRes.ok) throw new Error(`GitHub HTTP ${createRes.status}`);
        const created = await createRes.json();
        state.sync.gistId = created.id;
        state.sync.lastSync = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
        saveSyncConfig();
        if (!silent) showToast("Sincronização criada ✓");
        return true;
      }

      const getRes = await fetch(`https://api.github.com/gists/${state.sync.gistId}?t=${Date.now()}`, {
        headers,
        cache: "no-store",
      });
      if (!getRes.ok) throw new Error(`GitHub HTTP ${getRes.status}`);
      const gist = await getRes.json();
      const rawContent = gist.files?.[SYNC_FILENAME]?.content || "{}";
      const remoteData = JSON.parse(rawContent);
      const { merged, localChanged, remoteNeedsUpdate } = mergeItems(state.itemPrefs, remoteData.items || {});

      if (localChanged) {
        state.itemPrefs = merged;
        rebuildSetsFromItemPrefs();
        savePrefs();
        render();
      }

      if (pushIfLocalNewer && remoteNeedsUpdate) {
        const patchRes = await fetch(`https://api.github.com/gists/${state.sync.gistId}`, {
          method: "PATCH",
          headers,
          body: JSON.stringify({
            files: {
              [SYNC_FILENAME]: {
                content: JSON.stringify({ items: state.itemPrefs, updatedAt: new Date().toISOString() }, null, 2),
              },
            },
          }),
        });
        if (!patchRes.ok) throw new Error(`GitHub HTTP ${patchRes.status}`);
      }

      state.sync.lastSync = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
      saveSyncConfig();
      if (!silent) showToast("Sincronizado ✓");
      return true;
    } catch (err) {
      state.sync.error = "Não foi possível sincronizar. Verifique o token.";
      if (!silent) showToast("Erro ao sincronizar");
      return false;
    } finally {
      state.sync.syncing = false;
      updateSyncButton();
      if (!$("sync-modal").hidden) renderSyncModal();
    }
  }

  function schedulePushSync() {
    if (!state.sync.token || !state.sync.gistId) return;
    clearTimeout(schedulePushSync._timer);
    schedulePushSync._timer = setTimeout(() => {
      syncWithGist({ pushIfLocalNewer: true, silent: true });
    }, 450);
  }

  function consumePairingHash() {
    const h = location.hash || "";
    if (!h.startsWith("#sync=")) return false;
    const raw = decodeURIComponent(h.slice(6));
    const idx = raw.indexOf(":");
    if (idx <= 0) return false;
    const token = raw.slice(0, idx).trim();
    const gistId = raw.slice(idx + 1).trim();
    if (!token || !gistId) return false;
    state.sync.token = token;
    state.sync.gistId = gistId;
    saveSyncConfig();
    history.replaceState(null, "", location.pathname + location.search);
    return true;
  }

  function renderSyncModal() {
    const body = $("sync-body");
    if (state.sync.token && state.sync.gistId) {
      const pairingUrl = `${location.origin}${location.pathname}#sync=${encodeURIComponent(`${state.sync.token}:${state.sync.gistId}`)}`;
      body.innerHTML = `
        <div class="sync-status">
          <strong>Conectado ✓</strong>${state.sync.lastSync ? ` · Última sincronização às ${esc(state.sync.lastSync)}` : ""}
        </div>
        <p>Tudo que você favoritar ou descartar no celular aparece automaticamente no PC (e vice-versa).</p>
        <div class="sync-actions">
          <button type="button" id="sync-now-btn" class="primary-btn">Sincronizar agora</button>
          <button type="button" id="sync-pair-btn" class="secondary-btn">Copiar link p/ outro aparelho</button>
          <button type="button" id="sync-disconnect-btn" class="danger-btn">Desconectar</button>
        </div>
        <p style="font-size:12.5px">Para parear o outro aparelho (PC ou iPhone), copie o link acima, mande para você mesma e abra uma única vez.</p>
      `;
      $("sync-now-btn").addEventListener("click", () => syncWithGist({ pushIfLocalNewer: true, silent: false }));
      $("sync-pair-btn").addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(pairingUrl);
          showToast("Link de pareamento copiado!");
        } catch {
          prompt("Copie este link e abra no outro aparelho:", pairingUrl);
        }
      });
      $("sync-disconnect-btn").addEventListener("click", () => {
        state.sync = { token: "", gistId: "", lastSync: "", syncing: false, error: "" };
        try { localStorage.removeItem(SYNC_KEY); } catch {}
        updateSyncButton();
        renderSyncModal();
        showToast("Sincronização desconectada");
      });
      return;
    }

    body.innerHTML = `
      <p>Conecte uma única vez com seu GitHub para manter favoritos e descartes sincronizados entre iPhone e PC.</p>
      <p style="font-size:13px">
        1. <a href="https://github.com/settings/tokens/new?scopes=gist&description=Radar+Direito+Sync" target="_blank" rel="noopener">Gerar token do GitHub (só permissão <code>gist</code>)</a><br>
        2. Cole o token abaixo e toque em <strong>Conectar</strong>.
      </p>
      <div class="sync-field">
        <label for="sync-token-input">Token do GitHub (Gist)</label>
        <input type="password" id="sync-token-input" class="search-input" placeholder="ghp_..." value="${esc(state.sync.token)}" autocomplete="off" />
      </div>
      <div class="sync-field">
        <label for="sync-gist-input">ID do Gist (deixe em branco no 1º aparelho)</label>
        <input type="text" id="sync-gist-input" class="search-input" placeholder="Opcional" value="${esc(state.sync.gistId)}" autocomplete="off" />
      </div>
      ${state.sync.error ? `<p style="color:var(--danger);font-size:13px">${esc(state.sync.error)}</p>` : ""}
      <div class="sync-actions">
        <button type="button" id="sync-connect-btn" class="primary-btn">Conectar e sincronizar</button>
      </div>
    `;
    $("sync-connect-btn").addEventListener("click", async () => {
      const token = $("sync-token-input").value.trim();
      const gistId = $("sync-gist-input").value.trim();
      if (!token) {
        showToast("Cole o token do GitHub");
        return;
      }
      state.sync.token = token;
      state.sync.gistId = gistId;
      saveSyncConfig();
      const ok = await syncWithGist({ pushIfLocalNewer: true, silent: false });
      if (ok) renderSyncModal();
    });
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

  // --- Formatação limpa ---
  function fmtLocalMod(v) {
    let loc = String(v.localizacao || "").trim();
    const mod = String(v.modalidade || "").trim();
    if (loc.includes(" - ")) {
      const i = loc.lastIndexOf(" - ");
      loc = `${loc.slice(0, i).trim()} (${loc.slice(i + 3).trim()})`;
    }
    if (mod && loc.toLowerCase().includes(mod.toLowerCase())) return loc;
    return [loc, mod].filter(Boolean).join(" · ");
  }

  function fmtArea(v) {
    let a = String(v.area || v.titulo || "").trim();
    const lt = v.lado_trabalhista;
    if (lt && typeof lt === "object" && lt.lado_curto) {
      a += a.toLowerCase().includes("trabalh") ? ` · ${lt.lado_curto}` : ` · Trab.: ${lt.lado_curto}`;
    }
    return a;
  }

  function extrairAtividades(v, maxItens = 2, maxChars = 135) {
    const p = v.pratica;
    const arr =
      p && typeof p === "object" && Array.isArray(p.atribuicoes_vaga)
        ? p.atribuicoes_vaga
        : Array.isArray(p)
          ? p
          : [];
    const out = [];
    for (const item of arr) {
      const txt = String(item || "")
        .replace(/\s+/g, " ")
        .replace(/^[\s•\-–;:]+|[\s•\-–;:]+$/g, "");
      if (txt.length < 12 || txt.endsWith(":")) continue;
      const low = txt.toLowerCase();
      if (RUIDO.some((r) => low.includes(r))) continue;
      out.push(txt);
      if (out.length >= maxItens) break;
    }
    let joined = out.join("; ");
    if (maxChars && joined.length > maxChars) {
      joined = joined.slice(0, maxChars - 1).replace(/\s+\S*$/, "").replace(/[,;.]+$/, "") + "…";
    }
    return joined;
  }

  function tagsGrupo(grp) {
    const tags = [];
    if (grp.some((v) => v.destaque_penal)) tags.push("★ Penal");
    if (grp.some((v) => v.destaque_empresa_grande)) tags.push("★ Grande");
    return tags.length ? ` · ${tags.join(" · ")}` : "";
  }

  // --- Filtros e agrupamento ---
  function populateAreas() {
    const sel = $("area-select");
    const areas = [...new Set(state.vagas.map((v) => (v.area || "").trim()).filter(Boolean))].sort((a, b) =>
      a.localeCompare(b, "pt-BR")
    );
    const current = state.area;
    sel.innerHTML =
      `<option value="todas">Todas as áreas</option>` +
      areas.map((a) => `<option value="${esc(a)}">${esc(a)}</option>`).join("");
    if (areas.includes(current)) {
      sel.value = current;
    } else {
      state.area = "todas";
      sel.value = "todas";
    }
  }

  function countActiveFilters() {
    let n = 0;
    if (state.search.trim()) n++;
    if (state.destaque !== "todos") n++;
    if (state.area !== "todas") n++;
    if (state.geo !== "todos") n++;
    if (state.natureza !== "todos") n++;
    if (state.sort !== "nota") n++;
    return n;
  }

  function updateFilterBadge() {
    const n = countActiveFilters();
    const badge = $("filters-count");
    const btn = $("filters-toggle");
    if (n > 0) {
      badge.textContent = String(n);
      badge.hidden = false;
      btn.classList.add("active");
    } else {
      badge.hidden = true;
      btn.classList.toggle("active", state.filtersOpen);
    }
  }

  function getFilteredVagas() {
    const q = norm(state.search.trim());
    return state.vagas.filter((v) => {
      const isFav = state.favorites.has(v.id);
      const isDisc = state.discarded.has(v.id);

      if (state.tab === "descartadas") {
        if (!isDisc) return false;
      } else {
        if (isDisc) return false;
        if (state.tab === "novas" && !v.nova_hoje) return false;
        if (state.tab === "favoritas" && !isFav) return false;
      }

      if (state.destaque === "penal" && !v.destaque_penal) return false;
      if (state.destaque === "grandes" && !v.destaque_empresa_grande) return false;
      if (state.destaque === "trabalhista" && !v.lado_trabalhista) return false;

      if (state.area !== "todas" && (v.area || "").trim() !== state.area) return false;

      if (state.geo === "poa" && v.escopo_geo !== "Porto Alegre") return false;
      if (state.geo === "remoto" && v.modalidade !== "Remoto") return false;

      if (state.natureza !== "todos" && v.instituicao?.natureza !== state.natureza) return false;

      if (q) {
        const hay = norm(
          [
            v.instituicao?.nome,
            v.titulo,
            v.area,
            v.localizacao,
            v.modalidade,
            v.remuneracao?.texto,
            extrairAtividades(v, 5, 0),
          ].join(" ")
        );
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function sortVagas(arr) {
    const out = [...arr];
    out.sort((a, b) => {
      if (state.sort === "novas") {
        const dn = (b.nova_hoje ? 1 : 0) - (a.nova_hoje ? 1 : 0);
        if (dn !== 0) return dn;
      } else if (state.sort === "prazo") {
        const pa = a.prazo_iso || "9999-12-31";
        const pb = b.prazo_iso || "9999-12-31";
        if (pa !== pb) return pa.localeCompare(pb);
      } else if (state.sort === "nome") {
        const nn = (a.instituicao?.nome || "").localeCompare(b.instituicao?.nome || "", "pt-BR");
        if (nn !== 0) return nn;
      }
      return (b.score?.nota_geral || 0) - (a.score?.nota_geral || 0);
    });
    return out;
  }

  function groupByInst(vagas) {
    const mapa = new Map();
    for (const v of vagas) {
      const nome = v.instituicao?.nome || "Instituição";
      if (!mapa.has(nome)) mapa.set(nome, []);
      mapa.get(nome).push(v);
    }
    const grupos = [...mapa.entries()].map(([nome, grp]) => [nome, sortVagas(grp)]);
    grupos.sort((a, b) => {
      if (state.sort === "nome") return a[0].localeCompare(b[0], "pt-BR");
      if (state.sort === "prazo") {
        const pa = a[1][0].prazo_iso || "9999-12-31";
        const pb = b[1][0].prazo_iso || "9999-12-31";
        if (pa !== pb) return pa.localeCompare(pb);
      }
      if (state.sort === "novas") {
        const na = a[1].some((v) => v.nova_hoje) ? 1 : 0;
        const nb = b[1].some((v) => v.nova_hoje) ? 1 : 0;
        if (nb !== na) return nb - na;
      }
      const ma = Math.max(...a[1].map((v) => v.score?.nota_geral || 0));
      const mb = Math.max(...b[1].map((v) => v.score?.nota_geral || 0));
      if (mb !== ma) return mb - ma;
      return a[0].localeCompare(b[0], "pt-BR");
    });
    return grupos;
  }

  // --- Renderização ---
  function renderDetailsBox(v) {
    const sc = v.score || {};
    const pq = sc.por_que || {};
    const parts = [];

    parts.push(`<h4>Avaliação (${(sc.nota_geral || 0).toFixed(1)}/10)</h4>`);
    parts.push(`<div class="score-row">`);
    if (sc.aprendizado != null) {
      parts.push(
        `<div class="score-item"><strong>Aprendizado ${sc.aprendizado.toFixed(1)}:</strong> ${esc(pq.aprendizado || "")}</div>`
      );
    }
    if (sc.crescimento != null) {
      parts.push(
        `<div class="score-item"><strong>Crescimento ${sc.crescimento.toFixed(1)}:</strong> ${esc(pq.crescimento || "")}</div>`
      );
    }
    if (sc.efetivacao != null) {
      parts.push(
        `<div class="score-item"><strong>Efetivação ${sc.efetivacao.toFixed(1)}:</strong> ${esc(pq.efetivacao || "")}</div>`
      );
    }
    parts.push(`</div>`);

    const ben = v.beneficios?.itens || [];
    if (ben.length) {
      parts.push(`<h4>Benefícios</h4><ul>${ben.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`);
    }

    const req = v.requisitos?.itens || [];
    if (req.length) {
      parts.push(`<h4>Requisitos</h4><ul>${req.slice(0, 5).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`);
    } else if (v.requisitos?.resumo) {
      parts.push(`<h4>Requisitos</h4><div>${esc(v.requisitos.resumo)}</div>`);
    }

    const ativAll = extrairAtividades(v, 5, 0);
    if (ativAll) {
      parts.push(`<h4>Atividades</h4><div>${esc(ativAll)}</div>`);
    }

    const rep = v.reputacao;
    if (rep) {
      const repBits = [];
      if (rep.glassdoor_nota) repBits.push(`Glassdoor ${rep.glassdoor_nota}/5`);
      if (rep.glassdoor_resumo) repBits.push(rep.glassdoor_resumo);
      else if (Array.isArray(rep.destaques_verificados) && rep.destaques_verificados.length) {
        repBits.push(rep.destaques_verificados.slice(0, 2).join(" • "));
      }
      if (repBits.length) {
        parts.push(`<h4>Reputação</h4><div>${esc(repBits.join(" — "))}</div>`);
      }
    }

    return `<div class="details-box">${parts.join("")}</div>`;
  }

  function renderGrupos(subset, detalhado, startIdx) {
    const grupos = groupByInst(subset);
    return grupos
      .map(([nome, grp], i) => {
        const idx = startIdx + i;
        const tags = tagsGrupo(grp);

        if (grp.length === 1) {
          const v = grp[0];
          const isFav = state.favorites.has(v.id);
          const isDisc = state.discarded.has(v.id);
          const isOpen = state.expandedDetails.has(v.id);
          const isCmp = state.compare.includes(v.id);
          const nota = (v.score?.nota_geral || 0).toFixed(1);
          const u = v.link_candidatura;

          const bullets = [];
          if (detalhado) {
            bullets.push(`<div class="bullet-line">– ${esc(fmtArea(v))}</div>`);
            bullets.push(`<div class="bullet-line">– ${esc(fmtLocalMod(v))}</div>`);
            const bh = [v.remuneracao?.texto, v.horario?.texto].filter(Boolean);
            if (bh.length) bullets.push(`<div class="bullet-line">– ${esc(bh.join(" · "))}</div>`);
            const ativ = extrairAtividades(v, 2, 130);
            if (ativ) bullets.push(`<div class="bullet-line">– ${esc(ativ)}</div>`);
            if (v.prazo_label) bullets.push(`<div class="bullet-line">– Prazo: ${esc(v.prazo_label)}</div>`);
          } else {
            const resumo = [fmtLocalMod(v)];
            if (v.remuneracao?.texto) resumo.push(v.remuneracao.texto);
            bullets.push(`<div class="bullet-line">${esc(resumo.join(" · "))}</div>`);
          }

          return `<article class="card" data-id="${esc(v.id)}">
            <div class="card-head">
              <h3 class="inst-title">${idx}. ${esc(nome)}${tags ? `<span class="tag">${esc(tags)}</span>` : ""} · ${
                detalhado ? `${nota}/10` : esc(fmtArea(v))
              }</h3>
              <div class="card-actions">
                <button type="button" class="icon-btn ${isFav ? "fav" : ""}" data-action="fav" data-id="${esc(v.id)}" title="${
                  isFav ? "Remover dos favoritos" : "Favoritar"
                }" aria-label="Favoritar">${isFav ? "★" : "☆"}</button>
                <button type="button" class="icon-btn danger" data-action="discard" data-id="${esc(v.id)}" title="${
                  isDisc ? "Restaurar vaga" : "Descartar vaga"
                }" aria-label="${isDisc ? "Restaurar" : "Descartar"}">${isDisc ? "↩" : "×"}</button>
              </div>
            </div>
            <div class="bullets">${bullets.join("")}</div>
            <div class="link-row">
              <a href="${esc(u)}" target="_blank" rel="noopener">${esc(dom(u))}</a>
              <button type="button" class="mini-link ${isOpen ? "active" : ""}" data-action="details" data-id="${esc(v.id)}">${
                isOpen ? "Ocultar detalhes" : "Ver detalhes"
              }</button>
              <button type="button" class="mini-link ${isCmp ? "active" : ""}" data-action="compare" data-id="${esc(v.id)}">${
                isCmp ? "✓ Comparando" : "Comparar"
              }</button>
            </div>
            ${isOpen ? renderDetailsBox(v) : ""}
          </article>`;
        }

        const mx = Math.max(...grp.map((v) => v.score?.nota_geral || 0)).toFixed(1);
        const subItems = grp
          .map((v) => {
            const isFav = state.favorites.has(v.id);
            const isDisc = state.discarded.has(v.id);
            const isOpen = state.expandedDetails.has(v.id);
            const isCmp = state.compare.includes(v.id);
            const meta = [(v.score?.nota_geral || 0).toFixed(1), v.modalidade];
            if (v.lado_trabalhista?.lado_curto) meta.push(`Trab.: ${v.lado_trabalhista.lado_curto}`);
            if (v.remuneracao?.texto) meta.push(v.remuneracao.texto);
            if (v.prazo_label) meta.push(`Prazo: ${v.prazo_label}`);
            const u = v.link_candidatura;
            return `<div class="sub-item" data-id="${esc(v.id)}">
              <div class="sub-top">
                <div class="sub-title">– ${esc(v.titulo)}</div>
                <div class="card-actions">
                  <button type="button" class="icon-btn ${isFav ? "fav" : ""}" data-action="fav" data-id="${esc(v.id)}" title="${
                    isFav ? "Remover dos favoritos" : "Favoritar"
                  }" aria-label="Favoritar">${isFav ? "★" : "☆"}</button>
                  <button type="button" class="icon-btn danger" data-action="discard" data-id="${esc(v.id)}" title="${
                    isDisc ? "Restaurar vaga" : "Descartar vaga"
                  }" aria-label="${isDisc ? "Restaurar" : "Descartar"}">${isDisc ? "↩" : "×"}</button>
                </div>
              </div>
              <div class="sub-meta">${esc(meta.join(" · "))}</div>
              <div class="sub-links">
                <a href="${esc(u)}" target="_blank" rel="noopener">${esc(dom(u))}</a>
                <button type="button" class="mini-link ${isOpen ? "active" : ""}" data-action="details" data-id="${esc(v.id)}">${
                  isOpen ? "Ocultar detalhes" : "Ver detalhes"
                }</button>
                <button type="button" class="mini-link ${isCmp ? "active" : ""}" data-action="compare" data-id="${esc(v.id)}">${
                  isCmp ? "✓ Comparando" : "Comparar"
                }</button>
              </div>
              ${isOpen ? renderDetailsBox(v) : ""}
            </div>`;
          })
          .join("");

        return `<article class="card">
          <div class="card-head">
            <h3 class="inst-title">${idx}. ${esc(nome)} (${grp.length} vagas) · até ${mx}/10${
              tags ? `<span class="tag">${esc(tags)}</span>` : ""
            }</h3>
          </div>
          <div class="sub-list">${subItems}</div>
        </article>`;
      })
      .join("");
  }

  function renderCompareBar() {
    const bar = $("compare-bar");
    if (state.compare.length === 0) {
      bar.hidden = true;
      return;
    }
    bar.hidden = false;
    $("compare-count").textContent = `${state.compare.length} para comparar`;
  }

  function openCompareModal() {
    const itens = state.compare
      .map((id) => state.vagas.find((v) => v.id === id))
      .filter(Boolean);
    if (!itens.length) return;

    const row = (label, fn) => `<tr><th>${label}</th>${itens.map((v) => `<td>${fn(v)}</td>`).join("")}</tr>`;

    $("compare-body").innerHTML = `<table class="compare-table">
      ${row("Vaga", (v) => `<strong>${esc(v.instituicao?.nome)}</strong><br>${esc(v.titulo)}<br><a href="${esc(v.link_candidatura)}" target="_blank" rel="noopener">${esc(dom(v.link_candidatura))}</a>`)}
      ${row("Nota", (v) => `<strong>${(v.score?.nota_geral || 0).toFixed(1)}/10</strong><br>A:${(v.score?.aprendizado || 0).toFixed(1)} · C:${(v.score?.crescimento || 0).toFixed(1)} · E:${(v.score?.efetivacao || 0).toFixed(1)}`)}
      ${row("Área", (v) => esc(fmtArea(v)))}
      ${row("Local", (v) => esc(fmtLocalMod(v)))}
      ${row("Bolsa / Hor.", (v) => esc([v.remuneracao?.texto, v.horario?.texto].filter(Boolean).join(" · ") || "—"))}
      ${row("Prazo", (v) => esc(v.prazo_label || "—"))}
    </table>`;
    $("compare-modal").hidden = false;
  }

  function render() {
    const m = state.meta || {};
    const dataCurta = (m.atualizado_br || "").split(" ")[0].slice(0, 5);
    $("page-title").textContent = dataCurta ? `🌸 Radar Direito · ${dataCurta}` : "🌸 Radar Direito";

    const ativas = state.vagas.filter((v) => !state.discarded.has(v.id));
    const totalInst = new Set(ativas.map((v) => v.instituicao?.nome)).size;
    const novasTotal = ativas.filter((v) => v.nova_hoje).length;
    $("page-subtitle").textContent = `${novasTotal} novas hoje · ${ativas.length} abertas (${totalInst} inst.)`;

    const favCount = [...state.favorites].filter((id) => state.vagas.some((v) => v.id === id && !state.discarded.has(id))).length;
    $("fav-count").textContent = favCount > 0 ? `(${favCount})` : "";

    document.querySelectorAll(".tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === state.tab);
    });
    document.querySelectorAll("#destaque-chips .chip").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.destaque === state.destaque);
    });
    updateFilterBadge();

    const filtradas = getFilteredVagas();
    const instFiltradas = new Set(filtradas.map((v) => v.instituicao?.nome)).size;
    $("results-summary").textContent = `${filtradas.length} vaga(s) em ${instFiltradas} inst.`;

    const container = $("list-container");
    if (!filtradas.length) {
      const msg =
        state.tab === "favoritas"
          ? "Nenhuma vaga favoritada ainda. Toque na estrela ☆ em qualquer vaga para salvar aqui."
          : state.tab === "descartadas"
            ? "Nenhuma vaga descartada."
            : state.tab === "novas"
              ? "Nenhuma vaga nova com os filtros atuais."
              : "Nenhuma vaga encontrada com esses filtros.";
      container.innerHTML = `<div class="empty-state">${esc(msg)}</div>`;
      renderCompareBar();
      return;
    }

    if (state.tab === "todas" && state.sort === "nota" && countActiveFilters() === 0) {
      const novas = filtradas.filter((v) => v.nova_hoje);
      const antigas = filtradas.filter((v) => !v.nova_hoje);
      let html = "";
      if (novas.length) {
        html += renderGrupos(novas, true, 1);
      } else {
        html += `<p class="subtitle">Nenhuma vaga nova hoje — as oportunidades abaixo continuam abertas.</p>`;
      }
      if (antigas.length) {
        const startIdx = groupByInst(novas).length + 1;
        html += `<h2 class="section-sep">📌 ANTERIORES AINDA ABERTAS (${antigas.length})</h2>`;
        html += renderGrupos(antigas, false, startIdx);
      }
      container.innerHTML = html;
    } else {
      container.innerHTML = renderGrupos(filtradas, true, 1);
    }

    const fontesOk = (m.fontes || [])
      .filter((f) => f.aprovadas > 0)
      .map((f) => `${esc(f.nome)} (${f.aprovadas})`)
      .join(" · ");
    $("page-footer").innerHTML = `Atualizado: ${esc(m.atualizado_br || "")}${
      fontesOk ? `<br>Fontes: ${fontesOk}` : ""
    }`;

    renderCompareBar();
  }

  // --- Eventos ---
  function bindEvents() {
    $("theme-btn").addEventListener("click", cycleTheme);

    $("filters-toggle").addEventListener("click", () => {
      state.filtersOpen = !state.filtersOpen;
      $("filters-panel").hidden = !state.filtersOpen;
      $("filters-toggle").setAttribute("aria-expanded", String(state.filtersOpen));
      updateFilterBadge();
    });

    document.querySelectorAll(".tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.tab = btn.dataset.tab;
        render();
      });
    });

    $("search-input").addEventListener("input", (e) => {
      state.search = e.target.value;
      render();
    });

    document.querySelectorAll("#destaque-chips .chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.destaque = btn.dataset.destaque;
        render();
      });
    });

    $("area-select").addEventListener("change", (e) => {
      state.area = e.target.value;
      render();
    });

    $("geo-select").addEventListener("change", (e) => {
      state.geo = e.target.value;
      render();
    });

    $("natureza-select").addEventListener("change", (e) => {
      state.natureza = e.target.value;
      render();
    });

    $("sort-select").addEventListener("change", (e) => {
      state.sort = e.target.value;
      render();
    });

    $("clear-filters").addEventListener("click", () => {
      state.search = "";
      state.destaque = "todos";
      state.area = "todas";
      state.geo = "todos";
      state.natureza = "todos";
      state.sort = "nota";
      $("search-input").value = "";
      $("area-select").value = "todas";
      $("geo-select").value = "todos";
      $("natureza-select").value = "todos";
      $("sort-select").value = "nota";
      render();
    });

    $("list-container").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-action]");
      if (!btn) return;
      const action = btn.dataset.action;
      const id = btn.dataset.id;

      if (action === "fav") {
        const nextFav = !state.favorites.has(id);
        setItemPref(id, { fav: nextFav });
        showToast(nextFav ? "Salva nos favoritos ★" : "Removida dos favoritos");
        render();
      } else if (action === "discard") {
        const nextDisc = !state.discarded.has(id);
        setItemPref(id, { disc: nextDisc });
        if (nextDisc) state.compare = state.compare.filter((x) => x !== id);
        showToast(nextDisc ? "Vaga descartada" : "Vaga restaurada");
        render();
      } else if (action === "details") {
        if (state.expandedDetails.has(id)) state.expandedDetails.delete(id);
        else state.expandedDetails.add(id);
        render();
      } else if (action === "compare") {
        if (state.compare.includes(id)) {
          state.compare = state.compare.filter((x) => x !== id);
        } else if (state.compare.length >= MAX_COMPARE) {
          showToast(`Máximo de ${MAX_COMPARE} vagas para comparar`);
        } else {
          state.compare.push(id);
        }
        render();
      }
    });

    $("compare-open").addEventListener("click", openCompareModal);
    $("compare-clear").addEventListener("click", () => {
      state.compare = [];
      render();
    });
    $("compare-close").addEventListener("click", () => {
      $("compare-modal").hidden = true;
    });
    $("compare-modal").addEventListener("click", (e) => {
      if (e.target === $("compare-modal")) $("compare-modal").hidden = true;
    });

    $("sync-btn").addEventListener("click", () => {
      renderSyncModal();
      $("sync-modal").hidden = false;
    });
    $("sync-close").addEventListener("click", () => {
      $("sync-modal").hidden = true;
    });
    $("sync-modal").addEventListener("click", (e) => {
      if (e.target === $("sync-modal")) $("sync-modal").hidden = true;
    });

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && state.sync.token && state.sync.gistId) {
        syncWithGist({ pushIfLocalNewer: false, silent: true });
      }
    });
  }

  async function init() {
    loadPrefs();
    loadSyncConfig();
    const pairedNow = consumePairingHash();
    updateSyncButton();
    applyTheme(localStorage.getItem(THEME_KEY) || "auto");
    bindEvents();

    try {
      const res = await fetch(`data/vagas.json?t=${Date.now()}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.meta = data.meta || {};
      state.vagas = Array.isArray(data.vagas) ? data.vagas : [];
      populateAreas();
      render();
      if (state.sync.token && state.sync.gistId) {
        syncWithGist({ pushIfLocalNewer: true, silent: !pairedNow });
      }
    } catch {
      $("page-subtitle").textContent = "Não foi possível carregar as vagas agora.";
      $("list-container").innerHTML =
        `<div class="empty-state">Verifique sua conexão e recarregue a página.</div>`;
    }
  }

  init();
})();
