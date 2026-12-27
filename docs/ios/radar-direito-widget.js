// Radar de Estágios em Direito — Widget Rosa & Lista Rolável (Scriptable iOS)
// Tema automático (Claro / Escuro) em tons de rosa • Baixíssimo consumo de bateria
//
// Recursos:
// - Na Tela de Início (Widget Médio = penúltimo maior no iPhone, ou Grande):
//   * Empresas agrupadas em 1 linha com contagem (ex.: "5 vagas"), sem repetir a mesma empresa.
//   * Apenas dados confirmados nos anúncios/editais (sem estimativas nem selos Fato/Est.).
//   * Destaques para ★ Direito Penal (PENAL), ★ Empresas Grandes (GRANDE) e Lado Trabalhista confirmado.
//   * Suporta Parâmetro no "Editar Widget" para Conjunto Inteligente (Smart Stack):
//     digite 1, 2, 3, 4 ou 5 para deslizar entre páginas na Tela de Início,
//     ou digite "penal", "grandes" ou "remoto" para filtrar!
// - No app Scriptable (ao abrir o script ou tocar em "Ver todas ↕" / empresa agrupada):
//   * Lista vertical rolável (UITable) em tons de rosa, agrupada por empresa,
//     para deslizar para cima e para baixo por TODAS as vagas ativas com ficha completa!

const WIDGET_URL = "https://evellynlwt.github.io/radar-estagios-direito/data/widget.json";
const VAGAS_URL = "https://evellynlwt.github.io/radar-estagios-direito/data/vagas.json";
const SITE_URL = "https://evellynlwt.github.io/radar-estagios-direito/";
const CACHE_WIDGET = "radar-direito-widget-cache.json";
const CACHE_VAGAS = "radar-direito-vagas-cache.json";
const RUN_SCRIPT_URL = "scriptable:///run/Radar%20Direito";

// Paleta dinâmica em tons de rosa (adapta automaticamente ao modo Claro/Escuro do iPhone)
const dyn = (lightHex, darkHex) => Color.dynamic(new Color(lightHex), new Color(darkHex));

const THEME = {
  gradTop: dyn("#FFF6F9", "#24101A"),
  gradBottom: dyn("#FDE8F0", "#170A11"),
  bg: dyn("#FFF7FA", "#160D12"),
  cardBg: dyn("#FFFFFFDD", "#2A1520DC"),
  groupBg: dyn("#FCEAF2", "#321725"),
  cardBorder: dyn("#F3CFD9", "#4F283C"),
  title: dyn("#361321", "#FCEAF1"),
  sub: dyn("#734B5C", "#CFA7B7"),
  accent: dyn("#BE185D", "#F472B6"),
  accentText: dyn("#FFFFFF", "#240C18"),
  scoreBg: dyn("#FAD6E4", "#4D2238"),
  scoreText: dyn("#9D174D", "#FBCFE8"),
  newBg: dyn("#BE185D", "#F472B6"),
  newText: dyn("#FFFFFF", "#240C18"),
  penalBg: dyn("#BE123C", "#FB7185"),
  penalText: dyn("#FFFFFF", "#290913"),
  grandeBg: dyn("#832968", "#D896C8"),
  grandeText: dyn("#FFFFFF", "#230D1E"),
  pubBg: dyn("#E3EFFD", "#1E3252"),
  pubText: dyn("#1E4E8C", "#9EC5FE"),
  muted: dyn("#8F6B7A", "#A87E90"),
  headerBg: dyn("#FCE8F0", "#2A1520"),
  chipBg: dyn("#FFFFFF", "#22121B"),
  chipActiveBg: dyn("#BE185D", "#F472B6"),
  chipActiveText: dyn("#FFFFFF", "#240C18"),
};

async function carregarJSON(url, cacheName, validator) {
  const fm = FileManager.local();
  const cachePath = fm.joinPath(fm.documentsDirectory(), cacheName);

  try {
    const req = new Request(url);
    req.timeoutInterval = 14;
    const data = await req.loadJSON();
    if (validator(data)) {
      fm.writeString(cachePath, JSON.stringify(data));
      return { data, offline: false };
    }
  } catch (err) {}

  if (fm.fileExists(cachePath)) {
    try {
      const cached = JSON.parse(fm.readString(cachePath));
      if (validator(cached)) return { data: cached, offline: true };
    } catch (err) {}
  }

  return { data: null, offline: true };
}

