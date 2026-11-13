# champions_duplas.py


# =========================
# PROCESSAMENTO PRINCIPAL
# =========================

def processar_champions_duplas(conn, ano, rodada_atual):
    """
    Reconstrói a Champions de Duplas até a rodada informada.
    Nada é gravado no banco.
    """

    if rodada_atual < 20:
        return {
            "ranking": [],
            "grupos": {},
            "fase_grupos": None,
            "oitavas": None,
            "quartas": None,
            "semifinais": None,
            "final": None,
            "campeao": None,
        }

    cursor = conn.cursor()

    try:
        ranking = buscar_ranking_duplas(
            cursor,
            ano,
            rodada=20
        )

        if len(ranking) != 32:
            raise RuntimeError(
                f"Esperadas 32 duplas na rodada 20, "
                f"mas foram encontradas {len(ranking)}."
            )

        grupos = criar_grupos(ranking)

        fase_grupos = None

        if rodada_atual >= 20:
            fase_grupos = processar_fase_grupos(
                cursor,
                ano,
                grupos,
                rodada_atual
            )
        
        
        oitavas = None

        if rodada_atual >= 27:
            oitavas = montar_oitavas(grupos)

        if rodada_atual >= 28 and oitavas:
            oitavas = processar_ida_oitavas(
                cursor,
                ano,
                oitavas
            )

        if rodada_atual >= 29 and oitavas:
            oitavas = processar_volta_oitavas(
                cursor,
                ano,
                oitavas
            )
        
        
    
        quartas = None
        if rodada_atual >= 29 and oitavas:
            quartas = montar_quartas(oitavas)

        if rodada_atual >= 30 and quartas:
            quartas = processar_ida_quartas(cursor, ano, quartas)

        if rodada_atual >= 31 and quartas:
            quartas = processar_volta_quartas(cursor, ano, quartas)

        semifinais = None
        if rodada_atual >= 31 and quartas:
            semifinais = montar_semifinais(quartas)

        if rodada_atual >= 32 and semifinais:
            semifinais = processar_ida_semifinais(cursor, ano, semifinais)

        if rodada_atual >= 33 and semifinais:
            semifinais = processar_volta_semifinais(cursor, ano, semifinais)

        final = None
        campeao = None
        if rodada_atual >= 33 and semifinais:
            final = montar_final(semifinais)

        if rodada_atual >= 34 and final:
            final = processar_final(cursor, ano, final)
            campeao = final["campeao"]

        resultado = {
            "ranking": ranking,
            "grupos": grupos,
            "fase_grupos": fase_grupos,
            "oitavas": oitavas,
            "quartas": quartas,
            "semifinais": semifinais,
            "final": final,
            "campeao": campeao,
        }

        return resultado

    finally:
        cursor.close()


# =========================
# BUSCAR RANKING
# =========================

def buscar_ranking_duplas(cursor, ano, rodada):
    """
    Retorna o ranking das duplas usando a soma dos pontos
    dos dois integrantes na rodada informada.
    """

    cursor.execute(
        """
        SELECT
            d.id AS dupla_id,
            d.nome AS dupla,
            STRING_AGG(
                t.nome,
                ' + '
                ORDER BY t.id
            ) AS integrantes,
            COALESCE(SUM(tp.pontos), 0) AS pontos

        FROM duplas d

        JOIN duplas_times_ligacao l
            ON l.dupla_id = d.id

        JOIN duplas_times t
            ON t.id = l.time_id

        JOIN duplas_times_pontuacoes tp
            ON tp.time_id = t.id

        JOIN rodadas_duplas r
            ON r.id = tp.rodada_id

        WHERE r.ano = %s
          AND r.numero = %s

        GROUP BY
            d.id,
            d.nome

        ORDER BY
            pontos DESC,
            d.id ASC
        """,
        (
            ano,
            rodada,
        ),
    )

    linhas = cursor.fetchall()

    ranking = []

    for posicao, linha in enumerate(linhas, start=1):
        dupla_id, nome_dupla, integrantes, pontos = linha

        ranking.append({
            "posicao": posicao,
            "id": dupla_id,
            "nome": nome_dupla,
            "times": integrantes,
            "pontos": float(pontos),
        })

    return ranking


