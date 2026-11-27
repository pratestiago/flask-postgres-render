from flask import Flask, render_template, abort
from qual_banco_conectado import print_info_conexao, get_info_conexao, get_connection
from copamundo import get_classificacao_grupos
from champions_duplas import processar_champions_duplas
from champions import calcular_classificacao_grupos_champions

import psycopg2
import os

app = Flask(__name__)


# =========================
# AMBIENTE DA APLICAÇÃO
# =========================

AMBIENTE = os.getenv("AMBIENTE", "LOCAL")

def get_nome_ambiente():
    ambiente = os.getenv("AMBIENTE", "PROD")

    if ambiente == "TESTE":
        return "🧪 TESTE"

    if os.getenv("DATABASE_URL"):
        return "🌐 NEON"

    return "🚀 PRODUÇÃO LOCAL"  

def get_ambiente_classe():
    ambiente = os.getenv("AMBIENTE", "PROD")

    if ambiente == "TESTE":
        return "ambiente-teste"

    if os.getenv("DATABASE_URL"):
        return "ambiente-neon"

    return "ambiente-local"

@app.context_processor
def inject_ambiente():
    return {
        "ambiente_nome": get_nome_ambiente(),
        "ambiente_classe": get_ambiente_classe()
    }



# =========================
# CONFIGURAÇÃO DO BANCO
# =========================

DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "4705"
}

DATABASE_URL = os.getenv("DATABASE_URL")





def apenas_local():
    if os.getenv("DATABASE_URL"):
        abort(404)

@app.route("/teste-ambiente")
def teste_ambiente():
    return f"Ambiente atual: {AMBIENTE}"


# =========================
# PAINEL ADMIN (LOCAL)
# =========================

@app.route("/admin")
def admin():

    apenas_local()

    return render_template("admin.html", ambiente=AMBIENTE)


@app.route("/admin/conexao")
def admin_conexao():

    apenas_local()

    conn = get_connection()

    banco, usuario, host = get_info_conexao(conn)

    # ainda imprime no terminal (opcional, mas útil)
    print_info_conexao(conn)

    conn.close()

    return f"""
    <h1>📡 Conexão com Banco</h1>

    <p><b>Banco:</b> {banco}</p>
    <p><b>Usuário:</b> {usuario}</p>
    <p><b>Host:</b> {host}</p>

    <br><br>
    <a href="/admin">⬅ Voltar ao painel</a>
    """


# =========================
# ROTAS BÁSICAS
# =========================
@app.route("/")
def home():
    conn = get_connection()
    cursor = conn.cursor()

    # Vencedor da rodada
    cursor.execute("""
        SELECT
            r.numero,
            c.nome,
            t.nome_time,
            rr.pontos
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.numero = (
              SELECT MAX(numero)
              FROM rodadas
              WHERE ano = 2026
          )
        ORDER BY rr.pontos DESC
        LIMIT 1
    """)
    vencedor_rodada = cursor.fetchone()

    # Líder do mês
    cursor.execute("""
        SELECT
            r.mes,
            c.nome,
            t.nome_time,
            SUM(rr.pontos)
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.mes = (
              SELECT MAX(mes)
              FROM rodadas
              WHERE ano = 2026
          )
        GROUP BY r.mes, c.nome, t.nome_time
        ORDER BY SUM(rr.pontos) DESC
        LIMIT 1
    """)
    lider_mes = cursor.fetchone()

    # Líder do turno
    cursor.execute("""
        SELECT
            turno,
            c.nome,
            t.nome_time,
            SUM(rr.pontos)
        FROM (
            SELECT
                rr.*,
                CASE
                    WHEN r.numero BETWEEN 1 AND 19 THEN 1
                    ELSE 2
                END AS turno
            FROM resultado_rodada rr
            JOIN rodadas r ON r.id = rr.rodada_id
            WHERE r.ano = 2026
        ) rr
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE turno = (
            SELECT
                CASE
                    WHEN MAX(numero) <= 19 THEN 1
                    ELSE 2
                END
            FROM rodadas
            WHERE ano = 2026
        )
        GROUP BY turno, c.nome, t.nome_time
        ORDER BY SUM(rr.pontos) DESC
        LIMIT 1
    """)
    lider_turno = cursor.fetchone()

        # Líder de cartoletas (rodada atual)
    cursor.execute("""
        SELECT
            r.numero,
            c.nome,
            t.nome_time,
            rr.patrimonio
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.numero = (
              SELECT MAX(numero)
              FROM rodadas
              WHERE ano = 2026
          )
        ORDER BY rr.patrimonio DESC
        LIMIT 1
    """)
    lider_cartoletas = cursor.fetchone()


    # Líder do campeonato
    cursor.execute("""
        SELECT
            c.nome,
            t.nome_time,
            SUM(rr.pontos)
        FROM resultado_rodada rr
        JOIN rodadas r ON r.id = rr.rodada_id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
        GROUP BY c.nome, t.nome_time
        ORDER BY SUM(rr.pontos) DESC
        LIMIT 1
    """)
    lider_campeonato = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        vencedor_rodada=vencedor_rodada,
        lider_mes=lider_mes,
        lider_turno=lider_turno,
        lider_cartoletas=lider_cartoletas,
        lider_campeonato=lider_campeonato
    )

