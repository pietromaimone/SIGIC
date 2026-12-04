import math
import os
from datetime import datetime

# ---------------------------------------------------------------------
# 1. DADOS DA COLÔNIA
# ---------------------------------------------------------------------

# DICIONÁRIO de módulos: chave = sigla, valor = dados do módulo.
# Escolhido porque acessamos cada módulo direto pela sigla: modulos["MED"]
modulos = {
    "ENE": {"nome": "Armazenamento de Energia", "consumo": 5,  "prioridade": 1,
            "capacidade": 2000, "comunicacao": "alta",  "status": "ativo"},
    "O2":  {"nome": "Produção de Oxigênio",     "consumo": 40, "prioridade": 1,
            "capacidade": 150,  "comunicacao": "media", "status": "ativo"},
    "HAB": {"nome": "Habitação",                "consumo": 25, "prioridade": 1,
            "capacidade": 200,  "comunicacao": "media", "status": "ativo"},
    "MED": {"nome": "Suporte Médico",           "consumo": 15, "prioridade": 2,
            "capacidade": 100,  "comunicacao": "alta",  "status": "ativo"},
    "CTR": {"nome": "Centro de Controle",       "consumo": 12, "prioridade": 2,
            "capacidade": 150,  "comunicacao": "alta",  "status": "ativo"},
    "COM": {"nome": "Comunicação",              "consumo": 10, "prioridade": 3,
            "capacidade": 80,   "comunicacao": "alta",  "status": "ativo"},
    "AGR": {"nome": "Agricultura",              "consumo": 30, "prioridade": 3,
            "capacidade": 250,  "comunicacao": "media", "status": "manutencao"},
    "LAB": {"nome": "Laboratório Científico",   "consumo": 20, "prioridade": 4,
            "capacidade": 120,  "comunicacao": "baixa", "status": "alerta"},
}

# LISTA de conexões. Cada conexão é uma TUPLA (origem, destino, metros).
# Tupla porque o cabo é uma informação fixa, que não deve ser alterada.
conexoes = [
    ("ENE", "O2", 50), ("ENE", "HAB", 50), ("ENE", "CTR", 40),
    ("ENE", "AGR", 45), ("O2", "HAB", 45), ("O2", "AGR", 50),
    ("HAB", "MED", 41), ("MED", "CTR", 40), ("CTR", "COM", 40),
    ("COM", "LAB", 42),
]

# Cabos que PODERIAM ser instalados no futuro (origem, destino, metros).
# O sistema testa cada um para descobrir qual deixa a rede mais segura.
cabos_possiveis = [
    ("CTR", "LAB", 76), ("MED", "COM", 57), ("HAB", "COM", 85), ("AGR", "LAB", 151),
]

# Geração de energia da base em kW: TUPLA (solar, nuclear)
GERACAO = (180, 40)

# Quanto cada status consome do valor normal (manutenção gasta metade)
FATOR_STATUS = {"ativo": 1.0, "alerta": 1.0, "manutencao": 0.5, "inativo": 0.0}

# TUPLA com nomes das prioridades (posição 1 = prioridade 1, etc.)
NOMES_PRIORIDADE = ("", "1 - VITAL", "2 - ALTA", "3 - MÉDIA", "4 - BAIXA")


# ---------------------------------------------------------------------
# 2. MONTAGEM DO GRAFO
# ---------------------------------------------------------------------

def montar_lista_adjacencia(conexoes):
    """Lista de adjacência: para cada módulo, a lista de vizinhos
    e a distância do cabo. Ex.: {"ENE": [("O2", 50), ("HAB", 50), ...]}
    É a estrutura que os algoritmos usam para andar pela rede."""
    adj = {sigla: [] for sigla in modulos}
    for origem, destino, distancia in conexoes:
        adj[origem].append((destino, distancia))
        adj[destino].append((origem, distancia))  # cabo funciona nos dois sentidos
    return adj