# =========================
# CRIAR GRUPOS
# =========================

def criar_grupos(ranking):
    """
    Distribui as 32 duplas em 8 grupos, seguindo a posição
    do ranking:

    1º ao 8º   -> grupos A ao H
    9º ao 16º  -> grupos A ao H
    17º ao 24º -> grupos A ao H
    25º ao 32º -> grupos A ao H
    """

    if len(ranking) != 32:
        raise ValueError(
            f"Para criar os grupos são necessárias 32 duplas. "
            f"Foram recebidas {len(ranking)}."
        )

    letras_grupos = [
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "H",
    ]

    grupos = {
        letra: []
        for letra in letras_grupos
    }

    for indice, dupla in enumerate(ranking):
        letra_grupo = letras_grupos[indice % 8]

        dupla_grupo = dupla.copy()
        dupla_grupo["grupo"] = letra_grupo

        grupos[letra_grupo].append(dupla_grupo)

    return grupos

# =========================
# CALENDÁRIO DA FASE DE GRUPOS
# =========================

CALENDARIO_GRUPOS = {

    # Rodada 22
    22: [
        (0, 3),
        (1, 2),
    ],

    # Rodada 23
    23: [
        (0, 2),
        (1, 3),
    ],

    # Rodada 24
    24: [
        (0, 1),
        (2, 3),
    ],

    # Rodada 25 (volta)
    25: [
        (3, 0),
        (2, 1),
    ],

    # Rodada 26 (volta)
    26: [
        (2, 0),
        (3, 1),
    ],

    # Rodada 27 (volta)
    27: [
        (1, 0),
        (3, 2),
    ],
}

# =========================
# ATUALIZAR CLASSIFICAÇÃO
# =========================

def atualizar_classificacao(
    dupla_a,
    dupla_b,
    pontos_a,
    pontos_b
):
    """
    Atualiza a classificação das duas duplas após um confronto.

    Regras:
    - vitória por diferença de 10 pontos ou mais:
      vencedor recebe 3 e perdedor recebe 0;
    - vitória por diferença menor que 10 pontos:
      vencedor recebe 2 e perdedor recebe 1;
    - empate:
      cada dupla recebe 1 ponto.
    """

    # Garante que os campos existam
    for dupla in (dupla_a, dupla_b):
        dupla.setdefault("pg", 0)
        dupla.setdefault("j", 0)
        dupla.setdefault("v", 0)
        dupla.setdefault("e", 0)
        dupla.setdefault("d", 0)
        dupla.setdefault("gp", 0.0)
        dupla.setdefault("gc", 0.0)
        dupla.setdefault("saldo", 0.0)

    pontos_a = float(pontos_a)
    pontos_b = float(pontos_b)

    # Jogos disputados
    dupla_a["j"] += 1
    dupla_b["j"] += 1

    # Pontos marcados e sofridos
    dupla_a["gp"] += pontos_a
    dupla_a["gc"] += pontos_b

    dupla_b["gp"] += pontos_b
    dupla_b["gc"] += pontos_a

    # Empate
    if pontos_a == pontos_b:
        dupla_a["e"] += 1
        dupla_b["e"] += 1

        dupla_a["pg"] += 1
        dupla_b["pg"] += 1

    else:
        diferenca = abs(pontos_a - pontos_b)

        if pontos_a > pontos_b:
            vencedora = dupla_a
            perdedora = dupla_b
        else:
            vencedora = dupla_b
            perdedora = dupla_a

        vencedora["v"] += 1
        perdedora["d"] += 1

        if diferenca >= 10:
            vencedora["pg"] += 3
        else:
            vencedora["pg"] += 2
            perdedora["pg"] += 1

    # Atualiza o saldo
    dupla_a["saldo"] = dupla_a["gp"] - dupla_a["gc"]
    dupla_b["saldo"] = dupla_b["gp"] - dupla_b["gc"]
    
    
    # =========================