function criarGradiente() {
  const grad = new LinearGradient();
  grad.colors = [THEME.gradTop, THEME.gradBottom];
  grad.locations = [0, 1];
  grad.startPoint = new Point(0, 0);
  grad.endPoint = new Point(1, 1);
  return grad;
}

function truncar(txt, maxLen) {
  const s = String(txt || "").trim();
  if (s.length <= maxLen) return s;
  return s.slice(0, maxLen - 1) + "…";
}

function formatarBolsaCurta(txt) {
  if (!txt) return "";
  const s = String(txt).trim();
  if (s.toLowerCase().includes("tabela oficial")) return "Tabela oficial";
  return truncar(s.replace(/\s*\(.*?\)/g, "").trim(), 20);
}

function adicionarBadge(stack, texto, bgColor, textColor) {
  const b = stack.addStack();
  b.backgroundColor = bgColor;
  b.cornerRadius = 4;
  b.setPadding(1, 4, 1, 4);
  const t = b.addText(texto);
  t.font = Font.boldSystemFont(7);
  t.textColor = textColor;
}

function adicionarLinhaVagaWidget(container, vaga, modoGrande) {
  const qtd = Number(vaga.qtd_vagas || 1);
  const row = container.addStack();
  row.layoutHorizontally();
  row.centerAlignContent();
  row.backgroundColor = THEME.cardBg;
  row.cornerRadius = 11;
  row.borderColor = THEME.cardBorder;
  row.borderWidth = 0.5;
  row.setPadding(modoGrande ? 7 : 5, 9, modoGrande ? 7 : 5, 8);
  row.url = qtd > 1 ? RUN_SCRIPT_URL : (vaga.url || SITE_URL);

  const left = row.addStack();
  left.layoutVertically();
  left.spacing = 1.5;

  const topLine = left.addStack();
  topLine.layoutHorizontally();
  topLine.centerAlignContent();
  topLine.spacing = 3.5;

  if (vaga.destaque_penal) {
    adicionarBadge(topLine, "PENAL", THEME.penalBg, THEME.penalText);
  }
  if (vaga.destaque_empresa_grande) {
    adicionarBadge(topLine, "GRANDE", THEME.grandeBg, THEME.grandeText);
  }
  if (!vaga.destaque_penal && !vaga.destaque_empresa_grande && vaga.nova) {
    adicionarBadge(topLine, "NOVA", THEME.newBg, THEME.newText);
  }
  if (vaga.natureza === "Pública" && !vaga.destaque_penal) {
    adicionarBadge(topLine, "PÚBLICA", THEME.pubBg, THEME.pubText);
  }

  const instTxt = topLine.addText(truncar(vaga.instituicao, modoGrande ? 24 : (qtd > 1 ? 18 : 21)));
  instTxt.font = Font.semiboldSystemFont(modoGrande ? 11.5 : 10.5);
  instTxt.textColor = THEME.title;
  instTxt.lineLimit = 1;

  if (qtd > 1) {
    adicionarBadge(topLine, `${qtd} vagas`, THEME.scoreBg, THEME.scoreText);
  }

  const bolsaCurta = formatarBolsaCurta(vaga.bolsa);

  if (modoGrande) {
    if (vaga.titulo) {
      const sub1 = left.addText(truncar(vaga.titulo, 40));
      sub1.font = Font.regularSystemFont(10);
      sub1.textColor = THEME.sub;
      sub1.lineLimit = 1;
    }

    const metaPartes = [vaga.modalidade, vaga.lado_trabalhista, bolsaCurta, vaga.prazo].filter(Boolean);
    if (metaPartes.length) {
      const metaTxt = left.addText(metaPartes.join(" • "));
      metaTxt.font = Font.mediumSystemFont(8.8);
      metaTxt.textColor = THEME.muted;
      metaTxt.lineLimit = 1;
    }
  } else {
    const subPartes = [vaga.modalidade, vaga.lado_trabalhista, bolsaCurta].filter(Boolean);
    if (subPartes.length) {
      const sub = left.addText(subPartes.join(" • "));
      sub.font = Font.regularSystemFont(9.2);
      sub.textColor = THEME.sub;
      sub.lineLimit = 1;
    }
  }

  row.addSpacer();

  const scoreBox = row.addStack();
  scoreBox.backgroundColor = THEME.scoreBg;
  scoreBox.cornerRadius = 8;
  scoreBox.setPadding(4, 7, 4, 7);
  scoreBox.layoutVertically();
  scoreBox.centerAlignContent();

  const scoreVal = scoreBox.addText(`${Number(vaga.nota || 0).toFixed(1)}`);
  scoreVal.font = Font.boldSystemFont(modoGrande ? 12 : 11);
  scoreVal.textColor = THEME.scoreText;

  if (modoGrande) {
    const den = scoreBox.addText("/10");
    den.font = Font.semiboldSystemFont(7.5);
    den.textColor = THEME.scoreText;
    den.textOpacity = 0.75;
  }
}