def montar_matriz_adjacencia(conexoes):
    """Matriz de adjacência: tabela 8x8 onde a linha i e a coluna j
    guardam a distância entre os módulos (0 = sem cabo direto)."""
    siglas = list(modulos)
    n = len(siglas)
    matriz = [[0] * n for _ in range(n)]
    for origem, destino, distancia in conexoes:
        i = siglas.index(origem)
        j = siglas.index(destino)
        matriz[i][j] = distancia
        matriz[j][i] = distancia
    return matriz


adj = montar_lista_adjacencia(conexoes)



# ---------------------------------------------------------------------
# 3. ALGORITMOS DE GRAFOS
# ---------------------------------------------------------------------

ALFA_PERDA = 0.0005   # perda de energia por metro de cabo (0,05 % por metro)


def dijkstra(adj, origem, ignorar=()):
    """DIJKSTRA: acha a menor distância da origem até todos os módulos.
    Ideia: sempre visita primeiro o módulo mais próximo ainda não visitado
    e tenta melhorar (relaxar) a distância dos vizinhos dele.
    'ignorar' = módulos fora de operação (usado nas simulações de falha).
    Retorna: distancia (dict) e anterior (dict, para montar o caminho)."""
    distancia = {m: math.inf for m in adj}   # começa tudo "infinito"
    anterior = {m: None for m in adj}
    visitados = set()
    distancia[origem] = 0

    while True:
        # 1) escolhe o módulo não visitado com a menor distância
        atual = None
        for m in adj:
            if m not in visitados and m not in ignorar:
                if atual is None or distancia[m] < distancia[atual]:
                    atual = m
        if atual is None or distancia[atual] == math.inf:
            break                       # não tem mais ninguém alcançável
        visitados.add(atual)

        # 2) relaxa as arestas: tenta chegar nos vizinhos por um caminho menor
        for vizinho, metros in adj[atual]:
            if vizinho in ignorar:
                continue
            nova = distancia[atual] + metros
            if nova < distancia[vizinho]:
                distancia[vizinho] = nova
                anterior[vizinho] = atual
    return distancia, anterior


def montar_caminho(anterior, destino):
    """Volta pelo dicionário 'anterior' do destino até a origem."""
    caminho = []
    while destino is not None:
        caminho.append(destino)
        destino = anterior[destino]
    return caminho[::-1]               # inverte: origem -> destino


def eficiencia(caminho):
    """Quanto da energia chega no fim do caminho.
    Em cada cabo sobra (1 - 0,0005 x metros)."""
    eta = 1.0
    for i in range(len(caminho) - 1):
        for vizinho, metros in adj[caminho[i]]:
            if vizinho == caminho[i + 1]:
                eta *= (1 - ALFA_PERDA * metros)
    return eta


def bfs(adj, origem):
    """BFS (busca em largura): explora a rede em 'camadas'.
    Primeiro os vizinhos diretos, depois os vizinhos dos vizinhos...
    Usa uma FILA (o primeiro que entra é o primeiro que sai).
    Retorna a ordem de visita e quantos saltos cada módulo está da origem."""
    fila = [origem]
    saltos = {origem: 0}
    ordem = []
    while fila:
        atual = fila.pop(0)            # tira do começo da fila
        ordem.append(atual)
        for vizinho, _ in adj[atual]:
            if vizinho not in saltos:
                saltos[vizinho] = saltos[atual] + 1
                fila.append(vizinho)   # entra no fim da fila
    return ordem, saltos


def dfs(adj, origem, ignorar=()):
    """DFS (busca em profundidade): segue um caminho até o fim antes de
    voltar e tentar outro. Usa uma PILHA (o último que entra sai primeiro).
    Serve para saber quais módulos estão conectados entre si."""
    pilha = [origem]
    visitados = []
    while pilha:
        atual = pilha.pop()            # tira do topo da pilha
        if atual in visitados or atual in ignorar:
            continue
        visitados.append(atual)
        for vizinho, _ in adj[atual]:
            if vizinho not in visitados:
                pilha.append(vizinho)
    return visitados