# BUSCAR PONTOS DA RODADA
# =========================

def buscar_pontos_rodada_duplas(cursor, ano, rodada):
    """
    Retorna um dicionário no formato:

    {
        dupla_id: pontos_da_dupla
    }

    A pontuação da dupla é a soma dos dois integrantes.
    """

    cursor.execute(
        """
        SELECT
            d.id AS dupla_id,
            COALESCE(SUM(tp.pontos), 0) AS pontos

        FROM duplas d

        JOIN duplas_times_ligacao l
            ON l.dupla_id = d.id

        JOIN duplas_times t
            ON t.id = l.time_id

        JOIN duplas_times_pontuacoes tp
            ON tp.time_id = t.id

        JOIN rodadas_duplas r
            ON r.id = tp.rodada_id

        WHERE r.ano = %s
          AND r.numero = %s

        GROUP BY
            d.id
        """,
        (
            ano,
            rodada,
        ),
    )

    linhas = cursor.fetchall()

    return {
        dupla_id: float(pontos)
        for dupla_id, pontos in linhas
    }
    
# =========================
# PROCESSAR RODADA DE UM GRUPO
# =========================

def processar_rodada_grupo(
    grupo,
    pontos_rodada,
    rodada
):
    """
    Processa os dois confrontos de um grupo em uma rodada.

    Retorna uma lista de confrontos pronta para o front.
    """

    confrontos_calendario = CALENDARIO_GRUPOS.get(rodada)

    if confrontos_calendario is None:
        raise ValueError(
            f"A rodada {rodada} não pertence à fase de grupos."
        )

    if len(grupo) != 4:
        raise ValueError(
            f"Esperadas 4 duplas no grupo, "
            f"mas foram recebidas {len(grupo)}."
        )

    confrontos = []

    for ordem, (indice_a, indice_b) in enumerate(
        confrontos_calendario,
        start=1
    ):
        dupla_a = grupo[indice_a]
        dupla_b = grupo[indice_b]

        pontos_a = pontos_rodada.get(dupla_a["id"])
        pontos_b = pontos_rodada.get(dupla_b["id"])

        # A rodada ainda não possui resultado completo
        if pontos_a is None or pontos_b is None:
            confrontos.append({
                "ordem": ordem,
                "rodada": rodada,
                "dupla_a": dupla_a,
                "dupla_b": dupla_b,
                "pontos_a": pontos_a,
                "pontos_b": pontos_b,
                "pontos_tabela_a": None,
                "pontos_tabela_b": None,
                "resultado_tabela": None,
                "status": "aguardando",
            })

            continue

        pontos_tabela_a, pontos_tabela_b = calcular_pontos_tabela(
            pontos_a,
            pontos_b
        )

        atualizar_classificacao(
            dupla_a,
            dupla_b,
            pontos_a,
            pontos_b
        )

        confrontos.append({
            "ordem": ordem,
            "rodada": rodada,
            "dupla_a": dupla_a,
            "dupla_b": dupla_b,
            "pontos_a": pontos_a,
            "pontos_b": pontos_b,
            "pontos_tabela_a": pontos_tabela_a,
            "pontos_tabela_b": pontos_tabela_b,
            "resultado_tabela": (
                f"{pontos_tabela_a} x {pontos_tabela_b}"
            ),
            "status": "encerrado",
        })

    return confrontos    

# =========================
# CALCULAR PONTOS DA TABELA
# =========================

