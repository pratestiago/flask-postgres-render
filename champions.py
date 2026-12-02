# champions.py


def processar_champions(conn, ano, rodada):

    if rodada not in (20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31):
        return

    cursor = conn.cursor()

    try:

        if rodada == 20:

            ranking = buscar_ranking(cursor, ano, rodada)

            if len(ranking) != 83:
                raise RuntimeError(
                    f"Esperados 83 times, mas foram encontrados {len(ranking)}."
                )

            diretos = ranking[:45]
            repescagem = ranking[45:]

            print(f"[Champions] Classificados diretamente: {len(diretos)}")
            print(f"[Champions] Times na repescagem: {len(repescagem)}")

            gravar_classificacao_inicial(
                cursor,
                ano,
                diretos,
                repescagem
            )

            criar_repescagem(
                cursor,
                ano
            )

        elif rodada == 21:

            processar_ida_repescagem(
                cursor,
                ano
            )

        elif rodada == 22:

            processar_volta_repescagem(
                cursor,
                ano
            )

            criar_grupos_champions(
                cursor,
                ano
            )

            criar_jogos_grupos_champions(
                cursor,
                ano
            )

        elif rodada in (23, 24, 25, 26, 27):

            processar_rodada_grupos_champions(
                cursor,
                ano,
                rodada
            )

        elif rodada == 28:

            # Processa a última rodada da fase de grupos
            processar_rodada_grupos_champions(
                cursor,
                ano,
                rodada
            )

            # Com a fase de grupos encerrada,
            # cria os 16 confrontos dos 16-avos
            criar_16_avos_champions(
                cursor,
                ano
            )

        elif rodada == 29:

            # Processa a ida dos 16-avos
            processar_ida_16_avos_champions(
                cursor,
                ano
            )

        elif rodada == 30:

            # Processa a volta dos 16-avos
            processar_volta_16_avos_champions(
                cursor,
                ano
            )

    # Cria os 8 confrontos das oitavas
            criar_oitavas_champions(
                cursor,
                ano
            )

        elif rodada == 31:

    # Processa a ida das oitavas de final
            processar_ida_oitavas_champions(
                cursor,
                ano
            )     

        
                      

    finally:
        cursor.close()


def buscar_ranking(cursor, ano, rodada):
    """
    Retorna o ranking usando somente os pontos da rodada informada.
    """

    cursor.execute(
        """
        SELECT
            t.id AS time_id,
            t.nome_time,
            rr.pontos
        FROM resultado_rodada rr
        JOIN rodadas r
            ON r.id = rr.rodada_id
        JOIN times t
            ON t.id = rr.time_id
        WHERE r.ano = %s
          AND r.numero = %s
          AND t.temporada = %s
        ORDER BY
            rr.pontos DESC,
            t.id
        """,
        (ano, rodada, ano),
    )

    return cursor.fetchall()


def gravar_classificacao_inicial(cursor, ano, diretos, repescagem):
    """
    Grava os 83 participantes da Champions em competicao_times.
    """

    cursor.execute(
        """
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
        """,
        (ano,),
    )

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions do ano {ano} não encontrada."
        )

    competicao_id = competicao[0]

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM competicao_times
        WHERE competicao_id = %s
        """,
        (competicao_id,),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        raise RuntimeError(
            f"A Champions {ano} já possui "
            f"{total_existente} times cadastrados."
        )

    for posicao, time in enumerate(diretos, start=1):
        time_id, nome_time, pontos = time

        cursor.execute(
            """
            INSERT INTO competicao_times (
                competicao_id,
                time_id,
                ranking_inicial,
                status,
                rodada_eliminacao,
                classificacao_final
            )
            VALUES (%s, %s, %s, 'direto', NULL, NULL)
            """,
            (
                competicao_id,
                time_id,
                posicao,
            ),
        )

    for posicao, time in enumerate(repescagem, start=46):
        time_id, nome_time, pontos = time

        cursor.execute(
            """
            INSERT INTO competicao_times (
                competicao_id,
                time_id,
                ranking_inicial,
                status,
                rodada_eliminacao,
                classificacao_final
            )
            VALUES (%s, %s, %s, 'repescagem', NULL, NULL)
            """,
            (
                competicao_id,
                time_id,
                posicao,
            ),
        )

    print("[Champions] 83 participantes gravados em competicao_times.")
    
    
    
def criar_repescagem(cursor, ano):
    """
    Cria os 19 confrontos da repescagem da Champions.
    """

    cursor.execute(
        """
        SELECT
            c.id,
            cf.id,
            cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
        AND c.ano = %s
        AND LOWER(cf.nome_fase) = 'repescagem'
        ORDER BY c.id, cf.id
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Fase repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_repescagem = dados

    cursor.execute(
        """
        SELECT
            ct.time_id,
            ct.ranking_inicial
        FROM competicao_times ct
        WHERE ct.competicao_id = %s
          AND ct.status = 'repescagem'
        ORDER BY ct.ranking_inicial
        """,
        (competicao_id,),
    )

    times = cursor.fetchall()

    if len(times) != 38:
        raise RuntimeError(
            "Esperados 38 times para a repescagem, "
            f"mas foram encontrados {len(times)}."
        )

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        """,
        (competicao_id, fase_id),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        raise RuntimeError(
            f"A repescagem já possui {total_existente} confrontos."
        )

    for indice in range(19):
        time_a_id, ranking_a = times[indice]
        time_b_id, ranking_b = times[-(indice + 1)]

        cursor.execute(
            """
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                NULL, NULL, NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
            """,
            (
                competicao_id,
                fase_id,
                rodada_repescagem,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                indice + 1,
            ),
        )

    print("[Champions] 19 confrontos da repescagem criados.")
    
def processar_ida_repescagem(cursor, ano):
    """
    Processa a ida da repescagem da Champions.
    """

    print("[Champions] Processando ida da repescagem...")

    # Localiza a competição e a fase da repescagem
    cursor.execute(
        """
        SELECT
            c.id,
            cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id = dados

    # Busca a rodada 21
    cursor.execute(
        """
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 21
        """,
        (ano,),
    )

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 21 do ano {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Busca os 19 confrontos da repescagem
    cursor.execute(
        """
        SELECT
            id,
            time_a_id,
            time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
        """,
        (competicao_id, fase_id),
    )

    confrontos = cursor.fetchall()

    if len(confrontos) != 19:
        raise RuntimeError(
            f"Esperados 19 confrontos, encontrados {len(confrontos)}."
        )

    # Grava a pontuação da ida de cada confronto
    for confronto_id, time_a_id, time_b_id in confrontos:

        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_a_id),
        )

        pontos_a = cursor.fetchone()

        if not pontos_a:
            raise RuntimeError(
                f"Pontuação não encontrada para o time {time_a_id}."
            )

        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_b_id),
        )

        pontos_b = cursor.fetchone()

        if not pontos_b:
            raise RuntimeError(
                f"Pontuação não encontrada para o time {time_b_id}."
            )

        cursor.execute(
            """
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
            """,
            (
                confronto_id,
                rodada_id,
                pontos_a[0],
                pontos_b[0],
            ),
        )

    # Marca todos os confrontos como em andamento
    cursor.execute(
        """
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
        """,
        (competicao_id, fase_id),
    )

    print("[Champions] Ida da repescagem processada.")
    
    
