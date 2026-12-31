import pytest
from conclusao import concluir

BOAS = {
    "operacoes_atual": 100,
    "linhas_atual": 100,
    "linhas_candidato": 70,
    "tempo_atual": 10.0,
    "tempo_candidato": 15.0,
}


def test_criterios_e_limites():
    """TU-012"""
    assert concluir(BOAS, [])["decisao"] == "adotar"
    assert concluir(BOAS, ["candidato", "nenhum"])["decisao"] == "adotar"
    for medidas, conferencia, reprovado in [
        (BOAS, ["atual"], 1),
        (BOAS, ["atual", ""], 1),
        ({**BOAS, "linhas_candidato": 71}, [], 2),
        ({**BOAS, "tempo_candidato": 15.1}, [""], 3),
    ]:
        resultado = concluir(medidas, conferencia)
        assert resultado["decisao"] == "não adotar"
        assert [c["numero"] for c in resultado["criterios"] if c["situacao"] == "reprovado"] == [
            reprovado
        ]


def test_mais_rapido():
    """TU-012"""
    assert concluir(BOAS, [])["mais_rapido"] is False
    assert concluir({**BOAS, "tempo_candidato": 9.9}, [])["mais_rapido"] is True


def test_pendente_e_sem_dados():
    """TU-013"""
    assert concluir(BOAS, ["candidato", ""])["decisao"] == "pendente"
    for campo in ("operacoes_atual", "linhas_atual", "tempo_atual"):
        with pytest.raises(ValueError):
            concluir({**BOAS, campo: 0}, [])
    with pytest.raises(ValueError):
        concluir(BOAS, ["talvez"])