@app.route("/participantes")
def participantes():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            c.nome AS cartoleiro,
            t.nome_time,
            COALESCE(d.nome, '—') AS divisao
        FROM cartoleiros c
        JOIN times t ON t.cartoleiro_id = c.id
        LEFT JOIN times_divisoes td ON td.time_id = t.id
        LEFT JOIN divisoes d ON d.id = td.divisao_id
        WHERE t.temporada = 2026
        ORDER BY d.id NULLS LAST, t.nome_time
    """)

    participantes = cursor.fetchall()

    cursor.close()
    conn.close()

    

    return render_template(
        "participantes.html",
        participantes=participantes
    )



# =========================
# RESULTADOS - RODADA ATUAL
# =========================

@app.route("/resultados/rodada")
def resultados_rodada():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            r.numero AS rodada,
            c.nome AS cartoleiro,
            t.nome_time,
            rr.pontos,
            rr.patrimonio,
            rr.posicao
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.numero = (
              SELECT MAX(numero)
              FROM rodadas
              WHERE ano = 2026
          )
        ORDER BY rr.pontos DESC
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    rodada_atual = resultados[0][0] if resultados else None

    return render_template(
    "resultados_rodada.html",
    rodada=rodada_atual,
    resultados=resultados
)


# =========================
# RESULTADOS - OUTROS (PLACEHOLDER)
# =========================

@app.route("/resultados/mensal")
def resultados_mensal():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            r.mes,
            c.nome AS cartoleiro,
            t.nome_time,
            SUM(rr.pontos) AS pontos_mes
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.mes = (
              SELECT MAX(mes)
              FROM rodadas
              WHERE ano = 2026
          )
        GROUP BY r.mes, c.nome, t.nome_time
        ORDER BY pontos_mes DESC
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    mes_atual = resultados[0][0] if resultados else None

    return render_template(
        "resultados_mensal.html",
        resultados=resultados,
        mes=mes_atual
    )




@app.route("/resultados/turno")
def resultados_turno():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            CASE
                WHEN r.numero BETWEEN 1 AND 19 THEN 1
                ELSE 2
            END AS turno,
            c.nome AS cartoleiro,
            t.nome_time,
            SUM(rr.pontos) AS pontos_turno
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
        GROUP BY turno, c.nome, t.nome_time
        ORDER BY turno, pontos_turno DESC
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "resultados_turno.html",
        resultados=resultados
    )



@app.route("/resultados/cartoletas")
def resultados_cartoletas():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            r.numero AS rodada,
            c.nome AS cartoleiro,
            t.nome_time,
            rr.patrimonio,
            rr.variacao_patrimonio
        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
          AND r.numero = (
              SELECT MAX(numero)
              FROM rodadas
              WHERE ano = 2026
          )
        ORDER BY rr.patrimonio DESC
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    rodada_atual = resultados[0][0] if resultados else None

    return render_template(
        "resultados_cartoletas.html",
        rodada=rodada_atual,
        resultados=resultados
    )



@app.route("/resultados/maior-pontuador")
def resultados_maior_pontuador():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            r.numero AS rodada,
            c.nome AS cartoleiro,
            t.nome_time,
            rr.pontos
        FROM resultado_rodada rr
        JOIN rodadas r ON r.id = rr.rodada_id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
        ORDER BY rr.pontos DESC
        LIMIT 10
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "resultados_maior_pontuador.html",
        resultados=resultados
    )



@app.route("/resultados/rodada-a-rodada")
def resultados_rodada_a_rodada():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            r.numero AS rodada,
            c.nome AS cartoleiro,
            t.nome_time,
            rr.pontos
        FROM resultado_rodada rr
        JOIN rodadas r ON r.id = rr.rodada_id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
        ORDER BY c.nome, r.numero
    """)

    dados = cursor.fetchall()

    cursor.close()
    conn.close()

    # -------------------------
    # PROCESSAMENTO EM PYTHON
    # -------------------------

    rodadas_existentes = sorted({d[0] for d in dados})

    tabela = {}

    for rodada, cartoleiro, time, pontos in dados:
        chave = (cartoleiro, time)

        if chave not in tabela:
            tabela[chave] = {
                "cartoleiro": cartoleiro,
                "time": time,
                "rodadas": {},
                "total": 0
            }

        tabela[chave]["rodadas"][rodada] = pontos
        tabela[chave]["total"] += pontos

    # Converter para lista e ordenar por total
    ranking = list(tabela.values())
    ranking.sort(key=lambda x: x["total"], reverse=True)

    return render_template(
        "resultados_rodada_a_rodada.html",
        rodadas=rodadas_existentes,
        ranking=ranking
    )

@app.route("/classificacao")
def classificacao_geral():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            c.nome AS cartoleiro,
            t.nome_time,
            SUM(rr.pontos) AS total_pontos,

            -- diferença para o da frente
            SUM(rr.pontos)
              - LAG(SUM(rr.pontos)) OVER (ORDER BY SUM(rr.pontos) DESC)
              AS diff_frente,

            -- diferença para o líder
            SUM(rr.pontos)
              - MAX(SUM(rr.pontos)) OVER ()
              AS diff_lider

        FROM rodadas r
        JOIN resultado_rodada rr ON rr.rodada_id = r.id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE r.ano = 2026
        GROUP BY c.nome, t.nome_time
        ORDER BY total_pontos DESC
    """)

    resultados = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "classificacao.html",
        resultados=resultados
    )



@app.route("/series")
def series_home():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, nome
        FROM divisoes
        ORDER BY nivel
    """)
    divisoes = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "series_home.html",
        divisoes=divisoes
    )


@app.route("/series/<int:divisao_id>")
def series(divisao_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Buscar nome da divisão
    cursor.execute("""
    SELECT nome
    FROM divisoes
    WHERE id = %s
    """, (divisao_id,))
    divisao = cursor.fetchone()


    if not divisao:
        cursor.close()
        conn.close()
        abort(404)

    # Classificação da série
    cursor.execute("""
        SELECT
            c.nome AS cartoleiro,
            t.nome_time,
            SUM(rr.pontos) AS total_pontos
        FROM resultado_rodada rr
        JOIN rodadas r ON r.id = rr.rodada_id
        JOIN times t ON t.id = rr.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        JOIN times_divisoes td 
            ON td.time_id = t.id
           AND td.temporada = 2026
        WHERE r.ano = 2026
          AND td.divisao_id = %s
        GROUP BY c.nome, t.nome_time
        ORDER BY total_pontos DESC
    """, (divisao_id,))

    classificacao = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "series.html",
        divisao_nome=divisao[0],
        classificacao=classificacao
    )