def processar_volta_repescagem(cursor, ano):
    """
    Processa a volta da repescagem da Champions.

    Regras:
    - ida = rodada 21, ordem 1;
    - volta = rodada 22, ordem 2;
    - vencedor definido pela soma dos dois jogos;
    - em caso de empate, vence o melhor ranking da rodada 20.
    """

    print("[Champions] Processando volta da repescagem...")

    # =========================
    # LOCALIZAR COMPETIÇÃO E FASE
    # =========================
    cursor.execute(
        """
        SELECT
            c.id,
            cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id = dados

    # =========================
    # LOCALIZAR RODADA 22
    # =========================
    cursor.execute(
        """
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 22
        """,
        (ano,),
    )

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 22 do ano {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # =========================
    # BUSCAR CONFRONTOS
    # =========================
    cursor.execute(
        """
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
        """,
        (competicao_id, fase_id),
    )

    confrontos = cursor.fetchall()

    if len(confrontos) != 19:
        raise RuntimeError(
            f"Esperados 19 confrontos, encontrados {len(confrontos)}."
        )

    # =========================
    # PROCESSAR CADA CONFRONTO
    # =========================
    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Pontuação do time A na rodada 22
        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_a_id),
        )

        resultado_a = cursor.fetchone()

        if not resultado_a:
            raise RuntimeError(
                f"Pontuação da rodada 22 não encontrada "
                f"para o time {time_a_id}."
            )

        pontos_volta_a = resultado_a[0]

        # Pontuação do time B na rodada 22
        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_b_id),
        )

        resultado_b = cursor.fetchone()

        if not resultado_b:
            raise RuntimeError(
                f"Pontuação da rodada 22 não encontrada "
                f"para o time {time_b_id}."
            )

        pontos_volta_b = resultado_b[0]

        # =========================
        # GRAVAR JOGO DA VOLTA
        # =========================
        cursor.execute(
            """
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
            """,
            (
                confronto_id,
                rodada_id,
                pontos_volta_a,
                pontos_volta_b,
            ),
        )

        # =========================
        # BUSCAR JOGO DA IDA
        # =========================
        cursor.execute(
            """
            SELECT
                pontuacao_a,
                pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
            """,
            (confronto_id,),
        )

        jogo_ida = cursor.fetchone()

        if not jogo_ida:
            raise RuntimeError(
                f"Jogo de ida não encontrado para o confronto "
                f"{confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # =========================
        # CALCULAR PLACAR AGREGADO
        # =========================
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # =========================
        # DEFINIR VENCEDOR
        # =========================
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            # Melhor posição na rodada 20.
            # Ranking menor significa posição melhor.
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # =========================
        # FINALIZAR CONFRONTO
        # =========================
        cursor.execute(
            """
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
            """,
            (
                total_a,
                total_b,
                vencedor_id,
                perdedor_id,
                confronto_id,
            ),
        )

    print(
        "[Champions] 19 jogos da volta processados "
        "e classificados definidos."
    )    
    
def criar_grupos_champions(cursor, ano):
    """
    Cria os 16 grupos da Champions após o fim da repescagem.

    Regra:
    - 45 classificados diretamente pela rodada 20;
    - 19 vencedores da repescagem;
    - grupos A até P;
    - distribuição seguindo o ranking inicial da rodada 20.
    """

    print("[Champions] Criando fase de grupos...")

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute(
        """
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        LIMIT 1
        """,
        (ano,),
    )

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # =========================
    # EVITAR DUPLICAÇÃO
    # =========================
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM champions_grupos
        WHERE competicao_id = %s
        """,
        (competicao_id,),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] Grupos já possuem "
            f"{total_existente} times cadastrados."
        )
        return

    # =========================
    # BUSCAR 45 DIRETOS
    # =========================
    cursor.execute(
        """
        SELECT
            time_id,
            ranking_inicial
        FROM competicao_times
        WHERE competicao_id = %s
          AND status = 'direto'
        ORDER BY ranking_inicial
        """,
        (competicao_id,),
    )

    diretos = cursor.fetchall()

    if len(diretos) != 45:
        raise RuntimeError(
            f"Esperados 45 classificados diretos, "
            f"encontrados {len(diretos)}."
        )

    # =========================
    # BUSCAR 19 VENCEDORES
    # =========================
    cursor.execute(
        """
        SELECT
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
          AND cc.status = 'finalizado'
          AND cc.vencedor_id IS NOT NULL
        ORDER BY cc.ordem_na_fase
        """,
        (competicao_id,),
    )

    vencedores = cursor.fetchall()

    if len(vencedores) != 19:
        raise RuntimeError(
            f"Esperados 19 vencedores da repescagem, "
            f"encontrados {len(vencedores)}."
        )

    letras = [
        chr(codigo)
        for codigo in range(ord("A"), ord("P") + 1)
    ]

    # =========================
    # DISTRIBUIR OS DIRETOS
    # =========================
    for indice, (time_id, ranking_inicial) in enumerate(diretos):

        grupo = letras[indice % 16]

        cursor.execute(
            """
            INSERT INTO champions_grupos (
                competicao_id,
                ano,
                grupo,
                time_id,
                origem,
                ranking_inicial
            )
            VALUES (%s, %s, %s, %s, 'direto', %s)
            """,
            (
                competicao_id,
                ano,
                grupo,
                time_id,
                ranking_inicial,
            ),
        )

    # =========================
    # DISTRIBUIR VENCEDORES
    # =========================
    #
    # Os 45 diretos deixam:
    #
    # A-M = 3 times
    # N-P = 2 times
    #
    # Portanto começamos a repescagem no grupo N,
    # exatamente como fizemos na Copa do Mundo.
    #
    inicio = letras.index("N")

    for indice, (time_id, ranking_inicial) in enumerate(vencedores):

        grupo = letras[(inicio + indice) % 16]

        cursor.execute(
            """
            INSERT INTO champions_grupos (
                competicao_id,
                ano,
                grupo,
                time_id,
                origem,
                ranking_inicial
            )
            VALUES (%s, %s, %s, %s, 'repescagem', %s)
            """,
            (
                competicao_id,
                ano,
                grupo,
                time_id,
                ranking_inicial,
            ),
        )

    # =========================
    # VALIDAR RESULTADO
    # =========================
    cursor.execute(
        """
        SELECT
            grupo,
            COUNT(*)
        FROM champions_grupos
        WHERE competicao_id = %s
        GROUP BY grupo
        ORDER BY grupo
        """,
        (competicao_id,),
    )

    grupos = cursor.fetchall()

    if len(grupos) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados {len(grupos)}."
        )

    for grupo, total in grupos:
        if total != 4:
            raise RuntimeError(
                f"Grupo {grupo} ficou com {total} times "
                "em vez de 4."
            )

    print(
        "[Champions] 16 grupos criados com "
        "4 times cada."
    )    

def criar_jogos_grupos_champions(cursor, ano):
    """
    Cria antecipadamente os jogos das rodadas 23 a 28.

    Cada grupo possui:
    - 4 times
    - 6 confrontos diferentes
    - ida e volta
    - 12 jogos no total
    """

    print("[Champions] Criando jogos da fase de grupos...")

    # Localizar competição
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # Evitar duplicação
    cursor.execute("""
        SELECT COUNT(*)
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
    """, (competicao_id,))

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] Jogos dos grupos já existem "
            f"({total_existente} registros)."
        )
        return

    # Buscar os grupos
    cursor.execute("""
        SELECT
            grupo,
            time_id,
            ranking_inicial
        FROM champions_grupos
        WHERE competicao_id = %s
        ORDER BY grupo, ranking_inicial
    """, (competicao_id,))

    dados = cursor.fetchall()

    grupos = {}

    for grupo, time_id, ranking in dados:
        grupos.setdefault(grupo, []).append(time_id)

    if len(grupos) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados {len(grupos)}."
        )

    for grupo, times in grupos.items():

        if len(times) != 4:
            raise RuntimeError(
                f"Grupo {grupo} possui {len(times)} times."
            )

        a, b, c, d = times

        jogos = [
            # IDA
            (23, 1, a, b),
            (23, 2, c, d),

            (24, 1, a, c),
            (24, 2, b, d),

            (25, 1, a, d),
            (25, 2, b, c),

            # VOLTA
            (26, 1, b, a),
            (26, 2, d, c),

            (27, 1, c, a),
            (27, 2, d, b),

            (28, 1, d, a),
            (28, 2, c, b),
        ]

        for rodada, ordem, time_a, time_b in jogos:

            cursor.execute("""
                INSERT INTO champions_grupo_jogos (
                    competicao_id,
                    ano,
                    grupo,
                    rodada,
                    ordem_na_rodada,
                    time_a_id,
                    time_b_id,
                    pontuacao_a,
                    pontuacao_b,
                    status
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s,
                    NULL, NULL,
                    'criado'
                )
            """, (
                competicao_id,
                ano,
                grupo,
                rodada,
                ordem,
                time_a,
                time_b
            ))

    print(
        "[Champions] 192 jogos da fase de grupos criados "
        "(16 grupos x 12 jogos)."
    )    
    
def processar_rodada_grupos_champions(cursor, ano, rodada):
    """
    Processa uma rodada da fase de grupos da Champions.

    Rodadas válidas:
    23, 24, 25, 26, 27 e 28.

    A função:
    - busca os jogos já criados em champions_grupo_jogos;
    - busca os pontos reais em resultado_rodada;
    - grava pontuacao_a e pontuacao_b;
    - marca o jogo como finalizado.
    """

    if rodada not in (23, 24, 25, 26, 27, 28):
        raise ValueError(
            f"Rodada {rodada} não pertence à fase de grupos."
        )

    print(
        f"[Champions] Processando fase de grupos - rodada {rodada}..."
    )

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # =========================
    # LOCALIZAR RODADA
    # =========================
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = %s
    """, (ano, rodada))

    rodada_db = cursor.fetchone()

    if not rodada_db:
        raise RuntimeError(
            f"Rodada {rodada} do ano {ano} não encontrada."
        )

    rodada_id = rodada_db[0]

    # =========================
    # BUSCAR JOGOS
    # =========================
    cursor.execute("""
        SELECT
            id,
            grupo,
            ordem_na_rodada,
            time_a_id,
            time_b_id
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND rodada = %s
        ORDER BY
            grupo,
            ordem_na_rodada
    """, (
        competicao_id,
        ano,
        rodada
    ))

    jogos = cursor.fetchall()

    # 16 grupos x 2 jogos = 32
    if len(jogos) != 32:
        raise RuntimeError(
            f"Esperados 32 jogos na rodada {rodada}, "
            f"mas foram encontrados {len(jogos)}."
        )

    # =========================
    # PROCESSAR JOGOS
    # =========================
    for (
        jogo_id,
        grupo,
        ordem,
        time_a_id,
        time_b_id
    ) in jogos:

        # Pontuação do time A
        cursor.execute("""
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
        """, (
            rodada_id,
            time_a_id
        ))

        resultado_a = cursor.fetchone()

        if not resultado_a:
            raise RuntimeError(
                f"Pontuação não encontrada para o time "
                f"{time_a_id} na rodada {rodada}."
            )

        pontos_a = resultado_a[0]

        # Pontuação do time B
        cursor.execute("""
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
        """, (
            rodada_id,
            time_b_id
        ))

        resultado_b = cursor.fetchone()

        if not resultado_b:
            raise RuntimeError(
                f"Pontuação não encontrada para o time "
                f"{time_b_id} na rodada {rodada}."
            )

        pontos_b = resultado_b[0]

        # Atualizar jogo
        cursor.execute("""
            UPDATE champions_grupo_jogos
            SET
                pontuacao_a = %s,
                pontuacao_b = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            pontos_a,
            pontos_b,
            jogo_id
        ))

    print(
        f"[Champions] Rodada {rodada} da fase de grupos "
        f"processada: {len(jogos)} jogos atualizados."
    )    
    