def conexoes_criticas(adj):
    """Acha os PONTOS FRACOS da rede usando DFS:
    - pontes: cabos que, se romperem, deixam módulos isolados
    - pontos de articulação: módulos que, se falharem, dividem a rede
    Técnica de Tarjan: guarda a ordem em que cada módulo foi descoberto
    (descoberta) e o módulo mais antigo que ele alcança por outro
    caminho (low). Se um vizinho não tem outro caminho de volta, o cabo
    entre eles é uma ponte."""
    descoberta, low = {}, {}
    pontes, articulacoes = [], set()
    contador = [0]

    def visitar(u, pai):
        descoberta[u] = low[u] = contador[0]
        contador[0] += 1
        filhos = 0
        for v, _ in adj[u]:
            if v not in descoberta:              # vizinho novo: desce na DFS
                filhos += 1
                visitar(v, u)
                low[u] = min(low[u], low[v])
                if low[v] > descoberta[u]:       # v não volta por outro caminho
                    pontes.append((u, v))
                if pai is not None and low[v] >= descoberta[u]:
                    articulacoes.add(u)
            elif v != pai:                       # achou um caminho alternativo
                low[u] = min(low[u], descoberta[v])
        if pai is None and filhos > 1:
            articulacoes.add(u)

    visitar(list(adj)[0], None)
    return pontes, sorted(articulacoes)


# ---------------------------------------------------------------------
# 4. SIMULAÇÕES E DECISÕES
# ---------------------------------------------------------------------

PASTA_AUX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquivos_auxiliares")


def registrar_decisao(texto):
    """GOVERNANÇA: toda decisão automática fica gravada com data e hora,
    para que a equipe possa conferir depois por que o sistema agiu assim."""
    os.makedirs(PASTA_AUX, exist_ok=True)
    with open(os.path.join(PASTA_AUX, "log_decisoes.txt"), "a", encoding="utf-8") as arq:
        arq.write(f"[{datetime.now():%d/%m/%Y %H:%M}] {texto}\n")


def consumo_real(sigla):
    """Consumo considerando o status do módulo."""
    m = modulos[sigla]
    return m["consumo"] * FATOR_STATUS[m["status"]]


def distribuir_energia(adj_rede, ignorar=()):
    """Usa o Dijkstra a partir do Armazenamento (ENE) para achar a melhor
    rota de energia até cada módulo e quanto se perde no caminho.
    Retorna uma LISTA de dicionários, uma linha por módulo."""
    distancia, anterior = dijkstra(adj_rede, "ENE", ignorar)
    linhas = []
    for sigla in modulos:
        if sigla in ignorar:
            continue
        if distancia[sigla] == math.inf:          # não tem caminho até ele
            linhas.append({"sigla": sigla, "caminho": None, "consumo": consumo_real(sigla)})
            continue
        caminho = montar_caminho(anterior, sigla)
        eta = eficiencia_rede(caminho, adj_rede)
        linhas.append({"sigla": sigla, "caminho": caminho, "metros": distancia[sigla],
                       "eta": eta, "consumo": consumo_real(sigla),
                       "enviado": consumo_real(sigla) / eta})
    return linhas


def eficiencia_rede(caminho, adj_rede):
    """Igual à eficiencia(), mas para qualquer versão da rede."""
    eta = 1.0
    for i in range(len(caminho) - 1):
        for vizinho, metros in adj_rede[caminho[i]]:
            if vizinho == caminho[i + 1]:
                eta *= (1 - ALFA_PERDA * metros)
    return eta


