#!/usr/bin/env python3
"""
Radar de Estágios em Direito (Porto Alegre + Remoto Brasil)
Coletor automatizado gratuito em Python 3.12 stdlib pura (zero dependências externas).

Critérios estritos:
  - Porto Alegre/RS: Presencial, Híbrido ou Remoto.
  - Região metropolitana e demais localidades: EXCLUSIVAMENTE Remoto.
  - Instituições públicas e privadas sem preferência.
  - Exibição limpa apenas de informações confirmadas nas fontes oficiais.
"""

from __future__ import annotations

import base64
import concurrent.futures
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUT_DIR = ROOT_DIR / "docs" / "data"
INSTITUICOES_PATH = DATA_DIR / "instituicoes.json"
VAGAS_OUT = OUT_DIR / "vagas.json"
WIDGET_OUT = OUT_DIR / "widget.json"
NOTA_OUT = OUT_DIR / "nota-diaria.txt"
NOTIF_OUT = OUT_DIR / "notificacao.txt"

SITE_URL = os.environ.get(
    "RADAR_SITE_URL", "https://evellynlwt.github.io/radar-estagios-direito/"
)

BRT = dt.timezone(dt.timedelta(hours=-3))
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

GUPY_CAREER_SUBDOMAINS = [
    # Grandes bancas POA & Remoto BR
    "soutocorrea",
    "silveiroadvogados",
    "tozzinifreire",
    "veirano",
    "machadomeyer",
    "mattosfilho",
    "pinheironeto",
    "demarest",
    "bmalaw",
    "lefosse",
    "lbca",
    "qca",
    "sicredi",
    "banrisul",
    "jusbrasil",
    "villelabrasilbank",
    "ativagr",
    "capemisa",
    # Grandes marcas / empresas (mídia, bebidas, varejo, bancos, RS)
    "gruporbs",
    "sejasbt",
    "gss",
    "cocacola",
    "solarcocacola",
    "koandina",
    "globo",
    "ambev",
    "lojasrenner",
    "renner",
    "grupoboticario",
    "vemproitau",
    "lojaspanvel",
    "hospitalmoinhos",
    "unimedpoa",
    "slcagricola",
    "zenvia",
    "ipiranga",
    "vivo",
    "localiza",
    "randoncorp",
    "mondelez",
    "weg",
    "vibra",
    "getnet",
    "stone",
]

GUPY_SEARCH_QUERIES = [
    "term=Est%C3%A1gio%20Direito&state=Rio%20Grande%20do%20Sul",
    "term=Estagi%C3%A1rio%20Direito&state=Rio%20Grande%20do%20Sul",
    "term=Est%C3%A1gio%20Jur%C3%ADdico&state=Rio%20Grande%20do%20Sul",
    "term=Estagi%C3%A1rio%20Jur%C3%ADdico&state=Rio%20Grande%20do%20Sul",
    "term=Est%C3%A1gio%20Direito%20Penal&state=Rio%20Grande%20do%20Sul",
    "term=Est%C3%A1gio%20Criminal&state=Rio%20Grande%20do%20Sul",
    "term=Est%C3%A1gio%20Direito&workplaceTypes[]=remote",
    "term=Direito&workplaceTypes[]=remote",
    "term=Jur%C3%ADdico&workplaceTypes[]=remote",
    "term=Est%C3%A1gio%20Jur%C3%ADdico&workplaceTypes[]=remote",
    "term=Estagi%C3%A1rio%20Jur%C3%ADdico&workplaceTypes[]=remote",
    "term=Direito%20Penal&workplaceTypes[]=remote",
    "term=Criminal&workplaceTypes[]=remote",
]

REMOTAR_SEARCHES = [
    ("direito", 3),
    ("juridico", 2),
    ("estagio", 2),
]

TERMOS_DIREITO = [
    "direito",
    "juridic",
    "advocac",
    "advogad",
    "contencioso",
    "consultivo jurid",
    "tributar",
    "trabalhist",
    "civel",
    "penal",
    "criminal",
    "societar",
    "compliance",
    "lgpd",
    "protecao de dados",
    "propriedade intelectual",
    "contratos",
    "defensoria",
    "promotoria",
    "juizado",
    "procuradoria",
    "tribunal",
    "legal",
    "m&a",
    "familia e sucessoes",
    "bancario",
    "recuperacao de credito",
    "securitario",
    "consumidor",
    "digital",
    "pi & digital",
    "onboarding",
]

TERMOS_DIREITO_FORTE = [
    "direito",
    "juridic",
    "advocac",
    "contencioso",
    "defensoria",
    "promotoria",
    "procuradoria",
    "ciencias juridicas",
    "tributar",
    "trabalhist",
    "civel",
    "penal",
    "societar",
    "compliance",
    "propriedade intelectual",
    "recuperacao de credito",
    "contratos",
]

TERMOS_OUTRAS_AREAS = [
    "engenharia",
    "tecnologia da informacao",
    "desenvolvedor",
    "software",
    "dados",
    "data ",
    "bi ",
    "esteticista",
    "enfermagem",
    "farmacia",
    "medicina",
    "auxiliar medico",
    "arquitetura",
    "musculacao",
    "educacao fisica",
    "psicologia",
    "pedagogia",
    "contabilidade",
    "contabil",
    "comunicacao",
    "marketing",
    "jornalismo",
    "publicidade",
    "rh ",
    "recursos humanos",
    "recrutamento",
    "setor de obras",
    "manutencao",
    "vendas",
    "comercial",
    "administracao",
    "design",
    "financeiro",
    "professor",
    "tutor",
    "docente",
    "coordenador curso",
]

TERMOS_NAO_ESTAGIO = [
    "advogado",
    "advogada",
    "analista",
    "assistente juridico",
    "assistente juridica",
    "auxiliar juridico",
    "professor",
    "professora",
    "docente",
    "coordenador",
    "coordenadora",
    "gerente",
    "diretor",
    "diretora",
    "jovem aprendiz",
    "aprendiz",
    "socio ",
    "trainee",
    "tutor",
    "paralegal pleno",
    "paralegal senior",
    "secretaria",
    "especialista",
]

TERMOS_ESTAGIO = [
    "estagio",
    "estagiario",
    "estagiaria",
    "estag ",
    "intern",
    "internship",
]

TERMOS_POS_RESIDENCIA = [
    "pos-graduacao",
    "pos graduacao",
    "pos-graduando",
    "pos graduando",
    "residencia juridica",
    "residente juridic",
    "mestrado",
    "doutorado",
    "especializacao em andamento",
    "bacharel em direito",
    "formado em direito",
    "graduado em direito",
    "ensino superior completo",
]

PRESENCIAL_EXIGIDO_PATTERNS = [
    r"\bpresencial\b",
    r"\bmodelo\s+h[ií]brido\b",
    r"\btrabalho\s+h[ií]brido\b",
    r"\bsistema\s+h[ií]brido\b",
    r"\b\d+\s*(?:x|vezes|dias)\s*(?:por\s+semana|na\s+semana|/sem)?\s*(?:presencial|no\s+escrit[oó]rio|em\s+escrit[oó]rio)\b",
    r"\bh[ií]brido\s+(?:em|na|no)\s+(?!porto\s+alegre)",
    r"\bresidir\s+(?:em|no|na)\s+(?!rio\s+grande\s+do\s+sul|rs\b|porto\s+alegre)",
    r"\bdisponibilidade\s+para\s+(?:atuar|comparecer|estar|ir)\s+(?:presencialmente|no\s+escrit[oó]rio|em\s+s[aã]o\s+paulo|no\s+rio|em\s+curitiba|em\s+belo\s+horizonte|em\s+bras[ií]lia|em\s+recife|em\s+salvador|em\s+fortaleza)",
]


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

def norm_text(val: str | None) -> str:
    if not val:
        return ""
    s = html.unescape(str(val))
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    text = re.sub(r"<\s*(br|p|div|li|h[1-6])\b[^>]*>", "\n", raw, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def extract_bullets(raw: str | None, max_items: int = 8) -> list[str]:
    if not raw:
        return []
    items = []
    li_matches = re.findall(r"<li[^>]*>(.*?)</li>", raw, flags=re.I | re.S)
    if li_matches:
        for m in li_matches:
            txt = strip_html(m).replace("\n", " ").strip(" ;•-–—")
            if 6 <= len(txt) <= 280:
                items.append(txt)
    else:
        plain = strip_html(raw)
        for ln in plain.splitlines():
            ln = re.sub(r"^[\s•\-*–—·✔️✅►▪]+", "", ln).strip(" ;")
            if 8 <= len(ln) <= 260:
                items.append(ln)
    seen = set()
    out = []
    for it in items:
        k = norm_text(it)
        if k not in seen:
            seen.add(k)
            out.append(it)
        if len(out) >= max_items:
            break
    return out


def http_get(url: str, timeout: int = 18, headers: dict[str, str] | None = None) -> tuple[int | None, str]:
    req_headers = {"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.5"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.status, raw.decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return None, ""


def extract_next_data(page_html: str) -> dict[str, Any] | None:
    m = re.search(
        r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        page_html,
        flags=re.S | re.I,
    )
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def decode_gupy_job_id(url: str | None) -> str | None:
    if not url:
        return None
    m = re.search(r"/jobs/(\d+)", url)
    if m:
        return m.group(1)
    m2 = re.search(r"/job/([A-Za-z0-9_\-=]+)", url)
    if m2:
        token = m2.group(1)
        pad = "=" * ((4 - len(token) % 4) % 4)
        try:
            decoded = base64.b64decode(token + pad).decode("utf-8", errors="ignore")
            data = json.loads(decoded)
            if "jobId" in data:
                return str(data["jobId"])
        except Exception:
            pass
    return None


def canonical_url(url: str | None) -> str:
    if not url:
        return ""
    parsed = urllib.parse.urlsplit(url.strip())
    drop_keys = {"jobboardsource", "origem", "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref"}
    if "=" in parsed.query:
        qs = [
            (k, v)
            for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() not in drop_keys
        ]
        query = urllib.parse.urlencode(qs)
    else:
        # Preserva tokens sem chave=valor (ex.: DPE-RS logincandidato.aspx?<token>)
        query = parsed.query
    path = re.sub(r"/{2,}", "/", parsed.path).rstrip("/")
    return urllib.parse.urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), path, query, ""))


def iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    s = str(raw).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    m2 = re.match(r"^(\d{2})/(\d{2})/(\d{4})", s)
    if m2:
        d, mo, y = m2.groups()
        return f"{y}-{mo}-{d}"
    return None


def fmt_date_br(iso: str | None) -> str:
    if not iso:
        return "Não informado"
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", iso)
    if not m:
        return iso
    y, mo, d = m.groups()
    return f"{d}/{mo}/{y}"


def fmt_brl(val: float | int) -> str:
    s = f"{float(val):,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def today_brt() -> dt.date:
    return dt.datetime.now(BRT).date()


def now_brt_iso() -> str:
    return dt.datetime.now(BRT).isoformat(timespec="seconds")


def now_brt_label() -> str:
    return dt.datetime.now(BRT).strftime("%d/%m/%Y às %H:%M (Brasília)")


def make_id(prefix: str, raw_key: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw_key).strip("-").lower()
    if len(clean) > 64:
        clean = hashlib.sha1(raw_key.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}:{clean}"


# ---------------------------------------------------------------------------
# Filtros estritos e regras de negócio
# ---------------------------------------------------------------------------

def is_porto_alegre(city: str | None, title: str = "", address: str = "") -> bool:
    c = norm_text(city)
    if c in {"porto alegre", "porto alegre - rs", "porto alegre/rs", "poa"} or "porto alegre" in c:
        return True
    t = norm_text(title)
    if not c and (re.search(r"\bpoa\b", t) or "porto alegre" in t or "porto alegre" in norm_text(address)):
        return True
    return False


def passa_criterio_geografico(
    modalidade: str,
    cidade: str | None,
    titulo: str = "",
    descricao: str = "",
    requisitos: str = "",
) -> bool:
    """
    Porto Alegre: Presencial, Híbrido ou Remoto.
    Qualquer outra cidade ou cidade não informada: EXCLUSIVAMENTE Remoto,
    sem exigência de presencialidade/hibridismo no texto.
    """
    mod = norm_text(modalidade)
    em_poa = is_porto_alegre(cidade, titulo)

    if em_poa:
        return mod in {"presencial", "hibrido", "remoto"}

    if mod != "remoto":
        return False

    # Bloqueio de falso-remoto: título/requisitos/descrição exigem presencial ou híbrido fora de POA
    texto_titulo = norm_text(titulo)
    if re.search(r"\b(presencial|hibrido)\b", texto_titulo):
        return False

    texto_verif = norm_text(f"{requisitos}\n{descricao[:1800]}")
    # Remove menções negativas comuns ("sem necessidade presencial", "não presencial", "100% remoto")
    texto_verif = re.sub(r"\b(nao\s+presencial|sem\s+(?:necessidade\s+de\s+)?presencial|100%\s+remoto|totalmente\s+remoto|remoto\s+ou\s+presencial|presencial,\s*hibrido\s+ou\s+remoto|desafio\s+em\s+grupo\s*-\s*remoto\s+ou\s+presencial|entrevista\s*(?:online|remota)\s*ou\s*presencial)\b", " ", texto_verif)

    # Se a descrição mencionar explicitamente que o modelo/regime de trabalho é híbrido ou presencial fora de POA
    for pat in PRESENCIAL_EXIGIDO_PATTERNS:
        if re.search(pat, texto_verif):
            return False

    # Se a vaga lista uma cidade/UF específica fora de POA/RS no título, só aceita se reforçar remoto
    cidade_ou_uf_fora = re.search(
        r"\b(?:sao paulo|barueri|campinas|curitiba|belo horizonte|rio de janeiro|recife|salvador|fortaleza|joao pessoa|brasilia|florianopolis|uberlandia|belem|vitoria|goiania|manaus)\b"
        r"|(?:[-/|]\s*(?:sp|rj|mg|pr|sc|df|ba|pe|ce|pb|go|es|pa|am|mt|ms|rn|al|se|ma|pi|to|ro|ac|rr|ap)\b)",
        texto_titulo,
    )
    if cidade_ou_uf_fora:
        if "remoto" not in texto_titulo and "home office" not in texto_titulo:
            return False

    # Bloqueia vaga rotulada como remota no agregador mas cujo corpo diz "time ... em São Paulo" sem confirmar home office/remoto
    m_corpo_cidade = re.search(
        r"\b(?:time|equipe|atuar|vaga|escritorio|unidade)\b[^.\n]{0,40}\bem\s+(?:sao paulo|barueri|campinas|curitiba|belo horizonte|rio de janeiro|recife|salvador|fortaleza|brasilia|florianopolis)\b",
        texto_verif,
    )
    if m_corpo_cidade and not re.search(r"\b(remoto|home office|trabalho a distancia|teletrabalho|anywhere office)\b", norm_text(f"{titulo}\n{descricao[:1800]}")):
        return False

    return True


