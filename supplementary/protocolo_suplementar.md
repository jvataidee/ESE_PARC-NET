# Materiais complementares do protocolo SPARC-Net

Este suplemento acompanha o artigo *Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite*. O objetivo geral da pesquisa é propor o SPARC-Net, um modelo híbrido para previsão de um passo à frente que combina um SARIMA com parâmetros compartilhados por região e duas correções sobre os resíduos prequenciais. O suplemento detalha a seleção dos recortes, a preparação das séries, o ajuste dos modelos e o protocolo para responder às questões de pesquisa.

1. [Dados e seleção dos centros](#1-dados-e-seleção-dos-centros)
2. [Preparo das séries](#2-preparo-das-séries)
3. [Arquitetura e ajuste do SPARC-Net](#3-arquitetura-e-ajuste-do-sparc-net)
4. [Seleção de ordens e hiperparâmetros](#4-seleção-de-ordens-e-hiperparâmetros)
5. [Modelos e comparações](#5-modelos-e-comparações)
6. [Métricas, cobertura e custo](#6-métricas-cobertura-e-custo)
7. [Análise estatística](#7-análise-estatística)
8. [STARIMA e variante linear](#8-starima-e-variante-linear)
9. [Referências](#referências)

## 1. Dados e seleção dos centros

A amostra terrestre cobre sete contextos de uso e cobertura da terra na Amazônia, onde o monitoramento por satélite apoia a fiscalização ambiental. São 14 centros terrestres, dois por contexto. O recorte em torno de cada centro define a região $`r`$, e a sequência de imagens de um produto nessa região forma um cubo. Os nove produtos terrestres geram 126 cubos. Os seis recortes do GOES-16 e os nove do OISST completam os 141 cubos do estudo.

![Mapa dos centros terrestres e dos recortes atmosféricos e oceânicos](figures/mapa_biomas.png)

*Figura 1. Centros terrestres na Amazônia por contexto de uso da terra (a) e recortes do GOES-16 na Amazônia e no Cerrado e do OISST no Atlântico (b).*

As coordenadas terrestres correspondem às 14 linhas com `biome = amazonia` em [br_biomes_points.csv](regions/br_biomes_points.csv). Os demais centros desse arquivo pertencem a uma amostragem anterior. As coordenadas atmosféricas e oceânicas estão em [atmospheric_points.csv](regions/atmospheric_points.csv) e [ocean_points.csv](regions/ocean_points.csv).

### Seleção dos centros terrestres

A seleção histórica usou o limite da Amazônia do IBGE (2026), a cobertura do solo da Coleção 11 do MapBiomas (2026), com resolução de 30 m, e os critérios da tabela abaixo. O procedimento divide o bioma em células de $`0{,}05^\circ`$ (cerca de 5,5 km) e ordena as células de cada contexto pela contagem decrescente de pixels elegíveis. Empates seguem uma ordem fixa derivada da semente 42. O candidato de cada célula é o centroide dos pixels elegíveis, deslocado para o pixel elegível mais próximo. No desmatamento, usa-se o centroide dos alertas. A seleção aceita os dois primeiros candidatos de cada contexto que estejam a pelo menos 20 km de todos os centros já aceitos.

| Contexto | Critério da contagem por célula | Período |
|---|---|---|
| Desmatamento | Alertas do MapBiomas Alerta | 2019 a 2024 |
| Agricultura | Lavoura temporária, como soja, cana, arroz e algodão | 2024 |
| Vegetação nativa | Formações naturais, como florestais, savânicas, campestres e alagadas | 2024 |
| Fogo recorrente | Pixels queimados em pelo menos dois anos, ancorados na vegetação nativa de 2022 | 2019 a 2022 |
| Pastagem | Pixels de pastagem em todos os anos, com exclusão de células de fogo recorrente | 2019 a 2022 |
| Expansão urbana | Pixels que passaram a área urbana entre o primeiro e o último ano | 2019 a 2022 |
| Mineração | Pixels que passaram a mineração entre o primeiro e o último ano | 2019 a 2022 |

![Fluxograma da seleção dos centros](figures/fluxo_escolha_centros.png)

*Figura 2. Ordenação de células, escolha de candidatos e verificação da distância mínima entre centros.*

A seleção é dirigida e retrospectiva. Ela privilegia locais onde o fenômeno de interesse é mais frequente, e parte dos mapas e alertas é posterior ao início das séries ou contemporânea das partições reservadas. Esses registros definem a amostra e são usados somente na escolha dos locais. As conclusões se referem aos centros selecionados, cujas coordenadas estão registradas nos CSVs.

O limite de 20 km do procedimento ainda permite sobreposição entre recortes de 32 km. Nos centros selecionados, a menor distância é de aproximadamente 102 km, o que leva a 14 grupos terrestres no desenho. O número efetivo depende da elegibilidade dos recortes em cada contraste (Seção 7).

As [máscaras dos estratos](regions/strata_masks/) documentam o critério aplicado em torno dos centros. Cada arquivo cobre um quadrado de 32 km na grade de 30 m e guarda a máscara compactada (`mask_packed`), sua forma original (`mask_shape`), os limites em WGS84 (`bounds`), os códigos de classe e a contagem de anos usados. Os dois centros de desmatamento são documentados pelos polígonos do MapBiomas Alerta.

### Produtos e grades temporais

As séries terrestres são mensais e terminam em outubro de 2026. Os recortes vão de aproximadamente 1,3 km de lado no Sentinel-1 e no Sentinel-2 a 32 km na LST. O centro do recorte pode ficar até um pixel a sudoeste da coordenada de referência. A estimativa de cerca de 6% de posições mensais sem LST válida depende da conferência das máscaras dos cubos finais.

| Alvo | Produto | Início |
|---|---|---|
| NDVI | Landsat 8 e 9, Coleção 2, nível 2 | Jan. 2020 |
| NDVI | Sentinel-2 | Jul. 2015 |
| NDVI | CBERS/WFI (INPE, 2026) | Jan. 2020 |
| NDVI | MODIS | Mar. 2000 |
| LST | MODIS Terra, 1 km | Jan. 2019 |
| GPP | MODIS | Jan. 2021 |
| LAI | MODIS | Jan. 2019 |
| Retroespalhamento $`\gamma^0`$ VH | Sentinel-1 RTC | Nov. 2014 |
| Razão VH/VV, em dB | Sentinel-1 RTC | Nov. 2014 |

| Produto | Recortes | Período e alvo |
|---|---|---|
| GOES-16 (NOAA/NESDIS, 2026) | 6, três na Amazônia e três no Cerrado, representando regimes de convecção tropical e continental | Jan. a mar. de 2023. Temperatura de brilho do canal 13 do ABI (10,3 µm). Varreduras selecionadas com intervalo mínimo de 90 minutos. |
| OISST (NOAA/NCEI, 2026) | 9, três por regime de corrente no Atlântico | 2015 a 2024. Temperatura diária da superfície do mar. |

O intervalo de 90 minutos no GOES-16 é o mínimo entre varreduras selecionadas. A interpretação de uma defasagem em passos como duração física depende da regularidade dos horários observados no cubo.

| Sigla ou produto | Significado |
|---|---|
| NDVI | *Normalized Difference Vegetation Index*, índice de vegetação por diferença normalizada |
| LST | *Land Surface Temperature*, temperatura da superfície terrestre |
| GPP | *Gross Primary Productivity*, produtividade primária bruta |
| LAI | *Leaf Area Index*, índice de área foliar |
| MODIS | *Moderate Resolution Imaging Spectroradiometer*, sensor dos satélites Terra e Aqua |
| Landsat 8 e 9 | Satélites da NASA e do USGS. A Coleção 2, nível 2, fornece refletância de superfície. |
| Sentinel-1 | Satélites de radar de abertura sintética (SAR) em banda C do programa Copernicus |
| Sentinel-2 | Satélites ópticos multiespectrais do programa Copernicus |
| RTC | *Radiometric Terrain Correction*, correção radiométrica do relevo |
| $`\gamma^0`$ | Retroespalhamento normalizado pela geometria de observação |
| VH e VV | VH usa emissão vertical e recepção horizontal. VV usa emissão e recepção verticais. |
| CBERS/WFI | *China-Brazil Earth Resources Satellite* com a câmera *Wide Field Imager* |
| GOES-16 | *Geostationary Operational Environmental Satellite* 16, da NOAA |
| ABI | *Advanced Baseline Imager*, imageador do GOES-16 |
| OISST | *Optimum Interpolation Sea Surface Temperature*, temperatura da superfície do mar por interpolação ótima |

## 2. Preparo das séries

Nos produtos terrestres, cada composto mensal usa até oito cenas do próprio mês, priorizadas pela menor fração mascarada no recorte. O valor de cada pixel é o quantil de 25% das observações aprovadas pelo controle de qualidade. O composto torna-se disponível ao fim do mês e serve de observação de referência $`y_t`$ antes do preenchimento e da suavização. A quantidade de cenas válidas pode influenciar o quantil. A sensibilidade a sombra, bruma e disponibilidade de cenas depende do produto e será examinada em dados anteriores ao teste. No caso de LST e Sentinel-1, a adoção do mesmo quantil padroniza a composição mensal entre produtos.

A entrada $`x_t`$ é formada preenchendo lacunas com a última observação válida do pixel (LOCF, *last observation carried forward*). Posições anteriores à primeira observação permanecem ausentes. Nas séries mensais, aplica-se Savitzky–Golay causal, com janela de cinco meses e polinômio de grau dois, avaliado na extremidade final da janela [Savitzky e Golay, 1964]. O preparo do GOES-16 e do OISST preserva suas grades temporais e aplica o controle de qualidade específico do produto.

O Sentinel-1 e a banda vermelha do Sentinel-2 são reamostrados de 10 para 20 m por média ponderada com filtro triangular $`4\times4`$. A reamostragem é a única etapa do preparo que atua sobre o *speckle* do Sentinel-1. O alvo preserva a unidade física original, e a seleção de cenas segue a ordenação pela fração mascarada. A elegibilidade na análise é definida pelo suporte observável de cada cubo (Seção 6).

A **origem** é o último passo disponível para prever o seguinte. A **persistência** repete a última observação, e o *naive* sazonal usa a observação de um ciclo anterior. A calibração e a avaliação usam a observação aprovada pelo controle de qualidade, $`y_t`$, enquanto o ajuste usa a entrada preparada, $`x_t`$.

### Protocolo experimental

A Figura 3 apresenta a partição cronológica e a sequência de busca, reajuste e avaliação. Cada série é dividida em aproximadamente 70% para treino, 15% para validação e 15% para teste. Na validação, o prefixo de ajuste termina ao fim do treino. Após selecionar os hiperparâmetros, reajustam-se a base, a CNN e os pesos nos 85% iniciais. Na avaliação de um passo, o histórico do pixel é atualizado em cada origem, e os parâmetros permanecem fixos.

![Etapas do protocolo experimental e divisão cronológica das séries](figures/diagrama_protocolo.png)

*Figura 3. Preparo, seleção na validação, reajuste e avaliação no teste retido, com a divisão cronológica das séries.*

## 3. Arquitetura e ajuste do SPARC-Net

Zhang (2003) aplica correção neural aos resíduos de um ARIMA em séries univariadas. Benson et al. (2024) investigam o papel da vizinhança na previsão de NDVI pelo Contextformer, que prevê variações a partir da última observação válida. O SPARC-Net examina o uso da vizinhança em outra etapa, na correção do erro que resta após a previsão por SARIMA *pooled* e a correção sazonal.

O compartilhamento de parâmetros permite ajustar um SARIMA por região e manter o estado de cada pixel. Sobre essa previsão, o modelo aplica um termo baseado no resíduo do ciclo anterior. A CNN usa os mapas do resíduo restante para estimar a segunda correção. A Figura 4 mostra como essas parcelas entram na previsão de um passo à frente.

![Arquitetura do modelo híbrido SPARC-Net](figures/diagrama_sparcnet.png)

*Figura 4. Arquitetura do SPARC-Net. À previsão do SARIMA pooled somam-se o termo sazonal e a correção convolucional do resíduo restante, ponderados por região. As séries e os mapas são representações esquemáticas.*

### Base e resíduos prequenciais

Para gerar a sequência residual em um prefixo de ajuste, estima-se o SARIMA *pooled* na primeira metade desse prefixo. Com os parâmetros congelados, prevê-se um passo de cada vez na metade restante. O resíduo prequencial é $`e_t=x_t-\widehat{x}^{B}_{t\mid t-1}`$, com a previsão registrada antes de observar $`x_t`$. A base usada na previsão final é reajustada com todo o prefixo.

O termo sazonal é $`s_t=e_{t-m}`$ quando o resíduo defasado é observado e finito, e vale zero nos demais casos. O período nominal é $`m=12`$ nas séries mensais, $`m=16`$ no GOES-16 e $`m=365`$ no OISST. Os dois últimos correspondem a um ciclo diário nominal em passos de 90 minutos e a um ciclo anual aproximado em passos diários, respectivamente. Após ponderar o termo sazonal, o alvo da CNN é $`u_t=e_t-a_s s_t`$.

### Entrada e busca da CNN

A rede estima o mapa seguinte de resíduos a partir de $`L`$ mapas anteriores. Os $`3L+1`$ canais se distribuem da seguinte forma.

| Canais | Conteúdo |
|---:|---|
| $`L`$ | Mapas de $`u`$ divididos pela raiz do valor quadrático médio dos resíduos de treino, com divisor 1 se essa quantidade for nula |
| $`L`$ | Máscaras de validade temporal |
| $`L`$ | Máscaras que distinguem valores observados de valores preenchidos |
| 1 | Máscara do domínio válido do recorte, como a superfície oceânica elegível no OISST |

A perda quadrática média é calculada no resíduo normalizado, sobre posições observadas, finitas e pertencentes ao domínio. O alvo residual é calculado a partir de $`x_t`$, que, nos produtos mensais, já passou pela suavização. A saída é reconvertida à unidade do produto antes da composição com a base e o termo sazonal.

| Hiperparâmetro | Valores |
|---|---|
| Janela $`L`$ | 6 ou 12 |
| Núcleo espacial $`k\times k`$ | $`k = 3, 5`$ ou $`7`$ |
| Camadas ocultas | 1 a 4, com ou sem dilatação |
| Canais ocultos | 8 a 64 |
| Taxa de aprendizado | $`10^{-4}`$ a $`3\times10^{-3}`$, em escala logarítmica |
| Decaimento de pesos | $`10^{-6}`$ a $`10^{-2}`$, em escala logarítmica |

Cada configuração é verificada quanto à compatibilidade com o tamanho do recorte. Na ablação espacial, todas as convoluções têm núcleo $`1\times1`$, inclusive a de saída. A busca usa o mesmo orçamento e os demais graus de liberdade, com tamanho de núcleo fixo. Como a ablação também reduz o número de parâmetros, a QP2 compara as duas arquiteturas e sua interpretação leva em conta essa diferença de capacidade.

### Janelas e calibração dos pesos

As primeiras $`\max(L,m)`$ posições residuais dão contexto às janelas. As origens restantes são divididas cronologicamente em cerca de 40% para treino, 30% para parada antecipada e 30% para calibração. Reserva-se um mínimo de três janelas em cada etapa. Como $`m=12`$ nas séries mensais, os valores candidatos de $`L`$ têm o mesmo suporte estrutural. A tabela mostra as contagens nominais derivadas das séries completas. A quantidade efetiva de alvos depende das máscaras em cada cubo.

| Produto | Meses | Treino / parada / calibração antes da validação | Treino / parada / calibração antes do teste |
|---|---:|---:|---:|
| GPP | 70 | 5 / 4 / 4 | 8 / 5 / 5 |
| Landsat e CBERS | 82 | 7 / 5 / 5 | 9 / 7 / 7 |
| LST e LAI | 94 | 9 / 6 / 6 | 12 / 8 / 8 |
| Sentinel-2 | 136 | 14 / 11 / 11 | 18 / 14 / 14 |
| Sentinel-1, VH e VH/VV | 144 | 16 / 11 / 11 | 19 / 15 / 15 |
| NDVI MODIS | 320 | 40 / 30 / 30 | 50 / 37 / 37 |

Para evitar vazamento durante o ajuste da rede, adota-se um peso sazonal interno por origem nas janelas de treino e parada: em cada origem, esse peso é calibrado apenas com alvos anteriores a ela, usando a escala MASE do prefixo de ajuste, e aplicado ao histórico e ao alvo da janela. A última camada da rede é inicializada com correção zero, estado preservado quando nenhuma época melhora a perda de parada em relação ao preditor nulo.

Concluído o ajuste da CNN, os pesos finais $`a_s`$ e $`a_c`$ usados na inferência são calibrados por região na partição de calibração (os 30% finais dos resíduos), na grade $`\{0;\,0{,}25;\,0{,}5;\,1\}`$, pelo MASE calculado sobre $`y`$ nos mesmos pares pixel–origem. Seleciona-se primeiro $`a_s`$ e, com esse valor fixo, usa-se $`a_c>0`$ somente quando ele reduz o MASE em relação a $`a_c=0`$. Empates favorecem o menor peso. A previsão de um passo é

```math
\widehat y^P_{t+1\mid t}
=\widehat x^B_{t+1\mid t}+a_s s_{t+1}+a_c\widehat u_{t+1\mid t}.
```

Com $`a_c=0`$, a previsão coincide com a da ablação sazonal $`S`$. A QP1 avalia a política que pode ativar a CNN em função da calibração. Nas séries mais curtas (como GPP, Landsat e CBERS), o número reduzido de janelas temporais pode levar a calibração a manter $`a_c=0`$ com maior frequência, gerando empates ($`D_g=0`$) que reduzem o poder efetivo do teste de troca de sinais. O efeito no teste será estimado em todas as regiões elegíveis, e a distribuição dos pesos, incluindo a fração de regiões com $`a_c=0`$, será relatada por produto e semente. A análise restrita às regiões em que a CNN foi ativada é exploratória.

## 4. Seleção de ordens e hiperparâmetros

No ARIMA, no SARIMA e no STARIMA, a seleção de ordens ocorre dentro do prefixo de ajuste. Usa-se KPSS para $`d`$ e a força sazonal para $`D`$ quando aplicável, com votação em até 128 séries. As demais ordens são escolhidas por busca em escada [Hyndman e Khandakar, 2008], com $`p,q\leq3`$ e $`P,Q\leq1`$ na parte sazonal.

No SARIMA *pooled*, os coeficientes autorregressivos, de médias móveis, sazonais e de intercepto são compartilhados na região. Cada pixel mantém o próprio estado. O ajuste minimiza a soma condicional de quadrados em uma subgrade regular com passo dois nas linhas e nas colunas. Seja $`\mathcal P_r`$ o conjunto de pixels de ajuste na região $`r`$, e $`\mathcal T_i`$ o conjunto de posições observadas do pixel $`i`$ após as defasagens iniciais. A função objetivo é

```math
\widehat\theta_r=\arg\min_\theta
\sum_{i\in\mathcal P_r}\sum_{t\in\mathcal T_i}
\bigl(x_{i,t}-\widehat x_{i,t\mid t-1}(\theta)\bigr)^2.
```

As ordens candidatas são comparadas no mesmo suporte. Os parâmetros selecionados são aplicados a todos os pixels elegíveis da região. Com $`\mathrm{SQ}`$ como a soma de quadrados dos resíduos e $`n`$ como o número de parcelas elegíveis, o critério regional é

```math
\mathrm{AICc}
=n\ln\!\left[\max\!\left(\frac{\mathrm{SQ}}{n},10^{-12}\right)\right]
+2k+\frac{2k(k+1)}{n-k-1}.
```

No cálculo do AICc, $`k`$ inclui a variância residual comum, além dos coeficientes do modelo. Assim, $`k=p+q+2`$ para o ARIMA e $`k=p+q+P+Q+2`$ para o SARIMA com intercepto regional. Exige-se $`n>k+1`$. O critério usa a aproximação gaussiana condicional com variância comum e serve para ordenar candidatos no mesmo suporte. A inferência usa grupos espaciais (Seção 7).

Nos modelos com busca de hiperparâmetros, usa-se o amostrador TPE do Optuna [Akiba et al., 2019], com até 30 tentativas por braço e região e até 32 pixels sorteados por região. Nos modelos de mapa, a amostragem restringe as posições usadas na busca e preserva os pixels de contexto. Cada tentativa é ajustada no treino e avaliada na validação. As sementes 42, 52 e 62 são usadas nos métodos estocásticos. Os resultados do teste são obtidos com a configuração congelada.

## 5. Modelos e comparações

Os objetivos específicos da pesquisa correspondem às três questões abaixo.

- **QP1 (confirmatória).** Estimar, por produto terrestre, a diferença de erro entre o SPARC-Net ($`P`$), cuja CNN pode ser ativada pela calibração regional, e a variante com apenas a correção sazonal ($`S`$). A estimativa usa todas as regiões elegíveis, incluindo as que recebem $`a_c=0`$.
- **QP2 (confirmatória).** Comparar, por produto terrestre, o erro do SPARC-Net ($`P`$) com o da variante com convoluções $`1\times1`$ ($`A`$) para investigar a contribuição da vizinhança na correção. A interpretação considera a diferença de capacidade entre as arquiteturas.
- **QP3 (exploratória).** Examinar a contribuição do termo sazonal residual na comparação entre $`S`$ e a base SARIMA *pooled* ($`B`$) e comparar o SPARC-Net, suas variantes e as referências quanto a erro, cobertura, falhas e custo computacional, incluindo GOES-16 e OISST.

As QP1 e QP2 formam uma família de 18 contrastes confirmatórios bilaterais, dois por produto terrestre. A Seção 7 detalha a análise desses contrastes e a análise exploratória da QP3.

| Papel | Modelos |
|---|---|
| Método proposto | SPARC-Net ($`P`$) |
| Ablações | Correção sazonal com $`a_c=0`$ ($`S`$) e SPARC-Net com convoluções $`1\times1`$ ($`A`$) |
| Base | SARIMA *pooled* ($`B`$) |
| Referências estatísticas | *Naive* sazonal, ARIMA *pooled* e STARIMA *pooled* |
| Variante exploratória | SPARC-Net com apenas a convolução de saída, linear |
| Referências diretas | LightGBM [Ke et al., 2017], LSTM [Hochreiter e Schmidhuber, 1997] e DLinear [Zeng et al., 2023] |
| Referências espaço-temporais | Earthformer [Gao et al., 2022] e CorrDiff adaptado [Mardani et al., 2025], com U-Net e difusão residual |
| Auxiliares | Persistência e U-Net, usadas como referências auxiliares e fora dos postos principais |

A comparação inclui 13 modelos e dois auxiliares. Earthformer e CorrDiff são adaptados à previsão de um passo. Eles entram na ordenação principal se a razão entre o MASE médio regional da melhor tentativa e o da persistência nos mesmos pixels de validação for de até $`1{,}10`$. O filtro se aplica a essas adaptações, concebidas para tarefas de mapa com maior disponibilidade de dados. Os resultados dos dois métodos são relatados nas tabelas descritivas, inclusive quando o critério de inclusão nos postos é descumprido. Uma falha técnica é registrada separadamente.

| Comparação exploratória | Interpretação |
|---|---|
| $`S`$ × $`B`$ | Efeito do termo sazonal residual |
| SARIMA × ARIMA | Efeito da sazonalidade na base |
| STARIMA × ARIMA | Diferenças associadas à vizinhança e à forma de tratar o intercepto |
| SPARC-Net × referências e variante linear | Desempenho relativo em erro, disponibilidade de previsão e custo |

## 6. Métricas, cobertura e custo

### Erro e suporte pareado

Para cada pixel, $`\mathcal E`$ reúne pares de posições consecutivas do prefixo de ajuste com ambas as observações válidas. A escala $`q`$ e o MASE do modelo $`K`$ são

```math
q=\frac{1}{|\mathcal E|}\sum_{v\in\mathcal E}|y_v-y_{v-1}|,
\qquad
\mathrm{MASE}_K=\frac{1}{|\mathcal O|\,q}\sum_{t\in\mathcal O}
\left|y_{t+1}-\widehat y^K_{t+1\mid t}\right|.
```

Exigem-se pelo menos 12 pares para a escala, $`q`$ positivo e finito e, no mínimo, quatro origens em $`\mathcal O`$ com alvo observado e previsão válida em ambos os modelos. Pixels com escala nula ou indefinida são inelegíveis para todos os braços. Para métodos estocásticos, toma-se a média dos erros absolutos entre as sementes por pixel e origem. Os pixels elegíveis recebem peso igual no centro, e os centros recebem peso igual no produto. A análise primária usa o suporte de cada par. A interseção das previsões válidas dos modelos disponíveis é usada como análise de sensibilidade.

| Métrica | Interpretação |
|---|---|
| MASE [Hyndman e Koehler, 2006] | Erro escalonado pela variação média entre observações adjacentes do prefixo de ajuste |
| MAE | Erro absoluto médio na unidade do produto |
| Cobertura e falhas | Fração de alvos observados com previsão e número de cubos sem previsão válida |
| Custo | Tempo de parede de busca, ajuste e previsão |
| Ganho frente à persistência | 1 − (MAE do modelo ÷ MAE da persistência), no mesmo suporte |
| Posto médio de MASE [Demšar, 2006] | Ordenação descritiva dos métodos entre produtos |

MASE igual a 1 significa que o erro tem a mesma magnitude que a variação média adjacente do ajuste. O empate com a persistência no teste é indicado por ganho igual a zero na comparação direta com esse método, quando o denominador é positivo. A ausência de previsão é contabilizada na cobertura e nas falhas. O erro usa as previsões válidas no suporte pareado.

### Erro e custo

O tempo é medido no mesmo hardware por região e etapa. A fronteira de Pareto usa, por produto, o MASE em suporte comum e o tempo total de busca, ajuste e previsão no mesmo conjunto de regiões. O custo de execução independente de um híbrido inclui sua base. Um método domina outro quando melhora um critério e tem desempenho igual ou melhor no outro. A cobertura e as falhas acompanham a fronteira, que identifica onde uma alternativa de menor custo domina o SPARC-Net. Quando várias alternativas ficam na fronteira, a escolha depende do compromisso entre erro e tempo.

## 7. Análise estatística

### Grupos espaciais e efeito

A unidade de reamostragem é o grupo espacial. Recortes com sobreposição de área, inclusive por meio de um recorte intermediário, são reunidos no mesmo grupo. Os contrastes terrestres têm até 14 grupos elegíveis. Sejam $`\overline{\mathrm{MASE}}_P`$ e $`\overline{\mathrm{MASE}}_K`$ as médias regionais dos dois métodos no suporte do par. O ganho relativo é

```math
G_{PK}=1-\frac{\overline{\mathrm{MASE}}_P}{\overline{\mathrm{MASE}}_K}.
```

Valores positivos favorecem $`P`$. Se o MASE do comparador for nulo ou indefinido, registra-se o ganho como indefinido e relata-se a diferença absoluta quando ela puder ser calculada.

### Teste bilateral de troca de sinais

Seja $`D_g`$ a soma das diferenças de MASE das regiões elegíveis do grupo $`g`$, com $`n`$ grupos e $`N_R`$ regiões elegíveis. A troca de um sinal por grupo conserva o peso igual por região. Com até 16 grupos, enumeram-se as $`2^n`$ combinações, e o valor de $`p`$ é

```math
p=\frac{1}{2^n}\sum_{\varepsilon\in\{-1,+1\}^n}
\mathbf{1}\!\left[
\left|\frac{1}{N_R}\sum_g \varepsilon_g D_g\right|
\ge
\left|\frac{1}{N_R}\sum_g D_g\right|
\right].
```

A validade do teste depende de a distribuição conjunta das diferenças, sob a hipótese nula, ser invariável às trocas de sinais consideradas [Canay et al., 2017]. A independência entre grupos e a simetria das diferenças são condições suficientes para essa invariância. A plausibilidade dessas condições será examinada na validação. A separação geográfica e o agrupamento por sobreposição reduzem parte da dependência.

Sem empates adicionais no extremo da distribuição, o menor $`p`$ bilateral é $`2/2^n`$. Com três grupos, o mínimo é 0,25. Com 14, é $`2/2^{14}\approx0{,}00012`$. O primeiro limiar de Holm na família de 18 contrastes é $`0{,}05/18\approx0{,}0028`$, atingível a partir de 10 grupos. Esses limites descrevem a resolução do teste. O número efetivo de grupos acompanha cada contraste.

### Intervalo de confiança

O intervalo de confiança (IC) de 95% de $`G_{PK}`$ usa 2.000 réplicas de *bootstrap* hierárquico pareado, inspirado na reamostragem temporal em blocos [Künsch, 1989]. Em cada réplica sorteiam-se, com reposição, grupos espaciais e blocos de origens dentro dos grupos. As origens avaliáveis são ordenadas em blocos não sobrepostos, e o último bloco pode ser mais curto. O sorteio é compartilhado pelos modelos e pelos centros do mesmo grupo, por posição do bloco. As regiões sorteadas têm peso igual.

O comprimento é $`b=\max\{2,\lceil(\max_r n_{\mathrm{val},r})^{1/3}\rceil\}`$, com $`n_{\mathrm{val},r}`$ como o número de passos de validação da região $`r`$. Fixam-se a regra e os metadados de validação antes do teste. Nas séries terrestres completas, obtêm-se blocos de três ou quatro origens mensais. Os limites do IC são os percentis 2,5% e 97,5% das réplicas. Quando alguma réplica gera ganho relativo indefinido, o IC relativo é registrado como indefinido. O ajuste por multiplicidade incide sobre os valores de $`p`$, e os ICs são individuais por contraste.

### Regra de decisão e sensibilidade

Holm (1979) ajusta os 18 valores de $`p`$ da família confirmatória. A regra combina três desfechos para contrastes avaliáveis [Jones e Tukey, 2000] com a exigência de concordância entre teste e IC.

| Desfecho | Condição |
|---|---|
| SPARC-Net melhor | $`p`$ ajustado $`<0{,}05`$ e IC de $`G_{PK}`$ inteiramente acima de zero |
| SPARC-Net pior | $`p`$ ajustado $`<0{,}05`$ e IC de $`G_{PK}`$ inteiramente abaixo de zero |
| Inconclusivo | Contraste avaliável sem evidência suficiente para concluir pela direção do efeito |

Declarações direcionais exigem plano congelado antes do teste, família confirmatória completa e pelo menos dois grupos elegíveis. Contrastes com ganho, IC ou valor de $`p`$ indefinidos são registrados como casos não avaliáveis, com seu motivo e a diferença absoluta quando disponível. O ganho e seu IC dão a magnitude e a incerteza do efeito [Arcuri e Briand, 2011; Wasserstein e Lazar, 2016]. Demonstrar equivalência exigiria um procedimento próprio com margem prática predefinida.

As análises de sensibilidade são descritivas. Repetem-se os contrastes deixando um grupo de fora por vez e usando o suporte comum aos modelos disponíveis. Na QP3, os postos também são calculados com Earthformer e CorrDiff incluídos independentemente do filtro de validação.

Para auditoria, serão preservados o identificador da versão de código, o hash da configuração, as partições, as origens, as máscaras de elegibilidade, as sementes, os hiperparâmetros, as previsões, as falhas, os tempos e a descrição do ambiente. A configuração, a família de contrastes e as regras de análise são congeladas antes do acesso ao teste.

## 8. STARIMA e variante linear

### STARIMA

No STARIMA [Pfeifer e Deutsch, 1980], o vetor $`\mathbf z_t`$ dos pixels da região, após $`d`$ diferenças, é modelado por

```math
\mathbf z_t
=\sum_{k=1}^{p}(\phi_{k0}\mathbf I+\phi_{k1}\mathbf W)\mathbf z_{t-k}
+\sum_{k=1}^{q}(\theta_{k0}\mathbf I+\theta_{k1}\mathbf W)\boldsymbol\varepsilon_{t-k}
+\boldsymbol\varepsilon_t.
```

A matriz $`\mathbf W`$ calcula a média dos vizinhos válidos de primeira ordem nas quatro direções ortogonais. Na ausência de vizinhos válidos, usa-se o valor do próprio pixel. As ordens espaciais AR e MA, $`\lambda`$ e $`\mu`$, assumem 0 ou 1 e valem para todas as defasagens temporais. Uma ordem zero fixa em zero os coeficientes espaciais do respectivo termo. Quando $`d=0`$, centra-se cada pixel pela média do histórico de ajuste e repõe-se essa média na previsão.

O ajuste por soma condicional de quadrados compartilha os parâmetros na região, com restrições de estacionariedade e invertibilidade. A média previamente calculada por pixel é tratada como parte fixa do preparo, e a especificação prescinde de intercepto. A busca em escada usa o AICc com $`k=p(1+\lambda)+q(1+\mu)+1`$, incluindo a variância residual comum.

### Variante linear

A variante linear mantém apenas a convolução de saída do corretor. A comparação exploratória com o SPARC-Net verifica se adicionar camadas ocultas e ativações melhora o desempenho em relação à correção espacial linear. Essa variante tem sua própria busca.

## Referências

A lista reúne as fontes adicionais citadas no suplemento. As referências compartilhadas estão no artigo.

- Akiba, T., Sano, S., Yanase, T., Ohta, T. e Koyama, M. (2019). Optuna: A next-generation hyperparameter optimization framework. *Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining*, 2623–2631.
- Arcuri, A. e Briand, L. (2011). A practical guide for using statistical tests to assess randomized algorithms in software engineering. *Proceedings of the 33rd International Conference on Software Engineering*, 1–10.
- IBGE (2026). [Biomas e sistema costeiro-marinho do Brasil](https://www.ibge.gov.br/geociencias/informacoes-ambientais/vegetacao/15842-biomas.html). Acesso em 19 de outubro de 2026.
- INPE (2026). [CBERS/WFI: Level-4-SR, Data Cube](https://data.inpe.br/bdc/stac/v1/collections/CBERS-WFI-8D-1). Acesso em 19 de outubro de 2026.
- MapBiomas (2026). [Metodologia MapBiomas: visão geral](https://brasil.mapbiomas.org/iniciativas-e-produtos/metodologia-mapbiomas/visao-geral/). Acesso em 19 de outubro de 2026.
- NOAA/NCEI (2026). [Optimum Interpolation Sea Surface Temperature (OISST) v2.1](https://www.ncei.noaa.gov/products/optimum-interpolation-sst). Acesso em 19 de outubro de 2026.
- NOAA/NESDIS (2026). [Advanced Baseline Imager (ABI)](https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/advanced-baseline-imager-abi). Acesso em 19 de outubro de 2026.
- Savitzky, A. e Golay, M. J. E. (1964). Smoothing and differentiation of data by simplified least squares procedures. *Analytical Chemistry*, 36(8), 1627–1639.
- Wasserstein, R. L. e Lazar, N. A. (2016). The ASA's statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133.