def mostrar_distribuicao(linhas):
    """Imprime a tabela da distribuição de energia."""
    print(f"{'Módulo':<8}{'Rota':<24}{'Metros':>7}{'Efic.':>9}{'Precisa':>10}{'Envia':>10}")
    sem_energia = []
    total_consumo = total_enviado = 0
    for l in linhas:
        if l["caminho"] is None:
            sem_energia.append(l["sigla"])
            print(f"{l['sigla']:<8}{'SEM ENERGIA':<24}")
            continue
        total_consumo += l["consumo"]
        total_enviado += l["enviado"]
        print(f"{l['sigla']:<8}{'>'.join(l['caminho']):<24}{l['metros']:>6}m"
              f"{l['eta'] * 100:>8.2f}%{l['consumo']:>8.1f}kW{l['enviado']:>8.2f}kW")
    perda = total_enviado - total_consumo
    print(f"\nPerda total nos cabos: {perda:.2f} kW "
          f"({perda / total_enviado * 100:.2f} % do que saiu do Armazenamento)")
    return sem_energia


def sugerir_cabo():
    """OTIMIZAÇÃO: testa cada cabo possível, recalcula as pontes e
    escolhe o que elimina mais pontos fracos com o menor comprimento."""
    pontes_hoje = len(conexoes_criticas(adj)[0])
    melhor = None
    for a, b, metros in cabos_possiveis:
        teste = montar_lista_adjacencia(conexoes + [(a, b, metros)])
        ganho = pontes_hoje - len(conexoes_criticas(teste)[0])
        if ganho > 0 and (melhor is None or ganho > melhor[3]
                          or (ganho == melhor[3] and metros < melhor[2])):
            melhor = (a, b, metros, ganho)
    return melhor


# ---------------------------------------------------------------------
# MODELAGEM MATEMÁTICA
# ---------------------------------------------------------------------
# MODELO A - Crescimento do consumo com a expansão da colônia
#   C(n) = C0 + c*n + b*n^2   consumo com n módulos novos (kW)
#   G(n) = G0 + g*n           geração (cada módulo novo traz painéis)
#   M(n) = G(n) - C(n)        margem: energia que sobra
#   M'(n) = g - c - 2*b*n = 0  ->  n* = (g - c) / (2b)   (margem máxima)
#   M''(n) = -2b < 0           ->  é um ponto de MÁXIMO
#
# MODELO B - Perda de energia ao transferir reservas
#   Enviar E kWh com potência P demora t = E/P horas.
#   L(P) = k*E*P + s*E/P      (perda nos cabos + perda com sistema ligado)
#   L'(P) = k*E - s*E/P^2 = 0  ->  P* = raiz(s/k)            (perda mínima)
#   L''(P) = 2*s*E/P^3 > 0     ->  é um ponto de MÍNIMO
# ---------------------------------------------------------------------

EXP_C, EXP_G, EXP_B = 18, 30, 0.6   # kW por módulo novo, kW gerado por módulo, sobrecarga
PERDA_K, PERDA_S = 0.0004, 2        # perda nos cabos (por kW) e consumo do sistema ligado (kW)


def margem(n, C0, G0):
    """M(n): quanto sobra de energia com n módulos novos."""
    return (G0 + EXP_G * n) - (C0 + EXP_C * n + EXP_B * n ** 2)


def perda_transferencia(P, E):
    """L(P): energia perdida para transferir E kWh com potência P."""
    return PERDA_K * E * P + PERDA_S * E / P


def derivada(f, x, h=0.0001):
    """Derivada numérica (definição de limite) para conferir a conta."""
    return (f(x + h) - f(x - h)) / (2 * h)


# ---------------------------------------------------------------------
# 5. FUNÇÕES DO MENU
# ---------------------------------------------------------------------

def titulo(texto):
    print("\n" + "=" * 60)
    print(" " + texto)
    print("=" * 60)


def escolher_modulo(mensagem):
    """Pede uma sigla até o usuário digitar uma que existe."""
    while True:
        sigla = input(f"{mensagem} ({', '.join(modulos)}): ").strip().upper()
        if sigla in modulos:
            return sigla
        print("  Sigla inválida, tente de novo.")