def calcular_pontos_tabela(pontos_a, pontos_b):
    """
    Retorna os pontos conquistados pelas duas duplas
    na classificação do grupo.
    """

    pontos_a = float(pontos_a)
    pontos_b = float(pontos_b)

    if pontos_a == pontos_b:
        return 1, 1

    diferenca = abs(pontos_a - pontos_b)

    if pontos_a > pontos_b:
        if diferenca >= 10:
            return 3, 0

        return 2, 1

    if diferenca >= 10:
        return 0, 3

    return 1, 2

# =========================
# PROCESSAR FASE DE GRUPOS
# =========================

def processar_fase_grupos(
    cursor,
    ano,
    grupos,
    rodada_atual
):
    """
    Monta toda a fase de grupos das rodadas 22 a 27.

    - Todos os confrontos aparecem no front desde o início.
    - Rodadas já disputadas recebem pontuação.
    - Rodadas futuras ficam com status "aguardando".
    - A classificação acumula somente jogos já realizados.
    """

    confrontos = {
        letra: []
        for letra in grupos
    }

    # Processa o calendário inteiro
    for rodada in range(22, 28):

        # Só busca pontos se a rodada já aconteceu
        if rodada <= rodada_atual:
            pontos_rodada = buscar_pontos_rodada_duplas(
                cursor,
                ano,
                rodada
            )
        else:
            pontos_rodada = {}

        for letra, grupo in grupos.items():

            confrontos_rodada = processar_rodada_grupo(
                grupo,
                pontos_rodada,
                rodada
            )

            confrontos[letra].extend(
                confrontos_rodada
            )
            
    # Ordena a classificação de cada grupo
    for letra, grupo in grupos.items():
        grupo.sort(
        key=lambda dupla: (
            dupla.get("pg", 0),
            dupla.get("gp", 0),
            -dupla["posicao"]  # ranking inicial da rodada 20
        ),
        reverse=True
    )

    # posição atual dentro do grupo
        for posicao, dupla in enumerate(grupo, start=1):
            dupla["posicao_grupo"] = posicao            

    return confrontos
    
    # =========================
# MONTAR OITAVAS DE FINAL
# =========================

def montar_oitavas(grupos):
    """
    Monta os confrontos das oitavas de final usando
    os dois primeiros colocados de cada grupo.

    Cruzamentos:
    O1 -> 1º A x 2º B
    O2 -> 1º C x 2º D
    O3 -> 1º E x 2º F
    O4 -> 1º G x 2º H

    O5 -> 1º B x 2º A
    O6 -> 1º D x 2º C
    O7 -> 1º F x 2º E
    O8 -> 1º H x 2º G
    """

    cruzamentos = [
        ("A", 0, "B", 1),
        ("C", 0, "D", 1),
        ("E", 0, "F", 1),
        ("G", 0, "H", 1),

        ("B", 0, "A", 1),
        ("D", 0, "C", 1),
        ("F", 0, "E", 1),
        ("H", 0, "G", 1),
    ]

    oitavas = []

    for numero, (
        grupo_a,
        indice_a,
        grupo_b,
        indice_b
    ) in enumerate(cruzamentos, start=1):

        dupla_a = grupos[grupo_a][indice_a]
        dupla_b = grupos[grupo_b][indice_b]

        oitavas.append({
            "jogo": numero,

            "dupla_a": dupla_a,
            "grupo_a": grupo_a,
            "posicao_a": indice_a + 1,

            "dupla_b": dupla_b,
            "grupo_b": grupo_b,
            "posicao_b": indice_b + 1,

            "rodada_ida": 28,
            "rodada_volta": 29,

            "pontos_ida_a": None,
            "pontos_ida_b": None,

            "pontos_volta_a": None,
            "pontos_volta_b": None,

            "total_a": None,
            "total_b": None,

            "vencedor": None,

            "status": "aguardando",
        })

    return oitavas

# =========================
# PROCESSAR IDA DAS OITAVAS
# =========================