def calcular_classificacao_grupos_champions(cursor, ano):
    """
    Calcula a classificação da fase de grupos da Champions.

    Pontuação:
    - vitória por 5 pontos ou mais: 3 x 0
    - vitória por menos de 5 pontos: 2 x 1
    - empate: 1 x 1

    Desempates:
    1. pontos da tabela
    2. saldo de pontos Cartola
    3. pontos Cartola marcados
    4. melhor ranking inicial
    """

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        return {}

    competicao_id = competicao[0]

    # =========================
    # TIMES DOS GRUPOS
    # =========================
    cursor.execute("""
        SELECT
            cg.grupo,
            cg.time_id,
            cg.ranking_inicial,
            t.nome_time,
            c.nome
        FROM champions_grupos cg
        JOIN times t
            ON t.id = cg.time_id
        LEFT JOIN cartoleiros c
            ON c.id = t.cartoleiro_id
        WHERE cg.competicao_id = %s
        ORDER BY
            cg.grupo,
            cg.ranking_inicial
    """, (competicao_id,))

    classificacao = {}

    for (
        grupo,
        time_id,
        ranking,
        nome_time,
        cartoleiro
    ) in cursor.fetchall():

        classificacao.setdefault(grupo, {})

        classificacao[grupo][time_id] = {
            "time_id": time_id,
            "time": nome_time,
            "cartoleiro": cartoleiro,
            "ranking": ranking,

            "j": 0,
            "v": 0,
            "e": 0,
            "d": 0,

            "pontos": 0,

            "pro": 0.0,
            "contra": 0.0,
            "saldo": 0.0,
        }

    # =========================
    # JOGOS FINALIZADOS
    # =========================
    cursor.execute("""
        SELECT
            grupo,
            time_a_id,
            time_b_id,
            pontuacao_a,
            pontuacao_b
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND status = 'finalizado'
          AND pontuacao_a IS NOT NULL
          AND pontuacao_b IS NOT NULL
        ORDER BY
            rodada,
            grupo,
            ordem_na_rodada
    """, (
        competicao_id,
        ano
    ))

    jogos = cursor.fetchall()

    # =========================
    # CALCULAR CLASSIFICAÇÃO
    # =========================
    for (
        grupo,
        time_a_id,
        time_b_id,
        pontuacao_a,
        pontuacao_b
    ) in jogos:

        if grupo not in classificacao:
            continue

        if time_a_id not in classificacao[grupo]:
            continue

        if time_b_id not in classificacao[grupo]:
            continue

        time_a = classificacao[grupo][time_a_id]
        time_b = classificacao[grupo][time_b_id]

        pontos_a = float(pontuacao_a)
        pontos_b = float(pontuacao_b)

        # Jogos
        time_a["j"] += 1
        time_b["j"] += 1

        # Pontos Cartola pró/contra
        time_a["pro"] += pontos_a
        time_a["contra"] += pontos_b

        time_b["pro"] += pontos_b
        time_b["contra"] += pontos_a

        # =========================
        # EMPATE
        # =========================
        if pontos_a == pontos_b:

            time_a["e"] += 1
            time_b["e"] += 1

            time_a["pontos"] += 1
            time_b["pontos"] += 1

        # =========================
        # TIME A VENCEU
        # =========================
        elif pontos_a > pontos_b:

            diferenca = pontos_a - pontos_b

            time_a["v"] += 1
            time_b["d"] += 1

            if diferenca >= 5:
                time_a["pontos"] += 3
            else:
                time_a["pontos"] += 2
                time_b["pontos"] += 1

        # =========================
        # TIME B VENCEU
        # =========================
        else:

            diferenca = pontos_b - pontos_a

            time_b["v"] += 1
            time_a["d"] += 1

            if diferenca >= 5:
                time_b["pontos"] += 3
            else:
                time_b["pontos"] += 2
                time_a["pontos"] += 1

        time_a["saldo"] = (
            time_a["pro"] - time_a["contra"]
        )

        time_b["saldo"] = (
            time_b["pro"] - time_b["contra"]
        )

    # =========================
    # ORDENAR GRUPOS
    # =========================
    resultado = {}

    for grupo, times in classificacao.items():

        lista = list(times.values())

        lista.sort(
            key=lambda time: (
                -time["pontos"],
                -time["saldo"],
                -time["pro"],
                time["ranking"]
            )
        )

        for posicao, time in enumerate(
            lista,
            start=1
        ):
            time["posicao"] = posicao

        resultado[grupo] = lista

    return resultado    

def criar_16_avos_champions(cursor, ano):
    """
    Cria os 16 confrontos dos 16-avos da Champions.

    Chaveamento:
    1º A x 2º B
    1º B x 2º A
    1º C x 2º D
    1º D x 2º C
    ...
    1º O x 2º P
    1º P x 2º O

    Ida: rodada 29
    Volta: rodada 30
    """

    print("[Champions] Criando confrontos dos 16-avos...")

    # =========================
    # LOCALIZAR COMPETIÇÃO E FASE
    # =========================
    cursor.execute("""
        SELECT
            c.id,
            cf.id,
            cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Fase 16-avos da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_fase = dados

    # =========================
    # GARANTIR QUE A FASE DE
    # GRUPOS TERMINOU
    # =========================
    cursor.execute("""
        SELECT COUNT(*)
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND status = 'finalizado'
    """, (competicao_id, ano))

    total_finalizados = cursor.fetchone()[0]

    if total_finalizados != 192:
        raise RuntimeError(
            f"A fase de grupos ainda não terminou. "
            f"Jogos finalizados: {total_finalizados}/192."
        )

    # =========================
    # EVITAR DUPLICAÇÃO
    # =========================
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] 16-avos já possuem "
            f"{total_existente} confrontos."
        )
        return

    # =========================
    # CLASSIFICAÇÃO FINAL
    # DOS GRUPOS
    # =========================
    classificacao = calcular_classificacao_grupos_champions(
        cursor,
        ano
    )

    if len(classificacao) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados "
            f"{len(classificacao)}."
        )

    classificados = {}

    for grupo in "ABCDEFGHIJKLMNOP":

        times = classificacao.get(grupo)

        if not times or len(times) != 4:
            raise RuntimeError(
                f"Classificação inválida no grupo {grupo}."
            )

        classificados[grupo] = {
            "primeiro": times[0],
            "segundo": times[1]
        }

    # =========================
    # CHAVEAMENTO
    # =========================
    confrontos = []

    pares_grupos = [
        ("A", "B"),
        ("C", "D"),
        ("E", "F"),
        ("G", "H"),
        ("I", "J"),
        ("K", "L"),
        ("M", "N"),
        ("O", "P"),
    ]

    for grupo_a, grupo_b in pares_grupos:

        # 1º A x 2º B
        confrontos.append((
            classificados[grupo_a]["primeiro"],
            classificados[grupo_b]["segundo"]
        ))

        # 1º B x 2º A
        confrontos.append((
            classificados[grupo_b]["primeiro"],
            classificados[grupo_a]["segundo"]
        ))

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, "
            f"foram montados {len(confrontos)}."
        )

    # =========================
    # GRAVAR CONFRONTOS
    # =========================
    for ordem, (time_a, time_b) in enumerate(
        confrontos,
        start=1
    ):

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a["time_id"],
            time_b["time_id"],
            time_a["ranking"],
            time_b["ranking"],
            ordem
        ))

    print(
        "[Champions] 16 confrontos dos 16-avos "
        "criados com sucesso."
    )

def processar_ida_16_avos_champions(cursor, ano):
    """
    Processa a ida dos 16-avos da Champions.
    Rodada 29, ordem 1.
    """

    print("[Champions] Processando ida dos 16-avos...")

    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"16-avos da Champions {ano} não encontrados."
        )

    competicao_id, fase_id = dados

    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 29
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 29 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    cursor.execute("""
        SELECT id, time_a_id, time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, encontrados {len(confrontos)}."
        )

    for confronto_id, time_a_id, time_b_id in confrontos:

        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if time_a_id not in pontos or time_b_id not in pontos:
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                f"da rodada 29."
            )

        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos[time_a_id],
            pontos[time_b_id]
        ))

    cursor.execute("""
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    print(
        "[Champions] Ida dos 16-avos processada: "
        "16 jogos atualizados."
    )    

def processar_volta_16_avos_champions(cursor, ano):
    """
    Processa a volta dos 16-avos da Champions.

    Ida: rodada 29
    Volta: rodada 30

    Desempate: melhor ranking inicial da rodada 20.
    """

    print("[Champions] Processando volta dos 16-avos...")

    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"16-avos da Champions {ano} não encontrados."
        )

    competicao_id, fase_id = dados

    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 30
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 30 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, encontrados {len(confrontos)}."
        )

    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Buscar pontuação da ida
        cursor.execute("""
            SELECT pontuacao_a, pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
        """, (confronto_id,))

        jogo_ida = cursor.fetchone()

        if not jogo_ida or any(p is None for p in jogo_ida):
            raise RuntimeError(
                f"Ida incompleta no confronto {confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # Buscar pontuação da rodada 30
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if time_a_id not in pontos or time_b_id not in pontos:
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                f"da rodada 30."
            )

        pontos_volta_a = pontos[time_a_id]
        pontos_volta_b = pontos[time_b_id]

        # Gravar jogo da volta
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos_volta_a,
            pontos_volta_b
        ))

        # Somar ida + volta
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # Definir classificado
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # Finalizar confronto
        cursor.execute("""
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            total_a,
            total_b,
            vencedor_id,
            perdedor_id,
            confronto_id
        ))

    print(
        "[Champions] Volta dos 16-avos processada: "
        "16 confrontos finalizados e classificados definidos."
    )

def criar_oitavas_champions(cursor, ano):

    print("[Champions] Criando confrontos das oitavas...")

    # Localizar competição e fase das oitavas
    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'oitavas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Oitavas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id, rodada_fase = dados

    # Evitar confrontos duplicados
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    if cursor.fetchone()[0] > 0:
        print("[Champions] Confrontos das oitavas já existem.")
        return

    # Buscar vencedores dos 16-avos
    cursor.execute("""
        SELECT
            cc.id,
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = '16-avos'
          AND cc.status = 'finalizado'
        ORDER BY cc.ordem_na_fase
    """, (competicao_id,))

    vencedores = cursor.fetchall()

    if len(vencedores) != 16:
        raise RuntimeError(
            f"Esperados 16 classificados, encontrados {len(vencedores)}."
        )

    # Formar 8 confrontos: 1x2, 3x4, 5x6...
    for indice in range(0, 16, 2):

        origem_a, time_a, ranking_a = vencedores[indice]
        origem_b, time_b, ranking_b = vencedores[indice + 1]

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                 NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a,
            time_b,
                        ranking_a,
            ranking_b,
            indice // 2 + 1
        ))

    print("[Champions] 8 confrontos das oitavas criados.")

# champions.py