def visualizar_rede():
    titulo("MAPA DA REDE DA COLÔNIA")
    print("""
            O2 ──45── HAB ──41── MED
           /  \\        |          |
         50    50      50         40
         /      \\      |          |
      AGR ──45── ENE ──40──────── CTR ──40── COM ──42── LAB
    """)
    print("Lista de adjacência (vizinho: metros de cabo):")
    for sigla, vizinhos in adj.items():
        texto = ", ".join(f"{v}:{d}m" for v, d in vizinhos)
        print(f"  {sigla:>4} -> {texto}")

    print("\nMatriz de adjacência (0 = sem cabo direto):")
    siglas = list(modulos)
    matriz = montar_matriz_adjacencia(conexoes)
    print("      " + "".join(f"{s:>5}" for s in siglas))
    for i, sigla in enumerate(siglas):
        print(f"  {sigla:>4}" + "".join(f"{v:>5}" for v in matriz[i]))

    total = sum(d for _, _, d in conexoes)
    print(f"\n{len(modulos)} módulos, {len(conexoes)} cabos, {total} m de cabo no total.")


def consultar_modulo():
    titulo("CONSULTA DE MÓDULO")
    sigla = escolher_modulo("Qual módulo")
    m = modulos[sigla]
    print(f"  Módulo ........ {sigla} - {m['nome']}")
    print(f"  Status ........ {m['status'].upper()}")
    print(f"  Prioridade .... {NOMES_PRIORIDADE[m['prioridade']]}")
    print(f"  Consumo ....... {m['consumo']} kW")
    print(f"  Capacidade .... {m['capacidade']} kWh")
    print(f"  Comunicação ... {m['comunicacao']}")
    print(f"  Ligado a ...... {', '.join(v for v, _ in adj[sigla])}")
    # autonomia = quanto tempo a reserva aguenta se a rede cair
    print(f"  Autonomia ..... {m['capacidade'] / m['consumo']:.1f} horas sem a rede")


def caminho_minimo():
    titulo("CAMINHO MÍNIMO (DIJKSTRA)")
    origem = escolher_modulo("Origem")
    destino = escolher_modulo("Destino")
    distancia, anterior = dijkstra(adj, origem)
    caminho = montar_caminho(anterior, destino)
    eta = eficiencia(caminho)
    print(f"\n  Melhor rota ... {' -> '.join(caminho)}")
    print(f"  Distância ..... {distancia[destino]} m de cabo")
    print(f"  Saltos ........ {len(caminho) - 1}")
    print(f"  Eficiência .... {eta * 100:.2f} % (perde {(1 - eta) * 100:.2f} % no caminho)")
    if origem == "ENE":
        consumo = modulos[destino]["consumo"]
        print(f"  Para o {destino} receber {consumo} kW, o Armazenamento "
              f"precisa enviar {consumo / eta:.2f} kW.")


def explorar_rede():
    titulo("EXPLORAÇÃO DA REDE (BFS e DFS)")
    origem = escolher_modulo("Começar por qual módulo")
    ordem, saltos = bfs(adj, origem)
    print(f"\nBFS a partir de {origem} (por camadas):")
    for nivel in range(max(saltos.values()) + 1):
        camada = [m for m in ordem if saltos[m] == nivel]
        print(f"  {nivel} salto(s): {', '.join(camada)}")
    visitados = dfs(adj, origem)
    print(f"\nDFS a partir de {origem} (em profundidade):")
    print("  " + " -> ".join(visitados))
    if len(visitados) == len(modulos):
        print("\nResultado: a rede é CONEXA, todos os módulos se alcançam.")
    else:
        print("\nATENÇÃO: existem módulos isolados!")


