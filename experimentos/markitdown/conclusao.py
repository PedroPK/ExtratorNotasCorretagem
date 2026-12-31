"""Aplica os critérios definidos no REQ-005, antes da medição."""

REDUCAO_MINIMA = 0.30
RAZAO_MAXIMA = 1.5
RESPOSTAS = {"", "atual", "candidato", "nenhum"}


def concluir(medidas, conferencia):
    for campo in ("operacoes_atual", "linhas_atual", "tempo_atual"):
        if not medidas[campo]:
            raise ValueError(f"sem dados para comparar: {campo}")
    estranhas = set(conferencia) - RESPOSTAS
    if estranhas:
        raise ValueError(f"resposta inválida na conferência: {sorted(estranhas)}")

    perdidas = conferencia.count("atual")
    por_conferir = conferencia.count("")
    reducao = 1 - medidas["linhas_candidato"] / medidas["linhas_atual"]
    razao = medidas["tempo_candidato"] / medidas["tempo_atual"]

    if perdidas:
        situacao_1 = "reprovado"
    else:
        situacao_1 = "pendente" if por_conferir else "aprovado"
    criterios = [
        {
            "numero": 1,
            "criterio": "nenhuma operação correta perdida ou alterada",
            "valor": f"{perdidas} erradas, {por_conferir} por conferir",
            "situacao": situacao_1,
        },
        {
            "numero": 2,
            "criterio": "pelo menos 30% menos código de leitura",
            "valor": f"{reducao:.1%}",
            # A folga absorve só o arredondamento do ponto flutuante no limite.
            "situacao": "aprovado" if reducao >= REDUCAO_MINIMA - 1e-9 else "reprovado",
        },
        {
            "numero": 3,
            "criterio": "tempo até 1,5 vez o atual",
            "valor": f"{razao:.2f} vez",
            "situacao": "aprovado" if razao <= RAZAO_MAXIMA + 1e-9 else "reprovado",
        },
    ]
    situacoes = {c["situacao"] for c in criterios}
    if "reprovado" in situacoes:
        decisao = "não adotar"
    else:
        decisao = "pendente" if "pendente" in situacoes else "adotar"
    return {"decisao": decisao, "criterios": criterios, "mais_rapido": razao < 1}