def processar_champions(conn, ano, rodada):

    if rodada not in range(20, 38):
        return

    cursor = conn.cursor()

    try:

        if rodada == 20:

            ranking = buscar_ranking(cursor, ano, rodada)

            if len(ranking) != 83:
                raise RuntimeError(
                    f"Esperados 83 times, mas foram encontrados {len(ranking)}."
                )

            diretos = ranking[:45]
            repescagem = ranking[45:]

            print(f"[Champions] Classificados diretamente: {len(diretos)}")
            print(f"[Champions] Times na repescagem: {len(repescagem)}")

            gravar_classificacao_inicial(
                cursor,
                ano,
                diretos,
                repescagem
            )

            criar_repescagem(
                cursor,
                ano
            )

        elif rodada == 21:

            processar_ida_repescagem(
                cursor,
                ano
            )

        elif rodada == 22:

            processar_volta_repescagem(
                cursor,
                ano
            )

            criar_grupos_champions(
                cursor,
                ano
            )

            criar_jogos_grupos_champions(
                cursor,
                ano
            )

        elif rodada in (23, 24, 25, 26, 27):

            processar_rodada_grupos_champions(
                cursor,
                ano,
                rodada
            )

        elif rodada == 28:

            # Processa a última rodada da fase de grupos
            processar_rodada_grupos_champions(
                cursor,
                ano,
                rodada
            )

            # Com a fase de grupos encerrada,
            # cria os 16 confrontos dos 16-avos
            criar_16_avos_champions(
                cursor,
                ano
            )

        elif rodada == 29:

            # Processa a ida dos 16-avos
            processar_ida_16_avos_champions(
                cursor,
                ano
            )

        elif rodada == 30:

            # Processa a volta dos 16-avos
            processar_volta_16_avos_champions(
                cursor,
                ano
            )

    # Cria os 8 confrontos das oitavas
            criar_oitavas_champions(
                cursor,
                ano
            )

        elif rodada == 31:

    # Processa a ida das oitavas de final
            processar_ida_oitavas_champions(
                cursor,
                ano
            )
        
        elif rodada == 32:

            # Processa a volta das oitavas de final
            processar_volta_oitavas_champions(
                cursor,
                ano
            )

            # Cria os confrontos das quartas de final
            criar_quartas_champions(
                cursor,
                ano
            )
         
        elif rodada == 33:
         processar_ida_quartas_champions(cursor, ano)     
         
        elif rodada == 34:

            # Processa a volta das quartas e define os vencedores
            processar_volta_quartas_champions(cursor, ano)

            # Cria os dois confrontos das semifinais
            criar_semifinais_champions(cursor, ano)  
            
        elif rodada == 35:

            # Processa a ida das semifinais
            processar_ida_semifinais_champions(cursor, ano)     
            
        elif rodada == 36:

            # Processa a volta das semifinais
            processar_volta_semifinais_champions(cursor, ano)

            # Cria o confronto da grande final
            criar_final_champions(cursor, ano)
        
        elif rodada == 37:

            # Processa a grande final e define o campeão
            processar_final_champions(cursor, ano)        
            

        
                      

    finally:
        cursor.close()


def buscar_ranking(cursor, ano, rodada):
    """
    Retorna o ranking usando somente os pontos da rodada informada.
    """

    cursor.execute(
        """
        SELECT
            t.id AS time_id,
            t.nome_time,
            rr.pontos
        FROM resultado_rodada rr
        JOIN rodadas r
            ON r.id = rr.rodada_id
        JOIN times t
            ON t.id = rr.time_id
        WHERE r.ano = %s
          AND r.numero = %s
          AND t.temporada = %s
        ORDER BY
            rr.pontos DESC,
            t.id
        """,
        (ano, rodada, ano),
    )

    return cursor.fetchall()


def gravar_classificacao_inicial(cursor, ano, diretos, repescagem):
    """
    Grava os 83 participantes da Champions em competicao_times.
    """

    cursor.execute(
        """
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
        """,
        (ano,),
    )

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions do ano {ano} não encontrada."
        )

    competicao_id = competicao[0]

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM competicao_times
        WHERE competicao_id = %s
        """,
        (competicao_id,),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        raise RuntimeError(
            f"A Champions {ano} já possui "
            f"{total_existente} times cadastrados."
        )

    for posicao, time in enumerate(diretos, start=1):
        time_id, nome_time, pontos = time

        cursor.execute(
            """
            INSERT INTO competicao_times (
                competicao_id,
                time_id,
                ranking_inicial,
                status,
                rodada_eliminacao,
                classificacao_final
            )
            VALUES (%s, %s, %s, 'direto', NULL, NULL)
            """,
            (
                competicao_id,
                time_id,
                posicao,
            ),
        )

    for posicao, time in enumerate(repescagem, start=46):
        time_id, nome_time, pontos = time

        cursor.execute(
            """
            INSERT INTO competicao_times (
                competicao_id,
                time_id,
                ranking_inicial,
                status,
                rodada_eliminacao,
                classificacao_final
            )
            VALUES (%s, %s, %s, 'repescagem', NULL, NULL)
            """,
            (
                competicao_id,
                time_id,
                posicao,
            ),
        )

    print("[Champions] 83 participantes gravados em competicao_times.")
    
    
    
def criar_repescagem(cursor, ano):
    """
    Cria os 19 confrontos da repescagem da Champions.
    """

    cursor.execute(
        """
        SELECT
            c.id,
            cf.id,
            cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
        AND c.ano = %s
        AND LOWER(cf.nome_fase) = 'repescagem'
        ORDER BY c.id, cf.id
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Fase repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_repescagem = dados

    cursor.execute(
        """
        SELECT
            ct.time_id,
            ct.ranking_inicial
        FROM competicao_times ct
        WHERE ct.competicao_id = %s
          AND ct.status = 'repescagem'
        ORDER BY ct.ranking_inicial
        """,
        (competicao_id,),
    )

    times = cursor.fetchall()

    if len(times) != 38:
        raise RuntimeError(
            "Esperados 38 times para a repescagem, "
            f"mas foram encontrados {len(times)}."
        )

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        """,
        (competicao_id, fase_id),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        raise RuntimeError(
            f"A repescagem já possui {total_existente} confrontos."
        )

    for indice in range(19):
        time_a_id, ranking_a = times[indice]
        time_b_id, ranking_b = times[-(indice + 1)]

        cursor.execute(
            """
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                NULL, NULL, NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
            """,
            (
                competicao_id,
                fase_id,
                rodada_repescagem,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                indice + 1,
            ),
        )

    print("[Champions] 19 confrontos da repescagem criados.")
    
def processar_ida_repescagem(cursor, ano):
    """
    Processa a ida da repescagem da Champions.
    """

    print("[Champions] Processando ida da repescagem...")

    # Localiza a competição e a fase da repescagem
    cursor.execute(
        """
        SELECT
            c.id,
            cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id = dados

    # Busca a rodada 21
    cursor.execute(
        """
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 21
        """,
        (ano,),
    )

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 21 do ano {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Busca os 19 confrontos da repescagem
    cursor.execute(
        """
        SELECT
            id,
            time_a_id,
            time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
        """,
        (competicao_id, fase_id),
    )

    confrontos = cursor.fetchall()

    if len(confrontos) != 19:
        raise RuntimeError(
            f"Esperados 19 confrontos, encontrados {len(confrontos)}."
        )

    # Grava a pontuação da ida de cada confronto
    for confronto_id, time_a_id, time_b_id in confrontos:

        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_a_id),
        )

        pontos_a = cursor.fetchone()

        if not pontos_a:
            raise RuntimeError(
                f"Pontuação não encontrada para o time {time_a_id}."
            )

        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_b_id),
        )

        pontos_b = cursor.fetchone()

        if not pontos_b:
            raise RuntimeError(
                f"Pontuação não encontrada para o time {time_b_id}."
            )

        cursor.execute(
            """
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
            """,
            (
                confronto_id,
                rodada_id,
                pontos_a[0],
                pontos_b[0],
            ),
        )

    # Marca todos os confrontos como em andamento
    cursor.execute(
        """
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
        """,
        (competicao_id, fase_id),
    )

    print("[Champions] Ida da repescagem processada.")
    
    