def mostrar_criticas():
    titulo("CONEXÕES CRÍTICAS")
    pontes, articulacoes = conexoes_criticas(adj)
    print("Cabos críticos (pontes) - se romperem, isolam parte da base:")
    for a, b in pontes:
        print(f"  {a} — {b}")
    print("\nMódulos críticos - se falharem, dividem a rede:")
    for m in articulacoes:
        print(f"  {m} - {modulos[m]['nome']}")
    if not pontes:
        print("  Nenhum! Toda conexão tem caminho alternativo.")
    sugestao = sugerir_cabo()
    if sugestao:
        a, b, metros, ganho = sugestao
        print(f"\nSUGESTÃO DO SISTEMA: instalar o cabo {a}—{b} ({metros} m).")
        print(f"Ele elimina {ganho} cabo(s) crítico(s), testando todos os cabos possíveis.")


def simular_falha():
    titulo("SIMULAÇÃO DE FALHA")
    print("  1 - Um cabo rompeu\n  2 - Um módulo parou")
    tipo = input("Escolha: ").strip()
    if tipo == "1":
        a = escolher_modulo("Ponta 1 do cabo")
        b = escolher_modulo("Ponta 2 do cabo")
        restantes = [c for c in conexoes if {c[0], c[1]} != {a, b}]
        if len(restantes) == len(conexoes):
            print("  Esse cabo não existe.")
            return
        print(f"\nCenário: cabo {a}—{b} rompido. Recalculando rotas...\n")
        rede, ignorar, cenario = montar_lista_adjacencia(restantes), (), f"cabo {a}-{b}"
    else:
        alvo = escolher_modulo("Qual módulo parou")
        if alvo == "ENE":
            print("\nCRÍTICO: o Armazenamento parou. Cada módulo usa a reserva local:")
            for m in modulos:
                if m != "ENE" and consumo_real(m) > 0:
                    print(f"  {m:>4}: aguenta {modulos[m]['capacidade'] / consumo_real(m):.1f} h")
            registrar_decisao("FALHA no ENE: módulos usando reserva local")
            return
        print(f"\nCenário: {modulos[alvo]['nome']} fora do ar. Recalculando rotas...\n")
        rede, ignorar, cenario = adj, (alvo,), f"módulo {alvo}"

    sem_energia = mostrar_distribuicao(distribuir_energia(rede, ignorar))
    vitais = [m for m in sem_energia if modulos[m]["prioridade"] <= 2]
    if vitais:
        decisao = f"URGENTE: {', '.join(vitais)} sem energia. Usar reserva local e reparar já."
    elif sem_energia:
        decisao = f"{', '.join(sem_energia)} sem energia, mas não são vitais. Reparo programado."
    else:
        decisao = "A rede achou outro caminho sozinha. Nenhum módulo ficou sem energia."
    print("\nDECISÃO: " + decisao)
    registrar_decisao(f"FALHA {cenario}: {decisao}")
    sugestao = sugerir_cabo()
    if sem_energia and sugestao:
        print(f"Sugestão: instalar o cabo {sugestao[0]}—{sugestao[1]} ({sugestao[2]} m) "
              f"elimina {sugestao[3]} ponto(s) fraco(s) da rede.")


