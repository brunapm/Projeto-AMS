# Relatório de desempenho da linha de base

**Projeto:** AMS · Assistente de Manutenção Segura · **Data:** 30/10/2026

## 1. A métrica primária

**Horas perdidas** (`agent-spec.md`, seção 1), em múltiplos do tempo médio de manutenção `Tm`. Quanto menor, melhor. Para cada caso, o custo depende da decisão do agente e do desfecho:

| Decisão | Sem falha | Com falha |
|---|---:|---:|
| Parar para manutenção | `Tm` | 0 |
| Inspecionar antes de operar | `Ti` | `Ti + (1 − d) × Tf` |
| Seguir operando | 0 | `Tf` |

`Tf = 5 Tm`, `Ti = 0,5 Tm` e a chance de a inspeção detectar a falha, `d = 0,8`, são estimativas, não medições.

## 2. O valor

```text
Métrica primária: horas perdidas (hd + hf + hi), em múltiplos de Tm, com Tf = 5 Tm, Ti = 0,5 Tm e d = 0,8; menor é melhor
Valor: 10.0 Tm
Conjunto: casos-dataset.csv — 30 casos rotulados {'seguir_operando': 20, 'parar_para_manutencao': 6, 'inspecionar_antes_de_operar': 4}
Agentes simples (a vencer): sempre parar = 24.0 Tm, sempre inspecionar = 21.0 Tm, nunca parar = 30.0 Tm
Métrica secundária: acerto da decisão = 23/30 = 0.7667
```

## 3. O conjunto

São 30 casos próprios do AI4I, em `D2/lab06-agente-baseline/casos-dataset.csv`. Não usei o conjunto de reserva. Os casos foram gerados em `notebooks/casos-d2-lab06.ipynb` com semente fixa. O AI4I não tem data, então não há período: os casos seguem a ordem do `udi`.

| Rótulo | Casos |
|---|---:|
| `seguir_operando` | 20 |
| `parar_para_manutencao` | 6 |
| `inspecionar_antes_de_operar` | 4 |

O conjunto tem 6 falhas (20%), contra 3,4% no AI4I, porque uma proporção real deixaria só 1 falha, sem casos difíceis. Os ciclos 56 e 114 são sequências reais escolhidas de propósito. Por isso, os 30 casos mostram se o agente funciona, e não quanto ele vale em operação.

## 4. Onde o agente erra

```text
Onde erra (o rótulo que o agente não deu):
  caso C05 (difícil: potência fora da faixa): decidiu seguir_operando, correto era parar_para_manutencao
  caso C10 (atípico: RNF): decidiu seguir_operando, correto era inspecionar_antes_de_operar
  caso C14 (difícil: memória com falha): decidiu inspecionar_antes_de_operar, correto era parar_para_manutencao
  caso C15 (difícil: memória sem falha): decidiu inspecionar_antes_de_operar, correto era seguir_operando
  caso C16 (difícil: desgaste alto sem falha): decidiu parar_para_manutencao, correto era inspecionar_antes_de_operar
  caso C25 (difícil: desgaste alto sem falha): decidiu parar_para_manutencao, correto era inspecionar_antes_de_operar
  caso C26 (difícil: desgaste alto sem falha): decidiu parar_para_manutencao, correto era inspecionar_antes_de_operar
```

**O padrão.** O agente erra em 7 dos 30 casos, e 6 deles estão nos grupos difíceis; o outro é o atípico. Os casos 16, 25 e 26 têm o mesmo erro: como o desgaste estava alto, o agente decide parar para manutenção, mas o correto era inspecionar antes de operar. Os casos 14 e 15 são relacionados à memória: no caso 14 havia uma falha e o agente decidiu inspecionar enquanto o correto era parar (cauteloso de menos), e no caso 15 ele inspeciona quando o correto era seguir (cauteloso demais). No caso 5, a potência estava fora da faixa e o agente decidiu seguir operando; esse erro custa 5 dos 10 Tm. O caso 10 é atípico: o registro está inconsistente, mas não houve falha.

