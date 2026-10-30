# Análise

## O que torna o problema difícil

**O ambiente é parcialmente observável.** A informação que decide nem sempre está nas leituras que o agente usa. No caso 5, desgaste e diferença de temperatura estavam normais, mas a potência estava fora da faixa (9049 W), e o agente decidiu seguir operando. Esse erro custa 5 dos 10 Tm. No AI4I inteiro, ele não avisa em 102 das 339 falhas. O dataset também não identifica máquinas, então o histórico mais útil não existe: a memória usa o ciclo de ferramenta como aproximação.

**O ambiente é estocástico do ponto de vista do agente.** A mesma leitura pode ou não acabar em falha. Nos casos 16, 25 e 26, o desgaste passou de 200 min, o agente parou e não havia falha. No AI4I inteiro, só 219 das 1375 paradas eram falhas reais (15,9%). Com os custos estimados, parar só compensa acima de 16,7%. A memória tem o mesmo limite: os casos 14 e 15 têm 2 falhas anteriores no ciclo, mas só o 14 falha.

**O problema é sequencial.** No roteiro de segurança, a ordem muda o custo: verificar com pendência aberta custa o dobro, e largura paga 89,0 em OS_ALTO, contra o ótimo de 77,5. A heurística admissível precisava saber quais pendências os itens ainda vão abrir: ela estima 23,5 no início, e o A* expande 9561 nós contra 11034 do custo uniforme, uma economia de só 13%.

## Que tipo de agente o problema realmente exige

O reativo simples não basta, porque nem toda falha aparece na leitura do instante. O estado interno é necessário, mas precisa estar ligado à máquina. Por ciclo de ferramenta, a memória mostrou o mecanismo em C14, reduzindo o custo de 5 para 1,5 Tm, mas no AI4I inteiro fez 720 inspeções para encontrar 18 falhas (2,5%), bem abaixo dos 12,5% em que inspecionar compensa.

O problema exige um agente baseado em utilidade: para cada ordem, ele precisa pesar a chance de falha contra o custo de parar, inspecionar ou seguir. Isso obriga o projeto a ter uma estimativa de probabilidade que combine sinais, custos declarados, memória por máquina e confirmação humana, já que quem age é o técnico. A busca continua útil, mas só para a ordem do roteiro de segurança, onde o A* garante o custo ótimo. Com isso, o agente não precisa de busca para avaliar o risco, porque isso é uma classificação, e não uma sequência de ações. Ele também não atua diretamente sobre a máquina: quem age é o técnico.

## O que isto muda no projeto

A D10 precisa trazer dados que a linha de base não tem: identificação da máquina, combinações como potência e desgaste × torque, tempos reais de `Tm`, `Tf` e `Ti` e as NRs como fonte verificável. A linha de base é competitiva nos 30 casos (10 Tm, contra 21 Tm do melhor agente simples) e pega 219 das 339 falhas com duas regras simples, o que mostra quanto um modelo precisa acrescentar para valer seu custo.
