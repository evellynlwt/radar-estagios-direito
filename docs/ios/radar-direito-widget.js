// Radar de Estágios em Direito — Widget Scriptable (iOS)
// Tema automático (Claro / Escuro) em tons de rosa • Baixíssimo consumo de bateria
// Otimizado para o tamanho Médio (penúltimo maior no iPhone) e Grande.
//
// Como usar:
// 1. Instale o app gratuito "Scriptable" na App Store.
// 2. Crie um novo script (+), cole este código e salve como "Radar Direito".
// 3. Adicione o widget do Scriptable (tamanho Médio) na Tela de Início e escolha "Radar Direito".

const WIDGET_URL = "https://evellynlwt.github.io/radar-estagios-direito/data/widget.json";
const SITE_URL = "https://evellynlwt.github.io/radar-estagios-direito/";
const CACHE_FILE = "radar-direito-widget-cache.json";

// Paleta dinâmica em tons de rosa (adapta automaticamente ao modo do iPhone)
const dyn = (lightHex, darkHex) => Color.dynamic(new Color(lightHex), new Color(darkHex));

const THEME = {
  gradTop: dyn("#FFF6F9", "#24101A"),
  gradBottom: dyn("#FDE8F0", "#170A11"),
  cardBg: dyn("#FFFFFFD8", "#2E1622D0"),
  cardBorder: dyn("#F3CFD9", "#4F283C"),
  title: dyn("#361321", "#FCEAF1"),
  sub: dyn("#734B5C", "#CFA7B7"),
  accent: dyn("#BE185D", "#F472B6"),
  accentText: dyn("#FFFFFF", "#240C18"),
  scoreBg: dyn("#FAD6E4", "#4D2238"),
  scoreText: dyn("#9D174D", "#FBCFE8"),
  newBg: dyn("#BE185D", "#F472B6"),
  newText: dyn("#FFFFFF", "#240C18"),
  muted: dyn("#8F6B7A", "#A87E90"),
  pubBg: dyn("#E3EFFD", "#1E3252"),
  pubText: dyn("#1E4E8C", "#9EC5FE"),
};

async function carregarDados() {
  const fm = FileManager.local();
  const cachePath = fm.joinPath(fm.documentsDirectory(), CACHE_FILE);

  try {
    const req = new Request(WIDGET_URL);
    req.timeoutInterval = 12;
    const data = await req.loadJSON();
    if (data && Array.isArray(data.top_vagas)) {
      fm.writeString(cachePath, JSON.stringify(data));
      return { data, offline: false };
    }
  } catch (err) {
    // Fallback silencioso para cache local
  }

  if (fm.fileExists(cachePath)) {
    try {
      const cached = JSON.parse(fm.readString(cachePath));
      return { data: cached, offline: true };
    } catch (err) {}
  }

  return {
    data: {
      atualizado_br: "offline",
      site_url: SITE_URL,
      total_ativas: 0,
      novas_hoje: 0,
      total_poa: 0,
      total_remoto: 0,
      top_vagas: [],
    },
    offline: true,
  };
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
  if (!txt) return "A confirmar";
  return truncar(String(txt).replace(/\s*\(.*?\)/g, "").trim(), 22);
}

function adicionarLinhaVaga(container, vaga, modoGrande) {
  const row = container.addStack();
  row.layoutHorizontally();
  row.centerAlignContent();
  row.backgroundColor = THEME.cardBg;
  row.cornerRadius = 11;
  row.borderColor = THEME.cardBorder;
  row.borderWidth = 0.5;
  row.setPadding(modoGrande ? 7 : 5, 9, modoGrande ? 7 : 5, 8);
  row.url = vaga.url || SITE_URL;

  const left = row.addStack();
  left.layoutVertically();
  left.spacing = 1.5;

  const topLine = left.addStack();
  topLine.layoutHorizontally();
  topLine.centerAlignContent();
  topLine.spacing = 4;

  if (vaga.nova) {
    const newBadge = topLine.addStack();
    newBadge.backgroundColor = THEME.newBg;
    newBadge.cornerRadius = 4;
    newBadge.setPadding(1, 4, 1, 4);
    const nt = newBadge.addText("NOVA");
    nt.font = Font.boldSystemFont(7.5);
    nt.textColor = THEME.newText;
  }

  if (vaga.natureza === "Pública") {
    const pBadge = topLine.addStack();
    pBadge.backgroundColor = THEME.pubBg;
    pBadge.cornerRadius = 4;
    pBadge.setPadding(1, 4, 1, 4);
    const pt = pBadge.addText("PÚBLICA");
    pt.font = Font.boldSystemFont(7.5);
    pt.textColor = THEME.pubText;
  }

  const instTxt = topLine.addText(truncar(vaga.instituicao, modoGrande ? 30 : 25));
  instTxt.font = Font.semiboldSystemFont(modoGrande ? 12 : 11);
  instTxt.textColor = THEME.title;
  instTxt.lineLimit = 1;

  const subParts = [];
  if (modoGrande) {
    subParts.push(truncar(vaga.titulo, 38));
    const sub1 = left.addText(subParts[0]);
    sub1.font = Font.regularSystemFont(10);
    sub1.textColor = THEME.sub;
    sub1.lineLimit = 1;

    const metaTxt = left.addText(
      `${vaga.modalidade} • ${formatarBolsaCurta(vaga.bolsa)} • ${vaga.prazo || "Aberta"}`
    );
    metaTxt.font = Font.mediumSystemFont(9);
    metaTxt.textColor = THEME.muted;
    metaTxt.lineLimit = 1;
  } else {
    const sub = left.addText(`${vaga.modalidade} • ${formatarBolsaCurta(vaga.bolsa)}`);
    sub.font = Font.regularSystemFont(9.5);
    sub.textColor = THEME.sub;
    sub.lineLimit = 1;
  }

  row.addSpacer();

  const scoreBox = row.addStack();
  scoreBox.backgroundColor = THEME.scoreBg;
  scoreBox.cornerRadius = 8;
  scoreBox.setPadding(4, 7, 4, 7);
  scoreBox.layoutVertically();
  scoreBox.centerAlignContent();

  const scoreVal = scoreBox.addText(`${Number(vaga.nota || 0).toFixed(1)}`);
  scoreVal.font = Font.boldSystemFont(modoGrande ? 12.5 : 11.5);
  scoreVal.textColor = THEME.scoreText;

  if (modoGrande) {
    const den = scoreBox.addText("/10");
    den.font = Font.semiboldSystemFont(7.5);
    den.textColor = THEME.scoreText;
    den.textOpacity = 0.75;
  }
}