async function montarWidget() {
  const { data: loaded, offline } = await carregarJSON(
    WIDGET_URL,
    CACHE_WIDGET,
    (d) => d && Array.isArray(d.top_vagas)
  );
  const data = loaded || {
    atualizado_br: "offline",
    site_url: SITE_URL,
    total_ativas: 0,
    total_instituicoes: 0,
    novas_hoje: 0,
    total_poa: 0,
    total_remoto: 0,
    total_penal: 0,
    total_empresas_grandes: 0,
    top_vagas: [],
  };

  const family = config.widgetFamily || "medium";
  const isLarge = family === "large";
  const limit = isLarge ? 5 : 3;

  // Parâmetro opcional para Smart Stack (deslizar na Tela de Início):
  // "1", "2", "3"... -> página; "penal" / "grandes" / "remoto" -> filtro
  const param = String(args.widgetParameter || "").trim().toLowerCase();
  let pool = [...(data.top_vagas || [])];
  let tagParam = "";

  if (param === "penal") {
    pool = pool.filter((v) => v.destaque_penal);
    tagParam = " • Penal";
  } else if (param === "grandes" || param === "grande") {
    pool = pool.filter((v) => v.destaque_empresa_grande);
    tagParam = " • Grandes";
  } else if (param === "remoto") {
    pool = pool.filter((v) => String(v.modalidade || "").toLowerCase().includes("remoto"));
    tagParam = " • Remoto";
  } else if (/^[1-9]$/.test(param)) {
    const page = parseInt(param, 10);
    const offset = (page - 1) * limit;
    if (offset < pool.length) {
      pool = pool.slice(offset, offset + limit);
      if (page > 1) tagParam = ` • Pág. ${page}`;
    } else {
      pool = pool.slice(0, limit);
    }
  }

  const w = new ListWidget();
  w.backgroundGradient = criarGradiente();
  // Tocar fora das linhas abre a lista rolável dentro do Scriptable!
  w.url = RUN_SCRIPT_URL;
  w.refreshAfterDate = new Date(Date.now() + 4 * 60 * 60 * 1000);

  if (family === "small") {
    w.setPadding(12, 12, 12, 12);
    const hdr = w.addStack();
    hdr.layoutHorizontally();
    hdr.centerAlignContent();
    const dot = hdr.addText("● ");
    dot.font = Font.boldSystemFont(10);
    dot.textColor = THEME.accent;
    const t = hdr.addText("Radar Direito");
    t.font = Font.boldSystemFont(11.5);
    t.textColor = THEME.title;

    w.addSpacer(6);
    const pill = w.addStack();
    pill.backgroundColor = THEME.newBg;
    pill.cornerRadius = 999;
    pill.setPadding(2, 8, 2, 8);
    const pt = pill.addText(
      data.novas_hoje > 0 ? `+${data.novas_hoje} novas` : `${data.total_ativas} ativas`
    );
    pt.font = Font.boldSystemFont(9.5);
    pt.textColor = THEME.newText;

    w.addSpacer();
    const top1 = pool[0];
    if (top1) {
      if (top1.destaque_penal) adicionarBadge(w, "★ PENAL", THEME.penalBg, THEME.penalText);
      const qtd1 = Number(top1.qtd_vagas || 1);
      const iTxt = w.addText(`${truncar(top1.instituicao, qtd1 > 1 ? 18 : 22)}${qtd1 > 1 ? ` (${qtd1})` : ""}`);
      iTxt.font = Font.semiboldSystemFont(11);
      iTxt.textColor = THEME.title;
      iTxt.lineLimit = 2;

      const sPartes = [top1.modalidade, `${Number(top1.nota).toFixed(1)}/10`].filter(Boolean);
      const sTxt = w.addText(sPartes.join(" • "));
      sTxt.font = Font.boldSystemFont(9.5);
      sTxt.textColor = THEME.accent;
    } else {
      const empty = w.addText("Sem vagas no filtro");
      empty.font = Font.regularSystemFont(10);
      empty.textColor = THEME.sub;
    }
    return w;
  }

  w.setPadding(isLarge ? 13 : 10, 13, isLarge ? 11 : 9, 13);

  // Cabeçalho
  const header = w.addStack();
  header.layoutHorizontally();
  header.centerAlignContent();

  const titleRow = header.addStack();
  titleRow.layoutHorizontally();
  titleRow.centerAlignContent();
  titleRow.spacing = 4;

  const dot = titleRow.addText("●");
  dot.font = Font.boldSystemFont(10);
  dot.textColor = THEME.accent;

  const title = titleRow.addText(`Radar Direito${tagParam}`);
  title.font = Font.boldSystemFont(isLarge ? 14.5 : 13);
  title.textColor = THEME.title;

  header.addSpacer();

  const newPill = header.addStack();
  newPill.backgroundColor = THEME.newBg;
  newPill.cornerRadius = 999;
  newPill.setPadding(3, 8, 3, 8);
  const npTxt = newPill.addText(
    data.novas_hoje > 0 ? `+${data.novas_hoje} novas` : `${data.total_ativas} ativas`
  );
  npTxt.font = Font.boldSystemFont(9);
  npTxt.textColor = THEME.newText;

  if (isLarge) {
    w.addSpacer(3);
    const stats = w.addText(
      `POA: ${data.total_poa} • Remoto: ${data.total_remoto} • ★ Penal: ${data.total_penal || 0} • ★ Grandes: ${data.total_empresas_grandes || 0}`
    );
    stats.font = Font.mediumSystemFont(9.5);
    stats.textColor = THEME.sub;
  }

  w.addSpacer(isLarge ? 8 : 6);

  const vagas = pool.slice(0, limit);
  if (vagas.length === 0) {
    const empty = w.addText("Nenhuma vaga para este filtro hoje. Toque para ver todas.");
    empty.font = Font.regularSystemFont(10.5);
    empty.textColor = THEME.sub;
  } else {
    const listStack = w.addStack();
    listStack.layoutVertically();
    listStack.spacing = isLarge ? 6 : 5;
    for (const v of vagas) {
      adicionarLinhaVagaWidget(listStack, v, isLarge);
    }
  }

  w.addSpacer();

  const footer = w.addStack();
  footer.layoutHorizontally();
  footer.centerAlignContent();
  const upd = footer.addText(
    offline ? "Offline (cache local)" : `Atualizado ${data.atualizado_br || ""}`
  );
  upd.font = Font.regularSystemFont(8.5);
  upd.textColor = THEME.muted;
  footer.addSpacer();
  const cta = footer.addText("Ver todas ↕");
  cta.font = Font.semiboldSystemFont(8.5);
  cta.textColor = THEME.accent;

  return w;
}