@app.route("/mata-matas")
def mata_matas_home():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, nome, tipo
        FROM competicoes
        WHERE status = 'ativa'
        ORDER BY nome
    """)

    competicoes = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "mata_matas_home.html",
        competicoes=competicoes
    )

@app.route("/copabrazil")
def copabrazil():

    conn = get_connection()
    cursor = conn.cursor()

    competicao_id = 1

    # =========================
    # BUSCAR FASES
    # =========================
    cursor.execute("""
        SELECT id, nome_fase, rodada
        FROM competicao_fases
        WHERE competicao_id = %s
        ORDER BY rodada
    """, (competicao_id,))

    fases_db = cursor.fetchall()

    # =========================
    # BUSCAR CONFRONTOS
    # =========================
    cursor.execute("""
        SELECT
            cc.fase_id,
            cc.ordem_na_fase,
            ta.nome_time,
            tb.nome_time,
            cc.pontuacao_a,
            cc.pontuacao_b,
            cc.vencedor_id,
            cc.ranking_a,
            cc.ranking_b
        FROM competicao_confrontos cc
        LEFT JOIN times ta ON ta.id = cc.time_a_id
        LEFT JOIN times tb ON tb.id = cc.time_b_id
        WHERE cc.competicao_id = %s
        ORDER BY cc.rodada, cc.ordem_na_fase
    """, (competicao_id,))

    confrontos_db = cursor.fetchall()

    # =========================
    # ORGANIZAR CONFRONTOS POR FASE
    # =========================
    confrontos_por_fase = {}

    for (
        fase_id,
        ordem,
        time_a,
        time_b,
        pontos_a,
        pontos_b,
        vencedor_id,
        ranking_a,
        ranking_b
    ) in confrontos_db:

        confrontos_por_fase.setdefault(fase_id, []).append({
            "time_a": time_a,
            "time_b": time_b,
            "pontos_a": pontos_a,
            "pontos_b": pontos_b,
            "vencedor_id": vencedor_id,
            "ranking_a": ranking_a,
            "ranking_b": ranking_b,
            "ordem_na_fase": ordem
        })

    # =========================
    # MONTAR FASES FINAL
    # =========================
    fases = []

    for fase_id, nome_fase, rodada in fases_db:

        fases.append({
            "nome": nome_fase,
            "rodada": rodada,
            "confrontos": confrontos_por_fase.get(fase_id, [])
        })

    cursor.close()
    conn.close()

    return render_template(
        "copabrasil.html",
        competicao=("id", "Copa Brasil"),
        fases=fases
    )


@app.route("/copamundo")
def copamundo():

    conn = get_connection()
    cursor = conn.cursor()

    ano = 2026

    # =========================
    # RODADA ATUAL
    # =========================
    cursor.execute("""
        SELECT MAX(numero)
        FROM rodadas
        WHERE ano = %s
    """, (ano,))
    
    rodada = cursor.fetchone()[0]

    # =========================
    # GRUPOS (BASE)
    # =========================
    cursor.execute("""
        SELECT grupo, t.nome_time
        FROM copamundo_grupos cg
        JOIN times t ON t.id = cg.time_id
        WHERE cg.ano = %s
        ORDER BY grupo
    """, (ano,))

    dados = cursor.fetchall()

    grupos = {}

    for grupo, nome in dados:
        grupos.setdefault(grupo, []).append({
            "time": nome,
            "pontos": 0,
            "classificado": False
        })

    # =========================
    # CLASSIFICAÇÃO REAL (SE JÁ TEM JOGOS)
    # =========================
    cursor.execute("""
        SELECT COUNT(*)
        FROM copamundo_jogos
        WHERE ano = %s
    """, (ano,))

    tem_jogos = cursor.fetchone()[0] > 0

    if tem_jogos:
        grupos = get_classificacao_grupos(cursor, ano)

    # =========================
    # REPESCAGEM (COM PONTOS)
    # =========================
  # =========================
    # REPESCAGEM (COM PONTOS)
    # =========================

    cursor.execute("""
        SELECT 
            cr.grupo,
            ta.nome_time,
            tb.nome_time,
            ra.pontos,
            rb.pontos
        FROM copamundo_repescagem cr
        JOIN times ta ON ta.id = cr.time_a_id
        JOIN times tb ON tb.id = cr.time_b_id

        -- 🔥 FIXA RODADA 11
        LEFT JOIN rodadas r11 
            ON r11.numero = 11 AND r11.ano = %s

        LEFT JOIN resultado_rodada ra 
            ON ra.time_id = cr.time_a_id
            AND ra.rodada_id = r11.id

        LEFT JOIN resultado_rodada rb 
            ON rb.time_id = cr.time_b_id
            AND rb.rodada_id = r11.id

        WHERE cr.ano = %s

        ORDER BY 
            CASE 
                WHEN cr.grupo >= 'N' THEN 0
                ELSE 1
            END,
            cr.grupo
    """, (ano, ano))

    repescagem = cursor.fetchall()

    # =========================
    # JOGOS DOS GRUPOS
    # =========================
    cursor.execute("""
        SELECT 
            cj.grupo,
            cj.rodada,
            ta.nome_time,
            tb.nome_time,
            cj.pontos_a,
            cj.pontos_b
        FROM copamundo_jogos cj
        JOIN times ta ON ta.id = cj.time_a_id
        JOIN times tb ON tb.id = cj.time_b_id
        WHERE cj.ano = %s
        ORDER BY cj.grupo, cj.rodada
    """, (ano,))

    jogos_raw = cursor.fetchall()

    jogos_grupos = {}

    for grupo, rodada_jogo, ta, tb, pa, pb in jogos_raw:

        jogos_grupos.setdefault(grupo, []).append({
            "rodada": rodada_jogo,
            "time_a": ta,
            "time_b": tb,
            "pontos_a": pa,
            "pontos_b": pb
        })


    
   # =========================
    # MATA-MATA
    # =========================
    cursor.execute("""
                SELECT 
                    f.nome_fase,
                    c.ordem_na_fase,
                    c.lado_chave,
                    ta.nome_time,
                    tb.nome_time,
                    c.pontuacao_a,
                    c.pontuacao_b
                FROM competicao_confrontos c
                JOIN competicao_fases f ON f.id = c.fase_id
                JOIN times ta ON ta.id = c.time_a_id
                JOIN times tb ON tb.id = c.time_b_id
                WHERE c.competicao_id = 4
                ORDER BY f.ordem, c.ordem_na_fase
    """)

    dados = cursor.fetchall()

    mata_mata = {}

    for fase, ordem, lado, a, b, pa, pb in dados:
        mata_mata.setdefault(fase, []).append({
            "ordem": ordem,
            "lado": lado,
            "time_a": a,
            "time_b": b,
            "pontos_a": pa,
            "pontos_b": pb
        })

    cursor.close()
    conn.close()

    return render_template(
        "copamundo.html",
        rodada=rodada,
        grupos=grupos,
        repescagem=repescagem,
        jogos_grupos=jogos_grupos,
        mata_mata=mata_mata
    )
    
# =========================
# CHAMPIONS
# =========================

# =========================
# CHAMPIONS
# =========================

@app.route("/champions")
def champions():

    ano = 2026

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # =========================
        # BUSCAR COMPETIÇÃO
        # =========================
        cursor.execute("""
            SELECT id, nome
            FROM competicoes
            WHERE tipo = 'champions'
              AND ano = %s
            LIMIT 1
        """, (ano,))

        competicao = cursor.fetchone()

        if not competicao:
            abort(404)

        competicao_id, competicao_nome = competicao


        # =========================
        # CLASSIFICADOS DIRETAMENTE
        # =========================
        cursor.execute("""
            SELECT
                ct.ranking_inicial,
                t.nome_time,
                c.nome AS cartoleiro
            FROM competicao_times ct
            JOIN times t
                ON t.id = ct.time_id
            JOIN cartoleiros c
                ON c.id = t.cartoleiro_id
            WHERE ct.competicao_id = %s
              AND ct.status = 'direto'
            ORDER BY ct.ranking_inicial
        """, (competicao_id,))

        classificados_diretos = cursor.fetchall()


        # =========================
        # REPESCAGEM
        # =========================
        cursor.execute("""
            SELECT
                cc.ordem_na_fase,

                cc.ranking_a,
                ta.nome_time AS time_a,
                ca.nome AS cartoleiro_a,

                ida.pontuacao_a AS ida_a,
                volta.pontuacao_a AS volta_a,
                cc.pontuacao_a AS total_a,

                cc.ranking_b,
                tb.nome_time AS time_b,
                cb.nome AS cartoleiro_b,

                ida.pontuacao_b AS ida_b,
                volta.pontuacao_b AS volta_b,
                cc.pontuacao_b AS total_b,

                cc.vencedor_id,
                cc.time_a_id,
                cc.time_b_id,
                cc.status,
                cf.rodada

            FROM competicao_confrontos cc

            JOIN competicao_fases cf
                ON cf.id = cc.fase_id

            LEFT JOIN times ta
                ON ta.id = cc.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            LEFT JOIN times tb
                ON tb.id = cc.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

            LEFT JOIN competicao_confronto_jogos ida
                ON ida.confronto_id = cc.id
               AND ida.ordem = 1

            LEFT JOIN competicao_confronto_jogos volta
                ON volta.confronto_id = cc.id
               AND volta.ordem = 2

            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = 'repescagem'

            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        repescagem_db = cursor.fetchall()

        repescagem = []

        for (
            ordem,

            ranking_a,
            time_a,
            cartoleiro_a,

            ida_a,
            volta_a,
            total_a,

            ranking_b,
            time_b,
            cartoleiro_b,

            ida_b,
            volta_b,
            total_b,

            vencedor_id,
            time_a_id,
            time_b_id,
            status,
            rodada
        ) in repescagem_db:

            repescagem.append({
                "ordem": ordem,

                "ranking_a": ranking_a,
                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ida_a": ida_a,
                "volta_a": volta_a,
                "total_a": total_a,
                "vencedor_a": vencedor_id == time_a_id,

                "ranking_b": ranking_b,
                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ida_b": ida_b,
                "volta_b": volta_b,
                "total_b": total_b,
                "vencedor_b": vencedor_id == time_b_id,

                "status": status,
                "rodada": rodada
            })


        # =========================
        # FASE DE GRUPOS
        # =========================
        cursor.execute("""
            SELECT
                cg.grupo,
                cg.ranking_inicial,
                t.nome_time,
                c.nome AS cartoleiro,
                cg.origem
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

        grupos_db = cursor.fetchall()

        grupos = {}

        for grupo, ranking, time, cartoleiro, origem in grupos_db:

            grupos.setdefault(grupo, []).append({
                "ranking": ranking,
                "time": time,
                "cartoleiro": cartoleiro,
                "origem": origem
            })


        # =========================
        # JOGOS DOS GRUPOS
        # =========================
        cursor.execute("""
            SELECT
                j.grupo,
                j.rodada,
                j.ordem_na_rodada,

                ta.nome_time AS time_a,
                ca.nome AS cartoleiro_a,
                j.pontuacao_a,

                tb.nome_time AS time_b,
                cb.nome AS cartoleiro_b,
                j.pontuacao_b,

                j.status

            FROM champions_grupo_jogos j

            JOIN times ta
                ON ta.id = j.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            JOIN times tb
                ON tb.id = j.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

            WHERE j.competicao_id = %s

            ORDER BY
                j.grupo,
                j.rodada,
                j.ordem_na_rodada
        """, (competicao_id,))

        jogos_db = cursor.fetchall()

        jogos_grupos = {}

        for (
            grupo,
            rodada_jogo,
            ordem_jogo,
            time_a,
            cartoleiro_a,
            pontuacao_a,
            time_b,
            cartoleiro_b,
            pontuacao_b,
            status
        ) in jogos_db:

            jogos_grupos.setdefault(grupo, []).append({
                "rodada": rodada_jogo,
                "ordem": ordem_jogo,

                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "pontuacao_a": pontuacao_a,

                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "pontuacao_b": pontuacao_b,

                "status": status
            })
        
        # =========================
        # CLASSIFICAÇÃO DOS GRUPOS
        # =========================
        classificacao_grupos = calcular_classificacao_grupos_champions(
            cursor,
            ano
        )
        
                # =========================
        # 16-AVOS DE FINAL
        # =========================
        cursor.execute("""
            SELECT
                cc.ordem_na_fase,

                cc.time_a_id,
                ta.nome_time AS time_a,
                ca.nome AS cartoleiro_a,
                cc.ranking_a,

                cc.time_b_id,
                tb.nome_time AS time_b,
                cb.nome AS cartoleiro_b,
                cc.ranking_b,

                ji.pontuacao_a AS ida_a,
ji.pontuacao_b AS ida_b,
jv.pontuacao_a AS volta_a,
jv.pontuacao_b AS volta_b,
cc.pontuacao_a AS total_a,
cc.pontuacao_b AS total_b,
cc.status

            FROM competicao_confrontos cc

            JOIN competicao_fases cf
                ON cf.id = cc.fase_id

            JOIN times ta
                ON ta.id = cc.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            JOIN times tb
                ON tb.id = cc.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

                LEFT JOIN competicao_confronto_jogos ji
    ON ji.confronto_id = cc.id
   AND ji.ordem = 1

LEFT JOIN competicao_confronto_jogos jv
    ON jv.confronto_id = cc.id
   AND jv.ordem = 2

            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = '16-avos'

            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        confrontos_16_avos = []

        for (
            ordem,
            time_a_id,
            time_a,
            cartoleiro_a,
            ranking_a,
            time_b_id,
            time_b,
            cartoleiro_b,
            ranking_b,
            ida_a,
            ida_b,
            volta_a,
            volta_b,
            total_a,
            total_b,
            status
        ) in cursor.fetchall():

            confrontos_16_avos.append({
                "ordem": ordem,

                "time_a_id": time_a_id,
                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ranking_a": ranking_a,

                "time_b_id": time_b_id,
                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ranking_b": ranking_b,

                "ida_a": ida_a,
                "ida_b": ida_b,
                "volta_a": volta_a,
                "volta_b": volta_b,
                "total_a": total_a,
                "total_b": total_b,
                "pontuacao_a": ida_a,
"pontuacao_b": ida_b,

                "status": status
            })

                    # =========================
        # OITAVAS DE FINAL
        # =========================
        cursor.execute("""
            SELECT
                cc.ordem_na_fase,

                cc.time_a_id,
                ta.nome_time,
                ca.nome,
                cc.ranking_a,

                cc.time_b_id,
                tb.nome_time,
                cb.nome,
                cc.ranking_b,

                ji.pontuacao_a,
                ji.pontuacao_b,
                jv.pontuacao_a,
                jv.pontuacao_b,

                cc.pontuacao_a,
                cc.pontuacao_b,
                cc.vencedor_id,
                cc.status

            FROM competicao_confrontos cc

            JOIN competicao_fases cf
                ON cf.id = cc.fase_id

            LEFT JOIN times ta
                ON ta.id = cc.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            LEFT JOIN times tb
                ON tb.id = cc.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

            LEFT JOIN competicao_confronto_jogos ji
                ON ji.confronto_id = cc.id
               AND ji.ordem = 1

            LEFT JOIN competicao_confronto_jogos jv
                ON jv.confronto_id = cc.id
               AND jv.ordem = 2

            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = 'oitavas de final'

            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        confrontos_oitavas = []

        for (
            ordem,
            time_a_id, time_a, cartoleiro_a, ranking_a,
            time_b_id, time_b, cartoleiro_b, ranking_b,
            ida_a, ida_b,
            volta_a, volta_b,
            total_a, total_b,
            vencedor_id, status
        ) in cursor.fetchall():

            confrontos_oitavas.append({
                "ordem": ordem,

                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ranking_a": ranking_a,

                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ranking_b": ranking_b,

                "ida_a": ida_a,
                "ida_b": ida_b,
                "volta_a": volta_a,
                "volta_b": volta_b,
                "total_a": total_a,
                "total_b": total_b,

                "vencedor_a": (
                    vencedor_id is not None
                    and vencedor_id == time_a_id
                ),
                "vencedor_b": (
                    vencedor_id is not None
                    and vencedor_id == time_b_id
                ),

                "status": status
            })




        # ==============================
        # CHAMPIONS - QUARTAS DE FINAL
        # ==============================

            cursor.execute("""
            SELECT
                cc.ordem_na_fase,

                cc.time_a_id,
                ta.nome_time,
                ca.nome,
                cc.ranking_a,

                cc.time_b_id,
                tb.nome_time,
                cb.nome,
                cc.ranking_b,

                ji.pontuacao_a,
                ji.pontuacao_b,
                jv.pontuacao_a,
                jv.pontuacao_b,

                cc.pontuacao_a,
                cc.pontuacao_b,
                cc.vencedor_id,
                cc.status

            FROM competicao_confrontos cc

            JOIN competicao_fases cf
                ON cf.id = cc.fase_id

            LEFT JOIN times ta
                ON ta.id = cc.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            LEFT JOIN times tb
                ON tb.id = cc.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

            LEFT JOIN competicao_confronto_jogos ji
                ON ji.confronto_id = cc.id
               AND ji.ordem = 1

            LEFT JOIN competicao_confronto_jogos jv
                ON jv.confronto_id = cc.id
               AND jv.ordem = 2

            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = 'quartas de final'

            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        confrontos_quartas = []

        for (
            ordem,
            time_a_id, time_a, cartoleiro_a, ranking_a,
            time_b_id, time_b, cartoleiro_b, ranking_b,
            ida_a, ida_b,
            volta_a, volta_b,
            total_a, total_b,
            vencedor_id, status
        ) in cursor.fetchall():

            confrontos_quartas.append({
                "ordem": ordem,

                "time_a_id": time_a_id,
                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ranking_a": ranking_a,

                "time_b_id": time_b_id,
                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ranking_b": ranking_b,

                "ida_a": ida_a,
                "ida_b": ida_b,

                "volta_a": volta_a,
                "volta_b": volta_b,

                "total_a": total_a,
                "total_b": total_b,

                "vencedor_id": vencedor_id,
                "status": status
            })   
            
        # ==============================
        # CHAMPIONS - SEMIFINAIS
        # ==============================
        cursor.execute("""
            SELECT
                cc.ordem_na_fase,
                cc.time_a_id, ta.nome_time, ca.nome, cc.ranking_a,
                cc.time_b_id, tb.nome_time, cb.nome, cc.ranking_b,
                ji.pontuacao_a, ji.pontuacao_b,
                jv.pontuacao_a, jv.pontuacao_b,
                cc.pontuacao_a, cc.pontuacao_b,
                cc.vencedor_id, cc.status
            FROM competicao_confrontos cc
            JOIN competicao_fases cf ON cf.id = cc.fase_id
            LEFT JOIN times ta ON ta.id = cc.time_a_id
            LEFT JOIN cartoleiros ca ON ca.id = ta.cartoleiro_id
            LEFT JOIN times tb ON tb.id = cc.time_b_id
            LEFT JOIN cartoleiros cb ON cb.id = tb.cartoleiro_id
            LEFT JOIN competicao_confronto_jogos ji
                ON ji.confronto_id = cc.id AND ji.ordem = 1
            LEFT JOIN competicao_confronto_jogos jv
                ON jv.confronto_id = cc.id AND jv.ordem = 2
            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = 'semifinal'
            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        confrontos_semifinais = []
        for (
            ordem,
            time_a_id, time_a, cartoleiro_a, ranking_a,
            time_b_id, time_b, cartoleiro_b, ranking_b,
            ida_a, ida_b, volta_a, volta_b,
            total_a, total_b, vencedor_id, status
        ) in cursor.fetchall():
            confrontos_semifinais.append({
                "ordem": ordem,
                "time_a_id": time_a_id,
                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ranking_a": ranking_a,
                "time_b_id": time_b_id,
                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ranking_b": ranking_b,
                "ida_a": ida_a,
                "ida_b": ida_b,
                "volta_a": volta_a,
                "volta_b": volta_b,
                "total_a": total_a,
                "total_b": total_b,
                "vencedor_id": vencedor_id,
                "status": status
            })
            
            
        # ==============================
        # CHAMPIONS - GRANDE FINAL
        # ==============================
        cursor.execute("""
            SELECT
                cc.ordem_na_fase,
                cc.time_a_id,
                ta.nome_time,
                ca.nome,
                cc.ranking_a,

                cc.time_b_id,
                tb.nome_time,
                cb.nome,
                cc.ranking_b,

                cc.pontuacao_a,
                cc.pontuacao_b,
                cc.vencedor_id,
                cc.status

            FROM competicao_confrontos cc

            JOIN competicao_fases cf
                ON cf.id = cc.fase_id

            LEFT JOIN times ta
                ON ta.id = cc.time_a_id

            LEFT JOIN cartoleiros ca
                ON ca.id = ta.cartoleiro_id

            LEFT JOIN times tb
                ON tb.id = cc.time_b_id

            LEFT JOIN cartoleiros cb
                ON cb.id = tb.cartoleiro_id

            WHERE cc.competicao_id = %s
              AND LOWER(cf.nome_fase) = 'final'

            ORDER BY cc.ordem_na_fase
        """, (competicao_id,))

        confrontos_final = []

        for (
            ordem,
            time_a_id, time_a, cartoleiro_a, ranking_a,
            time_b_id, time_b, cartoleiro_b, ranking_b,
            pontuacao_a, pontuacao_b,
            vencedor_id, status
        ) in cursor.fetchall():

            confrontos_final.append({
                "ordem": ordem,

                "time_a_id": time_a_id,
                "time_a": time_a,
                "cartoleiro_a": cartoleiro_a,
                "ranking_a": ranking_a,

                "time_b_id": time_b_id,
                "time_b": time_b,
                "cartoleiro_b": cartoleiro_b,
                "ranking_b": ranking_b,

                "pontuacao_a": pontuacao_a,
                "pontuacao_b": pontuacao_b,

                "vencedor_id": vencedor_id,
                "status": status
            })



    finally:
        cursor.close()
        conn.close()             


    return render_template(
        "champions.html",
        ano=ano,
        competicao_nome=competicao_nome,
        classificados_diretos=classificados_diretos,
        repescagem=repescagem,
        grupos=grupos,
        jogos_grupos=jogos_grupos,
        classificacao_grupos=classificacao_grupos,
        confrontos_16_avos=confrontos_16_avos,
        confrontos_oitavas=confrontos_oitavas,
        confrontos_quartas=confrontos_quartas,
        confrontos_semifinais=confrontos_semifinais,
        confrontos_final=confrontos_final,
    )

    
    
    
@app.route("/resultados/duplas")
def duplas():
    return render_template("duplas.html")

@app.route("/resultados/duplas/rodada")
def duplas_rodada():
    ano = 2026

    conn = get_connection()
    cur = conn.cursor()

    # 🔹 pega a última rodada disponível do ano
    cur.execute("""
        SELECT MAX(numero)
        FROM rodadas_duplas
        WHERE ano = %s
    """, (ano,))

    rodada = cur.fetchone()[0]

    # se ainda não existir rodada (primeiro acesso)
    if rodada is None:
        cur.close()
        conn.close()
        return render_template(
            "duplas_rodada.html",
            rodada=0,
            resultados=[]
        )

    # 🔹 busca os resultados da última rodada
    cur.execute("""
        SELECT
            d.nome AS dupla,
            STRING_AGG(t.nome, ' + ' ORDER BY t.id) AS times,
            SUM(tp.pontos) AS pontos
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
        GROUP BY d.id, d.nome
        ORDER BY pontos DESC
    """, (ano, rodada))

    resultados = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "duplas_rodada.html",
        rodada=rodada,
        resultados=resultados
    )        

@app.route("/resultados/duplas/classificacao-geral")
def duplas_classificacao_geral():
    ano = 2026  # depois pode virar dinâmico

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            d.nome AS dupla,
            STRING_AGG(DISTINCT t.nome, ' + ' ORDER BY t.nome) AS times,
            SUM(tp.pontos) AS pontos
        FROM duplas d
        JOIN duplas_times_ligacao l ON l.dupla_id = d.id
        JOIN duplas_times t ON t.id = l.time_id
        JOIN duplas_times_pontuacoes tp ON tp.time_id = t.id
        JOIN rodadas_duplas r ON r.id = tp.rodada_id
        WHERE r.ano = %s
        GROUP BY d.id, d.nome
        ORDER BY pontos DESC
    """, (ano,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    resultados = []

    lider_pontos = rows[0][2] if rows else 0
    pontos_anterior = None

    for dupla, times, pontos in rows:
        diff_frente = None if pontos_anterior is None else pontos_anterior - pontos
        diff_lider = lider_pontos - pontos

        resultados.append((
            dupla,
            times,
            pontos,
            diff_frente,
            diff_lider
        ))

        pontos_anterior = pontos

    return render_template(
        "duplas_classificacao_geral.html",
        resultados=resultados
    )

@app.route("/resultados/duplas/mensal")
def duplas_mensal():
    ano = 2026

    conn = get_connection()
    cur = conn.cursor()

    # 🔹 pega o último mês com rodadas do ano
    cur.execute("""
        SELECT MAX(mes)
        FROM rodadas_duplas
        WHERE ano = %s
          AND mes IS NOT NULL
    """, (ano,))

    mes = cur.fetchone()[0]

    # se ainda não existir mês
    if mes is None:
        cur.close()
        conn.close()
        return render_template(
            "duplas_mensal.html",
            ano=ano,
            mes=0,
            resultados=[]
        )

    # 🔹 busca os resultados do mês
    cur.execute("""
        SELECT
            d.nome AS dupla,
            STRING_AGG(DISTINCT t.nome, ' + ' ORDER BY t.nome) AS times,
            SUM(tp.pontos) AS pontos
        FROM duplas d
        JOIN duplas_times_ligacao l ON l.dupla_id = d.id
        JOIN duplas_times t ON t.id = l.time_id
        JOIN duplas_times_pontuacoes tp ON tp.time_id = t.id
        JOIN rodadas_duplas r ON r.id = tp.rodada_id
        WHERE r.ano = %s
          AND r.mes = %s
        GROUP BY d.id, d.nome
        ORDER BY pontos DESC
    """, (ano, mes))

    resultados = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "duplas_mensal.html",
        ano=ano,
        mes=mes,
        resultados=resultados
    )


@app.route("/resultados/duplas/turno")
def duplas_turno():
    ano = 2026  # depois pode virar dinâmico

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            CASE
                WHEN r.numero BETWEEN 1 AND 19 THEN 1
                ELSE 2
            END AS turno,
            d.nome AS dupla,
            STRING_AGG(DISTINCT t.nome, ' + ' ORDER BY t.nome) AS times,
            SUM(tp.pontos) AS pontos
        FROM rodadas_duplas r
        JOIN duplas_times_pontuacoes tp ON tp.rodada_id = r.id
        JOIN duplas_times t ON t.id = tp.time_id
        JOIN duplas_times_ligacao l ON l.time_id = t.id
        JOIN duplas d ON d.id = l.dupla_id
        WHERE r.ano = %s
        GROUP BY turno, d.id, d.nome
        ORDER BY turno, pontos DESC
    """, (ano,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    # separa por turno
    turno_1 = []
    turno_2 = []

    for turno, dupla, times, pontos in rows:
        if turno == 1:
            turno_1.append((dupla, times, pontos))
        else:
            turno_2.append((dupla, times, pontos))

    return render_template(
        "duplas_turno.html",
        ano=ano,
        turno_1=turno_1,
        turno_2=turno_2
    )

@app.route("/resultados/duplas/maior-pontuador")
def duplas_maior_pontuador():
    ano = 2026  # depois pode virar dinâmico

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            r.numero AS rodada,
            d.nome AS dupla,
            STRING_AGG(t.nome, ' + ' ORDER BY t.id) AS times,
            SUM(tp.pontos) AS pontos
        FROM rodadas_duplas r
        JOIN duplas_times_pontuacoes tp ON tp.rodada_id = r.id
        JOIN duplas_times t ON t.id = tp.time_id
        JOIN duplas_times_ligacao l ON l.time_id = t.id
        JOIN duplas d ON d.id = l.dupla_id
        WHERE r.ano = %s
        GROUP BY r.numero, d.id, d.nome
        ORDER BY pontos DESC
        LIMIT 10
    """, (ano,))

    resultados = cur.fetchall()
    cur.close()
    conn.close()

    return render_template(
        "duplas_maior_pontuador.html",
        ano=ano,
        resultados=resultados
    )
@app.route("/resultados/duplas/rodada-a-rodada")
def duplas_rodada_a_rodada():
    ano = 2026  # depois pode dinamizar

    conn = get_connection()
    cur = conn.cursor()

    # 1) pontos da dupla por rodada
    cur.execute("""
        SELECT
            d.id AS dupla_id,
            d.nome AS dupla,
            r.numero AS rodada,
            SUM(tp.pontos) AS pontos
        FROM duplas d
        JOIN duplas_times_ligacao l ON l.dupla_id = d.id
        JOIN duplas_times_pontuacoes tp ON tp.time_id = l.time_id
        JOIN rodadas_duplas r ON r.id = tp.rodada_id
        WHERE r.ano = %s
        GROUP BY d.id, d.nome, r.numero
        ORDER BY d.nome, r.numero
    """, (ano,))

    dados = cur.fetchall()

    # 2) nomes dos times por dupla
    cur.execute("""
        SELECT
            d.id AS dupla_id,
            STRING_AGG(t.nome, ' + ' ORDER BY t.id) AS times
        FROM duplas d
        JOIN duplas_times_ligacao l ON l.dupla_id = d.id
        JOIN duplas_times t ON t.id = l.time_id
        GROUP BY d.id
    """)

    times_duplas = {
        dupla_id: times
        for dupla_id, times in cur.fetchall()
    }

    cur.close()
    conn.close()

    # rodadas existentes
    rodadas = sorted({linha[2] for linha in dados})

    ranking = {}
    for dupla_id, dupla, rodada, pontos in dados:
        if dupla_id not in ranking:
            ranking[dupla_id] = {
                "dupla": dupla,
                "times": times_duplas.get(dupla_id, ""),
                "rodadas": {},
                "total": 0
            }

        ranking[dupla_id]["rodadas"][rodada] = pontos
        ranking[dupla_id]["total"] += pontos

    ranking_final = list(ranking.values())
    ranking_final.sort(key=lambda x: x["total"], reverse=True)

    return render_template(
        "duplas_rodada_a_rodada.html",
        rodadas=rodadas,
        ranking=ranking_final
    )

@app.route("/calendario")
def calendario():
    return render_template("calendario.html")

@app.route("/resultados/duplas/calendario_duplas")
def calendario_duplas():
    return render_template("calendario_duplas.html")

@app.route("/resultados/duplas/mata-mata")
def resultados_duplas_mata_mata():

    conn = get_connection()
    cursor = conn.cursor()

    # função para buscar ranking por rodada
    def buscar_duplas(rodada):
        cursor.execute("""
            SELECT
                d.nome AS dupla,
                STRING_AGG(t.nome, ' + ' ORDER BY t.id) AS times,
                SUM(tp.pontos) AS pontos
            FROM duplas d
            JOIN duplas_times_ligacao l ON l.dupla_id = d.id
            JOIN duplas_times t ON t.id = l.time_id
            JOIN duplas_times_pontuacoes tp ON tp.time_id = t.id
            JOIN rodadas_duplas r ON r.id = tp.rodada_id
            WHERE r.ano = 2026
              AND r.numero = %s
            GROUP BY d.id, d.nome
            ORDER BY pontos DESC
        """, (rodada,))
        return cursor.fetchall()

    ranking_r2 = buscar_duplas(2)
    ranking_r4 = buscar_duplas(4)
    ranking_r5 = buscar_duplas(5)
    ranking_r6 = buscar_duplas(6)
    ranking_r7 = buscar_duplas(7)
    ranking_r8 = buscar_duplas(8)

    fases, campeao = gerar_bracket_duplas(
        ranking_r2,
        [ranking_r4, ranking_r5, ranking_r6, ranking_r7, ranking_r8]
    )

    cursor.close()
    conn.close()

    return render_template(
        "matamatadupla.html",
        fases=fases,
        campeao=campeao
    )

@app.route("/premiacao")
def premiacao():
    return render_template("premiacao.html")

@app.route("/resultados/duplas/premiacao")
def premiacao_duplas():
    return render_template("premiacao_duplas.html")

@app.route("/vencedores")
def vencedores():

    conn = get_connection()
    cursor = conn.cursor()

    # ==========================
    # SIMPLES
    # ==========================
    cursor.execute("""
        SELECT 
            p.tipo,
            p.competicao,
            p.referencia,
            p.valor,
            p.observacao,
            p.data_registro,
            t.nome_time,
            c.nome AS cartoleiro
        FROM premios p
        JOIN times t ON t.id = p.time_id
        JOIN cartoleiros c ON c.id = t.cartoleiro_id
        WHERE p.competicao = 'Simples'
        AND p.ano = 2026
        ORDER BY 
            CASE p.tipo
                WHEN 'rodada' THEN 1
                WHEN 'mensal' THEN 2
                WHEN 'turno' THEN 3
                WHEN 'geral' THEN 4
                ELSE 5
            END,
            p.referencia;
    """)

    premios_simples = cursor.fetchall()

    # ==========================
    # DUPLAS
    # ==========================
    cursor.execute("""
        SELECT
            p.tipo,
            p.competicao,
            p.referencia,
            p.valor,
            p.observacao,
            p.data_registro,
            d.nome AS dupla,
            STRING_AGG(t.nome, ' + ' ORDER BY t.id) AS times
        FROM premios p
        JOIN duplas d ON d.id = p.time_id
        JOIN duplas_times_ligacao l ON l.dupla_id = d.id
        JOIN duplas_times t ON t.id = l.time_id
        WHERE p.competicao = 'Duplas'
        AND p.ano = 2026
        GROUP BY 
            p.id,
            p.tipo,
            p.competicao,
            p.referencia,
            p.valor,
            p.observacao,
            p.data_registro,
            d.nome
        ORDER BY 
            CASE p.tipo
                WHEN 'rodada' THEN 1
                WHEN 'mensal' THEN 2
                WHEN 'turno' THEN 3
                WHEN 'geral' THEN 4
                ELSE 5
            END,
            p.referencia;
    """)

    premios_duplas = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "vencedores.html",
        premios_simples=premios_simples,
        premios_duplas=premios_duplas
    )



# =========================
# BRACKET DUPLAS
# =========================

def gerar_bracket_duplas(ranking, pontos_por_rodada):

    times = ranking[:]
    fases = []

    fase_atual = times
    rodada_index = 0

    while len(fase_atual) > 1:

        confrontos = []
        vencedores = []

        total = len(fase_atual)

        rodada_pontos = []
        if rodada_index < len(pontos_por_rodada):
            rodada_pontos = pontos_por_rodada[rodada_index]

        mapa_pontos = {r[0]: r[2] for r in rodada_pontos}

        for i in range(total // 2):

            a = fase_atual[i]
            b = fase_atual[total - 1 - i]

            pa = mapa_pontos.get(a[0])
            pb = mapa_pontos.get(b[0])

            if pa is None or pb is None:
                vencedor = None
            else:
                vencedor = a if pa >= pb else b

            confrontos.append({
                "ordem": i + 1,
                "a": a,
                "b": b,
                "pa": pa,
                "pb": pb,
                "vencedor": vencedor
            })

            if vencedor:
                vencedores.append(vencedor)

        fases.append(confrontos)

        if not vencedores:
            break

        fase_atual = vencedores
        rodada_index += 1

    campeao = fase_atual[0] if len(fase_atual) == 1 else None

    return fases, campeao

@app.route("/resultados/duplas/champions")
def resultados_duplas_champions():

    ano = 2026
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT MAX(numero)
            FROM rodadas_duplas
            WHERE ano = %s
        """, (ano,))

        rodada_real = cursor.fetchone()[0]

        if rodada_real is None:
            rodada_real = 0

        # Temporário, apenas para testar a Champions no front
        rodada_atual = rodada_real

        resultado = processar_champions_duplas(
            conn,
            ano,
            rodada_atual
        )

        return render_template(
            "champions_duplas.html",
            resultado=resultado,
            ranking=resultado["ranking"],
            grupos=resultado["grupos"],
            fase_grupos=resultado["fase_grupos"],
            ano=ano,
            rodada_atual=rodada_atual
        )

    finally:
        cursor.close()
        conn.close()


        


@app.route("/direcao")
def direcao():
    return render_template("direcao.html")

@app.route("/health")
def health():
    return "OK"


# =========================
# PÁGINA GENÉRICA
# =========================

@app.route("/em-desenvolvimento")
def em_desenvolvimento():
    return render_template("em_desenvolvimento.html")

# =========================
# START
# =========================

if __name__ == "__main__":
    app.run(debug=True)