def processar_ida_oitavas(cursor, ano, oitavas):
    """
    Preenche os resultados da rodada 28,
    correspondente aos jogos de ida das oitavas.
    """

    pontos_rodada = buscar_pontos_rodada_duplas(
        cursor,
        ano,
        28
    )

    for confronto in oitavas:

        dupla_a = confronto["dupla_a"]
        dupla_b = confronto["dupla_b"]

        pontos_a = pontos_rodada.get(dupla_a["id"])
        pontos_b = pontos_rodada.get(dupla_b["id"])

        confronto["pontos_ida_a"] = pontos_a
        confronto["pontos_ida_b"] = pontos_b

        if pontos_a is not None and pontos_b is not None:
            confronto["status"] = "ida_encerrada"

    return oitavas

# =========================
# PROCESSAR VOLTA DAS OITAVAS (RODADA 29)
# =========================
def processar_volta_oitavas(cursor, ano, oitavas):
    """Soma ida (28) e volta (29), decidindo as 8 vagas nas quartas.

    Desempate no agregado: PG, GP da fase de grupos e ranking da rodada 20.
    Não grava nada no banco. Se faltar pontuação, mantém confronto pendente.
    """
    pontos_rodada = buscar_pontos_rodada_duplas(cursor, ano, 29)

    for confronto in oitavas:
        dupla_a = confronto["dupla_a"]
        dupla_b = confronto["dupla_b"]
        ida_a = confronto["pontos_ida_a"]
        ida_b = confronto["pontos_ida_b"]
        volta_a = pontos_rodada.get(dupla_a["id"])
        volta_b = pontos_rodada.get(dupla_b["id"])

        confronto["pontos_volta_a"] = volta_a
        confronto["pontos_volta_b"] = volta_b

        if any(p is None for p in (ida_a, ida_b, volta_a, volta_b)):
            # Não define classificado sem as duas partidas completas.
            continue

        total_a = round(ida_a + volta_a, 6)
        total_b = round(ida_b + volta_b, 6)
        confronto["total_a"] = total_a
        confronto["total_b"] = total_b

        if total_a > total_b:
            vencedor = dupla_a
        elif total_b > total_a:
            vencedor = dupla_b
        else:
            # Melhor campanha na fase de grupos, depois ranking inicial.
            criterio_a = (dupla_a.get("pg", 0), dupla_a.get("gp", 0), -dupla_a["posicao"])
            criterio_b = (dupla_b.get("pg", 0), dupla_b.get("gp", 0), -dupla_b["posicao"])
            vencedor = dupla_a if criterio_a > criterio_b else dupla_b
            confronto["desempate"] = "campanha_fase_grupos"

        confronto["vencedor"] = vencedor
        confronto["status"] = "encerrado"

    return oitavas


# =========================
# MONTAR QUARTAS DE FINAL
# =========================
def montar_quartas(oitavas):
    """O1 x O2, O3 x O4, O5 x O6, O7 x O8.

    Exibe confrontos a partir da conclusão das oitavas, sem gravar no banco.
    """
    if len(oitavas) != 8:
        raise ValueError("São necessários 8 confrontos de oitavas para montar as quartas.")

    quartas = []
    for indice in range(0, 8, 2):
        confronto_a = oitavas[indice]
        confronto_b = oitavas[indice + 1]
        quartas.append({
            "jogo": indice // 2 + 1,
            "origem_a": f"O{confronto_a['jogo']}",
            "origem_b": f"O{confronto_b['jogo']}",
            "dupla_a": confronto_a.get("vencedor"),
            "dupla_b": confronto_b.get("vencedor"),
            "rodada_ida": 30,
            "rodada_volta": 31,
            "pontos_ida_a": None,
            "pontos_ida_b": None,
            "pontos_volta_a": None,
            "pontos_volta_b": None,
            "total_a": None,
            "total_b": None,
            "vencedor": None,
            "status": "aguardando",
        })
    return quartas


