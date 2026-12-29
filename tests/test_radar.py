import base64
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import atualizar_radar as ar  # noqa: E402


class TestRadarEstagiosDireito(unittest.TestCase):
    def setUp(self) -> None:
        self.instituicoes = ar.carregar_instituicoes()

    def test_criterio_geografico_porto_alegre(self) -> None:
        self.assertTrue(ar.passa_criterio_geografico("Presencial", "Porto Alegre", "Estágio em Direito"))
        self.assertTrue(ar.passa_criterio_geografico("Híbrido", "Porto Alegre", "Estágio em Direito"))
        self.assertTrue(ar.passa_criterio_geografico("Remoto", "Porto Alegre", "Estágio em Direito"))

    def test_criterio_geografico_outras_cidades_apenas_remoto(self) -> None:
        self.assertFalse(ar.passa_criterio_geografico("Presencial", "Canoas", "Estágio em Direito"))
        self.assertFalse(ar.passa_criterio_geografico("Híbrido", "Cachoeirinha", "Estágio em Direito"))
        self.assertFalse(ar.passa_criterio_geografico("Híbrido", "São Paulo", "Estágio em Direito"))
        self.assertFalse(ar.passa_criterio_geografico("Presencial", "Novo Hamburgo", "Estágio em Direito"))
        self.assertTrue(ar.passa_criterio_geografico("Remoto", "São Paulo", "Estágio em Direito - Remoto"))
        self.assertTrue(ar.passa_criterio_geografico("Remoto", "", "Estágio em Direito"))

    def test_rejeita_falso_remoto(self) -> None:
        self.assertFalse(
            ar.passa_criterio_geografico(
                "Remoto",
                "",
                "Estágio em Direito",
                descricao="Modelo híbrido: 3x por semana presencial no escritório em São Paulo.",
            )
        )
        self.assertFalse(
            ar.passa_criterio_geografico(
                "Remoto",
                "São Paulo",
                "Estágio em Direito - SP",
                descricao="Atuação na sede.",
            )
        )

    def test_filtro_estagio_direito(self) -> None:
        self.assertTrue(ar.eh_estagio_direito("Estágio em Direito - Trabalhista", "vacancy_type_internship"))
        self.assertTrue(ar.eh_estagio_direito("Estagiário(a) de Direito | PI & Digital | POA", "vacancy_type_internship"))
        self.assertTrue(ar.eh_estagio_direito("Estágio Jurídico Tributário", ""))
        self.assertFalse(ar.eh_estagio_direito("Advogado Pleno - Contencioso Cível", "vacancy_type_effective"))
        self.assertFalse(ar.eh_estagio_direito("Analista – Bacharel em Direito", "vacancy_type_effective"))
        self.assertFalse(ar.eh_estagio_direito("Estágio em Engenharia Civil", "vacancy_type_internship"))
        self.assertFalse(ar.eh_estagio_direito("ESTETICISTA", "estagio", sector="ESTETICISTA"))
        self.assertFalse(ar.eh_estagio_direito("Estágio em TI | POA", "vacancy_type_internship"))
        self.assertFalse(ar.eh_estagio_direito("Professor I - Direito", "vacancy_type_effective"))
        # Rejeita pós-graduação e residência jurídica
        self.assertFalse(ar.eh_estagio_direito("22356 - PÓS GRADUAÇÃO EM ANDAMENTO - DIREITO: Criminal", "estagio"))
        self.assertFalse(ar.eh_estagio_direito("Residência Jurídica - Direito Penal", "residencia"))
        self.assertFalse(ar.eh_estagio_direito("Estágio em Direito", "vacancy_type_internship", requisitos="Pós-graduação em andamento"))
        # Aceita graduação mesmo se benefícios/descrição citarem desconto em pós-graduação
        self.assertTrue(
            ar.eh_estagio_direito(
                "Estágio em Direito - Cível",
                "vacancy_type_internship",
                descricao="Benefícios incluem desconto em pós-graduação e cursos.",
                requisitos="Cursando graduação em Direito do 3º ao 7º semestre.",
            )
        )

    def test_decode_gupy_job_id_base64(self) -> None:
        token = base64.b64encode(json.dumps({"jobId": 12981463, "source": "gupy_portal"}).encode()).decode()
        url_b64 = f"https://soutocorrea.gupy.io/job/{token}?jobBoardSource=gupy_portal"
        url_plain = "https://soutocorrea.gupy.io/jobs/12981463"
        self.assertEqual(ar.decode_gupy_job_id(url_b64), "12981463")
        self.assertEqual(ar.decode_gupy_job_id(url_plain), "12981463")

    def test_deduplicacao_multicamada(self) -> None:
        v1 = {
            "id": "gupy:12981463",
            "chave_plataforma": "gupy:12981463",
            "titulo": "Estágio em Direito - Trabalhista",
            "instituicao": {"nome": "Souto Correa Advogados", "natureza": "Privada"},
            "cidade": "Porto Alegre",
            "modalidade": "Híbrido",
            "remuneracao": {"texto": None, "valor_num": None},
            "beneficios": {"itens": []},
            "horario": {"texto": None},
            "pratica": {"atribuicoes_vaga": []},
            "link_candidatura": "https://soutocorrea.gupy.io/jobs/12981463?jobBoardSource=gupy_portal",
            "fontes": [{"nome": "Gupy", "url": "https://soutocorrea.gupy.io/jobs/12981463"}],
        }
        v2 = {
            "id": "gupy:12981463",
            "chave_plataforma": "gupy:12981463",
            "titulo": "Estágio em Direito - Trabalhista",
            "instituicao": {"nome": "Souto Correa Advogados", "natureza": "Privada"},
            "cidade": "Porto Alegre",
            "modalidade": "Híbrido",
            "remuneracao": {"texto": "R$ 2.100,00/mês", "valor_num": 2100.0},
            "beneficios": {"itens": ["Caju"]},
            "horario": {"texto": "30h semanais"},
            "pratica": {"atribuicoes_vaga": ["Elaborar petições"]},
            "link_candidatura": "https://soutocorrea.gupy.io/jobs/12981463?utm_source=remotar",
            "fontes": [{"nome": "Remotar", "url": "https://remotar.com.br/job/123"}],
        }
        res = ar.deduplicar_vagas([v1, v2])
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["remuneracao"]["texto"], "R$ 2.100,00/mês")
        self.assertEqual(len(res[0]["fontes"]), 2)

        # Duplicata semântica CIEE-RS
        c1 = {
            "id": "cieers:1",
            "chave_plataforma": "cieers:1",
            "titulo": "Estágio em Direito Trabalhista (Cód. 26/72405-8 01)",
            "instituicao": {"nome": "Escritório / Empresa confidencial via CIEE-RS (Praia De Belas)", "natureza": "Privada"},
            "cidade": "Porto Alegre",
            "modalidade": "Presencial",
            "remuneracao": {"texto": "R$ 1.973,68/mês", "valor_num": 1973.68},
            "fontes": [{"nome": "CIEE-RS", "url": "https://cieers.org.br/conjuntos/vagas?cidades=14"}],
        }
        c2 = dict(c1, id="cieers:2", chave_plataforma="cieers:2", titulo="Estágio em Direito Trabalhista (Cód. 26/71861-9 01)")
        self.assertEqual(len(ar.deduplicar_vagas([c1, c2])), 1)

        # DPE-RS editais distintos com token sem '=' na query string NÃO devem colapsar
        d1 = {
            "id": "dpers:22342",
            "chave_plataforma": "dpers:22342",
            "titulo": "22342 - DIREITO Júri",
            "instituicao": {"nome": "DPE-RS", "natureza": "Pública"},
            "cidade": "Porto Alegre",
            "modalidade": "Presencial",
            "link_candidatura": "https://estagios.defensoria.rs.def.br/portal/logincandidato.aspx?tokenA",
            "fontes": [],
        }
        d2 = dict(d1, id="dpers:22356", chave_plataforma="dpers:22356", titulo="22356 - DIREITO Criminal", link_candidatura="https://estagios.defensoria.rs.def.br/portal/logincandidato.aspx?tokenB")
        self.assertEqual(len(ar.deduplicar_vagas([d1, d2])), 2)

    def test_enriquecimento_apenas_dados_confirmados_e_score_orgao_publico(self) -> None:
        v_pub = {
            "id": "dpers:22342",
            "titulo": "22342 - ENSINO SUPERIOR - DIREITO - Defensoria Pública",
            "instituicao": {"nome": "Defensoria Pública do Estado do RS (DPE-RS)", "natureza": "Pública"},
            "cidade": "Porto Alegre",
            "modalidade": "Presencial",
            "escopo_geo": "Porto Alegre",
            "nivel": "Graduação",
            "remuneracao": {"texto": None, "valor_num": None},
            "beneficios": {"itens": ["Auxílio-alimentação"]},
            "horario": {"texto": "30h semanais"},
            "pratica": {"atribuicoes_vaga": ["Elaborar minutas de peças processuais"]},
            "descricao_resumo": "Pesquisa de doutrina e jurisprudência e acompanhamento de audiências.",
            "link_candidatura": "https://estagios.defensoria.rs.def.br/site",
            "fontes": [],
        }
        enr = ar.enriquecer_vaga(v_pub, self.instituicoes)
        self.assertEqual(enr["instituicao"]["natureza"], "Pública")
        self.assertLessEqual(enr["score"]["efetivacao"], 2.5)
        self.assertGreaterEqual(enr["score"]["aprendizado"], 8.5)
        self.assertNotIn("tipo", enr["score"])
        self.assertNotIn("exemplos_rotina", enr["pratica"])
        self.assertIsNotNone(enr["reputacao"])
        self.assertIsNone(enr["reputacao"]["glassdoor_nota"])  # nunca inventada
        self.assertIsNone(enr["reputacao"]["glassdoor_resumo"])  # sem filler quando não disponível
        self.assertIsNone(enr["reputacao"]["glassdoor_url"])  # sem link de busca genérica
        self.assertIn("tabela oficial", enr["remuneracao"]["texto"].lower())
        pq_pub = enr["score"]["por_que"]
        self.assertTrue(pq_pub["aprendizado"] and pq_pub["crescimento"] and pq_pub["efetivacao"])
        self.assertIn("concurso público", pq_pub["efetivacao"].lower())

        # Privada com destaques/relatos reais (Souto Correa): mantém reputação, sem Glassdoor URL genérica
        v_priv = {
            "id": "gupy:999",
            "titulo": "Estágio em Direito - Cível",
            "instituicao": {"nome": "Souto Correa Advogados", "natureza": "Privada"},
            "cidade": "Porto Alegre",
            "modalidade": "Híbrido",
            "escopo_geo": "Porto Alegre",
            "nivel": "Graduação",
            "remuneracao": {"texto": None, "valor_num": None},
            "beneficios": {"itens": []},
            "horario": {"texto": None},
            "pratica": {"atribuicoes_vaga": []},
            "descricao_resumo": "Atuação na área cível.",
            "link_candidatura": "https://soutocorrea.gupy.io/jobs/999",
            "fontes": [],
        }
        enr_priv = ar.enriquecer_vaga(v_priv, self.instituicoes)
        self.assertIsNone(enr_priv["remuneracao"]["texto"])
        self.assertIsNone(enr_priv["horario"]["texto"])
        self.assertEqual(enr_priv["beneficios"]["itens"], [])
        self.assertNotIn("exemplos_rotina", enr_priv["pratica"])
        self.assertNotIn("estimativa", enr_priv["score"]["justificativa"].lower())
        self.assertIsNotNone(enr_priv["reputacao"])
        self.assertIsNone(enr_priv["reputacao"]["glassdoor_resumo"])
        self.assertIsNone(enr_priv["reputacao"]["glassdoor_url"])
        self.assertTrue(len(enr_priv["reputacao"]["relatos_funcionarios"]) > 0)
        self.assertTrue(all("tipo" not in r for r in enr_priv["reputacao"]["relatos_funcionarios"]))

        # TozziniFreire mantém Glassdoor acessível e URL
        v_tozzini = dict(v_priv, id="gupy:998", instituicao={"nome": "TozziniFreire Advogados", "natureza": "Privada"})
        enr_toz = ar.enriquecer_vaga(v_tozzini, self.instituicoes)
        self.assertIsNotNone(enr_toz["reputacao"])
        self.assertTrue(enr_toz["reputacao"]["glassdoor_disponivel"])
        self.assertTrue(bool(enr_toz["reputacao"]["glassdoor_url"]))

        # Sem Glassdoor e sem destaques relevantes -> reputacao é None
        v_villela = dict(v_priv, id="gupy:997", instituicao={"nome": "GrupoVillela", "natureza": "Privada"})
        self.assertIsNone(ar.enriquecer_vaga(v_villela, self.instituicoes)["reputacao"])
        v_desc = dict(
            v_priv,
            id="gupy:996",
            instituicao={"nome": "Escritório Desconhecido Ltda", "natureza": "Privada"},
            modalidade="Remoto",
            descricao_resumo="Pesquisa de doutrina para clientes.",
            possibilidade_efetivacao=True,
        )
        enr_desc = ar.enriquecer_vaga(v_desc, self.instituicoes)
        self.assertIsNone(enr_desc["reputacao"])
        self.assertIn("+0,4", enr_desc["score"]["por_que"]["aprendizado"])
        self.assertIn("+0,2", enr_desc["score"]["por_que"]["crescimento"])
        self.assertIn("+0,7", enr_desc["score"]["por_que"]["efetivacao"])

    def test_geracao_widget_e_nota_agrupados_sem_rotulos(self) -> None:
        base = {
            "instituicao": {"nome": "Souto Correa Advogados", "natureza": "Privada"},
            "localizacao": "Porto Alegre - RS",
            "cidade": "Porto Alegre",
            "modalidade": "Híbrido",
            "escopo_geo": "Porto Alegre",
            "nivel": "Graduação",
            "remuneracao": {"texto": None, "valor_num": None},
            "beneficios": {"itens": ["VR/VA flexível (Caju)"]},
            "horario": {"texto": None},
            "pratica": {"atribuicoes_vaga": ["Elaboração de petições"]},
            "descricao_resumo": "Equipe trabalhista de alta complexidade.",
            "prazo_iso": "2027-01-04",
            "prazo_label": "04/01/2027",
            "nova_hoje": True,
        }
        v1 = ar.enriquecer_vaga(
            dict(
                base,
                id="gupy:12981463",
                titulo="Estágio em Direito - Trabalhista - Porto Alegre",
                link_candidatura="https://soutocorrea.gupy.io/jobs/12981463",
                fontes=[{"nome": "Gupy", "url": "https://soutocorrea.gupy.io/jobs/12981463"}],
            ),
            self.instituicoes,
        )
        v2 = ar.enriquecer_vaga(
            dict(
                base,
                id="gupy:12981499",
                titulo="Estágio em Direito - Tributário - Porto Alegre",
                prazo_iso="2027-01-10",
                prazo_label="10/01/2027",
                link_candidatura="https://soutocorrea.gupy.io/jobs/12981499",
                fontes=[{"nome": "Gupy", "url": "https://soutocorrea.gupy.io/jobs/12981499"}],
            ),
            self.instituicoes,
        )
        payload = {
            "meta": {
                "atualizado_em": "2026-12-27T14:00:00-03:00",
                "atualizado_br": "27/12/2026 às 14:00 (Brasília)",
                "total_ativas": 2,
                "novas_hoje": 2,
                "total_poa": 2,
                "total_remoto": 0,
                "fontes": [{"nome": "Gupy", "url": "https://portal.gupy.io", "aprovadas": 2}],
            },
            "vagas": [v1, v2],
        }
        widget = ar.gerar_widget_json(payload)
        w_bytes = len(json.dumps(widget, ensure_ascii=False).encode("utf-8"))
        self.assertLess(w_bytes, 20000)
        self.assertEqual(widget["total_instituicoes"], 1)
        self.assertEqual(len(widget["top_vagas"]), 1)
        self.assertEqual(widget["top_vagas"][0]["qtd_vagas"], 2)
        self.assertIsNone(widget["top_vagas"][0]["bolsa"])

        nota = ar.gerar_nota_diaria(payload)
        self.assertIn("novas hoje", nota)
        self.assertIn("Souto Correa Advogados (2 vagas)", nota)
        self.assertIn("04/01/2027", nota)
        for proibido in ("ESTIM.", "Estimativa", "estimativa", "FATO", "Fato", "A confirmar"):
            self.assertNotIn(proibido, nota)

        notif = ar.gerar_notificacao(payload)
        self.assertIn("2 vagas em 1 instituições", notif)
        self.assertIn("(2)", notif)
        for proibido in ("ESTIM", "Estimativa", "estimativa", "FATO", "Fato", "A confirmar"):
            self.assertNotIn(proibido, notif)

    def test_destaque_direito_penal_sem_falso_positivo_dpers(self) -> None:
        self.assertTrue(ar.eh_direito_penal("22356 - PÓS GRADUAÇÃO: 14 Defensoria Pública Esp Criminal", instituicao="DPE-RS"))
        self.assertTrue(ar.eh_direito_penal("22342 - DIREITO: 6 Defensoria Pública Esp do Júri", instituicao="DPE-RS"))
        self.assertTrue(ar.eh_direito_penal("Estágio em Direito Penal"))
        # Edital cível da DPE-RS que cita 'criminal' apenas na lista padrão de atribuições
        self.assertFalse(
            ar.eh_direito_penal(
                "22352 - PÓS GRADUAÇÃO: 5 Defensoria Pública Cível de 2 Grau",
                descricao="minutas de petições nas áreas cível, criminal, de direito público",
                instituicao="Defensoria Pública do Estado do RS (DPE-RS)",
            )
        )

    def test_detectar_lado_trabalhista(self) -> None:
        souto = ar.encontrar_instituicao("Souto Correa Advogados", self.instituicoes)
        trt4 = ar.encontrar_instituicao("TRT4", self.instituicoes)

        # Confirmado Empregador (defesa de empresas / eSocial)
        r1 = ar.detectar_lado_trabalhista(
            "Estágio em Direito - Trabalhista",
            descricao="Condução de defesa de empresas em reclamatórias e adequação ao eSocial.",
            instituicao_nome="Souto Correa Advogados",
            inst_curada=souto,
        )
        self.assertEqual(r1["lado_curto"], "Empregador")
        self.assertNotIn("tipo", r1)

        # Confirmado Empregador (Direito Empresarial no texto da vaga, caso TozziniFreire)
        r1b = ar.detectar_lado_trabalhista(
            "Estagiário(a) em Direito - Trabalhista",
            descricao="Atuação em 55 áreas do Direito Empresarial.",
            instituicao_nome="TozziniFreire Advogados",
        )
        self.assertEqual(r1b["lado_curto"], "Empregador")

        # Confirmado Empregado
        r2 = ar.detectar_lado_trabalhista(
            "Estágio em Direito Trabalhista",
            descricao="Atuação voltada à defesa dos trabalhadores e ajuizamento de reclamatórias.",
            instituicao_nome="Escritório Trabalhista Popular",
        )
        self.assertEqual(r2["lado_curto"], "Empregado")
        self.assertNotIn("tipo", r2)

        # Sem confirmação no texto -> None (mesmo se a instituição for corporativa)
        self.assertIsNone(
            ar.detectar_lado_trabalhista(
                "Estágio em Direito Trabalhista",
                descricao="Elaboração de peças processuais.",
                instituicao_nome="Souto Correa Advogados",
                inst_curada=souto,
            )
        )

        # Confidencial sem indicação -> None
        self.assertIsNone(
            ar.detectar_lado_trabalhista(
                "Estágio em Direito Trabalhista",
                descricao="Vaga confidencial.",
                instituicao_nome="Escritório confidencial via CIEE-RS",
            )
        )

        # Órgão julgador
        r5 = ar.detectar_lado_trabalhista("Estágio Direito", descricao="Atuação no TRT4", instituicao_nome="TRT4", inst_curada=trt4)
        self.assertEqual(r5["lado_curto"], "Órgão Julgador")

        # Não trabalhista
        self.assertIsNone(ar.detectar_lado_trabalhista("Estágio em Direito Tributário", descricao="CARF e RFB."))

    def test_eh_empresa_grande_e_notificacao_e_pin_widget(self) -> None:
        rbs = ar.encontrar_instituicao("Grupo RBS", self.instituicoes)
        self.assertTrue(ar.eh_empresa_grande("Grupo RBS", rbs))
        self.assertTrue(ar.eh_empresa_grande("Solar Coca-Cola"))
        self.assertTrue(ar.eh_empresa_grande("SBT"))
        self.assertTrue(ar.eh_empresa_grande("CAPEMISA Seguradora e Capitalização"))
        self.assertFalse(ar.eh_empresa_grande("Escritório Pequeno Silva & Cia"))

        v_geral = {"id": "a", "titulo": "Cível", "instituicao": {"nome": "Banca A", "natureza": "Privada"}, "modalidade": "Híbrido", "escopo_geo": "Porto Alegre", "nivel": "Graduação", "remuneracao": {"texto": "R$ 2.000"}, "prazo_iso": "2027-02-01", "prazo_label": "01/02/2027", "link_candidatura": "https://a.test", "nova_hoje": True, "banco_talentos": False, "destaque_penal": False, "destaque_empresa_grande": False, "lado_trabalhista": None, "score": {"nota_geral": 9.3}}
        v_geral_2 = dict(v_geral, id="a2", titulo="Tributário", score={"nota_geral": 8.9})
        v_penal = dict(v_geral, id="b", titulo="Criminal / Júri", instituicao={"nome": "DPE-RS", "natureza": "Pública"}, destaque_penal=True, score={"nota_geral": 6.6})
        v_grande = dict(v_geral, id="c", titulo="Jurídico", instituicao={"nome": "Grupo RBS", "natureza": "Privada"}, destaque_empresa_grande=True, score={"nota_geral": 8.0})
        v_extra = [dict(v_geral, id=f"x{i}", instituicao={"nome": f"Empresa {i}", "natureza": "Privada"}, score={"nota_geral": 8.8 - i * 0.1}) for i in range(16)]
        payload = {
            "meta": {
                "atualizado_em": "2026-12-27T14:00:00-03:00",
                "atualizado_br": "27/12/2026 às 14:00 (Brasília)",
                "total_ativas": 20,
                "novas_hoje": 3,
                "total_poa": 16,
                "total_remoto": 4,
                "total_penal": 1,
                "total_empresas_grandes": 1,
                "fontes": [],
            },
            "vagas": [v_geral, v_geral_2, v_penal, v_grande, *v_extra],
        }
        w = ar.gerar_widget_json(payload)
        self.assertEqual(len(w["top_vagas"]), 15)
        self.assertEqual(len({x["instituicao"] for x in w["top_vagas"]}), 15)
        top3_insts = {x["instituicao"] for x in w["top_vagas"][:3]}
        self.assertIn("Banca A", top3_insts)
        self.assertIn("DPE-RS", top3_insts)  # Penal pinado no Top 3
        self.assertIn("Grupo RBS", top3_insts)  # Grande pinada no Top 3
        banca_a = next(x for x in w["top_vagas"] if x["instituicao"] == "Banca A")
        self.assertEqual(banca_a["qtd_vagas"], 2)

        notif = ar.gerar_notificacao(payload)
        self.assertIn("Direito Penal", notif)
        self.assertIn("Empresas Grandes", notif)
        self.assertLess(len(notif), 400)


if __name__ == "__main__":
    unittest.main()