def processar_volta_repescagem(cursor, ano):
    """
    Processa a volta da repescagem da Champions.

    Regras:
    - ida = rodada 21, ordem 1;
    - volta = rodada 22, ordem 2;
    - vencedor definido pela soma dos dois jogos;
    - em caso de empate, vence o melhor ranking da rodada 20.
    """

    print("[Champions] Processando volta da repescagem...")

    # =========================
    # LOCALIZAR COMPETIÇÃO E FASE
    # =========================
    cursor.execute(
        """
        SELECT
            c.id,
            cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
        LIMIT 1
        """,
        (ano,),
    )

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Repescagem da Champions {ano} não encontrada."
        )

    competicao_id, fase_id = dados

    # =========================
    # LOCALIZAR RODADA 22
    # =========================
    cursor.execute(
        """
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 22
        """,
        (ano,),
    )

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 22 do ano {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # =========================
    # BUSCAR CONFRONTOS
    # =========================
    cursor.execute(
        """
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
        """,
        (competicao_id, fase_id),
    )

    confrontos = cursor.fetchall()

    if len(confrontos) != 19:
        raise RuntimeError(
            f"Esperados 19 confrontos, encontrados {len(confrontos)}."
        )

    # =========================
    # PROCESSAR CADA CONFRONTO
    # =========================
    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Pontuação do time A na rodada 22
        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_a_id),
        )

        resultado_a = cursor.fetchone()

        if not resultado_a:
            raise RuntimeError(
                f"Pontuação da rodada 22 não encontrada "
                f"para o time {time_a_id}."
            )

        pontos_volta_a = resultado_a[0]

        # Pontuação do time B na rodada 22
        cursor.execute(
            """
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
            """,
            (rodada_id, time_b_id),
        )

        resultado_b = cursor.fetchone()

        if not resultado_b:
            raise RuntimeError(
                f"Pontuação da rodada 22 não encontrada "
                f"para o time {time_b_id}."
            )

        pontos_volta_b = resultado_b[0]

        # =========================
        # GRAVAR JOGO DA VOLTA
        # =========================
        cursor.execute(
            """
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
            """,
            (
                confronto_id,
                rodada_id,
                pontos_volta_a,
                pontos_volta_b,
            ),
        )

        # =========================
        # BUSCAR JOGO DA IDA
        # =========================
        cursor.execute(
            """
            SELECT
                pontuacao_a,
                pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
            """,
            (confronto_id,),
        )

        jogo_ida = cursor.fetchone()

        if not jogo_ida:
            raise RuntimeError(
                f"Jogo de ida não encontrado para o confronto "
                f"{confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # =========================
        # CALCULAR PLACAR AGREGADO
        # =========================
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # =========================
        # DEFINIR VENCEDOR
        # =========================
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            # Melhor posição na rodada 20.
            # Ranking menor significa posição melhor.
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # =========================
        # FINALIZAR CONFRONTO
        # =========================
        cursor.execute(
            """
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
            """,
            (
                total_a,
                total_b,
                vencedor_id,
                perdedor_id,
                confronto_id,
            ),
        )

    print(
        "[Champions] 19 jogos da volta processados "
        "e classificados definidos."
    )    
    
def criar_grupos_champions(cursor, ano):
    """
    Cria os 16 grupos da Champions após o fim da repescagem.

    Regra:
    - 45 classificados diretamente pela rodada 20;
    - 19 vencedores da repescagem;
    - grupos A até P;
    - distribuição seguindo o ranking inicial da rodada 20.
    """

    print("[Champions] Criando fase de grupos...")

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute(
        """
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        LIMIT 1
        """,
        (ano,),
    )

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # =========================
    # EVITAR DUPLICAÇÃO
    # =========================
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM champions_grupos
        WHERE competicao_id = %s
        """,
        (competicao_id,),
    )

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] Grupos já possuem "
            f"{total_existente} times cadastrados."
        )
        return

    # =========================
    # BUSCAR 45 DIRETOS
    # =========================
    cursor.execute(
        """
        SELECT
            time_id,
            ranking_inicial
        FROM competicao_times
        WHERE competicao_id = %s
          AND status = 'direto'
        ORDER BY ranking_inicial
        """,
        (competicao_id,),
    )

    diretos = cursor.fetchall()

    if len(diretos) != 45:
        raise RuntimeError(
            f"Esperados 45 classificados diretos, "
            f"encontrados {len(diretos)}."
        )

    # =========================
    # BUSCAR 19 VENCEDORES
    # =========================
    cursor.execute(
        """
        SELECT
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = 'repescagem'
          AND cc.status = 'finalizado'
          AND cc.vencedor_id IS NOT NULL
        ORDER BY cc.ordem_na_fase
        """,
        (competicao_id,),
    )

    vencedores = cursor.fetchall()

    if len(vencedores) != 19:
        raise RuntimeError(
            f"Esperados 19 vencedores da repescagem, "
            f"encontrados {len(vencedores)}."
        )

    letras = [
        chr(codigo)
        for codigo in range(ord("A"), ord("P") + 1)
    ]

    # =========================
    # DISTRIBUIR OS DIRETOS
    # =========================
    for indice, (time_id, ranking_inicial) in enumerate(diretos):

        grupo = letras[indice % 16]

        cursor.execute(
            """
            INSERT INTO champions_grupos (
                competicao_id,
                ano,
                grupo,
                time_id,
                origem,
                ranking_inicial
            )
            VALUES (%s, %s, %s, %s, 'direto', %s)
            """,
            (
                competicao_id,
                ano,
                grupo,
                time_id,
                ranking_inicial,
            ),
        )

    # =========================
    # DISTRIBUIR VENCEDORES
    # =========================
    #
    # Os 45 diretos deixam:
    #
    # A-M = 3 times
    # N-P = 2 times
    #
    # Portanto começamos a repescagem no grupo N,
    # exatamente como fizemos na Copa do Mundo.
    #
    inicio = letras.index("N")

    for indice, (time_id, ranking_inicial) in enumerate(vencedores):

        grupo = letras[(inicio + indice) % 16]

        cursor.execute(
            """
            INSERT INTO champions_grupos (
                competicao_id,
                ano,
                grupo,
                time_id,
                origem,
                ranking_inicial
            )
            VALUES (%s, %s, %s, %s, 'repescagem', %s)
            """,
            (
                competicao_id,
                ano,
                grupo,
                time_id,
                ranking_inicial,
            ),
        )

    # =========================
    # VALIDAR RESULTADO
    # =========================
    cursor.execute(
        """
        SELECT
            grupo,
            COUNT(*)
        FROM champions_grupos
        WHERE competicao_id = %s
        GROUP BY grupo
        ORDER BY grupo
        """,
        (competicao_id,),
    )

    grupos = cursor.fetchall()

    if len(grupos) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados {len(grupos)}."
        )

    for grupo, total in grupos:
        if total != 4:
            raise RuntimeError(
                f"Grupo {grupo} ficou com {total} times "
                "em vez de 4."
            )

    print(
        "[Champions] 16 grupos criados com "
        "4 times cada."
    )    

def criar_jogos_grupos_champions(cursor, ano):
    """
    Cria antecipadamente os jogos das rodadas 23 a 28.

    Cada grupo possui:
    - 4 times
    - 6 confrontos diferentes
    - ida e volta
    - 12 jogos no total
    """

    print("[Champions] Criando jogos da fase de grupos...")

    # Localizar competição
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # Evitar duplicação
    cursor.execute("""
        SELECT COUNT(*)
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
    """, (competicao_id,))

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] Jogos dos grupos já existem "
            f"({total_existente} registros)."
        )
        return

    # Buscar os grupos
    cursor.execute("""
        SELECT
            grupo,
            time_id,
            ranking_inicial
        FROM champions_grupos
        WHERE competicao_id = %s
        ORDER BY grupo, ranking_inicial
    """, (competicao_id,))

    dados = cursor.fetchall()

    grupos = {}

    for grupo, time_id, ranking in dados:
        grupos.setdefault(grupo, []).append(time_id)

    if len(grupos) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados {len(grupos)}."
        )

    for grupo, times in grupos.items():

        if len(times) != 4:
            raise RuntimeError(
                f"Grupo {grupo} possui {len(times)} times."
            )

        a, b, c, d = times

        jogos = [
            # IDA
            (23, 1, a, b),
            (23, 2, c, d),

            (24, 1, a, c),
            (24, 2, b, d),

            (25, 1, a, d),
            (25, 2, b, c),

            # VOLTA
            (26, 1, b, a),
            (26, 2, d, c),

            (27, 1, c, a),
            (27, 2, d, b),

            (28, 1, d, a),
            (28, 2, c, b),
        ]

        for rodada, ordem, time_a, time_b in jogos:

            cursor.execute("""
                INSERT INTO champions_grupo_jogos (
                    competicao_id,
                    ano,
                    grupo,
                    rodada,
                    ordem_na_rodada,
                    time_a_id,
                    time_b_id,
                    pontuacao_a,
                    pontuacao_b,
                    status
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s,
                    NULL, NULL,
                    'criado'
                )
            """, (
                competicao_id,
                ano,
                grupo,
                rodada,
                ordem,
                time_a,
                time_b
            ))

    print(
        "[Champions] 192 jogos da fase de grupos criados "
        "(16 grupos x 12 jogos)."
    )    
    
def processar_rodada_grupos_champions(cursor, ano, rodada):
    """
    Processa uma rodada da fase de grupos da Champions.

    Rodadas válidas:
    23, 24, 25, 26, 27 e 28.

    A função:
    - busca os jogos já criados em champions_grupo_jogos;
    - busca os pontos reais em resultado_rodada;
    - grava pontuacao_a e pontuacao_b;
    - marca o jogo como finalizado.
    """

    if rodada not in (23, 24, 25, 26, 27, 28):
        raise ValueError(
            f"Rodada {rodada} não pertence à fase de grupos."
        )

    print(
        f"[Champions] Processando fase de grupos - rodada {rodada}..."
    )

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        raise RuntimeError(
            f"Champions {ano} não encontrada."
        )

    competicao_id = competicao[0]

    # =========================
    # LOCALIZAR RODADA
    # =========================
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = %s
    """, (ano, rodada))

    rodada_db = cursor.fetchone()

    if not rodada_db:
        raise RuntimeError(
            f"Rodada {rodada} do ano {ano} não encontrada."
        )

    rodada_id = rodada_db[0]

    # =========================
    # BUSCAR JOGOS
    # =========================
    cursor.execute("""
        SELECT
            id,
            grupo,
            ordem_na_rodada,
            time_a_id,
            time_b_id
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND rodada = %s
        ORDER BY
            grupo,
            ordem_na_rodada
    """, (
        competicao_id,
        ano,
        rodada
    ))

    jogos = cursor.fetchall()

    # 16 grupos x 2 jogos = 32
    if len(jogos) != 32:
        raise RuntimeError(
            f"Esperados 32 jogos na rodada {rodada}, "
            f"mas foram encontrados {len(jogos)}."
        )

    # =========================
    # PROCESSAR JOGOS
    # =========================
    for (
        jogo_id,
        grupo,
        ordem,
        time_a_id,
        time_b_id
    ) in jogos:

        # Pontuação do time A
        cursor.execute("""
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
        """, (
            rodada_id,
            time_a_id
        ))

        resultado_a = cursor.fetchone()

        if not resultado_a:
            raise RuntimeError(
                f"Pontuação não encontrada para o time "
                f"{time_a_id} na rodada {rodada}."
            )

        pontos_a = resultado_a[0]

        # Pontuação do time B
        cursor.execute("""
            SELECT pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id = %s
        """, (
            rodada_id,
            time_b_id
        ))

        resultado_b = cursor.fetchone()

        if not resultado_b:
            raise RuntimeError(
                f"Pontuação não encontrada para o time "
                f"{time_b_id} na rodada {rodada}."
            )

        pontos_b = resultado_b[0]

        # Atualizar jogo
        cursor.execute("""
            UPDATE champions_grupo_jogos
            SET
                pontuacao_a = %s,
                pontuacao_b = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            pontos_a,
            pontos_b,
            jogo_id
        ))

    print(
        f"[Champions] Rodada {rodada} da fase de grupos "
        f"processada: {len(jogos)} jogos atualizados."
    )    
    
def calcular_classificacao_grupos_champions(cursor, ano):
    """
    Calcula a classificação da fase de grupos da Champions.

    Pontuação:
    - vitória por 5 pontos ou mais: 3 x 0
    - vitória por menos de 5 pontos: 2 x 1
    - empate: 1 x 1

    Desempates:
    1. pontos da tabela
    2. saldo de pontos Cartola
    3. pontos Cartola marcados
    4. melhor ranking inicial
    """

    # =========================
    # LOCALIZAR COMPETIÇÃO
    # =========================
    cursor.execute("""
        SELECT id
        FROM competicoes
        WHERE tipo = 'champions'
          AND ano = %s
        ORDER BY id
        LIMIT 1
    """, (ano,))

    competicao = cursor.fetchone()

    if not competicao:
        return {}

    competicao_id = competicao[0]

    # =========================
    # TIMES DOS GRUPOS
    # =========================
    cursor.execute("""
        SELECT
            cg.grupo,
            cg.time_id,
            cg.ranking_inicial,
            t.nome_time,
            c.nome
        FROM champions_grupos cg
        JOIN times t
            ON t.id = cg.time_id
        LEFT JOIN cartoleiros c
            ON c.id = t.cartoleiro_id
        WHERE cg.competicao_id = %s
        ORDER BY
            cg.grupo,
            cg.ranking_inicial
    """, (competicao_id,))

    classificacao = {}

    for (
        grupo,
        time_id,
        ranking,
        nome_time,
        cartoleiro
    ) in cursor.fetchall():

        classificacao.setdefault(grupo, {})

        classificacao[grupo][time_id] = {
            "time_id": time_id,
            "time": nome_time,
            "cartoleiro": cartoleiro,
            "ranking": ranking,

            "j": 0,
            "v": 0,
            "e": 0,
            "d": 0,

            "pontos": 0,

            "pro": 0.0,
            "contra": 0.0,
            "saldo": 0.0,
        }

    # =========================
    # JOGOS FINALIZADOS
    # =========================
    cursor.execute("""
        SELECT
            grupo,
            time_a_id,
            time_b_id,
            pontuacao_a,
            pontuacao_b
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND status = 'finalizado'
          AND pontuacao_a IS NOT NULL
          AND pontuacao_b IS NOT NULL
        ORDER BY
            rodada,
            grupo,
            ordem_na_rodada
    """, (
        competicao_id,
        ano
    ))

    jogos = cursor.fetchall()

    # =========================
    # CALCULAR CLASSIFICAÇÃO
    # =========================
    for (
        grupo,
        time_a_id,
        time_b_id,
        pontuacao_a,
        pontuacao_b
    ) in jogos:

        if grupo not in classificacao:
            continue

        if time_a_id not in classificacao[grupo]:
            continue

        if time_b_id not in classificacao[grupo]:
            continue

        time_a = classificacao[grupo][time_a_id]
        time_b = classificacao[grupo][time_b_id]

        pontos_a = float(pontuacao_a)
        pontos_b = float(pontuacao_b)

        # Jogos
        time_a["j"] += 1
        time_b["j"] += 1

        # Pontos Cartola pró/contra
        time_a["pro"] += pontos_a
        time_a["contra"] += pontos_b

        time_b["pro"] += pontos_b
        time_b["contra"] += pontos_a

        # =========================
        # EMPATE
        # =========================
        if pontos_a == pontos_b:

            time_a["e"] += 1
            time_b["e"] += 1

            time_a["pontos"] += 1
            time_b["pontos"] += 1

        # =========================
        # TIME A VENCEU
        # =========================
        elif pontos_a > pontos_b:

            diferenca = pontos_a - pontos_b

            time_a["v"] += 1
            time_b["d"] += 1

            if diferenca >= 5:
                time_a["pontos"] += 3
            else:
                time_a["pontos"] += 2
                time_b["pontos"] += 1

        # =========================
        # TIME B VENCEU
        # =========================
        else:

            diferenca = pontos_b - pontos_a

            time_b["v"] += 1
            time_a["d"] += 1

            if diferenca >= 5:
                time_b["pontos"] += 3
            else:
                time_b["pontos"] += 2
                time_a["pontos"] += 1

        time_a["saldo"] = (
            time_a["pro"] - time_a["contra"]
        )

        time_b["saldo"] = (
            time_b["pro"] - time_b["contra"]
        )

    # =========================
    # ORDENAR GRUPOS
    # =========================
    resultado = {}

    for grupo, times in classificacao.items():

        lista = list(times.values())

        lista.sort(
            key=lambda time: (
                -time["pontos"],
                -time["saldo"],
                -time["pro"],
                time["ranking"]
            )
        )

        for posicao, time in enumerate(
            lista,
            start=1
        ):
            time["posicao"] = posicao

        resultado[grupo] = lista

    return resultado    

def criar_16_avos_champions(cursor, ano):
    """
    Cria os 16 confrontos dos 16-avos da Champions.

    Chaveamento:
    1º A x 2º B
    1º B x 2º A
    1º C x 2º D
    1º D x 2º C
    ...
    1º O x 2º P
    1º P x 2º O

    Ida: rodada 29
    Volta: rodada 30
    """

    print("[Champions] Criando confrontos dos 16-avos...")

    # =========================
    # LOCALIZAR COMPETIÇÃO E FASE
    # =========================
    cursor.execute("""
        SELECT
            c.id,
            cf.id,
            cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Fase 16-avos da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_fase = dados

    # =========================
    # GARANTIR QUE A FASE DE
    # GRUPOS TERMINOU
    # =========================
    cursor.execute("""
        SELECT COUNT(*)
        FROM champions_grupo_jogos
        WHERE competicao_id = %s
          AND ano = %s
          AND status = 'finalizado'
    """, (competicao_id, ano))

    total_finalizados = cursor.fetchone()[0]

    if total_finalizados != 192:
        raise RuntimeError(
            f"A fase de grupos ainda não terminou. "
            f"Jogos finalizados: {total_finalizados}/192."
        )

    # =========================
    # EVITAR DUPLICAÇÃO
    # =========================
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    total_existente = cursor.fetchone()[0]

    if total_existente > 0:
        print(
            f"[Champions] 16-avos já possuem "
            f"{total_existente} confrontos."
        )
        return

    # =========================
    # CLASSIFICAÇÃO FINAL
    # DOS GRUPOS
    # =========================
    classificacao = calcular_classificacao_grupos_champions(
        cursor,
        ano
    )

    if len(classificacao) != 16:
        raise RuntimeError(
            f"Esperados 16 grupos, encontrados "
            f"{len(classificacao)}."
        )

    classificados = {}

    for grupo in "ABCDEFGHIJKLMNOP":

        times = classificacao.get(grupo)

        if not times or len(times) != 4:
            raise RuntimeError(
                f"Classificação inválida no grupo {grupo}."
            )

        classificados[grupo] = {
            "primeiro": times[0],
            "segundo": times[1]
        }

    # =========================
    # CHAVEAMENTO
    # =========================
    confrontos = []

    pares_grupos = [
        ("A", "B"),
        ("C", "D"),
        ("E", "F"),
        ("G", "H"),
        ("I", "J"),
        ("K", "L"),
        ("M", "N"),
        ("O", "P"),
    ]

    for grupo_a, grupo_b in pares_grupos:

        # 1º A x 2º B
        confrontos.append((
            classificados[grupo_a]["primeiro"],
            classificados[grupo_b]["segundo"]
        ))

        # 1º B x 2º A
        confrontos.append((
            classificados[grupo_b]["primeiro"],
            classificados[grupo_a]["segundo"]
        ))

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, "
            f"foram montados {len(confrontos)}."
        )

    # =========================
    # GRAVAR CONFRONTOS
    # =========================
    for ordem, (time_a, time_b) in enumerate(
        confrontos,
        start=1
    ):

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a["time_id"],
            time_b["time_id"],
            time_a["ranking"],
            time_b["ranking"],
            ordem
        ))

    print(
        "[Champions] 16 confrontos dos 16-avos "
        "criados com sucesso."
    )