def eh_estagio_direito(
    titulo: str,
    job_type: str | None = None,
    descricao: str = "",
    sector: str = "",
    requisitos: str = "",
) -> bool:
    t = norm_text(titulo)
    jt = norm_text(job_type)
    sec = norm_text(sector)
    d = norm_text(descricao[:1200])
    req_n = norm_text(requisitos)

    # Rejeita pós-graduação e residência jurídica (somente graduação)
    if jt == "residencia":
        return False
    titulo_ou_setor = f"{t} {sec}".strip()
    if any(w in titulo_ou_setor for w in TERMOS_POS_RESIDENCIA):
        return False
    req_pos_terms = [
        "pos-graduacao",
        "pos graduacao",
        "pos-graduando",
        "pos graduando",
        "residencia juridica",
        "residente juridic",
        "ensino superior completo",
        "superior completo",
        "bacharel em direito",
        "formado em direito",
        "graduado em direito",
    ]
    if req_n and any(w in req_n for w in req_pos_terms):
        return False

    # Rejeições imediatas por título não-estágio
    if jt and jt not in {"vacancy_type_internship", "estagio", "intern"}:
        if not any(w in t for w in ["estag", "intern"]):
            return False

    if any(w in t for w in TERMOS_NAO_ESTAGIO):
        # Evita rejeitar "Estágio para apoio ao Advogado" etc.
        if "estag" not in t:
            return False

    e_estagio = (
        jt in {"vacancy_type_internship", "estagio", "intern"}
        or any(w in t for w in TERMOS_ESTAGIO)
    )
    if not e_estagio:
        return False

    # Checa se é Direito/Jurídico
    tem_direito_forte = any(w in titulo_ou_setor for w in TERMOS_DIREITO_FORTE)
    tem_outra_area = any(w in titulo_ou_setor for w in TERMOS_OUTRAS_AREAS)

    if tem_outra_area and not tem_direito_forte:
        return False

    if tem_direito_forte:
        return True

    # Casos como "Estágio - Onboarding" ou "Estágio em Legal Strategy" ou "Estágio em Contratos"
    if any(w in titulo_ou_setor for w in ["legal", "lgpd", "bancario", "onboarding", "digital"]):
        if any(w in d for w in ["direito", "juridic", "oab", "legislacao", "processo judicial", "pecas processuais"]):
            return True

    return False


def extrair_valor_mensal_texto(texto: str) -> float | None:
    """Extrai o maior valor monetário plausível de bolsa-auxílio (R$ 600 a R$ 6.000)."""
    if not texto:
        return None
    clean = norm_text(texto)
    # Procura contexto próximo a bolsa/auxílio/remuneração
    matches = re.findall(
        r"(?:bolsa(?:-|\s+)?aux[ií]lio|bolsa(?:\s+est[aá]gio)?|remunera[cç][aã]o|valor)[^.\n]{0,45}?r\$\s*(\d{1,2}\.?\d{3}(?:,\d{2})?|\d{3,4}(?:,\d{2})?)",
        clean,
    )
    vals = []
    for m in matches:
        try:
            v = float(m.replace(".", "").replace(",", "."))
            if 500 <= v <= 6500:
                vals.append(v)
        except ValueError:
            pass
    return vals[0] if vals else None


def extrair_carga_horaria(texto: str) -> str | None:
    if not texto:
        return None
    t = norm_text(texto)
    m = re.search(r"(\d{2})\s*h(?:oras)?\s*(?:/|por\s+)?sem(?:ana|anais)?", t)
    if m:
        h = int(m.group(1))
        if 15 <= h <= 36:
            return f"{h}h semanais ({h // 5}h/dia)" if h % 5 == 0 else f"{h}h semanais"
    m2 = re.search(r"\b([456])\s*h(?:oras)?\s*(?:por\s+dia|diarias|/dia)\b", t)
    if m2:
        h = int(m2.group(1))
        return f"{h * 5}h semanais ({h}h/dia)"
    m3 = re.search(r"(\d{1,2}[:h]\d{0,2}\s*(?:as|a|-|ate)\s*\d{1,2}[:h]\d{0,2})", t)
    if m3 and len(m3.group(1)) <= 22:
        return m3.group(1).upper()
    return None


def extrair_semestre(texto: str) -> str | None:
    if not texto:
        return None
    t = norm_text(texto)
    m = re.search(r"(?:entre\s+(?:o\s+)?)?(\d{1,2})[º°o]?\s*(?:ao|a|e|ate|[-–])\s*(?:o\s+)?(\d{1,2})[º°o]?\s*(?:semestre|periodo|fase)", t)
    if m:
        return f"Direito do {m.group(1)}º ao {m.group(2)}º semestre"
    m2 = re.search(r"a\s+partir\s+do\s+(\d{1,2})[º°o]?\s*(?:semestre|periodo|fase)", t)
    if m2:
        return f"Direito a partir do {m2.group(1)}º semestre"
    m3 = re.search(r"cursando\s+direito[^.;\n]{0,40}(\d{1,2}[º°o]?\s*(?:semestre|periodo))", t)
    if m3:
        return f"Direito ({m3.group(1)})"
    return None


def extrair_beneficios_texto(texto: str) -> list[str]:
    if not texto:
        return []
    t = norm_text(texto)
    mapa = [
        ("VR/VA flexível (Caju)", r"\bcaju\b"),
        ("Vale-refeição (VR)", r"\b(vale[- ]?refeicao|\bvr\b)\b"),
        ("Vale-alimentação (VA)", r"\b(vale[- ]?alimentacao|\bva\b|auxilio[- ]?alimentacao)\b"),
        ("Auxílio-transporte / VT", r"\b(vale[- ]?transporte|auxilio[- ]?transporte|\bvt\b)\b"),
        ("Auxílio home office", r"\bauxilio[- ]?(home office|remoto|internet|escritorio)\b"),
        ("Ajuda de custo", r"\bajuda de custo\b"),
        ("Seguro de vida", r"\bseguro de vida\b"),
        ("Plano de saúde", r"\b(plano de saude|assistencia medica|unimed|bradesco saude)\b"),
        ("Plano odontológico", r"\b(plano odontologico|assistencia odontologica|odontoprev)\b"),
        ("Gympass / Wellhub", r"\b(gympass|wellhub|totalpass)\b"),
        ("Day off de aniversário", r"\bday[- ]?off\b"),
        ("Apoio psicológico / bem-estar", r"\b(moodar|zenklub|souto cuida|saude emocional|saude mental|psicolog)\b"),
        ("Recesso remunerado", r"\brecesso remunerado\b"),
        ("Treinamentos / academia interna", r"\b(universidade|treinamentos?|programa de acolhimento)\b"),
        ("Competições de arbitragem", r"\barbitragem\b"),
        ("Avaliação de desempenho / feedback", r"\b(avaliacao de desempenho|feedback)\b"),
        ("Possibilidade de efetivação", r"\b(efetivacao|possibilidade de contratacao)\b"),
        ("Equipamentos fornecidos", r"\b(notebook|equipamento)\b"),
    ]
    encontrados = []
    for label, pat in mapa:
        if re.search(pat, t):
            encontrados.append(label)
    return encontrados


EMPRESAS_GRANDES_TERMOS = [
    "grupo rbs", "gruporbs", "rbs",
    "coca-cola", "coca cola", "solar coca-cola", "coca-cola andina", "coca-cola femsa", "koandina",
    "sbt", "grupo silvio santos", "sejasbt",
    "globo", "lojas renner", "renner s.a", "ambev", "gerdau", "tramontina",
    "itau", "bradesco", "santander", "banco do brasil", "caixa economica", "nubank",
    "mercado livre", "grupo boticario", "boticario", "natura",
    "vivo", "telefonica brasil", "claro", "tim ",
    "petrobras", "vale ", "braskem", "ipiranga", "dell", "sap ",
    "nestle", "unilever", "pepsico", "heineken", "mondelez",
    "panvel", "zaffari", "unimed", "hospital moinhos", "slc agricola",
    "randoncorp", "empresas randon", "randon", "marcopolo", "weg",
    "localiza", "magalu", "magazine luiza", "ifood", "stone", "xp inc", "btg pactual",
    "capemisa", "sicredi", "banrisul", "vibra", "getnet", "agibank", "b3 ", "embraer", "raizen",
]


def eh_direito_penal(titulo: str, area: str = "", descricao: str = "", instituicao: str = "") -> bool:
    """
    Detecta atuação em Direito Penal/Criminal/Júri sem falsos positivos
    (ex.: editais cíveis da DPE-RS que apenas listam matérias padrão no rodapé).
    """
    t = norm_text(f"{titulo} {area}")
    pat_penal = r"\b(?:direito\s+penal|penal|criminal|juri|tribunal\s+do\s+juri|execucao\s+penal|processo\s+penal|inquerito\s+policial|audiencia\s+de\s+custodia|crimes?|delitos?)\b"
    if re.search(pat_penal, t):
        return True
    # Em órgãos públicos com texto padrão multiárea (DPE-RS), confiar apenas no título/unidade
    inst_n = norm_text(instituicao)
    if "defensoria" in inst_n or "ministerio publico" in inst_n or "tribunal de justica" in inst_n:
        return False
    d = norm_text(descricao[:1200])
    return bool(re.search(r"\b(?:direito\s+penal|advocacia\s+criminal|contencioso\s+criminal|defesa\s+criminal|execucao\s+penal|tribunal\s+do\s+juri|processos?\s+criminais|acoes?\s+penais)\b", d))