# =========================
# PROCESSAR IDA DAS QUARTAS (RODADA 30)
# =========================
def processar_ida_quartas(cursor, ano, quartas):
    """Preenche os placares de ida das quartas sem gravar no banco."""
    pontos_rodada = buscar_pontos_rodada_duplas(cursor, ano, 30)

    for confronto in quartas:
        dupla_a = confronto.get("dupla_a")
        dupla_b = confronto.get("dupla_b")
        if not dupla_a or not dupla_b:
            continue

        pontos_a = pontos_rodada.get(dupla_a["id"])
        pontos_b = pontos_rodada.get(dupla_b["id"])
        confronto["pontos_ida_a"] = pontos_a
        confronto["pontos_ida_b"] = pontos_b

        if pontos_a is not None and pontos_b is not None:
            confronto["status"] = "ida_encerrada"

    return quartas


# =========================
# PROCESSAR VOLTA DAS QUARTAS (RODADA 31)
# =========================
def processar_volta_quartas(cursor, ano, quartas):
    """Soma ida (30) e volta (31) e define os semifinalistas.

    Em empate no agregado, desempata por PG e GP da fase de grupos
    e, por último, pelo ranking inicial da rodada 20.
    Não grava dados no banco.
    """
    pontos_rodada = buscar_pontos_rodada_duplas(cursor, ano, 31)

    for confronto in quartas:
        dupla_a = confronto.get("dupla_a")
        dupla_b = confronto.get("dupla_b")
        if not dupla_a or not dupla_b:
            continue

        ida_a = confronto.get("pontos_ida_a")
        ida_b = confronto.get("pontos_ida_b")
        volta_a = pontos_rodada.get(dupla_a["id"])
        volta_b = pontos_rodada.get(dupla_b["id"])

        confronto["pontos_volta_a"] = volta_a
        confronto["pontos_volta_b"] = volta_b

        if any(p is None for p in (ida_a, ida_b, volta_a, volta_b)):
            continue

        total_a = round(ida_a + volta_a, 6)
        total_b = round(ida_b + volta_b, 6)
        confronto["total_a"] = total_a
        confronto["total_b"] = total_b

        if total_a > total_b:
            vencedor = dupla_a
        elif total_b > total_a:
            vencedor = dupla_b
        else:
            criterio_a = (dupla_a.get("pg", 0), dupla_a.get("gp", 0), -dupla_a["posicao"])
            criterio_b = (dupla_b.get("pg", 0), dupla_b.get("gp", 0), -dupla_b["posicao"])
            vencedor = dupla_a if criterio_a > criterio_b else dupla_b
            confronto["desempate"] = "campanha_fase_grupos"

        confronto["vencedor"] = vencedor
        confronto["status"] = "encerrado"

    return quartas


# =========================
# SEMIFINAIS (IDA 32, VOLTA 33)
# =========================
def montar_semifinais(quartas):
    """Cruzamentos S1: Q1 x Q2 e S2: Q3 x Q4, sem persistência."""
    if len(quartas) != 4:
        raise ValueError("São necessários 4 confrontos de quartas para montar as semifinais.")

    semifinais = []
    for indice in range(0, 4, 2):
        qa, qb = quartas[indice], quartas[indice + 1]
        semifinais.append({
            "jogo": indice // 2 + 1,
            "origem_a": f"Q{qa['jogo']}",
            "origem_b": f"Q{qb['jogo']}",
            "dupla_a": qa.get("vencedor"),
            "dupla_b": qb.get("vencedor"),
            "rodada_ida": 32,
            "rodada_volta": 33,
            "pontos_ida_a": None,
            "pontos_ida_b": None,
            "pontos_volta_a": None,
            "pontos_volta_b": None,
            "total_a": None,
            "total_b": None,
            "vencedor": None,
            "status": "aguardando",
        })
    return semifinais