**A hipótese.** O agente olha uma variável por vez e conta falhas por ciclo de ferramenta, sem combinar sinais nem pesar a chance de falha contra o custo de cada ação. Ele não enxerga a potência no caso 5, a marcação inconsistente no caso 10 nem a diferença entre os casos 14 e 15: a memória indica risco, mas não separa o caso que vai falhar do que não vai. Um limiar fixo de desgaste também não separa risco de falha, como mostram os casos 16, 25 e 26.

## 5. A tabela comparativa de busca (item 4 da N2)

Usei duas instâncias de `problemas.checklist_ams`, porque são dois casos diferentes de conformidade: trabalho no nível do chão e em altura. Cada uma tem as 4 linhas não informadas e as 4 informadas.

### OS_CHAO

| Busca | Custo | Ações | Nós expandidos | Nós gerados | Prof. máx. | Segundos |
|---|---:|---:|---:|---:|---:|---:|
| largura | 58.0 | 16 | 577 | 580 | 16 | 0.002 |
| custo_uniforme | 54.5 | 16 | 577 | 580 | 16 | 0.0017 |
| profundidade_limitada(limite=32) | 58.0 | 16 | 17 | 16 | 16 | 0.0001 |
| aprofundamento_iterativo(limite=32) | 58.0 | 16 | 1457 | 3662 | 16 | 0.0113 |
| gulosa[admissivel] | 54.5 | 16 | 19 | 34 | 16 | 0.0003 |
| a_estrela[admissivel] | 54.5 | 16 | 469 | 528 | 16 | 0.0025 |
| gulosa[inadmissivel] | 54.5 | 16 | 19 | 34 | 16 | 0.0002 |
| a_estrela[inadmissivel] | 54.5 | 16 | 363 | 419 | 16 | 0.0019 |

### OS_ALTO

| Busca | Custo | Ações | Nós expandidos | Nós gerados | Prof. máx. | Segundos |
|---|---:|---:|---:|---:|---:|---:|
| largura | 89.0 | 20 | 11034 | 11040 | 20 | 0.033 |
| custo_uniforme | 77.5 | 20 | 11034 | 11040 | 20 | 0.0362 |
| profundidade_limitada(limite=32) | 89.0 | 20 | 21 | 20 | 20 | 0.0001 |
| aprofundamento_iterativo(limite=32) | 89.0 | 20 | 22197 | 92612 | 20 | 0.2581 |
| gulosa[admissivel] | 77.5 | 20 | 31 | 82 | 20 | 0.0005 |
| a_estrela[admissivel] | 77.5 | 20 | 9561 | 10240 | 20 | 0.0526 |
| gulosa[inadmissivel] | 77.5 | 20 | 31 | 82 | 20 | 0.0004 |
| a_estrela[inadmissivel] | 77.5 | 20 | 5635 | 6777 | 20 | 0.0345 |

**O A estrela com a heurística admissível manteve o custo ótimo?** Sim: 54,5 em OS_CHAO e 77,5 em OS_ALTO, os mesmos valores do custo uniforme.

**Expandiu menos que o custo uniforme? Quanto economizou?** Sim, 469 contra 577 nós em OS_CHAO (19%) e 9561 contra 11034 em OS_ALTO (13%).

**O que isso diz do espaço de estados?** A economia é pequena porque a heurística soma apenas os itens por verificar e as pendências já abertas, sem contar as pendências que esses itens ainda vão abrir: no início de OS_ALTO, ela estima 23,5 para um custo real de 77,5. Além disso, todos os itens e pendências são obrigatórios, então há muitas ordens igualmente ótimas, e a busca percorre várias delas. O custo só muda com o retrabalho de verificar um item com pendência aberta.

**Ressalva de contagem.** Na profundidade limitada, `nos_expandidos` conta entradas na recursão, não os nós expandidos como nas outras buscas, pois esse algoritmo não tem fronteira. Por isso, os 17 e 21 nós não se comparam diretamente com as outras linhas. Essa busca também não encontrou o caminho ótimo: ela devolveu custos de 58 e 89.