def detectar_lado_trabalhista(
    titulo: str,
    descricao: str = "",
    instituicao_nome: str = "",
    inst_curada: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """
    Identifica em vagas de Direito Trabalhista se a atuação é pelo Empregador (Reclamada),
    Empregado (Reclamante), Órgão Julgador ou Ambos, exclusivamente quando confirmado
    no texto da vaga ou pela natureza do órgão julgador. Caso contrário, retorna None.
    """
    t_all = norm_text(f"{titulo} {descricao}")
    eh_trab = bool(
        re.search(r"\b(?:trabalhist[ao]s?|direito\s+do\s+trabalho|clt|trt\d*|reclamatori[ao]s?|relacoes\s+sindicais|passivo\s+trabalhista|esocial)\b", norm_text(titulo))
        or re.search(r"\b(?:direito\s+do\s+trabalho|contencioso\s+trabalhista|consultivo\s+trabalhista|reclamatori[ao]s?\s+trabalhistas|trt\d*)\b", norm_text(descricao[:1500]))
    )
    if not eh_trab:
        return None

    # Órgão julgador
    inst_n = norm_text(instituicao_nome)
    if (inst_curada and inst_curada.get("atuacao_trabalhista") == "orgao_julgador") or "trt4" in inst_n or "justica do trabalho" in inst_n:
        return {
            "lado": "Órgão Julgador (Justiça do Trabalho)",
            "lado_curto": "Órgão Julgador",
            "evidencia": "Tribunal/órgão julgador — não atua por reclamante nem reclamada.",
        }

    pat_empregador = [
        r"\bdefesa\s+de\s+empresas\b",
        r"\breclamad[ao]s?\b",
        r"\bpassivo\s+trabalhista\b",
        r"\besocial\b",
        r"\brevisao\s+de\s+praticas\s+trabalhistas\b",
        r"\bclientes\s+empresariais\b",
        r"\bclientes?\s+corporativos?\b",
        r"\bassessoria\s+jur[ií]dica\s+a\s+empresas\b",
        r"\bempresas?\s+clientes?\b",
        r"\bdireito\s+empresarial\b",
        r"\bclientes\s+nacionais\s+e\s+multinacionais\b",
        r"\bconsultivo\s+trabalhista[^.\n]{0,30}empresas\b",
        r"\bcontencioso\s+trabalhista\s+empresarial\b",
        r"\bdepartamento\s+juridico[^.\n]{0,30}trabalhista\b",
        r"\bdefesa\s+patronal\b",
        r"\bsindicato\s+patronal\b",
        r"\bempregador(?:es)?\b",
    ]
    pat_empregado = [
        r"\breclamantes?\b",
        r"\bdefesa\s+d[eo]s?\s+trabalhador(?:es)?\b",
        r"\bdireitos?\s+d[eo]s?\s+trabalhador(?:es)?\b",
        r"\bsindicato\s+(?:laboral|profissional|dos\s+trabalhadores)\b",
        r"\brepresentacao\s+de\s+empregados\b",
        r"\batuacao\s+pelo\s+empregado\b",
        r"\bdefesa\s+dos\s+empregados\b",
        r"\bajuizamento\s+de\s+reclamatorias\b",
    ]

    tem_empregador = any(re.search(p, t_all) for p in pat_empregador)
    tem_empregado = any(re.search(p, t_all) for p in pat_empregado)

    if tem_empregador and tem_empregado:
        return {
            "lado": "Ambos / Misto (Empregador e Empregado)",
            "lado_curto": "Ambos / Misto",
            "evidencia": "Descrição menciona atuação tanto pelo polo patronal quanto pelo trabalhador.",
        }
    if tem_empregador:
        return {
            "lado": "Empregador (Reclamada / Empresas)",
            "lado_curto": "Empregador",
            "evidencia": "Texto oficial cita defesa de empresas, reclamada, passivo trabalhista, eSocial, Direito Empresarial ou clientes corporativos.",
        }
    if tem_empregado:
        return {
            "lado": "Empregado (Reclamante / Trabalhador)",
            "lado_curto": "Empregado",
            "evidencia": "Texto oficial cita atuação por reclamante, defesa de trabalhadores ou sindicato laboral.",
        }

    return None


def eh_empresa_grande(instituicao_nome: str, inst_curada: dict[str, Any] | None = None) -> bool:
    if inst_curada and inst_curada.get("empresa_grande") is True:
        return True
    nome_n = norm_text(instituicao_nome)
    if not nome_n or "confidencial" in nome_n:
        return False
    return any(termo in f"{nome_n} " for termo in EMPRESAS_GRANDES_TERMOS)


def inferir_area(titulo: str, descricao: str = "", natureza: str = "Privada") -> str:
    t_only = norm_text(titulo)
    ctx = norm_text(f"{titulo} {descricao[:800]}")
    # Direito Penal / Criminal / Júri sempre tem prioridade (inclusive na DPE-RS/MPRS)
    if re.search(r"\b(?:penal|criminal|juri|execucao penal|inquerito policial)\b", t_only):
        return "Direito Penal / Criminal / Júri"
    if "defensoria" in ctx:
        return "Defensoria Pública (Cível / Família / Direitos Humanos)"
    if "ministerio publico" in ctx or "promotoria" in ctx or "mprs" in ctx:
        return "Ministério Público (Tutela Coletiva / Cível / Penal)"
    if "trabalhist" in ctx:
        return "Direito do Trabalho"
    if "tributar" in ctx:
        return "Direito Tributário"
    if "propriedade intelectual" in ctx or "pi & digital" in ctx or "lgpd" in ctx or "digital" in ctx:
        return "PI, Direito Digital & LGPD"
    if "civel" in ctx or "consumidor" in ctx or "contencioso" in ctx:
        return "Contencioso Cível / Consumidor"
    if "m&a" in ctx or "societar" in ctx or "empresarial" in ctx:
        return "Empresarial / Societário & M&A"
    if "bancari" in ctx or "recuperacao de credito" in ctx or "securitar" in ctx or "onboarding" in ctx:
        return "Bancário / Contratos & Seguros"
    if "compliance" in ctx or "riscos" in ctx:
        return "Compliance & Governança"
    if natureza == "Pública":
        return "Prática Forense (Setor Público)"
    return "Direito / Jurídico Geral"


# ---------------------------------------------------------------------------
# Matching com Base Curada & Scoring 0-10
# ---------------------------------------------------------------------------

def carregar_instituicoes() -> list[dict[str, Any]]:
    if not INSTITUICOES_PATH.exists():
        return []
    with open(INSTITUICOES_PATH, encoding="utf-8") as f:
        return json.load(f).get("instituicoes", [])


def encontrar_instituicao(nome: str, instituicoes: list[dict[str, Any]]) -> dict[str, Any] | None:
    alvo = norm_text(nome)
    if not alvo:
        return None
    for inst in instituicoes:
        for alias in inst.get("aliases", []):
            al = norm_text(alias)
            if al and (al in alvo or alvo in al):
                return inst
    return None


def calcular_score(
    vaga: dict[str, Any],
    inst: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Classificação transparente de 0 a 10:
      - Aprendizado (40%)
      - Crescimento (30%)
      - Efetivação (30%)
    """
    natureza = vaga["instituicao"]["natureza"]
    titulo_n = norm_text(vaga["titulo"])
    atribuicoes = vaga.get("pratica", {}).get("atribuicoes_vaga", [])
    desc_n = norm_text(" ".join(atribuicoes) + " " + vaga.get("descricao_resumo", ""))
    benef_n = norm_text(" ".join(vaga.get("beneficios", {}).get("itens", [])))

    if inst and inst.get("score_base"):
        base_ap = float(inst["score_base"]["aprendizado"])
        base_cr = float(inst["score_base"]["crescimento"])
        base_ef = float(inst["score_base"]["efetivacao"])
        seg = inst.get("segmento") or ("Órgão público" if natureza == "Pública" else "Instituição privada")
        porte = inst.get("porte")
        perfil_base = f"{seg} ({porte})" if porte else seg
    elif natureza == "Pública":
        base_ap, base_cr, base_ef = 8.7, 6.8, 2.0
        perfil_base = "Órgão público (prática forense direta)"
    else:
        base_ap, base_cr, base_ef = 7.0, 6.8, 6.8
        perfil_base = "Empresa/escritório privado sem histórico detalhado publicado"

    ap, cr, ef = base_ap, base_cr, base_ef
    justificativas = []
    pq_ap = [f"Base {base_ap:.1f} pelo perfil ({perfil_base})"]
    if vaga.get("area"):
        pq_ap.append(f"Área: {vaga['area']}")

    if natureza == "Pública":
        pq_cr = [f"Base {base_cr:.1f} para órgão público (forte peso curricular, sem plano de carreira interno para estagiários)"]
    else:
        pq_cr = [f"Base {base_cr:.1f} pela estrutura e porte ({perfil_base})"]

    pq_ef = []

    # Ajustes de Aprendizado
    if any(w in desc_n for w in ["alta complexidade", "multinaciona", "acoes civis publicas", "pareceres", "memorandos", "pesquisa de doutrina", "audiencia", "juri", "reforma tributaria", "due diligence"]):
        ap += 0.4
        pq_ap.append("Atividades técnicas na vaga (pesquisa, minutas, audiências, pareceres ou due diligence) (+0,4)")
        justificativas.append("Atividades substantivas (pesquisa, minutas complexas, audiências ou pareceres).")
    if "volume" in titulo_n or "controladoria" in titulo_n or "massificad" in desc_n:
        ap -= 0.7
        cr -= 0.4
        pq_ap.append("Foco em contencioso de volume/controladoria tende a tarefas mais repetitivas (-0,7)")
        pq_cr.append("Rotina de volume/controladoria tende a reduzir curva de desenvolvimento (-0,4)")
        justificativas.append("Foco em contencioso de volume/controladoria tende a ser mais repetitivo.")
    if len(atribuicoes) >= 3:
        pq_ap.append(f"Vaga detalha {len(atribuicoes)} atribuições práticas")

    # Ajustes de Crescimento
    if any(w in benef_n for w in ["universidade", "treinamento", "feedback", "avaliacao de desempenho", "arbitragem"]):
        cr += 0.5
        pq_cr.append("Oferece trilha de treinamentos, feedback, academia interna ou arbitragem (+0,5)")
        justificativas.append("Oferece trilha formal de treinamento, feedbacks ou desenvolvimento.")
    if vaga.get("remuneracao", {}).get("valor_num"):
        val = vaga["remuneracao"]["valor_num"]
        if val >= 1900:
            cr += 0.3
            pq_cr.append(f"Bolsa divulgada acima da média regional ({fmt_brl(val)}) (+0,3)")
            justificativas.append(f"Bolsa divulgada acima da média regional ({fmt_brl(val)}).")
        elif val < 1200:
            cr -= 0.3
            pq_cr.append(f"Bolsa divulgada abaixo da média regional ({fmt_brl(val)}) (-0,3)")
    if vaga.get("modalidade") == "Remoto":
        cr += 0.2
        pq_cr.append("Modelo 100% remoto amplia acesso a equipes e mercados de outros polos (+0,2)")
        justificativas.append("Modelo 100% remoto amplia acesso a bancas e empresas de outros polos.")

    # Ajustes de Efetivação
    if natureza == "Pública":
        ef = min(ef, 2.5)
        pq_ef.append("Órgão público: não há efetivação direta após o estágio — o ingresso definitivo depende de concurso público (teto 2,5)")
        justificativas.append("Órgão público: efetivação direta não se aplica (ingresso via concurso); alto peso curricular.")
    else:
        pq_ef.append(f"Base {base_ef:.1f} pela taxa típica de retenção do perfil ({perfil_base})")
        if any(w in benef_n for w in ["efetivacao", "possibilidade de contratacao"]) or vaga.get("possibilidade_efetivacao") is True:
            ef += 0.7
            pq_ef.append("A vaga menciona explicitamente possibilidade de efetivação/contratação (+0,7)")
            justificativas.append("Vaga sinaliza explicitamente possibilidade de efetivação.")
        elif vaga.get("possibilidade_efetivacao") is False and "nao" in norm_text(vaga.get("observacao_efetivacao", "")):
            ef -= 0.6
            pq_ef.append("A vaga indica ausência de efetivação direta (-0,6)")

    # Penalidade leve para banco de talentos (sem contratação imediata garantida)
    if vaga.get("banco_talentos"):
        cr -= 0.5
        ef -= 0.5
        pq_cr.append("Banco de talentos sem vaga imediata garantida (-0,5)")
        if natureza != "Pública":
            pq_ef.append("Banco de talentos sem vaga imediata aberta (-0,5)")
        justificativas.append("Banco de talentos sem vaga imediata ou prazo fixo divulgado.")

    ap = round(max(1.0, min(10.0, ap)), 1)
    cr = round(max(1.0, min(10.0, cr)), 1)
    ef = round(max(1.0, min(10.0, ef)), 1)
    geral = round(0.40 * ap + 0.30 * cr + 0.30 * ef, 1)

    if not justificativas:
        justificativas.append("Classificação baseada no perfil da instituição, área de atuação e informações publicadas.")

    def _join_reason(parts: list[str]) -> str:
        txt = "; ".join(p.rstrip(".") for p in parts if p)
        return f"{txt}." if txt else ""

    return {
        "nota_geral": geral,
        "aprendizado": ap,
        "crescimento": cr,
        "efetivacao": ef,
        "formula": "40% Aprendizado + 30% Crescimento + 30% Efetivação",
        "por_que": {
            "aprendizado": _join_reason(pq_ap),
            "crescimento": _join_reason(pq_cr),
            "efetivacao": _join_reason(pq_ef),
        },
        "justificativa": " ".join(justificativas),
    }


def enriquecer_vaga(vaga: dict[str, Any], instituicoes: list[dict[str, Any]]) -> dict[str, Any]:
    inst_nome_bruto = vaga["instituicao"]["nome"]
    inst = encontrar_instituicao(inst_nome_bruto, instituicoes)
    if inst:
        vaga["instituicao"]["nome"] = inst["nome_exibicao"]
        vaga["instituicao"]["natureza"] = inst["natureza"]
        vaga["instituicao"]["segmento"] = inst["segmento"]
        vaga["instituicao"]["porte"] = inst.get("porte") or None
        rep = json.loads(json.dumps(inst["reputacao"]))
        if not rep.get("glassdoor_disponivel") and not rep.get("glassdoor_nota"):
            rep["glassdoor_resumo"] = None
            rep["glassdoor_url"] = None
        if rep.get("relatos_funcionarios"):
            for rel in rep["relatos_funcionarios"]:
                if isinstance(rel, dict):
                    rel.pop("tipo", None)
        has_relevant = bool(
            rep.get("glassdoor_nota")
            or rep.get("glassdoor_resumo")
            or rep.get("glassdoor_indicadores")
            or rep.get("destaques_verificados")
            or rep.get("relatos_funcionarios")
        )
        vaga["reputacao"] = rep if has_relevant else None
    else:
        natureza = vaga["instituicao"].get("natureza") or "Privada"
        vaga["instituicao"]["natureza"] = natureza
        vaga["instituicao"]["segmento"] = vaga["instituicao"].get("segmento") or ("Órgão público" if natureza == "Pública" else "Empresa / Escritório privado")
        vaga["instituicao"]["porte"] = None
        vaga["reputacao"] = None

    # Remuneração: apenas valor confirmado na vaga ou tabela oficial pública
    rem = vaga.get("remuneracao", {})
    if rem.get("texto"):
        vaga["remuneracao"] = {
            "texto": rem["texto"],
            "valor_num": rem.get("valor_num"),
        }
    elif inst and inst.get("bolsa_oficial_graduacao") and vaga.get("nivel") == "Graduação":
        vaga["remuneracao"] = {
            "texto": inst["bolsa_oficial_graduacao"],
            "valor_num": extrair_valor_mensal_texto(inst["bolsa_oficial_graduacao"]),
        }
    elif inst and "oficial" in (inst.get("bolsa_estimativa_faixa") or "").lower():
        if inst.get("chave") == "dpe-rs":
            texto_oficial = "Bolsa por hora + VA + VT (tabela oficial DPE-RS)"
        else:
            texto_oficial = inst["bolsa_estimativa_faixa"]
        vaga["remuneracao"] = {
            "texto": texto_oficial,
            "valor_num": extrair_valor_mensal_texto(texto_oficial),
        }
    else:
        vaga["remuneracao"] = {
            "texto": None,
            "valor_num": None,
        }

    # Benefícios: apenas itens citados diretamente na vaga/edital
    vaga["beneficios"] = {
        "itens": list(vaga.get("beneficios", {}).get("itens") or []),
    }

    # Horário: apenas quando divulgado na vaga/edital
    vaga["horario"] = {
        "texto": (vaga.get("horario", {}).get("texto") or None),
    }

    # Área & Atribuições publicadas (sem exemplos genéricos de rotina)
    texto_pratica = vaga.get("descricao_resumo", "") + " " + " ".join(vaga.get("pratica", {}).get("atribuicoes_vaga", []))
    vaga["area"] = vaga.get("area") or inferir_area(
        vaga["titulo"],
        texto_pratica,
        vaga["instituicao"]["natureza"],
    )
    vaga["pratica"] = {
        "atribuicoes_vaga": list(vaga.get("pratica", {}).get("atribuicoes_vaga") or []),
    }

    # Destaques: Direito Penal, Lado Trabalhista (somente confirmado), Empresa Grande
    texto_analise = vaga.pop("_texto_completo", None) or texto_pratica
    vaga["destaque_penal"] = eh_direito_penal(
        vaga["titulo"], vaga["area"], texto_analise, vaga["instituicao"]["nome"]
    )
    vaga["destaque_empresa_grande"] = eh_empresa_grande(vaga["instituicao"]["nome"], inst)
    vaga["lado_trabalhista"] = detectar_lado_trabalhista(
        vaga["titulo"], texto_analise, vaga["instituicao"]["nome"], inst
    )
    destaques = []
    if vaga["destaque_penal"]:
        destaques.append("Direito Penal")
    if vaga["destaque_empresa_grande"]:
        destaques.append("Empresa Grande")
    if vaga["lado_trabalhista"]:
        destaques.append(f"Trabalhista: {vaga['lado_trabalhista']['lado_curto']}")
    vaga["destaques"] = destaques

    # Score 0-10
    vaga["score"] = calcular_score(vaga, inst)
    return vaga


# ---------------------------------------------------------------------------
# Coleta por fonte
# ---------------------------------------------------------------------------

def _gupy_fetch_job_detail(subdomain: str, job_id: str) -> dict[str, Any]:
    if not subdomain or not job_id:
        return {}
    url = f"https://{subdomain}.gupy.io/jobs/{job_id}"
    st, body = http_get(url, timeout=14)
    if st != 200 or not body:
        return {}
    nd = extract_next_data(body)
    if not nd:
        return {}
    return nd.get("props", {}).get("pageProps", {}).get("job") or {}


def _gupy_subdomain_from_url(url: str | None) -> str | None:
    if not url:
        return None
    m = re.match(r"https?://([a-zA-Z0-9-]+)\.gupy\.io", url)
    if m and m.group(1).lower() != "portal":
        return m.group(1).lower()
    return None


def _gupy_workplace_to_modalidade(wp: str | None, is_remote: bool | None = None) -> str:
    w = norm_text(wp)
    if w == "remote" or is_remote is True:
        return "Remoto"
    if w == "hybrid":
        return "Híbrido"
    if w in {"on-site", "onsite"}:
        return "Presencial"
    return "Não informado"


def coletar_gupy(hoje: dt.date) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_by_id: dict[str, dict[str, Any]] = {}
    erros = 0

    # 1. Buscas globais no portal Gupy
    for qs in GUPY_SEARCH_QUERIES:
        url = f"https://portal.gupy.io/job-search/{qs}"
        st, body = http_get(url, timeout=15)
        if st != 200 or not body:
            erros += 1
            continue
        nd = extract_next_data(body)
        if not nd:
            erros += 1
            continue
        items = nd.get("props", {}).get("pageProps", {}).get("initialJobList", {}).get("data", []) or []
        for it in items:
            jid = str(it.get("id") or decode_gupy_job_id(it.get("jobUrl")) or "")
            if jid and jid not in raw_by_id:
                raw_by_id[jid] = {
                    "id": jid,
                    "name": it.get("name", ""),
                    "careerPageName": it.get("careerPageName", ""),
                    "type": it.get("type", ""),
                    "workplaceType": it.get("workplaceType", ""),
                    "isRemoteWork": it.get("isRemoteWork"),
                    "city": it.get("city") or "",
                    "state": it.get("state") or "",
                    "publishedDate": it.get("publishedDate"),
                    "applicationDeadline": it.get("applicationDeadline"),
                    "jobUrl": it.get("jobUrl") or "",
                    "subdomain": _gupy_subdomain_from_url(it.get("jobUrl")),
                }
        time.sleep(0.15)

    # 2. Páginas de carreira monitoradas (grandes bancas POA & grandes empresas como RBS, Coca-Cola, SBT, etc.)
    def _fetch_career_page(sub: str) -> tuple[str, str, list[dict[str, Any]]]:
        url = f"https://{sub}.gupy.io/"
        st, body = http_get(url, timeout=12)
        if st != 200 or not body:
            return sub, sub, []
        nd = extract_next_data(body)
        if not nd:
            return sub, sub, []
        pp = nd.get("props", {}).get("pageProps", {})
        company_name = (pp.get("careerPage") or {}).get("name") or sub
        jobs = pp.get("jobs") or []
        return sub, company_name, jobs

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for sub, company_name, jobs in ex.map(_fetch_career_page, GUPY_CAREER_SUBDOMAINS):
            for it in jobs:
                jid = str(it.get("id") or "")
                if not jid:
                    continue
                jurl = f"https://{sub}.gupy.io/jobs/{jid}"
                if jid not in raw_by_id:
                    raw_by_id[jid] = {
                        "id": jid,
                        "name": it.get("name", ""),
                        "careerPageName": company_name,
                        "type": it.get("type", ""),
                        "workplaceType": it.get("workplaceType", ""),
                        "isRemoteWork": it.get("isRemoteWork"),
                        "city": it.get("city") or "",
                        "state": it.get("state") or "",
                        "publishedDate": it.get("publishedDate"),
                        "applicationDeadline": it.get("applicationDeadline"),
                        "jobUrl": jurl,
                        "subdomain": sub,
                    }

    vagas: list[dict[str, Any]] = []
    for jid, item in raw_by_id.items():
        titulo = (item.get("name") or "").strip()
        if not eh_estagio_direito(titulo, item.get("type")):
            continue

        prazo_iso = iso_date(item.get("applicationDeadline"))
        if prazo_iso:
            try:
                p_dt = dt.date.fromisoformat(prazo_iso)
                if p_dt < hoje:
                    continue
                if p_dt.year >= 2030:
                    prazo_iso = None
            except ValueError:
                prazo_iso = None

        modalidade = _gupy_workplace_to_modalidade(item.get("workplaceType"), item.get("isRemoteWork"))
        cidade = (item.get("city") or "").strip()
        estado = (item.get("state") or "").strip()

        # Pré-filtro geográfico antes de buscar detalhe (economiza requisições)
        if not passa_criterio_geografico(modalidade, cidade, titulo):
            continue

        sub = item.get("subdomain") or _gupy_subdomain_from_url(item.get("jobUrl"))
        detail = _gupy_fetch_job_detail(sub, jid) if sub else {}
        time.sleep(0.12)

        desc_raw = (detail.get("description") or "") + "\n" + (detail.get("relevantExperiences") or "")
        resp_raw = detail.get("responsibilities") or ""
        prereq_raw = detail.get("prerequisites") or ""
        full_text = strip_html(f"{desc_raw}\n{resp_raw}\n{prereq_raw}")

        # Atualiza cidade/modalidade se vier mais preciso do detalhe
        if not cidade and detail.get("addressCity"):
            cidade = detail["addressCity"]
        if not estado and detail.get("addressState"):
            estado = detail["addressState"]
        if detail.get("workplaceType"):
            modalidade = _gupy_workplace_to_modalidade(detail["workplaceType"])

        # Pós-filtro geográfico e nível (rejeita pós-graduação/residência nos requisitos)
        if not eh_estagio_direito(titulo, item.get("type"), full_text, requisitos=strip_html(prereq_raw)):
            continue
        if not passa_criterio_geografico(modalidade, cidade, titulo, full_text, strip_html(prereq_raw)):
            continue

        if not prazo_iso and detail.get("expiresAt"):
            cand_prazo = iso_date(detail.get("expiresAt"))
            if cand_prazo:
                try:
                    c_dt = dt.date.fromisoformat(cand_prazo)
                    if c_dt < hoje:
                        continue
                    if c_dt.year < 2030:
                        prazo_iso = cand_prazo
                except ValueError:
                    pass

        link_direto = f"https://{sub}.gupy.io/jobs/{jid}" if sub else item.get("jobUrl")
        valor_num = extrair_valor_mensal_texto(full_text)
        carga = extrair_carga_horaria(full_text)
        semestre = extrair_semestre(strip_html(prereq_raw) + " " + full_text)
        beneficios = extrair_beneficios_texto(full_text)
        atribuicoes = extract_bullets(resp_raw, max_items=6)
        requisitos_lista = extract_bullets(prereq_raw, max_items=6)
        if not requisitos_lista and semestre:
            requisitos_lista = [semestre]

        is_bt = "banco de talentos" in norm_text(titulo)
        local_label = "100% Remoto (Brasil)" if (modalidade == "Remoto" and not is_porto_alegre(cidade, titulo)) else (f"{cidade}{' - RS' if 'rio grande do sul' in norm_text(estado) else (f' - {estado}' if estado else '')}".strip(" -") or "Porto Alegre - RS")
        if is_porto_alegre(cidade, titulo):
            local_label = "Porto Alegre - RS"

        pub_iso = iso_date(item.get("publishedDate") or detail.get("publishedAt"))

        vagas.append(
            {
                "id": make_id("gupy", jid),
                "chave_plataforma": f"gupy:{jid}",
                "titulo": titulo,
                "instituicao": {
                    "nome": (item.get("careerPageName") or sub or "Instituição").strip(),
                    "natureza": "Privada",
                },
                "localizacao": local_label,
                "cidade": "Porto Alegre" if is_porto_alegre(cidade, titulo) else (cidade or "Brasil (Remoto)"),
                "modalidade": modalidade,
                "escopo_geo": "Porto Alegre" if is_porto_alegre(cidade, titulo) else "Remoto (BR/RMPOA)",
                "nivel": "Graduação",
                "banco_talentos": is_bt,
                "remuneracao": {
                    "texto": f"{fmt_brl(valor_num)}/mês" if valor_num else None,
                    "valor_num": valor_num,
                },
                "beneficios": {
                    "itens": beneficios,
                },
                "horario": {
                    "texto": carga,
                },
                "requisitos": {
                    "resumo": semestre or (requisitos_lista[0] if requisitos_lista else None),
                    "lista": requisitos_lista,
                },
                "pratica": {
                    "atribuicoes_vaga": atribuicoes,
                },
                "descricao_resumo": strip_html(desc_raw)[:550],
                "_texto_completo": full_text,
                "prazo_iso": prazo_iso,
                "prazo_label": fmt_date_br(prazo_iso) if prazo_iso else ("Fluxo contínuo (Banco de Talentos)" if is_bt else None),
                "publicada_iso": pub_iso,
                "link_candidatura": link_direto,
                "fontes": [
                    {
                        "nome": "Gupy (Página oficial da vaga)",
                        "url": link_direto,
                    }
                ],
                "possibilidade_efetivacao": True if "efetivac" in norm_text(full_text) else None,
            }
        )

    status = {
        "nome": f"Gupy (Busca Global + {len(GUPY_CAREER_SUBDOMAINS)} páginas de carreira)",
        "url": "https://portal.gupy.io/job-search/term=Est%C3%A1gio%20Direito",
        "status": "ok" if raw_by_id else "degradado",
        "encontradas_brutas": len(raw_by_id),
        "aprovadas": len(vagas),
        "observacao": f"{len(vagas)} vagas válidas de {len(raw_by_id)} coletadas ({erros} falhas parciais)." if raw_by_id else "Não foi possível obter resultados da Gupy nesta execução.",
    }
    return vagas, status


def coletar_remotar(hoje: dt.date) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_by_id: dict[str, dict[str, Any]] = {}
    erros = 0

    for term, max_pages in REMOTAR_SEARCHES:
        for page in range(1, max_pages + 1):
            url = f"https://api.remotar.com.br/jobs?search={urllib.parse.quote(term)}&page={page}"
            st, body = http_get(url, timeout=15, headers={"Accept": "application/json"})
            if st != 200 or not body:
                erros += 1
                break
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                erros += 1
                break
            items = data.get("data") or []
            for it in items:
                rid = str(it.get("id") or "")
                if rid and rid not in raw_by_id:
                    raw_by_id[rid] = it
            last_page = (data.get("meta") or {}).get("last_page") or 1
            if page >= last_page or not items:
                break
            time.sleep(0.12)

    vagas: list[dict[str, Any]] = []
    for rid, it in raw_by_id.items():
        if it.get("expired") or it.get("active") is False:
            continue
        titulo = (it.get("title") or "").strip()
        desc = strip_html(it.get("description") or "")
        req_text = strip_html(json.dumps(it.get("jobRequirements") or "", ensure_ascii=False))
        if not eh_estagio_direito(titulo, it.get("type"), desc, requisitos=req_text):
            continue

        prazo_iso = iso_date(it.get("expiresAt"))
        if prazo_iso:
            try:
                if dt.date.fromisoformat(prazo_iso) < hoje:
                    continue
            except ValueError:
                prazo_iso = None

        if not passa_criterio_geografico("Remoto", "", titulo, desc, req_text):
            continue

        ext_link = (it.get("externalLink") or "").strip()
        gupy_id = decode_gupy_job_id(ext_link) if "gupy.io" in ext_link else None
        link_final = ext_link or f"https://remotar.com.br/job/{rid}"

        empresa = (
            it.get("companyDisplayName")
            or (it.get("company") or {}).get("name")
            or "Empresa (Remotar)"
        ).strip()

        # Extrair salário do campo estruturado ou texto
        sal_obj = it.get("jobSalary")
        sal_texto = None
        sal_num = None
        if isinstance(sal_obj, dict) and (sal_obj.get("value") or sal_obj.get("min")):
            v = sal_obj.get("value") or sal_obj.get("min")
            try:
                sal_num = float(v)
                if 500 <= sal_num <= 6500:
                    sal_texto = f"{fmt_brl(sal_num)}/mês"
            except (TypeError, ValueError):
                pass
        elif isinstance(sal_obj, str) and "r$" in sal_obj.lower():
            sal_num = extrair_valor_mensal_texto(sal_obj)
            sal_texto = sal_obj.strip() if sal_obj.strip() else (f"{fmt_brl(sal_num)}/mês" if sal_num else None)

        if not sal_num:
            sal_num = extrair_valor_mensal_texto(desc)
            if sal_num:
                sal_texto = f"{fmt_brl(sal_num)}/mês"

        # Benefícios estruturados + texto
        benefs = []
        raw_benef = it.get("jobBenefits") or []
        if isinstance(raw_benef, list):
            for b in raw_benef:
                if isinstance(b, dict) and b.get("name"):
                    benefs.append(str(b["name"]).strip())
                elif isinstance(b, str) and b.strip():
                    benefs.append(b.strip())
        for b2 in extrair_beneficios_texto(desc):
            if b2 not in benefs:
                benefs.append(b2)

        requisitos_lista = []
        raw_reqs = it.get("jobRequirements")
        if isinstance(raw_reqs, list):
            for r in raw_reqs:
                if isinstance(r, dict) and r.get("name"):
                    requisitos_lista.append(str(r["name"]).strip())
                elif isinstance(r, str) and r.strip():
                    requisitos_lista.append(r.strip())
        if not requisitos_lista:
            requisitos_lista = extract_bullets(it.get("description") or "", max_items=5)

        carga = extrair_carga_horaria(desc)
        semestre = extrair_semestre(desc)
        pub_iso = iso_date(it.get("createdAt"))

        vagas.append(
            {
                "id": make_id("gupy", gupy_id) if gupy_id else make_id("remotar", rid),
                "chave_plataforma": f"gupy:{gupy_id}" if gupy_id else f"remotar:{rid}",
                "titulo": titulo,
                "instituicao": {"nome": empresa, "natureza": "Privada"},
                "localizacao": "100% Remoto (Brasil)",
                "cidade": "Brasil (Remoto)",
                "modalidade": "Remoto",
                "escopo_geo": "Remoto (BR/RMPOA)",
                "nivel": "Graduação",
                "banco_talentos": "banco de talentos" in norm_text(titulo),
                "remuneracao": {
                    "texto": sal_texto,
                    "valor_num": sal_num,
                },
                "beneficios": {
                    "itens": benefs[:8],
                },
                "horario": {
                    "texto": carga,
                },
                "requisitos": {
                    "resumo": semestre or (requisitos_lista[0] if requisitos_lista else None),
                    "lista": requisitos_lista[:6],
                },
                "pratica": {
                    "atribuicoes_vaga": extract_bullets(it.get("description") or "", max_items=5),
                },
                "descricao_resumo": desc[:550],
                "_texto_completo": desc,
                "prazo_iso": prazo_iso,
                "prazo_label": fmt_date_br(prazo_iso) if prazo_iso else ("Fluxo contínuo (Banco de Talentos)" if "banco de talentos" in norm_text(titulo) else None),
                "publicada_iso": pub_iso,
                "link_candidatura": link_final,
                "fontes": [
                    {
                        "nome": "Remotar (API Pública)",
                        "url": f"https://remotar.com.br/job/{rid}",
                    }
                ] + ([{"nome": "Link externo de candidatura", "url": ext_link}] if ext_link else []),
                "possibilidade_efetivacao": True if "efetivac" in norm_text(desc) else None,
            }
        )

    status = {
        "nome": "Remotar (API JSON Pública — 100% Remoto)",
        "url": "https://remotar.com.br/",
        "status": "ok" if raw_by_id else "degradado",
        "encontradas_brutas": len(raw_by_id),
        "aprovadas": len(vagas),
        "observacao": f"{len(vagas)} vagas remotas de estágio em Direito entre {len(raw_by_id)} verificadas." if raw_by_id else "Falha ao consultar API Remotar.",
    }
    return vagas, status


def coletar_cieers() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = "https://cieers.org.br/conjuntos/vagas?cidades=14"
    st, body = http_get(url, timeout=16)
    if st != 200 or not body:
        return [], {
            "nome": "CIEE-RS (Porto Alegre)",
            "url": url,
            "status": "erro",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": f"Erro HTTP {st} ao consultar CIEE-RS.",
        }

    nd = extract_next_data(body)
    items = (((nd or {}).get("props") or {}).get("pageProps") or {}).get("initialDataJobs", {}).get("page", {}).get("items", []) or []

    vagas: list[dict[str, Any]] = []
    for it in items:
        if norm_text(it.get("type")) != "estagio":
            continue
        setor = (it.get("sector") or "").strip()
        titulo = f"Estágio em {setor.title()}" if "estag" not in norm_text(setor) else setor
        if not eh_estagio_direito(titulo, "estagio", sector=setor):
            continue

        cidade = (it.get("city") or "Porto Alegre").title()
        mod_raw = norm_text(it.get("modality") or "presencial")
        modalidade = "Remoto" if "remot" in mod_raw else ("Híbrido" if "hibrid" in mod_raw else "Presencial")
        if not passa_criterio_geografico(modalidade, cidade, titulo):
            continue

        oid = str(it.get("jobOfferId") or it.get("code") or "")
        code = (it.get("code") or "").strip()
        aid = it.get("aid") or {}
        aid_desc = (aid.get("description") or "").strip()
        aid_val = aid.get("value")
        aid_type = norm_text(aid.get("type"))
        val_num = float(aid_val) if isinstance(aid_val, (int, float)) and aid_val >= 400 and aid_type == "mes" else None
        if aid_desc and aid_type == "mes":
            bolsa_txt = f"{aid_desc}/mês"
        elif aid_desc and aid_type == "hora":
            bolsa_txt = f"{aid_desc}/hora"
        else:
            bolsa_txt = aid_desc or None

        benefs = []
        tv = it.get("transportationVoucher") or {}
        if tv.get("value"):
            benefs.append(f"Vale-transporte ({fmt_brl(tv['value'])}/{'mês' if norm_text(tv.get('type')) == 'mes' else 'dia'})")
        elif tv.get("paymentType"):
            benefs.append("Vale-transporte integral")
        ft = it.get("foodTicket") or {}
        mt = it.get("mealTicket") or {}
        if ft.get("value") and ft["value"] > 0:
            benefs.append(f"Vale-alimentação ({fmt_brl(ft['value'])})")
        if mt.get("value") and mt["value"] > 0:
            benefs.append(f"Vale-refeição ({fmt_brl(mt['value'])})")
        if it.get("hasPossibilityOfHiring"):
            benefs.append("Possibilidade de efetivação")

        bairro = (it.get("district") or "").title()
        local_label = f"Porto Alegre - RS ({bairro})" if bairro else "Porto Alegre - RS"
        horario = (it.get("schedule") or "").strip() or None
        empresa = (it.get("businessName") or "").strip() or f"Escritório / Empresa confidencial via CIEE-RS ({bairro or 'POA'})"

        vagas.append(
            {
                "id": make_id("cieers", oid),
                "chave_plataforma": f"cieers:{oid}",
                "titulo": f"{titulo} (Cód. {code})" if code else titulo,
                "instituicao": {"nome": empresa, "natureza": "Privada"},
                "localizacao": local_label,
                "cidade": "Porto Alegre",
                "modalidade": modalidade,
                "escopo_geo": "Porto Alegre",
                "nivel": "Graduação",
                "banco_talentos": False,
                "remuneracao": {
                    "texto": bolsa_txt,
                    "valor_num": val_num,
                },
                "beneficios": {
                    "itens": benefs,
                },
                "horario": {
                    "texto": horario,
                },
                "requisitos": {
                    "resumo": "Estudante de Direito matriculado com cadastro ativo no CIEE-RS",
                    "lista": [
                        f"Código da vaga no CIEE-RS: {code}" if code else "Consulte o portal do CIEE-RS",
                        "Matrícula ativa em Direito/Ciências Jurídicas e Sociais",
                    ],
                },
                "pratica": {
                    "atribuicoes_vaga": [
                        f"Atuação na área de {setor.title()} em {local_label}.",
                    ],
                },
                "descricao_resumo": f"Vaga pública listada no painel CIEE-RS para {setor.title()} em {local_label}." + (f" Bolsa: {bolsa_txt}." if bolsa_txt else ""),
                "prazo_iso": None,
                "prazo_label": None,
                "publicada_iso": None,
                "link_candidatura": url,
                "fontes": [
                    {
                        "nome": "CIEE-RS (Painel oficial POA)",
                        "url": url,
                    }
                ],
                "possibilidade_efetivacao": bool(it.get("hasPossibilityOfHiring")),
            }
        )

    status = {
        "nome": "CIEE-RS (Porto Alegre — 1ª página SSR de maior bolsa)",
        "url": url,
        "status": "ok",
        "encontradas_brutas": len(items),
        "aprovadas": len(vagas),
        "observacao": f"{len(vagas)} vagas jurídicas filtradas entre {len(items)} listadas na página inicial do CIEE-RS POA (ordenadas por maior bolsa).",
    }
    return vagas, status


def coletar_dpers(hoje: dt.date) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = "https://estagios.defensoria.rs.def.br/site"
    st, body = http_get(url, timeout=22)
    if st != 200 or not body:
        return [], {
            "nome": "Defensoria Pública do RS (DPE-RS)",
            "url": url,
            "status": "erro",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": f"Erro HTTP {st} ao consultar DPE-RS.",
        }

    # Quebra por cards contendo data-prazo-inscricao
    blocks = re.split(r'(?=<div[^>]+data-prazo-inscricao-de=")', body)
    total_cards = 0
    vagas: list[dict[str, Any]] = []

    for blk in blocks[1:]:
        total_cards += 1
        m_de = re.search(r'data-prazo-inscricao-de="(\d{4}-\d{2}-\d{2})"', blk)
        m_ate = re.search(r'data-prazo-inscricao="(\d{4}-\d{2}-\d{2})"', blk)
        if not m_ate:
            continue
        prazo_iso = m_ate.group(1)
        try:
            if dt.date.fromisoformat(prazo_iso) < hoje:
                continue
        except ValueError:
            continue

        # Status precisa ser Em Andamento (descarta Cancelado e Resultado Publicado)
        if "em andamento" not in norm_text(blk[:1200]):
            continue
        if "cancelado" in norm_text(blk[:1000]) or "resultado publicado" in norm_text(blk[:1000]):
            continue

        m_title = re.search(r'font-size:\s*18px;">\s*(.*?)\s*</div>', blk, flags=re.S)
        titulo_raw = html.unescape(re.sub(r"<[^>]+>", "", m_title.group(1))).strip() if m_title else ""
        if not titulo_raw:
            continue

        t_norm = norm_text(titulo_raw)
        if "direito" not in t_norm:
            continue
        if any(
            termo in t_norm
            for termo in (
                "ensino medio",
                "tecnico",
                "pos graduacao",
                "pos-graduacao",
                "residencia",
                "especializacao",
                "mestrado",
                "doutorado",
            )
        ):
            continue

        m_city = re.search(r'font-size:\s*17px;\s*margin-top:20px;">\s*(.*?)\s*</p>', blk, flags=re.S)
        cidade = html.unescape(re.sub(r"<[^>]+>", "", m_city.group(1))).strip() if m_city else ""

        # Determina modalidade
        modalidade = "Presencial"
        if "remoto" in t_norm and "presencial" not in t_norm:
            modalidade = "Remoto"
        if not passa_criterio_geografico(modalidade, cidade, titulo_raw):
            continue

        m_edital_id = re.match(r"^(\d{3,6})\s*-", titulo_raw)
        edital_id = m_edital_id.group(1) if m_edital_id else hashlib.sha1(titulo_raw.encode()).hexdigest()[:8]

        nivel = "Graduação"

        # Links de Edital e Inscrição
        m_edital_url = re.search(r'href="([^"]+)"[^>]*>\s*Ver Edital de Abertura\s*</a>', blk, flags=re.I)
        m_insc_url = re.search(r'href="([^"]+)"[^>]*>\s*Inscreva-se\s*</a>', blk, flags=re.I)
        edital_url = html.unescape(m_edital_url.group(1)) if m_edital_url else url
        insc_url = html.unescape(m_insc_url.group(1)) if m_insc_url else edital_url

        # Atribuições e requisitos
        m_attr = re.search(r'<p style="text-align:\s*justify;">(.*?)</p>', blk, flags=re.S)
        attr_txt = strip_html(m_attr.group(1)) if m_attr else ""
        atribuicoes = [ln.strip() for ln in attr_txt.splitlines() if len(ln.strip()) > 10][:6]

        m_req = re.search(r'Requisitos:\s*</h1>(.*?)</p>', blk, flags=re.S | re.I)
        req_txt = strip_html(m_req.group(1)).replace("\n", " ").strip() if m_req else "Matrícula em instituição reconhecida pelo MEC e conveniada à DPE-RS"

        m_local = re.search(r'Local da Prova:\s*</h1>(.*?)</p>', blk, flags=re.S | re.I)
        local_prova = strip_html(m_local.group(1)).replace("\n", " ").strip() if m_local else ""

        vagas.append(
            {
                "id": make_id("dpers", edital_id),
                "chave_plataforma": f"dpers:{edital_id}",
                "titulo": titulo_raw,
                "instituicao": {"nome": "Defensoria Pública do Estado do RS (DPE-RS)", "natureza": "Pública"},
                "localizacao": f"Porto Alegre - RS" + (f" ({local_prova})" if local_prova and len(local_prova) < 60 else ""),
                "cidade": "Porto Alegre",
                "modalidade": modalidade,
                "escopo_geo": "Porto Alegre",
                "nivel": nivel,
                "banco_talentos": False,
                "remuneracao": {
                    "texto": None,
                    "valor_num": None,
                },
                "beneficios": {
                    "itens": ["Auxílio-alimentação por dia efetivo", "Auxílio-transporte por dia efetivo", "Recesso remunerado"],
                },
                "horario": {
                    "texto": "30h semanais (turno manhã/tarde, podendo ser reduzida pela chefia)",
                },
                "requisitos": {
                    "resumo": req_txt[:180],
                    "lista": [req_txt] + ([f"Local da prova: {local_prova}"] if local_prova else []),
                },
                "pratica": {
                    "atribuicoes_vaga": atribuicoes,
                },
                "descricao_resumo": attr_txt[:500] or f"Edital oficial DPE-RS ({edital_id}) com inscrições até {fmt_date_br(prazo_iso)}.",
                "prazo_iso": prazo_iso,
                "prazo_label": fmt_date_br(prazo_iso),
                "publicada_iso": m_de.group(1) if m_de else None,
                "link_candidatura": insc_url,
                "fontes": [
                    {"nome": "Portal de Estágios DPE-RS", "url": url},
                    {"nome": "Edital de Abertura", "url": edital_url},
                    {"nome": "Tabela de Bolsa-Auxílio DPE-RS", "url": "https://www.defensoria.rs.def.br/bolsa-auxilio"},
                ],
                "possibilidade_efetivacao": False,
                "observacao_efetivacao": "Órgão público: ingresso efetivo mediante concurso público.",
            }
        )

    status = {
        "nome": "Defensoria Pública do RS (DPE-RS)",
        "url": url,
        "status": "ok",
        "encontradas_brutas": total_cards,
        "aprovadas": len(vagas),
        "observacao": f"{len(vagas)} editais abertos de Direito em Porto Alegre (entre {total_cards} editais no portal).",
    }
    return vagas, status


def coletar_linkedin(hoje: dt.date) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Coleta pública e sem login no LinkedIn (endpoint guest de busca).
    Usa poucas consultas direcionadas com pausa entre chamadas para evitar HTTP 429.
    """
    consultas = [
        (
            "Porto Alegre (Direito)",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
            + urllib.parse.urlencode(
                {
                    "keywords": "Estágio Direito",
                    "location": "Porto Alegre, Rio Grande do Sul, Brasil",
                    "f_TPR": "r2592000",
                    "start": "0",
                }
            ),
            False,
        ),
        (
            "Porto Alegre (Jurídico)",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
            + urllib.parse.urlencode(
                {
                    "keywords": "Estágio Jurídico",
                    "location": "Porto Alegre, Rio Grande do Sul, Brasil",
                    "f_TPR": "r2592000",
                    "start": "0",
                }
            ),
            False,
        ),
        (
            "Brasil Remoto (Direito)",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
            + urllib.parse.urlencode(
                {
                    "keywords": "Estágio Direito",
                    "geoId": "106057199",
                    "f_WT": "2",
                    "f_TPR": "r2592000",
                    "start": "0",
                }
            ),
            True,
        ),
    ]

    brutas = 0
    rate_limited = False
    vagas: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for idx, (_rotulo, url, force_remote) in enumerate(consultas):
        if idx > 0:
            time.sleep(2.5)
        st, body = http_get(url, timeout=16)
        if st == 429:
            rate_limited = True
            break
        if st != 200 or not body:
            continue

        cards = re.findall(r"<li[^>]*>(.*?)</li>", body, flags=re.S | re.I)
        for card in cards:
            m_id = re.search(r"urn:li:jobPosting:(\d+)", card)
            if not m_id:
                continue
            jid = m_id.group(1)
            if jid in seen_ids:
                continue
            brutas += 1

            m_title = re.search(r'<h3[^>]*base-search-card__title[^>]*>(.*?)</h3>', card, flags=re.S)
            m_comp = re.search(r'<h4[^>]*base-search-card__subtitle[^>]*>(.*?)</h4>', card, flags=re.S)
            m_loc = re.search(r'<span[^>]*job-search-card__location[^>]*>(.*?)</span>', card, flags=re.S)
            m_link = re.search(r'<a[^>]*base-card__full-link[^>]*href="([^"]+)"', card, flags=re.S)
            m_date = re.search(r'<time[^>]*datetime="(\d{4}-\d{2}-\d{2})"', card)

            titulo = strip_html(m_title.group(1)).replace("\n", " ").strip() if m_title else ""
            empresa = strip_html(m_comp.group(1)).replace("\n", " ").strip() if m_comp else ""
            loc_raw = strip_html(m_loc.group(1)).replace("\n", " ").strip() if m_loc else ""
            link = html.unescape(m_link.group(1)).split("?")[0] if m_link else f"https://www.linkedin.com/jobs/view/{jid}/"
            pub_iso = m_date.group(1) if m_date else None

            if not titulo or not empresa:
                continue
            if not eh_estagio_direito(titulo):
                continue

            t_n = norm_text(f"{titulo} {loc_raw}")
            if "hibrid" in t_n:
                modalidade = "Híbrido"
            elif "presencial" in t_n:
                modalidade = "Presencial"
            elif any(k in t_n for k in ("remoto", "home office", "teletrabalho", "100% remoto")):
                modalidade = "Remoto"
            else:
                # LinkedIn guest search costuma misturar vagas presenciais/híbridas mesmo com f_WT=2;
                # sem confirmação explícita de remoto no título/local, não classificar como Remoto.
                modalidade = "Presencial"

            cidade = loc_raw.split(",")[0].strip() if loc_raw else ""
            if not passa_criterio_geografico(modalidade, cidade, titulo):
                continue

            seen_ids.add(jid)
            em_poa = is_porto_alegre(cidade, titulo)
            local_label = "Porto Alegre - RS" if em_poa else "100% Remoto (Brasil)"

            vagas.append(
                {
                    "id": make_id("linkedin", jid),
                    "chave_plataforma": f"linkedin:{jid}",
                    "titulo": titulo,
                    "instituicao": {"nome": empresa, "natureza": "Privada"},
                    "localizacao": local_label,
                    "cidade": "Porto Alegre" if em_poa else "Brasil (Remoto)",
                    "modalidade": modalidade,
                    "escopo_geo": "Porto Alegre" if em_poa else "Remoto (BR/RMPOA)",
                    "nivel": "Graduação",
                    "banco_talentos": "banco de talentos" in norm_text(titulo),
                    "remuneracao": {"texto": None, "valor_num": None},
                    "beneficios": {"itens": []},
                    "horario": {"texto": None},
                    "requisitos": {"resumo": None, "lista": []},
                    "pratica": {"atribuicoes_vaga": []},
                    "descricao_resumo": "",
                    "prazo_iso": None,
                    "prazo_label": None,
                    "publicada_iso": pub_iso,
                    "link_candidatura": link,
                    "fontes": [{"nome": "LinkedIn (Busca pública de vagas)", "url": link}],
                    "possibilidade_efetivacao": None,
                }
            )

    status_label = "ok" if brutas > 0 else ("limitado_429" if rate_limited else "sem_resultados")
    obs = f"{len(vagas)} vagas aprovadas entre {brutas} coletadas no LinkedIn público."
    if rate_limited:
        obs += " (parte das consultas limitada por HTTP 429)."
    return vagas, {
        "nome": "LinkedIn (Busca pública — POA + Remoto BR)",
        "url": "https://www.linkedin.com/jobs/search/?keywords=Est%C3%A1gio%20Direito&location=Porto%20Alegre%2C%20Rio%20Grande%20do%20Sul%2C%20Brasil",
        "status": status_label,
        "encontradas_brutas": brutas,
        "aprovadas": len(vagas),
        "observacao": obs,
    }


def coletar_trf4() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = "https://www.trf4.jus.br/estagioportoalegre"
    st, body = http_get(url, timeout=18)
    if st != 200 or not body:
        return [], {
            "nome": "TRF4 / Justiça Federal (Porto Alegre)",
            "url": url,
            "status": "indisponivel_temporariamente",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": f"Portal respondeu HTTP {st or 'timeout'}; mantido como link de acompanhamento.",
        }
    text_n = norm_text(strip_html(body))
    if "nao ha processos seletivos com inscricoes abertas" in text_n:
        return [], {
            "nome": "TRF4 / Justiça Federal (Porto Alegre)",
            "url": url,
            "status": "sem_editais_abertos",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Consultado com sucesso: nenhum edital com inscrições abertas em Porto Alegre hoje.",
        }
    return [], {
        "nome": "TRF4 / Justiça Federal (Porto Alegre)",
        "url": url,
        "status": "verificar_pagina",
        "encontradas_brutas": 0,
        "aprovadas": 0,
        "observacao": "Página atualizada — vale conferir diretamente no link oficial se há novo edital de Direito.",
    }


def coletar_mprs() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = "https://www.mprs.mp.br/concursos/estagiario/comarcas/96/"
    st, body = http_get(url, timeout=25)
    if st != 200 or not body:
        return [], {
            "nome": "Ministério Público do RS (MPRS — Porto Alegre)",
            "url": url,
            "status": "timeout_ou_indisponivel",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Página oficial muito extensa (3,4 MB+) ou lenta no momento; mantida para consulta direta.",
        }

    # Procura links de abertura recentes com menção a direito e "abertas"
    hoje_ano = str(today_brt().year)
    matches = re.findall(r'href="(/media/areas/concursos/arquivos/estagios_' + hoje_ano + r'/poa_[^"]*abertura\.pdf)"', body, flags=re.I)
    return [], {
        "nome": "Ministério Público do RS (MPRS — Porto Alegre)",
        "url": url,
        "status": "monitorado_com_pdf",
        "encontradas_brutas": len(set(matches)),
        "aprovadas": 0,
        "observacao": f"{len(set(matches))} editais publicados em {hoje_ano} para POA (prazos em PDF; consulte diretamente para conferência).",
    }


def fontes_referencia_fixas() -> list[dict[str, Any]]:
    return [
        {
            "nome": "TJRS (Estágios)",
            "url": "https://www.tjrs.jus.br/novo/institucional/concursos-e-processos-seletivos/estagios/",
            "status": "monitoramento_link_oficial",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Portal institucional sujeito a timeout fora do Brasil; acompanhe pelo link oficial.",
        },
        {
            "nome": "TRT4 (Justiça do Trabalho RS)",
            "url": "https://www.trt4.jus.br/portais/trt4/estagios",
            "status": "monitoramento_link_oficial",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Protegido por firewall institucional (HTTP 403); mantido como link oficial de consulta.",
        },
        {
            "nome": "PGE-RS (Procuradoria-Geral do Estado)",
            "url": "https://www.pge.rs.gov.br/estagios",
            "status": "monitoramento_link_oficial",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Link oficial para consulta de editais estaduais de graduação e pós-graduação.",
        },
        {
            "nome": "CIEE Nacional — Processos Públicos (AGU, órgãos federais)",
            "url": "https://pp.ciee.org.br/vitrine/processos-seletivos/publico",
            "status": "monitoramento_link_oficial",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Consulte editais públicos federais (AGU, ministérios e autarquias).",
        },
        {
            "nome": "Coca-Cola FEMSA Brasil (Trabalhe Conosco)",
            "url": "https://trabalheconosco.vagas.com.br/femsa/oportunidades",
            "status": "monitoramento_link_oficial",
            "encontradas_brutas": 0,
            "aprovadas": 0,
            "observacao": "Portal Vagas.com.br (sem API aberta); link direto para acompanhar oportunidades jurídicas.",
        },
    ]


# ---------------------------------------------------------------------------
# Deduplicação e histórico de novidades
# ---------------------------------------------------------------------------

def _completeness_score(v: dict[str, Any]) -> int:
    score = 0
    if v.get("remuneracao", {}).get("texto"):
        score += 4
    if v.get("beneficios", {}).get("itens"):
        score += 3
    if v.get("horario", {}).get("texto"):
        score += 2
    if v.get("pratica", {}).get("atribuicoes_vaga"):
        score += len(v["pratica"]["atribuicoes_vaga"])
    if v.get("prazo_iso"):
        score += 2
    score += len(v.get("fontes", []))
    return score


def deduplicar_vagas(vagas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}
    url_to_key: dict[str, str] = {}
    sem_to_key: dict[str, str] = {}

    def merge_into(dst: dict[str, Any], src: dict[str, Any]) -> dict[str, Any]:
        primary, secondary = (dst, src) if _completeness_score(dst) >= _completeness_score(src) else (src, dst)
        merged = json.loads(json.dumps(primary))
        seen_urls = {canonical_url(f.get("url")) for f in merged.get("fontes", [])}
        for f in secondary.get("fontes", []):
            cu = canonical_url(f.get("url"))
            if cu and cu not in seen_urls:
                merged.setdefault("fontes", []).append(f)
                seen_urls.add(cu)
        return merged

    generic_urls = {
        canonical_url("https://cieers.org.br/conjuntos/vagas?cidades=14"),
        canonical_url("https://estagios.defensoria.rs.def.br/site"),
    }

    for v in vagas:
        plat_key = v.get("chave_plataforma") or v["id"]
        c_url = canonical_url(v.get("link_candidatura"))
        if c_url in generic_urls:
            c_url = ""
        # Remove código CIEE do título na assinatura semântica para pegar duplicatas exatas
        tit_limpo = re.sub(r"\(cod\..*?\)", "", norm_text(v.get("titulo", "")))
        tit_limpo = re.sub(r"\s+", " ", tit_limpo).strip()
        inst_n = norm_text(v.get("instituicao", {}).get("nome", ""))
        if "confidencial via ciee-rs" in inst_n:
            inst_n = "ciee-rs-confidencial"
        bolsa_n = str(v.get("remuneracao", {}).get("valor_num") or norm_text(v.get("remuneracao", {}).get("texto") or ""))
        sem_sig = f"{inst_n}|{tit_limpo}|{norm_text(v.get('cidade',''))}|{norm_text(v.get('modalidade',''))}|{bolsa_n}"

        target_key = None
        if plat_key in by_key:
            target_key = plat_key
        elif c_url and c_url in url_to_key:
            target_key = url_to_key[c_url]
        elif sem_sig in sem_to_key:
            target_key = sem_to_key[sem_sig]

        if target_key:
            by_key[target_key] = merge_into(by_key[target_key], v)
        else:
            by_key[plat_key] = v
            if c_url:
                url_to_key[c_url] = plat_key
            sem_to_key[sem_sig] = plat_key

    return list(by_key.values())


def aplicar_historico_novidades(vagas: list[dict[str, Any]], hoje: dt.date) -> None:
    historico: dict[str, str] = {}
    if VAGAS_OUT.exists():
        try:
            old = json.loads(VAGAS_OUT.read_text(encoding="utf-8"))
            for v in old.get("vagas", []):
                if v.get("id") and v.get("primeira_vez_vista"):
                    historico[v["id"]] = v["primeira_vez_vista"]
        except Exception:
            pass

    hoje_iso = hoje.isoformat()
    for v in vagas:
        pvv = historico.get(v["id"]) or hoje_iso
        v["primeira_vez_vista"] = pvv
        try:
            dias = (hoje - dt.date.fromisoformat(pvv)).days
        except ValueError:
            dias = 0
        v["nova_hoje"] = dias <= 1


# ---------------------------------------------------------------------------
# Geração das saídas (vagas.json, widget.json, nota-diaria.txt)
# ---------------------------------------------------------------------------

def agrupar_por_instituicao(vagas: list[dict[str, Any]]) -> list[tuple[str, list[dict[str, Any]]]]:
    grupos: dict[str, list[dict[str, Any]]] = {}
    for v in vagas:
        nome = (v.get("instituicao") or {}).get("nome") or "Instituição"
        grupos.setdefault(nome, []).append(v)
    return list(grupos.items())


def _encurtar_bolsa_widget(rem_txt: str | None) -> str | None:
    if not rem_txt:
        return None
    if "tabela oficial" in rem_txt.lower():
        return "Tabela oficial"
    if len(rem_txt) > 28:
        m = re.search(r"R\$\s*[\d.,]+(?:\s*a\s*R\$\s*[\d.,]+)?(?:/mês|/hora|/h)?", rem_txt)
        if m:
            return m.group(0)
        return rem_txt[:27].rstrip() + "…"
    return rem_txt


def _resumir_areas_grupo(grp: list[dict[str, Any]]) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    genericos = {"estagio", "estagio em direito", "direito", "poa", "porto alegre", "juridico", "banco de talentos"}
    for v in grp:
        titulo = (v.get("titulo") or "").strip()
        cand = ""
        partes = [p.strip() for p in re.split(r"\s*[|\-–—:]\s*", titulo) if p.strip()]
        for p in partes:
            pn = norm_text(p)
            if pn not in genericos and not re.match(r"^\d{3,6}$", pn) and "pos graduacao" not in pn and "ensino superior" not in pn and "direito em andamento" not in pn and "banco de talentos" not in pn:
                cand = p
        if not cand:
            cand = (v.get("area") or titulo).split(" (")[0].split(" / ")[0].strip()
        cand_clean = re.sub(r"^(?:est[aá]gi[oa]\w*\s*(?:em|de)?\s*)", "", cand, flags=re.I).strip() or cand
        if len(cand_clean) > 24:
            cand_clean = cand_clean[:23].rstrip() + "…"
        k = norm_text(cand_clean)
        if k and k not in seen:
            seen.add(k)
            labels.append(cand_clean)
    if not labels:
        return f"{len(grp)} vagas abertas"
    if len(labels) <= 3:
        resumo = ", ".join(labels)
    else:
        resumo = f"{', '.join(labels[:3])} +{len(labels) - 3}"
    return resumo[:58]


def _modalidade_resumo_grupo(grp: list[dict[str, Any]]) -> str:
    abbr = {"Presencial": "Pres.", "Híbrido": "Híb.", "Remoto": "Rem."}
    mods = list(dict.fromkeys(v.get("modalidade") for v in grp if v.get("modalidade")))
    if not mods:
        return ""
    if mods == ["Remoto"]:
        return "Remoto"
    all_poa = all(v.get("escopo_geo") == "Porto Alegre" for v in grp)
    if len(mods) == 1:
        return f"POA · {mods[0]}" if all_poa else mods[0]
    joined = "/".join(abbr.get(m, m) for m in mods)
    return f"POA · {joined}" if all_poa else joined


def _compactar_grupo_widget(nome: str, grp: list[dict[str, Any]]) -> dict[str, Any]:
    rep = sorted(
        grp,
        key=lambda x: (
            0 if x.get("banco_talentos") else 1,
            1 if x.get("nivel") == "Graduação" else 0,
            1 if x.get("destaque_penal") else 0,
            1 if x.get("destaque_empresa_grande") else 0,
            (x.get("score") or {}).get("nota_geral", 0),
        ),
        reverse=True,
    )[0]
    qtd = len(grp)
    nivel_label = "Grad."

    bolsa = next(
        (b for b in (_encurtar_bolsa_widget((v.get("remuneracao") or {}).get("texto")) for v in grp) if b),
        None,
    )
    prazos = [v["prazo_iso"] for v in grp if v.get("prazo_iso")]
    prazo_label = fmt_date_br(min(prazos)) if prazos else None
    lado_trab = next(
        (v["lado_trabalhista"]["lado_curto"] for v in grp if isinstance(v.get("lado_trabalhista"), dict) and v["lado_trabalhista"].get("lado_curto")),
        None,
    )

    return {
        "id": rep["id"],
        "titulo": rep["titulo"][:58] if qtd == 1 else _resumir_areas_grupo(grp),
        "instituicao": nome[:42],
        "qtd_vagas": qtd,
        "natureza": (rep.get("instituicao") or {}).get("natureza", "Privada"),
        "modalidade": _modalidade_resumo_grupo(grp),
        "nivel": nivel_label,
        "bolsa": bolsa,
        "nota": max((v.get("score") or {}).get("nota_geral", 0) for v in grp),
        "nova": any(bool(v.get("nova_hoje")) for v in grp),
        "prazo": prazo_label,
        "url": (rep.get("link_candidatura") or SITE_URL) if qtd == 1 else SITE_URL,
        "destaque_penal": any(bool(v.get("destaque_penal")) for v in grp),
        "destaque_empresa_grande": any(bool(v.get("destaque_empresa_grande")) for v in grp),
        "lado_trabalhista": lado_trab,
        "_all_bt": all(bool(v.get("banco_talentos")) for v in grp),
        "_has_grad": any(v.get("nivel") == "Graduação" for v in grp),
    }


def gerar_widget_json(payload_completo: dict[str, Any]) -> dict[str, Any]:
    vagas = payload_completo["vagas"]
    grupos = agrupar_por_instituicao(vagas)
    itens = [_compactar_grupo_widget(nome, grp) for nome, grp in grupos]

    ordered = sorted(
        itens,
        key=lambda x: (
            0 if x["_all_bt"] else 1,
            1 if x["_has_grad"] else 0,
            1 if x["nova"] else 0,
            1 if (x["destaque_penal"] or x["destaque_empresa_grande"]) else 0,
            x["nota"],
        ),
        reverse=True,
    )

    # Pin inteligente no Top 3 entre empresas únicas: melhor geral + melhor Penal + melhor Empresa Grande
    selecionadas: list[dict[str, Any]] = []
    seen_insts: set[str] = set()

    def _add_if_new(it: dict[str, Any] | None) -> None:
        if it and it["instituicao"] not in seen_insts:
            selecionadas.append(it)
            seen_insts.add(it["instituicao"])

    por_nota = sorted(
        itens,
        key=lambda x: (
            0 if x["_all_bt"] else 1,
            1 if x["_has_grad"] else 0,
            x["nota"],
        ),
        reverse=True,
    )
    melhor_geral = next((x for x in por_nota if not x["_all_bt"]), por_nota[0] if por_nota else None)
    _add_if_new(melhor_geral)

    melhor_penal = next(
        (x for x in sorted(itens, key=lambda it: (1 if it["_has_grad"] else 0, it["nota"]), reverse=True) if x["destaque_penal"] and x["instituicao"] not in seen_insts),
        None,
    )
    _add_if_new(melhor_penal)

    melhor_grande = next(
        (x for x in sorted(itens, key=lambda it: (0 if it["_all_bt"] else 1, it["nota"]), reverse=True) if x["destaque_empresa_grande"] and x["instituicao"] not in seen_insts),
        None,
    )
    _add_if_new(melhor_grande)

    for it in ordered:
        if len(selecionadas) >= 15:
            break
        _add_if_new(it)

    top_compact = [
        {k: val for k, val in it.items() if not k.startswith("_")}
        for it in selecionadas[:15]
    ]
    m = payload_completo["meta"]
    return {
        "atualizado_em": m["atualizado_em"],
        "atualizado_br": dt.datetime.now(BRT).strftime("%d/%m %H:%M"),
        "site_url": SITE_URL,
        "vagas_url": f"{SITE_URL.rstrip('/')}/data/vagas.json",
        "total_ativas": m["total_ativas"],
        "total_instituicoes": len(grupos),
        "novas_hoje": m["novas_hoje"],
        "total_poa": m["total_poa"],
        "total_remoto": m["total_remoto"],
        "total_penal": m.get("total_penal", 0),
        "total_empresas_grandes": m.get("total_empresas_grandes", 0),
        "top_vagas": top_compact,
    }


def gerar_notificacao(payload_completo: dict[str, Any]) -> str:
    """Resumo curto (~180-320 chars) ideal para banner de notificação diária do iPhone."""
    m = payload_completo["meta"]
    vagas = payload_completo["vagas"]
    grupos = agrupar_por_instituicao(vagas)
    total_inst = len(grupos)
    hora_curta = dt.datetime.now(BRT).strftime("%d/%m às %H:%M")
    penal_n = m.get("total_penal", 0)
    grandes_n = m.get("total_empresas_grandes", 0)

    partes_dest = []
    if penal_n:
        partes_dest.append(f"{penal_n} em Direito Penal")
    if grandes_n:
        partes_dest.append(f"{grandes_n} em Empresas Grandes")
    linha_dest = f"Destaques: {' • '.join(partes_dest)}." if partes_dest else "Sem destaques especiais hoje."

    itens_grupos = [
        (
            nome,
            grp,
            all(bool(v.get("banco_talentos")) for v in grp),
            max((v.get("score") or {}).get("nota_geral", 0) for v in grp),
        )
        for nome, grp in grupos
    ]
    itens_grupos.sort(key=lambda x: (0 if x[2] else 1, x[3]), reverse=True)

    top_snippets = []
    for nome, grp, _all_bt, nota in itens_grupos[:2]:
        tag = " (Penal)" if any(v.get("destaque_penal") for v in grp) else (" (Grande)" if any(v.get("destaque_empresa_grande") for v in grp) else "")
        qty_str = f" ({len(grp)})" if len(grp) > 1 else ""
        top_snippets.append(f"{nome.split(' (')[0]}{qty_str}{tag} {nota:.1f}/10")

    linhas = [
        f"Radar Direito ({hora_curta}): {m['total_ativas']} vagas em {total_inst} instituições ({m['novas_hoje']} novas).",
        linha_dest,
    ]
    if top_snippets:
        linhas.append(f"Top: {' • '.join(top_snippets)}.")
    return "\n".join(linhas).strip() + "\n"


def _extrair_atividades(v: dict[str, Any], max_itens: int = 2, max_chars: int = 120) -> str:
    p = v.get("pratica")
    if isinstance(p, dict):
        brutos = p.get("atribuicoes_vaga") or []
    elif isinstance(p, list):
        brutos = p
    elif isinstance(p, str):
        brutos = [p]
    else:
        brutos = []

    ruido = (
        "para nós, a diversidade",
        "buscamos profissionais",
        "oferecemos treinamento",
        "venha fazer parte",
        "somos um escritório",
        "nossa cultura",
        "trabalhar conosco",
        "sobre nós",
        "se você não encontrou",
        "banco de talentos",
        "cadastre-se",
        "inscreva-se",
        "reforçamos que",
        "acreditamos na",
        "requisitos:",
        "benefícios:",
        "etapas do processo",
    )
    limpos: list[str] = []
    for item in brutos:
        txt = re.sub(r"\s+", " ", str(item or "")).strip(" •-–;:")
        if not txt or len(txt) < 12:
            continue
        low = txt.lower()
        if txt.endswith(":") or any(r in low for r in ruido):
            continue
        if "você atuará em" in low or "suas responsabilidades" in low:
            continue
        limpos.append(txt)
        if len(limpos) >= max_itens:
            break

    if not limpos:
        return ""
    junto = "; ".join(limpos)
    if len(junto) > max_chars:
        junto = junto[: max_chars - 1].rsplit(" ", 1)[0].rstrip(",;.") + "…"
    return junto


def _dominio_curto(url: str) -> str:
    from urllib.parse import urlparse

    host = urlparse(url or "").netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host or "link-da-vaga"


def _fmt_local_mod(v: dict[str, Any]) -> str:
    loc = str(v.get("localizacao") or "").strip()
    mod = str(v.get("modalidade") or "").strip()
    if " - " in loc:
        cidade, uf = loc.rsplit(" - ", 1)
        loc_fmt = f"{cidade.strip()} ({uf.strip()})"
    else:
        loc_fmt = loc
    if mod and mod.lower() in loc_fmt.lower():
        return loc_fmt
    return f"{loc_fmt} · {mod}".strip(" ·")


def _fmt_area_nota(v: dict[str, Any]) -> str:
    area = str(v.get("area") or v.get("titulo") or "").strip()
    lt = v.get("lado_trabalhista")
    if isinstance(lt, dict) and lt.get("lado_curto"):
        if "trabalh" in area.lower():
            area = f"{area} · {lt['lado_curto']}"
        else:
            area = f"{area} · Trab.: {lt['lado_curto']}"
    return area


def gerar_nota_diaria(payload_completo: dict[str, Any]) -> str:
    m = payload_completo["meta"]
    vagas = payload_completo["vagas"]
    grupos_todos = agrupar_por_instituicao(vagas)
    novas = [v for v in vagas if v.get("nova_hoje")]
    antigas = [v for v in vagas if not v.get("nova_hoje")]

    data_curta = m["atualizado_br"].split(" ")[0][:5] if m.get("atualizado_br") else ""

    def _tags(grp: list[dict[str, Any]]) -> str:
        tags = []
        if any(v.get("destaque_penal") for v in grp):
            tags.append("★ Penal")
        if any(v.get("destaque_empresa_grande") for v in grp):
            tags.append("★ Grande")
        return f" · {' · '.join(tags)}" if tags else ""

    def _fmt_detalhado(subset: list[dict[str, Any]]) -> list[str]:
        linhas_sec: list[str] = []
        for idx, (nome, grp) in enumerate(agrupar_por_instituicao(subset), start=1):
            tag_str = _tags(grp)
            if len(grp) == 1:
                v = grp[0]
                linhas_sec.append(f"{idx}. {nome}{tag_str} · ({v['score']['nota_geral']:.1f}/10)")
                linhas_sec.append(f"– {_fmt_area_nota(v)}")
                linhas_sec.append(f"– {_fmt_local_mod(v)}")
                bolsa_hor = [
                    x
                    for x in (
                        (v.get("remuneracao") or {}).get("texto"),
                        (v.get("horario") or {}).get("texto"),
                    )
                    if x
                ]
                if bolsa_hor:
                    linhas_sec.append(f"– {' · '.join(bolsa_hor)}")
                ativ = _extrair_atividades(v)
                if ativ:
                    linhas_sec.append(f"– {ativ}")
                if v.get("prazo_label"):
                    linhas_sec.append(f"– Prazo: {v['prazo_label']}")
                linhas_sec.append("")
                linhas_sec.append(f"{v['link_candidatura']}")
                linhas_sec.append("")
            else:
                max_nota = max(v["score"]["nota_geral"] for v in grp)
                linhas_sec.append(f"{idx}. {nome} ({len(grp)} vagas) · até {max_nota:.1f}/10{tag_str}")
                for v in grp:
                    meta = [f"{v['score']['nota_geral']:.1f}", v["modalidade"]]
                    lt = v.get("lado_trabalhista")
                    if isinstance(lt, dict) and lt.get("lado_curto"):
                        meta.append(f"Trab.: {lt['lado_curto']}")
                    if (v.get("remuneracao") or {}).get("texto"):
                        meta.append(v["remuneracao"]["texto"])
                    if v.get("prazo_label"):
                        meta.append(f"Prazo: {v['prazo_label']}")
                    linhas_sec.append(f"– {v['titulo']} ({' · '.join(meta)})")
                    linhas_sec.append(f"{v['link_candidatura']}")
                linhas_sec.append("")
        return linhas_sec

    def _fmt_basico(subset: list[dict[str, Any]], start_idx: int = 1) -> list[str]:
        linhas_sec: list[str] = []
        idx = start_idx
        for nome, grp in agrupar_por_instituicao(subset):
            tag_str = _tags(grp)
            if len(grp) == 1:
                v = grp[0]
                partes = [v["localizacao"], v["modalidade"]]
                if (v.get("remuneracao") or {}).get("texto"):
                    partes.append(v["remuneracao"]["texto"])
                linhas_sec.append(f"{idx}. {nome}{tag_str} — {_fmt_area_nota(v)}")
                linhas_sec.append(" · ".join(partes))
                linhas_sec.append(v["link_candidatura"])
                linhas_sec.append("")
                idx += 1
            else:
                max_nota = max(v["score"]["nota_geral"] for v in grp)
                linhas_sec.append(f"{nome} ({len(grp)} vagas) · até {max_nota:.1f}{tag_str}")
                for v in grp:
                    bolsa = (v.get("remuneracao") or {}).get("texto")
                    linha_v = f"– {_fmt_area_nota(v)} ({v['score']['nota_geral']:.1f} · {v['modalidade']})"
                    if bolsa:
                        linha_v += f" · {bolsa}"
                    linhas_sec.append(linha_v)
                    linhas_sec.append(v["link_candidatura"])
                linhas_sec.append("")
        return linhas_sec

    linhas = [
        f"🌸 Radar Direito · {data_curta}",
        f"{m['novas_hoje']} novas hoje · {m['total_ativas']} abertas ({len(grupos_todos)} inst.)",
        "",
    ]

    if novas:
        linhas.extend(_fmt_detalhado(novas))
    else:
        linhas.append("Nenhuma vaga nova hoje — destaques abaixo continuam abertos.")
        linhas.append("")

    if antigas:
        linhas.append(f"📌 ANTERIORES AINDA ABERTAS ({len(antigas)})")
        linhas.append("")
        start_idx = len(agrupar_por_instituicao(novas)) + 1 if novas else 1
        linhas.extend(_fmt_basico(antigas, start_idx=start_idx))

    linhas.extend(
        [
            f"🔗 Painel completo: {SITE_URL}",
            f"Atualizado: {m['atualizado_br']}",
        ]
    )
    return "\n".join(linhas).strip() + "\n"


def gerar_nota_diaria_html(payload_completo: dict[str, Any]) -> str:
    import html as _html

    m = payload_completo["meta"]
    vagas = payload_completo["vagas"]
    grupos_todos = agrupar_por_instituicao(vagas)
    novas = [v for v in vagas if v.get("nova_hoje")]
    antigas = [v for v in vagas if not v.get("nova_hoje")]
    data_curta = m["atualizado_br"].split(" ")[0][:5] if m.get("atualizado_br") else ""

    def esc(s: Any) -> str:
        return _html.escape(str(s or ""))

    def _tags(grp: list[dict[str, Any]]) -> str:
        tags = []
        if any(v.get("destaque_penal") for v in grp):
            tags.append("★ Penal")
        if any(v.get("destaque_empresa_grande") for v in grp):
            tags.append("★ Grande")
        return f" · {' · '.join(tags)}" if tags else ""

    def _render_grupos(subset: list[dict[str, Any]], detalhado: bool = True, start_idx: int = 1) -> list[str]:
        blocos: list[str] = []
        for idx, (nome, grp) in enumerate(agrupar_por_instituicao(subset), start=start_idx):
            tag_str = _tags(grp)
            if len(grp) == 1:
                v = grp[0]
                u = v["link_candidatura"]
                if detalhado:
                    blocos.append(f'<p class="inst"><b>{idx}. {esc(nome)}{esc(tag_str)} · {v["score"]["nota_geral"]:.1f}/10</b></p>')
                    blocos.append('<div class="bullets">')
                    blocos.append(f'<div>– {esc(_fmt_area_nota(v))}</div>')
                    blocos.append(f'<div>– {esc(_fmt_local_mod(v))}</div>')
                    bh = [x for x in ((v.get("remuneracao") or {}).get("texto"), (v.get("horario") or {}).get("texto")) if x]
                    if bh:
                        blocos.append(f'<div>– {esc(" · ".join(bh))}</div>')
                    ativ = _extrair_atividades(v)
                    if ativ:
                        blocos.append(f'<div>– {esc(ativ)}</div>')
                    if v.get("prazo_label"):
                        blocos.append(f'<div>– Prazo: {esc(v["prazo_label"])}</div>')
                    blocos.append('</div>')
                    blocos.append(f'<p class="link-wrap"><a href="{esc(u)}">{esc(_dominio_curto(u))}</a></p>')
                else:
                    partes = [_fmt_local_mod(v)]
                    if (v.get("remuneracao") or {}).get("texto"):
                        partes.append(v["remuneracao"]["texto"])
                    blocos.append(f'<p class="inst"><b>{idx}. {esc(nome)}{esc(tag_str)}</b> — {esc(_fmt_area_nota(v))}</p>')
                    blocos.append(f'<div class="bullets"><div>{esc(" · ".join(partes))}</div></div>')
                    blocos.append(f'<p class="link-wrap"><a href="{esc(u)}">{esc(_dominio_curto(u))}</a></p>')
            else:
                mx = max(v["score"]["nota_geral"] for v in grp)
                blocos.append(f'<p class="inst"><b>{idx}. {esc(nome)} ({len(grp)} vagas) · até {mx:.1f}/10{esc(tag_str)}</b></p>')
                blocos.append('<div class="bullets">')
                for v in grp:
                    meta = [f"{v['score']['nota_geral']:.1f}", v["modalidade"]]
                    if (v.get("remuneracao") or {}).get("texto"):
                        meta.append(v["remuneracao"]["texto"])
                    if v.get("prazo_label"):
                        meta.append(f"Prazo: {v['prazo_label']}")
                    u = v["link_candidatura"]
                    blocos.append(
                        f'<div>– {esc(v["titulo"])} ({esc(" · ".join(meta))})<br>'
                        f'<a class="inline-link" href="{esc(u)}">{esc(_dominio_curto(u))}</a></div>'
                    )
                blocos.append('</div>')
        return blocos

    corpo: list[str] = []
    if novas:
        corpo.extend(_render_grupos(novas, detalhado=True, start_idx=1))
    else:
        corpo.append('<p class="sub">Nenhuma vaga nova hoje — destaques abaixo continuam abertos.</p>')
    if antigas:
        corpo.append(f'<h3 class="sep">📌 ANTERIORES AINDA ABERTAS ({len(antigas)})</h3>')
        start_idx = len(agrupar_por_instituicao(novas)) + 1 if novas else 1
        corpo.extend(_render_grupos(antigas, detalhado=False, start_idx=start_idx))

    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>🌸 Radar Direito</title>'
        '<style>'
        ':root{--bg:#fff;--fg:#1c1c1e;--muted:#48484a;--link:#c89200;--sep:#e5e5ea}'
        '@media(prefers-color-scheme:dark){:root{--bg:#1c1c1e;--fg:#f2f2f7;--muted:#c7c7cc;--link:#ffd60a;--sep:#38383a}}'
        'body{margin:0;padding:24px 20px 48px;background:var(--bg);color:var(--fg);'
        'font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,sans-serif;font-size:15px;line-height:1.45}'
        'main{max-width:520px;margin:0 auto}'
        'h1{margin:0 0 6px;font-size:26px;font-weight:800;letter-spacing:-0.02em}'
        '.sub{margin:0 0 22px;color:var(--muted);font-size:14.5px}'
        '.inst{margin:20px 0 6px;font-size:15.5px;line-height:1.35}'
        '.bullets{padding-left:16px;color:var(--muted);display:flex;flex-direction:column;gap:3px}'
        '.link-wrap{margin:10px 0 0}'
        'a{color:var(--link);text-decoration:underline;text-underline-offset:2px;font-weight:500}'
        '.inline-link{font-size:13.5px}'
        '.sep{margin:28px 0 8px;padding-top:16px;border-top:1px solid var(--sep);font-size:13px;letter-spacing:.03em;color:var(--muted)}'
        'footer{margin-top:32px;padding-top:14px;border-top:1px solid var(--sep);color:var(--muted);font-size:13px}'
        '</style></head><body><main>'
        f'<h1>🌸 Radar Direito · {esc(data_curta)}</h1>'
        f'<p class="sub">{m["novas_hoje"]} novas hoje · {m["total_ativas"]} abertas ({len(grupos_todos)} inst.)</p>'
        + "\n".join(corpo)
        + f'<footer>🔗 <a href="{esc(SITE_URL)}">Painel completo</a> · Atualizado: {esc(m["atualizado_br"])}</footer>'
        + "</main></body></html>\n"
    )


def gerar_widget_html(payload_completo: dict[str, Any], dark: bool = False) -> str:
    import html as _html

    m = payload_completo["meta"]
    vagas = payload_completo["vagas"]
    grupos = agrupar_por_instituicao(vagas)
    data_curta = m["atualizado_br"].split(" ")[0][:5] if m.get("atualizado_br") else ""

    def esc(s: Any) -> str:
        return _html.escape(str(s or ""))

    def _tags(grp: list[dict[str, Any]]) -> str:
        tags = []
        if any(v.get("destaque_penal") for v in grp):
            tags.append("★ Penal")
        if any(v.get("destaque_empresa_grande") for v in grp):
            tags.append("★ Grande")
        return f" · {' · '.join(tags)}" if tags else ""

    cards: list[str] = []
    # Mostra os 2 primeiros grupos lado a lado no formato exato do widget Médio do iPhone (360x170 @3x)
    exibidos = grupos[:2]
    for idx, (nome, grp) in enumerate(exibidos, start=1):
        tag_str = _tags(grp)
        v = grp[0]
        max_nota = max(x["score"]["nota_geral"] for x in grp)
        if len(grp) == 1:
            cabecalho = f"{idx}. {nome}{tag_str} · {max_nota:.1f}"
        else:
            cabecalho = f"{idx}. {nome} ({len(grp)}) · até {max_nota:.1f}{tag_str}"

        area_curta = _fmt_area_nota(v).replace("Direito do Trabalho", "Trabalhista")
        linhas_b = [
            f"<div>– {esc(area_curta)}</div>",
            f"<div>– {esc(_fmt_local_mod(v))}</div>",
        ]
        bh = [x for x in ((v.get("remuneracao") or {}).get("texto"), (v.get("horario") or {}).get("texto")) if x]
        if bh:
            linhas_b.append(f"<div>– {esc(' · '.join(bh))}</div>")
        if v.get("prazo_label"):
            linhas_b.append(f"<div>– Prazo: {esc(v['prazo_label'])}</div>")

        dom = _dominio_curto(v["link_candidatura"])
        cards.append(
            '<section class="card">'
            f'<div class="inst">{esc(cabecalho)}</div>'
            f'<div class="bullets">{"".join(linhas_b)}</div>'
            f'<div class="link">{esc(dom)}</div>'
            "</section>"
        )

    restantes = max(0, len(grupos) - len(exibidos))
    rodape = f"+{restantes} inst. · toque p/ ver todas" if restantes else "toque p/ ver todas"
    hora = m["atualizado_br"].split(" às ")[1].split(" ")[0] if " às " in m["atualizado_br"] else ""

    if dark:
        bg, fg, muted, link, border = "#1c1c1e", "#f2f2f7", "#c7c7cc", "#ffd60a", "#2c2c2e"
    else:
        bg, fg, muted, link, border = "#ffffff", "#1c1c1e", "#3a3a3c", "#c89200", "#e5e5ea"

    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><style>'
        f'html,body{{margin:0;padding:0;width:360px;height:170px;overflow:hidden;background:{bg};color:{fg};'
        'font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Liberation Sans","Noto Color Emoji",sans-serif}'
        '.wrap{position:fixed;inset:0;box-sizing:border-box;padding:13px 16px 10px;display:flex;flex-direction:column}'
        'header{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:9px}'
        'h1{margin:0;font-size:15px;font-weight:800;letter-spacing:-0.02em;white-space:nowrap}'
        f'.sub{{margin:0;font-size:10px;color:{muted};white-space:nowrap}}'
        '.grid{display:grid;grid-template-columns:1fr 1fr;gap:0;flex:1;min-height:0}'
        '.card{display:flex;flex-direction:column;min-width:0;padding-right:10px}'
        f'.card+.card{{padding-left:10px;padding-right:0;border-left:1px solid {border}}}'
        '.inst{font-size:11px;font-weight:700;line-height:1.25;margin-bottom:4px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}'
        f'.bullets{{padding-left:8px;font-size:10px;line-height:1.38;color:{muted}}}'
        '.bullets div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
        f'.link{{margin-top:auto;padding-top:4px;font-size:10px;font-weight:500;color:{link};text-decoration:underline;text-underline-offset:1.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}'
        f'footer{{margin-top:7px;padding-top:5px;border-top:1px solid {border};font-size:9.5px;color:{muted};display:flex;justify-content:space-between}}'
        '</style></head><body><div class="wrap">'
        f'<header><h1>🌸 Radar Direito · {esc(data_curta)}</h1>'
        f'<p class="sub">{m["novas_hoje"]} novas · {m["total_ativas"]} abertas</p></header>'
        f'<div class="grid">{"".join(cards)}</div>'
        f'<footer><span>{esc(rodape)}</span><span>{esc(hora)}</span></footer>'
        "</div></body></html>\n"
    )