def simular_tempestade():
    titulo("SIMULAÇÃO: TEMPESTADE DE POEIRA")
    print("A poeira cobre os painéis solares. A energia nuclear continua.\n")
    texto = input("Quanto da energia solar sobra? (%) [Enter = 30]: ").strip()
    solar = float(texto) / 100 if texto else 0.30
    texto = input("Quantas horas dura a tempestade? [Enter = 72]: ").strip()
    horas = float(texto) if texto else 72

    geracao = GERACAO[0] * solar + GERACAO[1]
    bateria = modulos["ENE"]["capacidade"]
    enviado = {l["sigla"]: l["enviado"] for l in distribuir_energia(adj)}
    ligados = [m for m in modulos if consumo_real(m) > 0]
    # ordem de corte: menos importante primeiro (prioridade 4, depois 3...);
    # empate na prioridade -> corta antes quem gasta mais
    ordem_corte = sorted(ligados, key=lambda m: (-modulos[m]["prioridade"], -consumo_real(m)))
    desligados = []

    while True:
        demanda = sum(enviado[m] for m in ligados if m not in desligados)
        falta = demanda - geracao
        autonomia = math.inf if falta <= 0 else bateria / falta
        if autonomia >= horas:
            break
        # prioridade 1 (vital) NUNCA é desligada automaticamente
        candidatos = [m for m in ordem_corte
                      if m not in desligados and modulos[m]["prioridade"] > 1]
        if not candidatos:
            break
        desligados.append(candidatos[0])

    print(f"\nGeração na tempestade: {geracao:.0f} kW | Bateria: {bateria} kWh")
    if desligados:
        print("Módulos desligados para economizar:")
        for m in desligados:
            print(f"  - {modulos[m]['nome']} ({NOMES_PRIORIDADE[modulos[m]['prioridade']]})")
    else:
        print("Nenhum módulo precisa ser desligado.")
    print(f"Consumo mantido: {demanda:.1f} kW")
    if autonomia == math.inf:
        resultado = "a geração cobre tudo, a bateria nem é usada."
    elif autonomia >= horas:
        resultado = f"a bateria aguenta {autonomia:.0f} h. Colônia SEGURA."
    else:
        resultado = f"mesmo só com o vital, a bateria dura {autonomia:.0f} h. ALERTA MÁXIMO."
    print("Resultado: " + resultado)
    registrar_decisao(f"TEMPESTADE solar {solar:.0%}, {horas:.0f} h: desligados {desligados}")


def modelagem():
    titulo("MODELAGEM MATEMÁTICA E OTIMIZAÇÃO")
    C0 = sum(consumo_real(m) for m in modulos)
    G0 = sum(GERACAO)

    print("MODELO A - Expansão da colônia")
    print(f"  C(n) = {C0:.0f} + {EXP_C}n + {EXP_B}n²  (consumo)")
    print(f"  G(n) = {G0} + {EXP_G}n          (geração)")
    print("  M(n) = G(n) - C(n)            (margem que sobra)")
    n_otimo = (EXP_G - EXP_C) / (2 * EXP_B)
    print(f"  M'(n) = 0  ->  n* = ({EXP_G} - {EXP_C}) / (2 x {EXP_B}) = {n_otimo:.0f} módulos novos")
    f = lambda n: margem(n, C0, G0)
    print(f"  Conferindo no computador: M'({n_otimo:.0f}) = {abs(derivada(f, n_otimo)):.4f} (zero, ok)")
    print("\n   n  | margem")
    for n in range(0, 30, 5):
        aviso = "  <- MÁXIMO" if n == n_otimo else ("  <- DÉFICIT" if f(n) < 0 else "")
        print(f"  {n:>3} | {f(n):6.1f} kW{aviso}")

    E = 500
    print(f"\nMODELO B - Perda ao transferir {E} kWh de reserva")
    print(f"  L(P) = k·E·P + s·E/P   (k = {PERDA_K}, s = {PERDA_S} kW)")
    P_otimo = math.sqrt(PERDA_S / PERDA_K)
    print(f"  L'(P) = 0  ->  P* = raiz({PERDA_S} / {PERDA_K}) = {P_otimo:.1f} kW")
    print("\n  Potência | perda")
    for P in (20, 40, P_otimo, 120, 200):
        aviso = "  <- MÍNIMO" if P == P_otimo else ""
        print(f"  {P:6.1f} kW | {perda_transferencia(P, E):5.1f} kWh{aviso}")
    melhor = min(range(5, 301), key=lambda p: perda_transferencia(p, E))
    print(f"  Testando de 5 a 300 kW, o computador também acha {melhor} kW (confirma).")