def processar_ida_semifinais(cursor, ano, semifinais):
    """Preenche a ida da rodada 32, mantendo a volta 33 pendente."""
    pontos_rodada = buscar_pontos_rodada_duplas(cursor, ano, 32)
    for confronto in semifinais:
        dupla_a = confronto.get("dupla_a")
        dupla_b = confronto.get("dupla_b")
        if not dupla_a or not dupla_b:
            continue
        pontos_a = pontos_rodada.get(dupla_a["id"])
        pontos_b = pontos_rodada.get(dupla_b["id"])
        confronto["pontos_ida_a"] = pontos_a
        confronto["pontos_ida_b"] = pontos_b
        if pontos_a is not None and pontos_b is not None:
            confronto["status"] = "ida_encerrada"
    return semifinais


# =========================
# PROCESSAR VOLTA DAS SEMIFINAIS (RODADA 33)
# =========================
def processar_volta_semifinais(cursor, ano, semifinais):
    """Soma ida (32) e volta (33) e define os dois finalistas.

    Em empate no agregado, desempata por PG e GP da fase de grupos
    e, por último, pelo ranking inicial da rodada 20.
    Não grava dados no banco.
    """
    pontos_rodada = buscar_pontos_rodada_duplas(cursor, ano, 33)

    for confronto in semifinais:
        dupla_a = confronto.get("dupla_a")
        dupla_b = confronto.get("dupla_b")
        if not dupla_a or not dupla_b:
            continue

        ida_a = confronto.get("pontos_ida_a")
        ida_b = confronto.get("pontos_ida_b")
        volta_a = pontos_rodada.get(dupla_a["id"])
        volta_b = pontos_rodada.get(dupla_b["id"])

        confronto["pontos_volta_a"] = volta_a
        confronto["pontos_volta_b"] = volta_b

        if any(p is None for p in (ida_a, ida_b, volta_a, volta_b)):
            continue

        total_a = round(ida_a + volta_a, 6)
        total_b = round(ida_b + volta_b, 6)
        confronto["total_a"] = total_a
        confronto["total_b"] = total_b

        if total_a > total_b:
            vencedor = dupla_a
        elif total_b > total_a:
            vencedor = dupla_b
        else:
            criterio_a = (dupla_a.get("pg", 0), dupla_a.get("gp", 0), -dupla_a["posicao"])
            criterio_b = (dupla_b.get("pg", 0), dupla_b.get("gp", 0), -dupla_b["posicao"])
            vencedor = dupla_a if criterio_a > criterio_b else dupla_b
            confronto["desempate"] = "campanha_fase_grupos"

        confronto["vencedor"] = vencedor
        confronto["status"] = "encerrado"

    return semifinais


# =========================
# GRANDE FINAL — JOGO ÚNICO (RODADA 34)
# =========================

def montar_final(semifinais):
    """Monta S1 x S2 sem inventar finalistas ainda não definidos."""
    if len(semifinais) != 2:
        raise ValueError("São necessárias 2 semifinais para montar a final.")

    return {
        "rodada": 34,
        "dupla_a": semifinais[0].get("vencedor"),
        "dupla_b": semifinais[1].get("vencedor"),
        "pontos_a": None,
        "pontos_b": None,
        "campeao": None,
        "status": "aguardando",
    }


def processar_final(cursor, ano, final):
    """Lê a rodada 34 e define a campeã pelo maior placar no jogo único."""
    dupla_a = final.get("dupla_a")
    dupla_b = final.get("dupla_b")
    if not dupla_a or not dupla_b:
        return final

    pontos = buscar_pontos_rodada_duplas(cursor, ano, 34)
    pontos_a = pontos.get(dupla_a["id"])
    pontos_b = pontos.get(dupla_b["id"])
    final["pontos_a"] = pontos_a
    final["pontos_b"] = pontos_b

    if pontos_a is None or pontos_b is None:
        return final

    if pontos_a > pontos_b:
        final["campeao"] = dupla_a
    elif pontos_b > pontos_a:
        final["campeao"] = dupla_b
    else:
        # Não há regra de desempate da final definida: não atribuir título arbitrariamente.
        final["status"] = "empate"
        return final

    final["status"] = "encerrado"
    return final
