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
            "remuneracao": {"texto": None, "valor_num": None, "tipo": "estimativa"},
            "beneficios": {"itens": [], "tipo": "estimativa"},
            "horario": {"texto": None, "tipo": "estimativa"},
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
            "remuneracao": {"texto": "R$ 2.100,00/mês", "valor_num": 2100.0, "tipo": "fato"},
            "beneficios": {"itens": ["Caju"], "tipo": "fato"},
            "horario": {"texto": "30h semanais", "tipo": "fato"},
            "pratica": {"atribuicoes_vaga": ["Elaborar petições"]},
            "link_candidatura": "https://soutocorrea.gupy.io/jobs/12981463?utm_source=remotar",
            "fontes": [{"nome": "Remotar", "url": "https://remotar.com.br/job/123"}],
        }
        res = ar.deduplicar_vagas([v1, v2])
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["remuneracao"]["tipo"], "fato")
        self.assertEqual(len(res[0]["fontes"]), 2)

        # Duplicata semântica CIEE-RS
        c1 = {
            "id": "cieers:1",
            "chave_plataforma": "cieers:1",
            "titulo": "Estágio em Direito Trabalhista (Cód. 26/72405-8 01)",
            "instituicao": {"nome": "Escritório / Empresa confidencial via CIEE-RS (Praia De Belas)", "natureza": "Privada"},
            "cidade": "Porto Alegre",
            "modalidade": "Presencial",
            "remuneracao": {"texto": "R$ 1.973,68/mês", "valor_num": 1973.68, "tipo": "fato"},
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

    def test_enriquecimento_fato_estimativa_e_score_orgao_publico(self) -> None:
        v_pub = {
            "id": "dpers:22342",
            "titulo": "22342 - ENSINO SUPERIOR - DIREITO - Defensoria Pública",
            "instituicao": {"nome": "Defensoria Pública do Estado do RS (DPE-RS)", "natureza": "Pública"},
            "cidade": "Porto Alegre",
            "modalidade": "Presencial",
            "escopo_geo": "Porto Alegre",
            "nivel": "Graduação",
            "remuneracao": {"texto": None, "valor_num": None, "tipo": "estimativa"},
            "beneficios": {"itens": ["Auxílio-alimentação"], "tipo": "fato"},
            "horario": {"texto": "30h semanais", "tipo": "fato"},
            "pratica": {"atribuicoes_vaga": ["Elaborar minutas de peças processuais"]},
            "descricao_resumo": "Pesquisa de doutrina e jurisprudência e acompanhamento de audiências.",
            "link_candidatura": "https://estagios.defensoria.rs.def.br/site",
            "fontes": [],
        }
        enr = ar.enriquecer_vaga(v_pub, self.instituicoes)
        self.assertEqual(enr["instituicao"]["natureza"], "Pública")
        self.assertLessEqual(enr["score"]["efetivacao"], 2.5)
        self.assertGreaterEqual(enr["score"]["aprendizado"], 8.5)
        self.assertEqual(enr["score"]["tipo"], "estimativa")
        self.assertEqual(enr["pratica"]["exemplos_tipo"], "estimativa")
        self.assertIsNone(enr["reputacao"]["glassdoor_nota"])  # nunca inventada

    def test_geracao_widget_e_nota(self) -> None:
        v = ar.enriquecer_vaga(
            {
                "id": "gupy:12981463",
                "titulo": "Estágio em Direito - Trabalhista - Porto Alegre",
                "instituicao": {"nome": "Souto Correa Advogados", "natureza": "Privada"},
                "localizacao": "Porto Alegre - RS",
                "cidade": "Porto Alegre",
                "modalidade": "Híbrido",
                "escopo_geo": "Porto Alegre",
                "nivel": "Graduação",
                "remuneracao": {"texto": None, "valor_num": None, "tipo": "estimativa"},
                "beneficios": {"itens": ["VR/VA flexível (Caju)"], "tipo": "fato"},
                "horario": {"texto": None, "tipo": "estimativa"},
                "pratica": {"atribuicoes_vaga": ["Elaboração de petições"]},
                "descricao_resumo": "Equipe trabalhista de alta complexidade.",
                "prazo_iso": "2027-01-04",
                "prazo_label": "04/01/2027",
                "link_candidatura": "https://soutocorrea.gupy.io/jobs/12981463",
                "nova_hoje": True,
                "fontes": [{"nome": "Gupy", "url": "https://soutocorrea.gupy.io/jobs/12981463"}],
            },
            self.instituicoes,
        )
        payload = {
            "meta": {
                "atualizado_em": "2026-12-27T07:30:00-03:00",
                "atualizado_br": "27/12/2026 às 07:30 (Brasília)",
                "total_ativas": 1,
                "novas_hoje": 1,
                "total_poa": 1,
                "total_remoto": 0,
                "fontes": [{"nome": "Gupy", "url": "https://portal.gupy.io", "aprovadas": 1}],
            },
            "vagas": [v],
        }
        widget = ar.gerar_widget_json(payload)
        w_bytes = len(json.dumps(widget, ensure_ascii=False).encode("utf-8"))
        self.assertLess(w_bytes, 20000)
        self.assertEqual(len(widget["top_vagas"]), 1)
        nota = ar.gerar_nota_diaria(payload)
        self.assertIn("NOVAS HOJE", nota)
        self.assertIn("Souto Correa", nota)
        self.assertIn("04/01/2027", nota)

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

        # Fato Empregador
        r1 = ar.detectar_lado_trabalhista(
            "Estágio em Direito - Trabalhista",
            descricao="Condução de defesa de empresas em reclamatórias e adequação ao eSocial.",
            instituicao_nome="Souto Correa Advogados",
            inst_curada=souto,
        )
        self.assertEqual(r1["lado_curto"], "Empregador")
        self.assertEqual(r1["tipo"], "fato")

        # Fato Empregado
        r2 = ar.detectar_lado_trabalhista(
            "Estágio em Direito Trabalhista",
            descricao="Atuação voltada à defesa dos trabalhadores e ajuizamento de reclamatórias.",
            instituicao_nome="Escritório Trabalhista Popular",
        )
        self.assertEqual(r2["lado_curto"], "Empregado")
        self.assertEqual(r2["tipo"], "fato")

        # Estimativa corporativa
        r3 = ar.detectar_lado_trabalhista(
            "Estágio em Direito Trabalhista",
            descricao="Elaboração de peças processuais.",
            instituicao_nome="Souto Correa Advogados",
            inst_curada=souto,
        )
        self.assertEqual(r3["lado_curto"], "Empregador")
        self.assertEqual(r3["tipo"], "estimativa")

        # Confidencial (CIEE-RS)
        r4 = ar.detectar_lado_trabalhista(
            "Estágio em Direito Trabalhista",
            descricao="Vaga confidencial.",
            instituicao_nome="Escritório confidencial via CIEE-RS",
        )
        self.assertEqual(r4["lado_curto"], "Confirmar lado")
        self.assertEqual(r4["tipo"], "nao_informado")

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

        v_geral = {"id": "a", "titulo": "Cível", "instituicao": {"nome": "Banca A", "natureza": "Privada"}, "modalidade": "Híbrido", "nivel": "Graduação", "remuneracao": {"texto": "R$ 2.000", "tipo": "fato"}, "prazo_iso": "2027-02-01", "prazo_label": "01/02/2027", "link_candidatura": "https://a.test", "nova_hoje": True, "banco_talentos": False, "destaque_penal": False, "destaque_empresa_grande": False, "lado_trabalhista": None, "score": {"nota_geral": 9.3}}
        v_penal = dict(v_geral, id="b", titulo="Criminal / Júri", instituicao={"nome": "DPE-RS", "natureza": "Pública"}, destaque_penal=True, score={"nota_geral": 6.6})
        v_grande = dict(v_geral, id="c", titulo="Jurídico", instituicao={"nome": "Grupo RBS", "natureza": "Privada"}, destaque_empresa_grande=True, score={"nota_geral": 8.0})
        v_extra = [dict(v_geral, id=f"x{i}", score={"nota_geral": 8.8 - i * 0.1}) for i in range(16)]
        payload = {
            "meta": {
                "atualizado_em": "2026-12-27T14:00:00-03:00",
                "atualizado_br": "27/12/2026 às 14:00 (Brasília)",
                "total_ativas": 19,
                "novas_hoje": 3,
                "total_poa": 15,
                "total_remoto": 4,
                "total_penal": 1,
                "total_empresas_grandes": 1,
                "fontes": [],
            },
            "vagas": [v_geral, v_penal, v_grande, *v_extra],
        }
        w = ar.gerar_widget_json(payload)
        self.assertEqual(len(w["top_vagas"]), 15)
        top3_ids = {x["id"] for x in w["top_vagas"][:3]}
        self.assertIn("b", top3_ids)  # Penal pinado no Top 3
        self.assertIn("c", top3_ids)  # Grande pinada no Top 3

        notif = ar.gerar_notificacao(payload)
        self.assertIn("Direito Penal", notif)
        self.assertIn("Empresas Grandes", notif)
        self.assertLess(len(notif), 400)


if __name__ == "__main__":
    unittest.main()