def processar_ida_16_avos_champions(cursor, ano):
    """
    Processa a ida dos 16-avos da Champions.
    Rodada 29, ordem 1.
    """

    print("[Champions] Processando ida dos 16-avos...")

    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"16-avos da Champions {ano} não encontrados."
        )

    competicao_id, fase_id = dados

    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 29
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 29 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    cursor.execute("""
        SELECT id, time_a_id, time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, encontrados {len(confrontos)}."
        )

    for confronto_id, time_a_id, time_b_id in confrontos:

        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if time_a_id not in pontos or time_b_id not in pontos:
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                f"da rodada 29."
            )

        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos[time_a_id],
            pontos[time_b_id]
        ))

    cursor.execute("""
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    print(
        "[Champions] Ida dos 16-avos processada: "
        "16 jogos atualizados."
    )    

def processar_volta_16_avos_champions(cursor, ano):
    """
    Processa a volta dos 16-avos da Champions.

    Ida: rodada 29
    Volta: rodada 30

    Desempate: melhor ranking inicial da rodada 20.
    """

    print("[Champions] Processando volta dos 16-avos...")

    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = '16-avos'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"16-avos da Champions {ano} não encontrados."
        )

    competicao_id, fase_id = dados

    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 30
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 30 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 16:
        raise RuntimeError(
            f"Esperados 16 confrontos, encontrados {len(confrontos)}."
        )

    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Buscar pontuação da ida
        cursor.execute("""
            SELECT pontuacao_a, pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
        """, (confronto_id,))

        jogo_ida = cursor.fetchone()

        if not jogo_ida or any(p is None for p in jogo_ida):
            raise RuntimeError(
                f"Ida incompleta no confronto {confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # Buscar pontuação da rodada 30
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if time_a_id not in pontos or time_b_id not in pontos:
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                f"da rodada 30."
            )

        pontos_volta_a = pontos[time_a_id]
        pontos_volta_b = pontos[time_b_id]

        # Gravar jogo da volta
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos_volta_a,
            pontos_volta_b
        ))

        # Somar ida + volta
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # Definir classificado
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # Finalizar confronto
        cursor.execute("""
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            total_a,
            total_b,
            vencedor_id,
            perdedor_id,
            confronto_id
        ))

    print(
        "[Champions] Volta dos 16-avos processada: "
        "16 confrontos finalizados e classificados definidos."
    )

def criar_oitavas_champions(cursor, ano):

    print("[Champions] Criando confrontos das oitavas...")

    # Localizar competição e fase das oitavas
    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'oitavas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Oitavas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id, rodada_fase = dados

    # Evitar confrontos duplicados
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    if cursor.fetchone()[0] > 0:
        print("[Champions] Confrontos das oitavas já existem.")
        return

    # Buscar vencedores dos 16-avos
    cursor.execute("""
        SELECT
            cc.id,
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = '16-avos'
          AND cc.status = 'finalizado'
        ORDER BY cc.ordem_na_fase
    """, (competicao_id,))

    vencedores = cursor.fetchall()

    if len(vencedores) != 16:
        raise RuntimeError(
            f"Esperados 16 classificados, encontrados {len(vencedores)}."
        )

    # Formar 8 confrontos: 1x2, 3x4, 5x6...
    for indice in range(0, 16, 2):

        origem_a, time_a, ranking_a = vencedores[indice]
        origem_b, time_b, ranking_b = vencedores[indice + 1]

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                 NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a,
            time_b,
                        ranking_a,
            ranking_b,
            indice // 2 + 1
        ))

    print("[Champions] 8 confrontos das oitavas criados.")

def processar_ida_oitavas_champions(cursor, ano):
    """
    Processa a ida das oitavas da Champions.
    Rodada 31, ordem 1.
    """

    print("[Champions] Processando ida das oitavas...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'oitavas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Oitavas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 31
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 31
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 31 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os oito confrontos
    cursor.execute("""
        SELECT id, time_a_id, time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 8:
        raise RuntimeError(
            f"Esperados 8 confrontos, encontrados {len(confrontos)}."
        )

    for confronto_id, time_a_id, time_b_id in confrontos:

        # Buscar pontos reais dos dois times
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                "da rodada 31."
            )

        # Gravar jogo de ida
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos[time_a_id],
            pontos[time_b_id]
        ))

    # Marcar confrontos como em andamento
    cursor.execute("""
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    print(
        "[Champions] Ida das oitavas processada: "
        "8 confrontos atualizados."
    )
    
def processar_volta_oitavas_champions(cursor, ano):

    print("[Champions] Processando volta das oitavas...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'oitavas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Oitavas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 32
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 32
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 32 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os 8 confrontos
    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 8:
        raise RuntimeError(
            f"Esperados 8 confrontos, encontrados {len(confrontos)}."
        )

    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Buscar pontuação da ida (rodada 31)
        cursor.execute("""
            SELECT pontuacao_a, pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
        """, (confronto_id,))

        jogo_ida = cursor.fetchone()

        if not jogo_ida or any(p is None for p in jogo_ida):
            raise RuntimeError(
                f"Ida incompleta no confronto {confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # Buscar pontuação da volta (rodada 32)
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                f"da rodada 32."
            )

        pontos_volta_a = pontos[time_a_id]
        pontos_volta_b = pontos[time_b_id]

        # Gravar jogo da volta
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos_volta_a,
            pontos_volta_b
        ))

        # Somar ida + volta
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # Definir classificado
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            # Desempate pelo ranking inicial da rodada 20
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # Finalizar confronto
        cursor.execute("""
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            total_a,
            total_b,
            vencedor_id,
            perdedor_id,
            confronto_id
        ))

    print(
        "[Champions] Volta das oitavas processada: "
        "8 confrontos finalizados e classificados definidos."
    )  
    
