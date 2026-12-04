# SIGIC – Missão Aurora Siger (FIAP)

Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia. Continuação do projeto da colônia: agora a base marciana é representada como uma **rede (grafo)**, e o sistema usa algoritmos para distribuir energia da forma mais eficiente e segura, encontrar pontos fracos e simular emergências.

Atividade integradora da FIAP.

## O que o sistema faz

1. **Representa a colônia como um grafo.** Os 8 módulos são os vértices, os 10 cabos de energia e dados são as arestas, e o peso de cada aresta é o comprimento do cabo em metros.
2. **Acha o melhor caminho** entre dois módulos com **Dijkstra**, calculando também quanta energia se perde no cabo.
3. **Explora a rede** com **BFS** (por camadas) e **DFS** (em profundidade).
4. **Encontra os pontos fracos**, ou seja, cabos e módulos que, se falharem, isolam parte da base, e **sugere sozinho** o melhor cabo novo para corrigir.
5. **Simula emergências:** rompimento de cabo, módulo fora do ar e tempestade de poeira.
6. **Modela matematicamente** a expansão da colônia e a perda de energia, com otimização por derivada.
7. **Gera um relatório ESG** e grava cada decisão automática num log, para fins de governança.

## A rede da colônia

![Rede da colônia Aurora Siger](assets/rede_colonia.png)

- **Verde:** rota ótima de energia a partir do Armazenamento
- **Vermelho tracejado:** conexão crítica (ponte)
- **Cor dos módulos:** prioridade, de 1 (vital) a 4 (pode desligar)

| Sigla | Módulo | Consumo | Prioridade | Status |
|---|---|---|---|---|
| ENE | Armazenamento de Energia | 5 kW | 1 – vital | ativo |
| O2 | Produção de Oxigênio | 40 kW | 1 – vital | ativo |
| HAB | Habitação | 25 kW | 1 – vital | ativo |
| MED | Suporte Médico | 15 kW | 2 – alta | ativo |
| CTR | Centro de Controle | 12 kW | 2 – alta | ativo |
| COM | Comunicação | 10 kW | 3 – média | ativo |
| AGR | Agricultura | 30 kW | 3 – média | manutenção |
| LAB | Laboratório Científico | 20 kW | 4 – baixa | alerta |

## Exemplo de entrada e saída

**Caminho mínimo (Dijkstra):**

```
Entrada: origem = ENE, destino = MED
Saída:   Melhor rota ... ENE -> CTR -> MED
         Distância ..... 80 m de cabo
         Eficiência .... 96.04 %
         Para o MED receber 15 kW, o Armazenamento precisa enviar 15.62 kW.
```

**Conexões críticas:**

```
Saída: Cabos críticos: COM — LAB, CTR — COM
       SUGESTÃO DO SISTEMA: instalar o cabo CTR—LAB (76 m).
```

**Falha de cabo:**

```
Entrada: cabo ENE — CTR rompido
Saída:   DECISÃO: A rede achou outro caminho sozinha. Nenhum módulo ficou sem energia.
```

**Tempestade de poeira:**

```
Entrada: solar = 30 %, duração = 72 h
Saída:   Desliga Laboratório e Agricultura
         Resultado: a bateria aguenta 125 h. Colônia SEGURA.
```

## Modelagem matemática

| Modelo | Fórmula | Resultado |
|---|---|---|
| Expansão da colônia | M(n) = (G₀ + g·n) − (C₀ + c·n + β·n²) | M′(n) = 0 → **10 módulos novos** dão a maior margem de energia |
| Perda na transferência | L(P) = k·E·P + s·E/P | L′(P) = 0 → **70,7 kW** é a potência com menor perda |

![Curvas dos modelos matemáticos](assets/modelos_matematicos.png)

## Estruturas de dados

| Estrutura | Onde foi usada |
|---|---|
| Dicionário | Módulos (acesso pela sigla), lista de adjacência e resultados do Dijkstra |
| Lista | Conexões, fila do BFS e pilha da DFS |
| Tupla | Cada cabo (origem, destino, metros) e a geração (solar, nuclear) |
| Matriz | Matriz de adjacência 8×8 com as distâncias |

## Arquivos do repositório

| Arquivo | O que é |
|---|---|
| `codigo_fonte.py` | O programa principal, com menu de 9 opções. |
| `rede_colonia.pdf` | Mapa da rede, proposta de expansão e matriz de adjacência. |
| `documentacao_complementar.pdf` | Documentação completa: rede, algoritmos, modelagem, simulações e ESG. |
| `arquivos_auxiliares/` | Exemplo de execução de todas as opções e log de decisões. |
| `assets/` | Imagens usadas neste README. |
| `link_video.txt` | Link do vídeo de apresentação. |

## Como rodar

Precisa só do Python 3 (nenhuma biblioteca extra).

```bash
git clone https://github.com/pietromaimone/PROJETO-SIGIC-FIAP.git
cd PROJETO-SIGIC-FIAP
python codigo_fonte.py
```

### Menu

```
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
```

## Sustentabilidade e governança (ESG)

- **Ambiental:** 82 % da energia vem do sol, e o sistema mede o desperdício nos cabos (4,56 kW, cerca de 3 %).
- **Social:** oxigênio, habitação e energia nunca são desligados automaticamente.
- **Governança:** cada decisão automática fica registrada com data e hora em `arquivos_auxiliares/log_decisoes.txt`. O sistema recomenda, mas quem decide é a equipe humana.

## Conclusão

A rede distribui energia com cerca de 97 % de eficiência, e os módulos vitais têm sempre mais de um caminho. Se o cabo principal rompe, a energia dá a volta sozinha e ninguém fica sem energia. O ponto fraco está no ramo Comunicação–Laboratório, que depende de um cabo só. O próprio sistema encontra esse problema e indica a solução: um cabo de 76 m entre o Centro de Controle e o Laboratório. Na tempestade de poeira, desligar só os módulos menos importantes basta para a bateria aguentar 125 horas, protegendo o suporte à vida.