def renderizar_widgets_png(payload_completo: dict[str, Any]) -> list[Path]:
    import shutil
    import subprocess
    import tempfile

    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        print("  [Widget PNG] Chrome/Chromium não encontrado — pulando geração de PNG.", file=sys.stderr)
        return []

    gerados: list[Path] = []
    with tempfile.TemporaryDirectory() as tmp:
        for dark, nome_arq in [(False, "widget.png"), (True, "widget-dark.png")]:
            html_path = Path(tmp) / f"{nome_arq}.html"
            html_path.write_text(gerar_widget_html(payload_completo, dark=dark), encoding="utf-8")
            out_path = OUT_DIR / nome_arq
            cmd = [
                chrome,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--hide-scrollbars",
                "--force-device-scale-factor=3",
                "--window-size=360,170",
                f"--screenshot={out_path}",
                html_path.resolve().as_uri(),
            ]
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if res.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000:
                    gerados.append(out_path)
                else:
                    print(f"  [Widget PNG] Falha ao renderizar {nome_arq}: {res.stderr[:200]}", file=sys.stderr)
            except Exception as exc:
                print(f"  [Widget PNG] Erro ao renderizar {nome_arq}: {exc}", file=sys.stderr)
    return gerados


def gerar_feed_rss(payload_completo: dict[str, Any]) -> str:
    import datetime as _dt
    import html as _html
    from email.utils import format_datetime

    m = payload_completo["meta"]
    vagas = sorted(
        payload_completo["vagas"],
        key=lambda v: (0 if v.get("nova_hoje") else 1, -v["score"]["nota_geral"]),
    )
    pub_date = format_datetime(_dt.datetime.now(_dt.timezone.utc))

    items: list[str] = []
    for v in vagas:
        inst = v["instituicao"]["nome"]
        nota = f"{v['score']['nota_geral']:.1f}/10"
        tags = []
        if v.get("nova_hoje"):
            tags.append("NOVA")
        if v.get("destaque_penal"):
            tags.append("★ Penal")
        if v.get("destaque_empresa_grande"):
            tags.append("★ Grande")
        prefixo = f"[{' · '.join(tags)}] " if tags else ""
        titulo = f"{prefixo}{inst} · {v['titulo']} ({nota})"

        detalhes = [_fmt_local_mod(v)]
        lt = v.get("lado_trabalhista")
        if isinstance(lt, dict) and lt.get("lado_curto"):
            detalhes.append(f"Trab.: {lt['lado_curto']}")
        if (v.get("remuneracao") or {}).get("texto"):
            detalhes.append(v["remuneracao"]["texto"])
        if (v.get("horario") or {}).get("texto"):
            detalhes.append(v["horario"]["texto"])
        if v.get("prazo_label"):
            detalhes.append(f"Prazo: {v['prazo_label']}")
        desc = " · ".join(detalhes)

        link = _html.escape(v["link_candidatura"])
        guid = _html.escape(v["id"])
        items.append(
            "    <item>\n"
            f"      <title>{_html.escape(titulo)}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"false\">{guid}</guid>\n"
            f"      <pubDate>{pub_date}</pubDate>\n"
            f"      <description>{_html.escape(desc)}</description>\n"
            "    </item>"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>🌸 Radar de Estágios em Direito</title>\n"
        f"    <link>{_html.escape(SITE_URL)}</link>\n"
        f"    <description>{m['novas_hoje']} novas hoje · {m['total_ativas']} abertas ({m['atualizado_br']})</description>\n"
        "    <language>pt-BR</language>\n"
        f"    <lastBuildDate>{pub_date}</lastBuildDate>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def executar() -> int:
    hoje = today_brt()
    instituicoes = carregar_instituicoes()
    todas_vagas: list[dict[str, Any]] = []
    status_fontes: list[dict[str, Any]] = []

    print(f"[Radar Direito] Iniciando coleta em {now_brt_label()}...")

    for nome, fn in [
        ("Gupy", lambda: coletar_gupy(hoje)),
        ("Remotar", lambda: coletar_remotar(hoje)),
        ("LinkedIn", lambda: coletar_linkedin(hoje)),
        ("CIEE-RS", coletar_cieers),
        ("DPE-RS", lambda: coletar_dpers(hoje)),
        ("TRF4", coletar_trf4),
        ("MPRS", coletar_mprs),
    ]:
        try:
            vs, st = fn()
            print(f"  [{nome}] bruto={st['encontradas_brutas']} aprovadas={st['aprovadas']} status={st['status']}")
            todas_vagas.extend(vs)
            status_fontes.append(st)
        except Exception as exc:
            print(f"  [{nome}] ERRO: {exc}", file=sys.stderr)
            status_fontes.append(
                {
                    "nome": nome,
                    "url": "",
                    "status": "erro",
                    "encontradas_brutas": 0,
                    "aprovadas": 0,
                    "observacao": f"Erro inesperado: {exc}",
                }
            )

    status_fontes.extend(fontes_referencia_fixas())

    # Deduplica antes e depois de normalizar nome da instituição
    dedup = deduplicar_vagas(todas_vagas)
    enriquecidas = [enriquecer_vaga(v, instituicoes) for v in dedup]
    finais = deduplicar_vagas(enriquecidas)

    aplicar_historico_novidades(finais, hoje)

    finais.sort(
        key=lambda x: (
            x["score"]["nota_geral"],
            1 if x.get("nova_hoje") else 0,
            x.get("prazo_iso") or "9999-12-31",
        ),
        reverse=True,
    )

    total_poa = sum(1 for v in finais if v["escopo_geo"] == "Porto Alegre")
    total_remoto = sum(1 for v in finais if v["modalidade"] == "Remoto" and v["escopo_geo"] != "Porto Alegre")
    novas_hoje = sum(1 for v in finais if v.get("nova_hoje"))
    publicas = sum(1 for v in finais if v["instituicao"]["natureza"] == "Pública")
    privadas = len(finais) - publicas
    total_penal = sum(1 for v in finais if v.get("destaque_penal"))
    total_grandes = sum(1 for v in finais if v.get("destaque_empresa_grande"))
    total_trabalhista = sum(1 for v in finais if v.get("lado_trabalhista"))
    total_instituicoes = len({v["instituicao"]["nome"] for v in finais})

    payload = {
        "meta": {
            "titulo": "Radar de Estágios em Direito",
            "escopo": "Estágio de Graduação em Direito • Porto Alegre (Presencial, Híbrido ou Remoto) • RMPOA e demais localidades (Exclusivamente Remoto)",
            "atualizado_em": now_brt_iso(),
            "atualizado_br": now_brt_label(),
            "horario_agendado": "14h00 (horário de Brasília)",
            "data_referencia": hoje.isoformat(),
            "site_url": SITE_URL,
            "total_ativas": len(finais),
            "total_instituicoes": total_instituicoes,
            "novas_hoje": novas_hoje,
            "total_poa": total_poa,
            "total_remoto": total_remoto,
            "total_publicas": publicas,
            "total_privadas": privadas,
            "total_penal": total_penal,
            "total_empresas_grandes": total_grandes,
            "total_trabalhista": total_trabalhista,
            "formula_score": "Nota Geral (0–10) = 40% Aprendizado + 30% Crescimento + 30% Efetivação. Em órgãos públicos, a efetivação direta depende de concurso público.",
            "fontes": status_fontes,
        },
        "vagas": finais,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    VAGAS_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    widget_payload = gerar_widget_json(payload)
    WIDGET_OUT.write_text(json.dumps(widget_payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    nota_txt = gerar_nota_diaria(payload)
    NOTA_OUT.write_text(nota_txt, encoding="utf-8")

    nota_html = gerar_nota_diaria_html(payload)
    (OUT_DIR / "nota-diaria.html").write_text(nota_html, encoding="utf-8")

    (OUT_DIR / "feed.xml").write_text(gerar_feed_rss(payload), encoding="utf-8")

    notif_txt = gerar_notificacao(payload)
    NOTIF_OUT.write_text(notif_txt, encoding="utf-8")

    pngs = renderizar_widgets_png(payload)

    print(
        f"[Radar Direito] Concluído: {len(finais)} vagas únicas "
        f"(Novas: {novas_hoje} | POA: {total_poa} | Remoto: {total_remoto} | "
        f"Penal: {total_penal} | Grandes: {total_grandes} | Trab: {total_trabalhista} | "
        f"Públicas: {publicas} | Privadas: {privadas})."
    )
    print(f"  -> {VAGAS_OUT} ({VAGAS_OUT.stat().st_size:,} bytes)")
    print(f"  -> {WIDGET_OUT} ({WIDGET_OUT.stat().st_size:,} bytes)")
    print(f"  -> {NOTA_OUT} ({NOTA_OUT.stat().st_size:,} bytes)")
    print(f"  -> {NOTIF_OUT} ({NOTIF_OUT.stat().st_size:,} bytes)")
    for p in pngs:
        print(f"  -> {p} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(executar())