def criar_quartas_champions(cursor, ano):

    print("[Champions] Criando confrontos das quartas...")

    # Localizar competição e fase das quartas
    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) IN (
              'quartas de final',
              'quartas'
          )
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Quartas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id, rodada_fase = dados

    # Evitar confrontos duplicados
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    if cursor.fetchone()[0] > 0:
        print("[Champions] Confrontos das quartas já existem.")
        return

    # Buscar os 8 vencedores das oitavas
    cursor.execute("""
        SELECT
            cc.id,
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = 'oitavas de final'
          AND cc.status = 'finalizado'
        ORDER BY cc.ordem_na_fase
    """, (competicao_id,))

    vencedores = cursor.fetchall()

    if len(vencedores) != 8:
        raise RuntimeError(
            f"Esperados 8 classificados, encontrados {len(vencedores)}."
        )

    # Formar 4 confrontos: 1x2, 3x4, 5x6, 7x8
    for indice in range(0, 8, 2):

        origem_a, time_a, ranking_a = vencedores[indice]
        origem_b, time_b, ranking_b = vencedores[indice + 1]

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a,
            time_b,
            ranking_a,
            ranking_b,
            indice // 2 + 1
        ))

    print("[Champions] 4 confrontos das quartas criados.") 
    
    
# =========================================================
# CHAMPIONS - QUARTAS DE FINAL - RODADA 33 (IDA)
# =========================================================

def processar_ida_quartas_champions(cursor, ano):

    print("[Champions] Processando ida das quartas...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'quartas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Quartas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 33
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 33
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 33 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os quatro confrontos
    cursor.execute("""
        SELECT id, time_a_id, time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 4:
        raise RuntimeError(
            f"Esperados 4 confrontos, encontrados {len(confrontos)}."
        )

    for confronto_id, time_a_id, time_b_id in confrontos:

        # Buscar pontuações reais da rodada 33
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                "da rodada 33."
            )

        # Registrar jogo de ida
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos[time_a_id],
            pontos[time_b_id]
        ))

    # Marcar os confrontos como em andamento
    cursor.execute("""
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    print(
        "[Champions] Ida das quartas processada: "
        "4 confrontos atualizados."
    ) 
    

def processar_volta_quartas_champions(cursor, ano):

    print("[Champions] Processando volta das quartas...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'quartas de final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Quartas da Champions {ano} não encontradas."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 34
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 34
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 34 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os quatro confrontos
    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 4:
        raise RuntimeError(
            f"Esperados 4 confrontos, encontrados {len(confrontos)}."
        )

    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Pontuação da ida (rodada 33)
        cursor.execute("""
            SELECT pontuacao_a, pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
        """, (confronto_id,))

        jogo_ida = cursor.fetchone()

        if not jogo_ida or any(p is None for p in jogo_ida):
            raise RuntimeError(
                f"Ida incompleta no confronto {confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # Pontuação da volta (rodada 34)
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                "da rodada 34."
            )

        pontos_volta_a = pontos[time_a_id]
        pontos_volta_b = pontos[time_b_id]

        # Registrar jogo da volta
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos_volta_a,
            pontos_volta_b
        ))

        # Somar ida e volta
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # Definir classificado
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            # Desempate pelo ranking inicial
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # Finalizar confronto
        cursor.execute("""
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            total_a,
            total_b,
            vencedor_id,
            perdedor_id,
            confronto_id
        ))

    print(
        "[Champions] Volta das quartas processada: "
        "4 confrontos finalizados e classificados definidos."
    )
    

def criar_semifinais_champions(cursor, ano):

    print("[Champions] Criando confrontos das semifinais...")

    # Localizar competição e fase das semifinais
    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) IN (
              'semifinais',
              'semifinal',
              'semifinais de final'
          )
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Fase das semifinais da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_fase = dados

    if rodada_fase != 35:
        raise RuntimeError(
            f"Semifinais deveriam começar na rodada 35, "
            f"mas a fase está configurada para {rodada_fase}."
        )

    # Evitar duplicação
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    if cursor.fetchone()[0] > 0:
        print("[Champions] Confrontos das semifinais já existem.")
        return

    # Buscar os quatro vencedores das quartas
    cursor.execute("""
        SELECT
            cc.id,
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = 'quartas de final'
          AND cc.status = 'finalizado'
          AND cc.vencedor_id IS NOT NULL
        ORDER BY cc.ordem_na_fase
    """, (competicao_id,))

    vencedores = cursor.fetchall()

    if len(vencedores) != 4:
        raise RuntimeError(
            f"Esperados 4 classificados das quartas, "
            f"encontrados {len(vencedores)}."
        )

    # Semifinal 1: vencedores das quartas 1 e 2
    # Semifinal 2: vencedores das quartas 3 e 4
    for indice in range(0, 4, 2):

        origem_a, time_a, ranking_a = vencedores[indice]
        origem_b, time_b, ranking_b = vencedores[indice + 1]

        cursor.execute("""
            INSERT INTO competicao_confrontos (
                competicao_id,
                fase_id,
                rodada,
                time_a_id,
                time_b_id,
                ranking_a,
                ranking_b,
                pontuacao_a,
                pontuacao_b,
                vencedor_id,
                perdedor_id,
                status,
                origem_time_a_confronto_id,
                origem_time_b_confronto_id,
                ordem_na_fase,
                lado_chave
            )
            VALUES (
                %s, %s, %s,
                %s, %s,
                %s, %s,
                NULL, NULL,
                NULL, NULL,
                'criado',
                NULL, NULL,
                %s,
                NULL
            )
        """, (
            competicao_id,
            fase_id,
            rodada_fase,
            time_a,
            time_b,
            ranking_a,
            ranking_b,
            indice // 2 + 1
        ))

    print("[Champions] 2 confrontos das semifinais criados.")
    

def processar_ida_semifinais_champions(cursor, ano):

    print("[Champions] Processando ida das semifinais...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'semifinal'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Semifinal da Champions {ano} não encontrada."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 35
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 35
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 35 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os dois confrontos
    cursor.execute("""
        SELECT id, time_a_id, time_b_id
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 2:
        raise RuntimeError(
            f"Esperados 2 confrontos, encontrados {len(confrontos)}."
        )

    for confronto_id, time_a_id, time_b_id in confrontos:

        # Buscar pontuações reais da rodada 35
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                "da rodada 35."
            )

        # Registrar jogo de ida
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos[time_a_id],
            pontos[time_b_id]
        ))

    # Marcar os confrontos como em andamento
    cursor.execute("""
        UPDATE competicao_confrontos
        SET status = 'em_andamento'
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    print(
        "[Champions] Ida das semifinais processada: "
        "2 confrontos atualizados."
    )

def processar_volta_semifinais_champions(cursor, ano):

    print("[Champions] Processando volta das semifinais...")

    # Localizar competição e fase
    cursor.execute("""
        SELECT c.id, cf.id
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'semifinal'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Semifinais da Champions {ano} não encontradas."
        )

    competicao_id, fase_id = dados

    # Localizar rodada 36
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 36
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError(
            f"Rodada 36 de {ano} não encontrada."
        )

    rodada_id = rodada[0]

    # Buscar os dois confrontos
    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
        ORDER BY ordem_na_fase
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 2:
        raise RuntimeError(
            f"Esperados 2 confrontos, encontrados {len(confrontos)}."
        )

    for (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) in confrontos:

        # Pontuação da ida (rodada 35)
        cursor.execute("""
            SELECT pontuacao_a, pontuacao_b
            FROM competicao_confronto_jogos
            WHERE confronto_id = %s
              AND ordem = 1
        """, (confronto_id,))

        jogo_ida = cursor.fetchone()

        if not jogo_ida or any(p is None for p in jogo_ida):
            raise RuntimeError(
                f"Ida incompleta no confronto {confronto_id}."
            )

        pontos_ida_a, pontos_ida_b = jogo_ida

        # Pontuação da volta (rodada 36)
        cursor.execute("""
            SELECT time_id, pontos
            FROM resultado_rodada
            WHERE rodada_id = %s
              AND time_id IN (%s, %s)
        """, (rodada_id, time_a_id, time_b_id))

        pontos = dict(cursor.fetchall())

        if (
            time_a_id not in pontos
            or time_b_id not in pontos
            or pontos[time_a_id] is None
            or pontos[time_b_id] is None
        ):
            raise RuntimeError(
                f"Pontuação incompleta no confronto {confronto_id} "
                "da rodada 36."
            )

        pontos_volta_a = pontos[time_a_id]
        pontos_volta_b = pontos[time_b_id]

        # Registrar jogo da volta
        cursor.execute("""
            INSERT INTO competicao_confronto_jogos (
                confronto_id,
                rodada_id,
                ordem,
                pontuacao_a,
                pontuacao_b,
                processado_em
            )
            VALUES (%s, %s, 2, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (confronto_id, ordem)
            DO UPDATE SET
                rodada_id = EXCLUDED.rodada_id,
                pontuacao_a = EXCLUDED.pontuacao_a,
                pontuacao_b = EXCLUDED.pontuacao_b,
                processado_em = CURRENT_TIMESTAMP
        """, (
            confronto_id,
            rodada_id,
            pontos_volta_a,
            pontos_volta_b
        ))

        # Somar ida e volta
        total_a = pontos_ida_a + pontos_volta_a
        total_b = pontos_ida_b + pontos_volta_b

        # Definir classificado
        if total_a > total_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id

        elif total_b > total_a:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

        else:
            # Desempate pelo ranking inicial
            if ranking_a < ranking_b:
                vencedor_id = time_a_id
                perdedor_id = time_b_id
            else:
                vencedor_id = time_b_id
                perdedor_id = time_a_id

        # Finalizar confronto
        cursor.execute("""
            UPDATE competicao_confrontos
            SET pontuacao_a = %s,
                pontuacao_b = %s,
                vencedor_id = %s,
                perdedor_id = %s,
                status = 'finalizado'
            WHERE id = %s
        """, (
            total_a,
            total_b,
            vencedor_id,
            perdedor_id,
            confronto_id
        ))

    print(
        "[Champions] Volta das semifinais processada: "
        "2 confrontos finalizados e finalistas definidos."
    )
    
    