def relatorio_esg():
    titulo("RELATÓRIO DE EFICIÊNCIA E ESG")
    linhas = distribuir_energia(adj)
    consumo = sum(l["consumo"] for l in linhas)
    enviado = sum(l["enviado"] for l in linhas)
    _, saltos = bfs(adj, "CTR")
    pontes, articulacoes = conexoes_criticas(adj)
    n = len(modulos)

    print("REDE")
    print(f"  Densidade ................... {2 * len(conexoes) / (n * (n - 1)):.2f} (1 = todos ligados a todos)")
    print(f"  Eficiência da distribuição .. {consumo / enviado * 100:.2f} %")
    print(f"  Saltos médios até o Controle  {sum(saltos.values()) / (n - 1):.2f}")
    print(f"  Pontos fracos ............... {len(pontes)} cabos e {len(articulacoes)} módulos")

    print("\nE - AMBIENTAL")
    print(f"  Energia renovável (solar) ... {GERACAO[0] / sum(GERACAO) * 100:.0f} %")
    print(f"  Desperdício nos cabos ....... {enviado - consumo:.2f} kW "
          f"(≈ {(enviado - consumo) * 24:.0f} kWh por dia)")
    print("\nS - SOCIAL (tripulação)")
    vitais = [m for m in modulos if modulos[m]["prioridade"] == 1]
    ok = all(modulos[m]["status"] == "ativo" for m in vitais)
    print(f"  Suporte à vida funcionando .. {'SIM' if ok else 'NÃO'} ({', '.join(vitais)})")
    print("\nG - GOVERNANÇA")
    fora = [m for m in modulos if modulos[m]["status"] != "ativo"]
    print(f"  Módulos fora do normal ...... {', '.join(fora) or 'nenhum'}")
    print("  Decisões gravadas em ........ arquivos_auxiliares/log_decisoes.txt")

    print("\nRECOMENDAÇÕES")
    sugestao = sugerir_cabo()
    if sugestao:
        print(f"  - Instalar o cabo {sugestao[0]}—{sugestao[1]} ({sugestao[2]} m) para eliminar pontos fracos.")
    pior = min((l for l in linhas if l["caminho"]), key=lambda l: l["eta"])
    print(f"  - {modulos[pior['sigla']]['nome']} tem a maior perda ({(1 - pior['eta']) * 100:.1f} %): "
          "colocar bateria local.")
    if any(modulos[m]["status"] == "manutencao" for m in modulos):
        print("  - Terminar a manutenção pendente para recuperar capacidade.")
    print("  - Transferir reservas na potência ideal do Modelo B (70,7 kW).")
    print("  - Expandir a base em lotes de até 10 módulos (Modelo A).")



# ---------------------------------------------------------------------
# 6. MENU PRINCIPAL
# ---------------------------------------------------------------------

def menu():
    while True:
        print("""
----------------------------------------------
  SIGIC - Aurora Siger | MENU
----------------------------------------------
  1 - Visualizar a rede da colônia
  2 - Consultar módulo
  3 - Caminho mínimo (Dijkstra)
  4 - Explorar a rede (BFS e DFS)
  5 - Conexões críticas
  6 - Simular falha
  7 - Simular tempestade de poeira
  8 - Modelagem matemática
  9 - Relatório ESG
  0 - Sair
----------------------------------------------""")
        opcao = input("Escolha: ").strip()
        if opcao == "1":
            visualizar_rede()
        elif opcao == "2":
            consultar_modulo()
        elif opcao == "3":
            caminho_minimo()
        elif opcao == "4":
            explorar_rede()
        elif opcao == "5":
            mostrar_criticas()
        elif opcao == "6":
            simular_falha()
        elif opcao == "7":
            simular_tempestade()
        elif opcao == "8":
            modelagem()
        elif opcao == "9":
            relatorio_esg()
        elif opcao == "0":
            print("Encerrando o SIGIC. Boa missão!")
            break
        else:
            print("Opção inválida.")


menu()