async function montarWidget() {
  const { data, offline } = await carregarDados();
  const family = config.widgetFamily || "medium";

  const w = new ListWidget();
  w.backgroundGradient = criarGradiente();
  w.url = data.site_url || SITE_URL;

  // Atualiza em janelas controladas pelo iOS (mínimo 4h) para economizar bateria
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
      data.novas_hoje > 0 ? `+${data.novas_hoje} novas hoje` : `${data.total_ativas} ativas`
    );
    pt.font = Font.boldSystemFont(9.5);
    pt.textColor = THEME.newText;

    w.addSpacer();
    const top1 = data.top_vagas[0];
    if (top1) {
      const iTxt = w.addText(truncar(top1.instituicao, 22));
      iTxt.font = Font.semiboldSystemFont(11.5);
      iTxt.textColor = THEME.title;
      iTxt.lineLimit = 2;

      const sTxt = w.addText(`${top1.modalidade} • ${Number(top1.nota).toFixed(1)}/10`);
      sTxt.font = Font.boldSystemFont(10);
      sTxt.textColor = THEME.accent;
    } else {
      const empty = w.addText("Sem vagas no cache");
      empty.font = Font.regularSystemFont(10);
      empty.textColor = THEME.sub;
    }
    return w;
  }

  const isLarge = family === "large";
  w.setPadding(isLarge ? 14 : 11, 13, isLarge ? 12 : 10, 13);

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

  const title = titleRow.addText("Radar Direito");
  title.font = Font.boldSystemFont(isLarge ? 15 : 13.5);
  title.textColor = THEME.title;

  header.addSpacer();

  const newPill = header.addStack();
  newPill.backgroundColor = THEME.newBg;
  newPill.cornerRadius = 999;
  newPill.setPadding(3, 8, 3, 8);
  const npTxt = newPill.addText(
    data.novas_hoje > 0 ? `+${data.novas_hoje} novas` : `${data.total_ativas} ativas`
  );
  npTxt.font = Font.boldSystemFont(9.5);
  npTxt.textColor = THEME.newText;

  if (isLarge) {
    w.addSpacer(4);
    const stats = w.addText(
      `POA: ${data.total_poa}  •  100% Remoto: ${data.total_remoto}  •  Total: ${data.total_ativas}`
    );
    stats.font = Font.mediumSystemFont(10);
    stats.textColor = THEME.sub;
  }

  w.addSpacer(isLarge ? 9 : 7);

  // Lista de vagas
  const limit = isLarge ? 5 : 3;
  const vagas = (data.top_vagas || []).slice(0, limit);

  if (vagas.length === 0) {
    const empty = w.addText("Abra o app ou verifique a conexão para carregar as vagas de hoje.");
    empty.font = Font.regularSystemFont(11);
    empty.textColor = THEME.sub;
  } else {
    const listStack = w.addStack();
    listStack.layoutVertically();
    listStack.spacing = isLarge ? 7 : 5;
    for (const v of vagas) {
      adicionarLinhaVaga(listStack, v, isLarge);
    }
  }

  w.addSpacer();

  // Rodapé
  const footer = w.addStack();
  footer.layoutHorizontally();
  footer.centerAlignContent();
  const upd = footer.addText(
    offline ? "Offline (cache local)" : `Atualizado ${data.atualizado_br || ""}`
  );
  upd.font = Font.regularSystemFont(8.5);
  upd.textColor = THEME.muted;
  footer.addSpacer();
  const cta = footer.addText("Abrir Radar ›");
  cta.font = Font.semiboldSystemFont(8.5);
  cta.textColor = THEME.accent;

  return w;
}

const widget = await montarWidget();
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  // Teste rápido dentro do app Scriptable (tamanho médio = penúltimo maior no iPhone)
  await widget.presentMedium();
}
Script.complete();