def criar_final_champions(cursor, ano):

    print("[Champions] Criando confronto da grande final...")

    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Final da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_fase = dados

    if rodada_fase != 37:
        raise RuntimeError(
            "A final deveria estar configurada para a rodada 37."
        )

    # Evitar duplicação da final
    cursor.execute("""
        SELECT COUNT(*)
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    if cursor.fetchone()[0] > 0:
        print("[Champions] A final já existe.")
        return

    # Buscar os vencedores das semifinais
    cursor.execute("""
        SELECT
            cc.id,
            cc.vencedor_id,
            ct.ranking_inicial
        FROM competicao_confrontos cc
        JOIN competicao_fases cf
            ON cf.id = cc.fase_id
        JOIN competicao_times ct
            ON ct.competicao_id = cc.competicao_id
           AND ct.time_id = cc.vencedor_id
        WHERE cc.competicao_id = %s
          AND LOWER(cf.nome_fase) = 'semifinal'
          AND cc.status = 'finalizado'
          AND cc.vencedor_id IS NOT NULL
        ORDER BY cc.ordem_na_fase
    """, (competicao_id,))

    vencedores = cursor.fetchall()

    if len(vencedores) != 2:
        raise RuntimeError(
            f"Esperados 2 finalistas, encontrados {len(vencedores)}."
        )

    origem_a, time_a, ranking_a = vencedores[0]
    origem_b, time_b, ranking_b = vencedores[1]

    if time_a == time_b:
        raise RuntimeError("Finalistas duplicados.")

    # Criar o confronto da grande final
    cursor.execute("""
        INSERT INTO competicao_confrontos (
            competicao_id,
            fase_id,
            rodada,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b,
            pontuacao_a,
            pontuacao_b,
            vencedor_id,
            perdedor_id,
            status,
            origem_time_a_confronto_id,
            origem_time_b_confronto_id,
            ordem_na_fase,
            lado_chave
        )
        VALUES (
            %s, %s, %s,
            %s, %s,
            %s, %s,
            NULL, NULL,
            NULL, NULL,
            'criado',
            %s, %s,
            1,
            NULL
        )
    """, (
        competicao_id,
        fase_id,
        rodada_fase,
        time_a,
        time_b,
        ranking_a,
        ranking_b,
        None,
        None
    ))

    print("[Champions] Grande final criada com sucesso!")
    



def processar_final_champions(cursor, ano):

    print("[Champions] Processando a grande final...")

    # Buscar a fase final
    cursor.execute("""
        SELECT c.id, cf.id, cf.rodada
        FROM competicoes c
        JOIN competicao_fases cf
            ON cf.competicao_id = c.id
        WHERE c.tipo = 'champions'
          AND c.ano = %s
          AND LOWER(cf.nome_fase) = 'final'
        LIMIT 1
    """, (ano,))

    dados = cursor.fetchone()

    if not dados:
        raise RuntimeError(
            f"Final da Champions {ano} não encontrada."
        )

    competicao_id, fase_id, rodada_fase = dados

    if rodada_fase != 37:
        raise RuntimeError(
            "A final deveria estar configurada para a rodada 37."
        )

    # Buscar o ID da rodada 37
    cursor.execute("""
        SELECT id
        FROM rodadas
        WHERE ano = %s
          AND numero = 37
    """, (ano,))

    rodada = cursor.fetchone()

    if not rodada:
        raise RuntimeError("Rodada 37 não encontrada.")

    rodada_id = rodada[0]

    # Buscar o confronto da grande final
    cursor.execute("""
        SELECT
            id,
            time_a_id,
            time_b_id,
            ranking_a,
            ranking_b
        FROM competicao_confrontos
        WHERE competicao_id = %s
          AND fase_id = %s
    """, (competicao_id, fase_id))

    confrontos = cursor.fetchall()

    if len(confrontos) != 1:
        raise RuntimeError(
            f"Esperado 1 confronto final, "
            f"encontrados {len(confrontos)}."
        )

    (
        confronto_id,
        time_a_id,
        time_b_id,
        ranking_a,
        ranking_b
    ) = confrontos[0]

    if (
        time_a_id is None
        or time_b_id is None
        or time_a_id == time_b_id
    ):
        raise RuntimeError("Finalistas inválidos.")

    # Buscar as pontuações dos finalistas
    cursor.execute("""
        SELECT time_id, pontos
        FROM resultado_rodada
        WHERE rodada_id = %s
          AND time_id IN (%s, %s)
    """, (rodada_id, time_a_id, time_b_id))

    pontos = dict(cursor.fetchall())

    if (
        time_a_id not in pontos
        or time_b_id not in pontos
        or pontos[time_a_id] is None
        or pontos[time_b_id] is None
    ):
        raise RuntimeError(
            "Pontuação incompleta na grande final."
        )

    pontos_a = pontos[time_a_id]
    pontos_b = pontos[time_b_id]

    # Definir campeão e vice-campeão
    if pontos_a > pontos_b:
        vencedor_id = time_a_id
        perdedor_id = time_b_id

    elif pontos_b > pontos_a:
        vencedor_id = time_b_id
        perdedor_id = time_a_id

    else:
        # Desempate pelo ranking inicial
        if (
            ranking_a is None
            or ranking_b is None
            or ranking_a == ranking_b
        ):
            raise RuntimeError(
                "Ranking inicial inválido para desempate."
            )

        if ranking_a < ranking_b:
            vencedor_id = time_a_id
            perdedor_id = time_b_id
        else:
            vencedor_id = time_b_id
            perdedor_id = time_a_id

    # Registrar o jogo único da final
    cursor.execute("""
        INSERT INTO competicao_confronto_jogos (
            confronto_id,
            rodada_id,
            ordem,
            pontuacao_a,
            pontuacao_b,
            processado_em
        )
        VALUES (%s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (confronto_id, ordem)
        DO UPDATE SET
            rodada_id = EXCLUDED.rodada_id,
            pontuacao_a = EXCLUDED.pontuacao_a,
            pontuacao_b = EXCLUDED.pontuacao_b,
            processado_em = CURRENT_TIMESTAMP
    """, (
        confronto_id,
        rodada_id,
        pontos_a,
        pontos_b
    ))

    # Finalizar o confronto
    cursor.execute("""
        UPDATE competicao_confrontos
        SET pontuacao_a = %s,
            pontuacao_b = %s,
            vencedor_id = %s,
            perdedor_id = %s,
            status = 'finalizado'
        WHERE id = %s
    """, (
        pontos_a,
        pontos_b,
        vencedor_id,
        perdedor_id,
        confronto_id
    ))

    print("[Champions] Grande final processada com sucesso!")
    print(f"[Champions] Campeão: time ID {vencedor_id}")
    print(f"[Champions] Vice-campeão: time ID {perdedor_id}")    