// =========================================================================
// Lista Vertical Rolável dentro do app Scriptable (UITable agrupada)
// =========================================================================
async function abrirListaRolavel() {
  const { data: loaded, offline } = await carregarJSON(
    VAGAS_URL,
    CACHE_VAGAS,
    (d) => d && Array.isArray(d.vagas)
  );

  if (!loaded || !Array.isArray(loaded.vagas)) {
    const a = new Alert();
    a.title = "Radar Direito";
    a.message = "Não foi possível carregar as vagas agora. Verifique sua conexão e tente novamente.";
    a.addAction("Abrir no Safari");
    a.addCancelAction("Fechar");
    const idx = await a.presentAlert();
    if (idx === 0) Safari.open(SITE_URL);
    return;
  }

  const todas = loaded.vagas;
  const meta = loaded.meta || {};
  let filtro = "todas";

  const table = new UITable();
  table.showSeparators = false;
  table.backgroundColor = THEME.bg;

  function filtrar() {
    let base = todas;
    if (filtro === "penal") base = todas.filter((v) => v.destaque_penal);
    else if (filtro === "grandes") base = todas.filter((v) => v.destaque_empresa_grande);
    else if (filtro === "remoto") base = todas.filter((v) => v.modalidade === "Remoto");
    else if (filtro === "trabalhista") base = todas.filter((v) => Boolean(v.lado_trabalhista));

    return [...base].sort((a, b) => {
      const sa = (a.destaque_penal ? 2 : 0) + (a.destaque_empresa_grande ? 1 : 0);
      const sb = (b.destaque_penal ? 2 : 0) + (b.destaque_empresa_grande ? 1 : 0);
      if (sb !== sa) return sb - sa;
      return (b.score?.nota_geral || 0) - (a.score?.nota_geral || 0);
    });
  }

  function agruparEmpresas(lista) {
    const map = new Map();
    for (const v of lista) {
      const nome = v.instituicao?.nome || "Instituição";
      if (!map.has(nome)) map.set(nome, []);
      map.get(nome).push(v);
    }
    return [...map.entries()];
  }

  async function mostrarDetalhesVaga(v) {
    const sheet = new Alert();
    sheet.title = v.instituicao?.nome || "Vaga";
    const sc = v.score || {};
    const linhas = [v.titulo];

    const tags = [];
    if (v.destaque_penal) tags.push("★ Direito Penal");
    if (v.destaque_empresa_grande) tags.push("★ Empresa Grande");
    if (tags.length) linhas.push(tags.join(" • "));

    linhas.push("");
    linhas.push(`Nota geral: ${Number(sc.nota_geral || 0).toFixed(1)}/10`);
    if (sc.por_que) {
      if (sc.por_que.aprendizado) linhas.push(`• Aprendizado ${sc.aprendizado}/10: ${sc.por_que.aprendizado}`);
      if (sc.por_que.crescimento) linhas.push(`• Crescimento ${sc.crescimento}/10: ${sc.por_que.crescimento}`);
      if (sc.por_que.efetivacao) linhas.push(`• Efetivação ${sc.efetivacao}/10: ${sc.por_que.efetivacao}`);
    } else {
      linhas.push(`Aprend. ${sc.aprendizado} | Cresc. ${sc.crescimento} | Efetiv. ${sc.efetivacao}`);
    }
    linhas.push("");
    linhas.push(`Local: ${v.localizacao} (${v.modalidade})`);

    if (v.remuneracao?.texto) linhas.push(`Bolsa: ${v.remuneracao.texto}`);
    if (v.horario?.texto) linhas.push(`Jornada: ${v.horario.texto}`);
    if (v.prazo_label) linhas.push(`Prazo: ${v.prazo_label}`);
    if (v.lado_trabalhista?.lado) linhas.push(`Lado trabalhista: ${v.lado_trabalhista.lado}`);
    if (v.beneficios?.itens?.length) linhas.push(`Benefícios: ${v.beneficios.itens.join(", ")}`);

    const rep = v.reputacao || null;
    if (rep) {
      if (rep.glassdoor_nota) {
        linhas.push(`Glassdoor: ${Number(rep.glassdoor_nota).toFixed(1).replace(".", ",")}/5,0`);
      } else if (rep.glassdoor_resumo) {
        linhas.push(`Glassdoor: ${truncar(rep.glassdoor_resumo, 140)}`);
      } else if (rep.destaques_verificados?.length) {
        linhas.push(`Destaque: ${truncar(rep.destaques_verificados[0], 140)}`);
      } else if (rep.relatos_funcionarios?.length) {
        linhas.push(`Relato: ${truncar(rep.relatos_funcionarios[0].texto, 140)}`);
      }
    }

    const temGlassdoor = Boolean(rep && (rep.glassdoor_disponivel || rep.glassdoor_nota) && rep.glassdoor_url);

    sheet.message = linhas.join("\n");

    sheet.addAction("Ir para candidatura ↗");
    if (temGlassdoor) sheet.addAction("Ver avaliações (Glassdoor)");
    sheet.addAction("Abrir Radar completo (comparar)");
    sheet.addCancelAction("Voltar à lista");

    const choice = await sheet.presentSheet();
    if (choice === 0 && v.link_candidatura) {
      Safari.open(v.link_candidatura);
    } else if (temGlassdoor && choice === 1) {
      Safari.open(rep.glassdoor_url);
    } else if ((temGlassdoor && choice === 2) || (!temGlassdoor && choice === 1)) {
      Safari.open(SITE_URL);
    }
  }

  function formatarSubtituloVaga(v) {
    const partes = [v.modalidade];
    if (v.lado_trabalhista?.lado_curto) partes.push(v.lado_trabalhista.lado_curto);
    const bolsa = formatarBolsaCurta(v.remuneracao?.texto);
    if (bolsa) partes.push(bolsa);
    if (v.prazo_label) {
      partes.push(v.prazo_label.startsWith("Fluxo") ? "Fluxo contínuo" : `Prazo: ${v.prazo_label}`);
    }
    return partes.filter(Boolean).join(" • ");
  }

  function renderTabela() {
    table.removeAllRows();
    const totalEmpresas = new Set(todas.map((v) => v.instituicao?.nome || "Instituição")).size;

    // Cabeçalho
    const hRow = new UITableRow();
    hRow.isHeader = true;
    hRow.height = 68;
    hRow.backgroundColor = THEME.headerBg;
    const hCell = hRow.addText(
      `● Radar Direito (${todas.length} vagas • ${totalEmpresas} empresas)`,
      `${offline ? "Offline (cache)" : `Atualizado ${meta.atualizado_br || ""}`} • ★ Penal: ${meta.total_penal || 0} • ★ Grandes: ${meta.total_empresas_grandes || 0}`
    );
    hCell.titleFont = Font.boldSystemFont(15.5);
    hCell.subtitleFont = Font.mediumSystemFont(11.2);
    hCell.titleColor = THEME.title;
    hCell.subtitleColor = THEME.sub;
    table.addRow(hRow);

    // Barra de filtros rápidos
    const fRow = new UITableRow();
    fRow.height = 44;
    fRow.backgroundColor = THEME.bg;
    fRow.cellSpacing = 4;
    const btns = [
      ["todas", "Todas"],
      ["penal", "★ Penal"],
      ["grandes", "★ Grandes"],
      ["remoto", "Remoto"],
      ["trabalhista", "Trab."],
    ];
    for (const [key, label] of btns) {
      const btn = fRow.addButton(label);
      btn.centerAligned();
      btn.onTap = () => {
        filtro = key;
        renderTabela();
      };
    }
    table.addRow(fRow);

    const lista = filtrar();
    if (lista.length === 0) {
      const emptyRow = new UITableRow();
      emptyRow.height = 80;
      emptyRow.backgroundColor = THEME.bg;
      const ec = emptyRow.addText("Nenhuma vaga neste filtro hoje.", "Toque em 'Todas' acima para ver todas as oportunidades.");
      ec.titleColor = THEME.title;
      ec.subtitleColor = THEME.sub;
      table.addRow(emptyRow);
    } else {
      const grupos = agruparEmpresas(lista);
      for (const [nome, grp] of grupos) {
        if (grp.length === 1) {
          const v = grp[0];
          const row = new UITableRow();
          row.height = 72;
          row.backgroundColor = THEME.cardBg;
          row.dismissOnSelect = false;

          const tags = [];
          if (v.destaque_penal) tags.push("★ PENAL");
          if (v.destaque_empresa_grande) tags.push("★ GRANDE");
          if (v.nova_hoje && tags.length === 0) tags.push("NOVA");
          const prefix = tags.length ? `[${tags.join(" · ")}] ` : "";

          const mainCell = row.addText(
            `${prefix}${nome}`,
            `${truncar(v.titulo, 46)}\n${formatarSubtituloVaga(v)}`
          );
          mainCell.widthWeight = 82;
          mainCell.titleFont = Font.semiboldSystemFont(13.5);
          mainCell.subtitleFont = Font.regularSystemFont(11);
          mainCell.titleColor = v.destaque_penal ? THEME.penalBg : THEME.title;
          mainCell.subtitleColor = THEME.sub;

          const scoreCell = row.addText(`${Number(v.score?.nota_geral || 0).toFixed(1)}`, "/10");
          scoreCell.widthWeight = 18;
          scoreCell.rightAligned();
          scoreCell.titleFont = Font.boldSystemFont(15);
          scoreCell.subtitleFont = Font.mediumSystemFont(10);
          scoreCell.titleColor = THEME.accent;
          scoreCell.subtitleColor = THEME.muted;

          row.onSelect = () => mostrarDetalhesVaga(v);
          table.addRow(row);
        } else {
          const hasPenal = grp.some((x) => x.destaque_penal);
          const hasGrande = grp.some((x) => x.destaque_empresa_grande);
          const maxNota = Math.max(...grp.map((x) => Number(x.score?.nota_geral || 0)));

          const gTags = [];
          if (hasPenal) gTags.push("★ PENAL");
          if (hasGrande) gTags.push("★ GRANDE");
          const gPrefix = gTags.length ? `[${gTags.join(" · ")}] ` : "";

          const gRow = new UITableRow();
          gRow.height = 46;
          gRow.backgroundColor = THEME.groupBg;
          const gCell = gRow.addText(`${gPrefix}${nome} • ${grp.length} vagas`);
          gCell.widthWeight = 78;
          gCell.titleFont = Font.boldSystemFont(13.5);
          gCell.titleColor = hasPenal ? THEME.penalBg : THEME.title;

          const gScore = gRow.addText(`até ${maxNota.toFixed(1)}`, "/10");
          gScore.widthWeight = 22;
          gScore.rightAligned();
          gScore.titleFont = Font.boldSystemFont(13);
          gScore.subtitleFont = Font.mediumSystemFont(9.5);
          gScore.titleColor = THEME.accent;
          gScore.subtitleColor = THEME.muted;
          table.addRow(gRow);

          for (const v of grp) {
            const sRow = new UITableRow();
            sRow.height = 62;
            sRow.backgroundColor = THEME.cardBg;
            sRow.dismissOnSelect = false;

            const rTag = v.destaque_penal ? "★ " : "";
            const subCell = sRow.addText(
              `↳ ${rTag}${truncar(v.titulo, 44)}`,
              formatarSubtituloVaga(v)
            );
            subCell.widthWeight = 82;
            subCell.titleFont = Font.semiboldSystemFont(12.5);
            subCell.subtitleFont = Font.regularSystemFont(10.5);
            subCell.titleColor = v.destaque_penal ? THEME.penalBg : THEME.title;
            subCell.subtitleColor = THEME.sub;

            const scCell = sRow.addText(`${Number(v.score?.nota_geral || 0).toFixed(1)}`);
            scCell.widthWeight = 18;
            scCell.rightAligned();
            scCell.titleFont = Font.boldSystemFont(13.5);
            scCell.titleColor = THEME.accent;

            sRow.onSelect = () => mostrarDetalhesVaga(v);
            table.addRow(sRow);
          }
        }
      }
    }

    // Rodapé com atalhos úteis
    const footSite = new UITableRow();
    footSite.height = 50;
    footSite.backgroundColor = THEME.headerBg;
    footSite.dismissOnSelect = false;
    const fc = footSite.addText("Abrir painel web completo ↗", "Comparar lado a lado, favoritar e descartar vagas");
    fc.titleColor = THEME.accent;
    fc.subtitleColor = THEME.sub;
    fc.titleFont = Font.semiboldSystemFont(13);
    footSite.onSelect = () => Safari.open(SITE_URL);
    table.addRow(footSite);

    const footPreview = new UITableRow();
    footPreview.height = 46;
    footPreview.backgroundColor = THEME.bg;
    footPreview.dismissOnSelect = false;
    const fp = footPreview.addText("Ver prévia do Widget (tamanho Médio)", "Como o widget aparece na Tela de Início");
    fp.titleColor = THEME.title;
    fp.subtitleColor = THEME.muted;
    fp.titleFont = Font.mediumSystemFont(12.5);
    footPreview.onSelect = async () => {
      const w = await montarWidget();
      await w.presentMedium();
    };
    table.addRow(footPreview);

    table.reload();
  }

  renderTabela();
  await table.present(false);
}

if (config.runsInWidget) {
  const widget = await montarWidget();
  Script.setWidget(widget);
} else {
  await abrirListaRolavel();
}
Script.complete();
