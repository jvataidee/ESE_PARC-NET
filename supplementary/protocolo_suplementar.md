# Materiais complementares do protocolo SPARC-Net

Este suplemento acompanha o artigo *Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite*. O objetivo geral da pesquisa é propor o SPARC-Net, um modelo híbrido para previsão de um passo à frente que combina um SARIMA *pooled* (com parâmetros compartilhados por região) a duas correções sobre os resíduos prequenciais. As seções a seguir detalham a seleção dos recortes, o preparo das séries, a arquitetura e o ajuste dos modelos, bem como os procedimentos de análise para responder às questões de pesquisa.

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

A amostra terrestre reúne 14 centros na Amazônia (dois por contexto de uso e cobertura da terra), bioma onde o monitoramento por satélite apoia a fiscalização ambiental. O recorte em torno de cada centro define a região $r$, e a sequência de imagens de um produto nessa região forma um cubo. Os nove produtos terrestres geram 126 cubos; somados aos seis recortes do GOES-16 e aos nove do OISST, totalizam os 141 cubos do estudo.

![Mapa dos centros terrestres e dos recortes atmosféricos e oceânicos](figures/mapa_biomas.png)

*Figura 1. Centros terrestres na Amazônia por contexto de uso da terra (a) e recortes do GOES-16 na Amazônia e no Cerrado e do OISST no Atlântico (b).*

As coordenadas terrestres correspondem às 14 linhas com `biome = amazonia` em [br_biomes_points.csv](regions/br_biomes_points.csv) (os demais registros do arquivo pertencem a uma amostragem anterior). As coordenadas atmosféricas e oceânicas constam em [atmospheric_points.csv](regions/atmospheric_points.csv) e [ocean_points.csv](regions/ocean_points.csv).

### 1.1. Seleção dos centros terrestres

A seleção utilizou o limite da Amazônia do IBGE (2026), a cobertura do solo da Coleção 11 do MapBiomas (2026), com resolução de 30 m, e os critérios da Tabela 1. O procedimento divide o bioma em células de $0{,}05^\circ$ (cerca de 5,5 km) e ordena as células de cada contexto pela contagem decrescente de pixels elegíveis, com empates resolvidos por ordem fixa derivada da semente 42. O candidato de cada célula é o centroide dos pixels elegíveis deslocado para o pixel elegível mais próximo; no desmatamento, emprega-se o centroide dos alertas. Aceitam-se os dois primeiros candidatos de cada contexto situados a pelo menos 20 km de todos os centros já selecionados.

| Contexto | Critério da contagem por célula | Período |
| --- | --- | --- |
| Desmatamento | Alertas do MapBiomas Alerta | 2019 a 2024 |
| Agricultura | Lavoura temporária (soja, cana, arroz e algodão) | 2024 |
| Vegetação nativa | Formações naturais (florestais, savânicas, campestres e alagadas) | 2024 |
| Fogo recorrente | Pixels queimados em pelo menos dois anos, ancorados na vegetação nativa de 2022 | 2019 a 2022 |
| Pastagem | Pixels de pastagem em todos os anos, excluídas células de fogo recorrente | 2019 a 2022 |
| Expansão urbana | Pixels convertidos em área urbana entre o primeiro e o último ano | 2019 a 2022 |
| Mineração | Pixels convertidos em mineração entre o primeiro e o último ano | 2019 a 2022 |

*Tabela 1. Critérios e períodos utilizados na seleção dos centros terrestres.*

![Fluxograma da seleção dos centros](figures/fluxo_escolha_centros.png)

*Figura 2. Ordenação de células, escolha de candidatos e verificação da distância mínima entre centros.*

A seleção é dirigida e retrospectiva: privilegia locais onde o fenômeno de interesse ocorre com maior frequência, e parte dos mapas e alertas é posterior ao início das séries ou contemporânea às partições reservadas. Esses registros definem apenas a amostra e não entram na modelagem; as conclusões restringem-se aos centros selecionados, cujas coordenadas constam nos arquivos CSV.

Embora o limite mínimo de 20 km ainda permita sobreposição entre recortes de 32 km, a menor distância observada entre os centros selecionados é de aproximadamente 102 km, o que resulta em 14 grupos espaciais distintos. O número efetivo de grupos em cada contraste depende da elegibilidade dos recortes (Seção 7).

As [máscaras dos estratos](regions/strata_masks/) documentam o critério aplicado em torno de cada centro. Cada arquivo cobre um quadrado de 32 km na grade de 30 m e armazena a máscara compactada (`mask_packed`), sua forma original (`mask_shape`), os limites em WGS84 (`bounds`), os códigos de classe e a contagem de anos considerados. Os dois centros de desmatamento são documentados pelos polígonos do MapBiomas Alerta.

### 1.2. Produtos e grades temporais

As séries terrestres têm frequência mensal e encerram-se em outubro de 2026 (Tabela 2). Os recortes variam de aproximadamente 1,3 km de lado no Sentinel-1 e no Sentinel-2 a 32 km na LST, e o centro pode ficar até um pixel a sudoeste da coordenada de referência. A estimativa preliminar de cerca de 6% de posições mensais sem LST válida depende da conferência das máscaras dos cubos finais.

| Alvo | Produto | Recorte (resolução e extensão) | Início |
| --- | --- | --- | --- |
| NDVI | Landsat 8 e 9, Coleção 2, nível 2 | $64\times64$ pixels (30 m; $\approx 1{,}9$ km) | Jan. 2020 |
| NDVI | Sentinel-2 | $64\times64$ pixels (20 m; $\approx 1{,}3$ km) | Jul. 2015 |
| NDVI | CBERS/WFI [INPE 2026] | $64\times64$ pixels (64 m; $\approx 4{,}1$ km) | Jan. 2020 |
| NDVI | MODIS | $64\times64$ pixels (250 m; 16 km) | Mar. 2000 |
| LST | MODIS Terra | $32\times32$ pixels (1 km; 32 km) | Jan. 2019 |
| GPP | MODIS | $32\times32$ pixels (500 m; 16 km) | Jan. 2021 |
| LAI | MODIS | $32\times32$ pixels (500 m; 16 km) | Jan. 2019 |
| Retroespalhamento $\gamma^0$ VH | Sentinel-1 RTC | $64\times64$ pixels (20 m; $\approx 1{,}3$ km) | Nov. 2014 |
| Razão VH/VV (em dB) | Sentinel-1 RTC | $64\times64$ pixels (20 m; $\approx 1{,}3$ km) | Nov. 2014 |

*Tabela 2. Produtos terrestres, dimensões dos recortes e início das séries mensais.*

Os produtos atmosféricos e oceânicos complementam a avaliação exploratória (Tabela 3). No GOES-16, o intervalo de 90 minutos corresponde ao mínimo entre varreduras selecionadas; portanto, a interpretação de uma defasagem em passos como duração física depende da regularidade dos horários observados no cubo. A Tabela 4 reúne as siglas dos produtos e sensores utilizados.

| Produto | Recortes | Dimensão (resolução e extensão) | Período e alvo |
| --- | --- | --- | --- |
| GOES-16 [NOAA/NESDIS 2026] | 6 (três na Amazônia e três no Cerrado, cobrindo regimes de convecção tropical e continental) | $64\times64$ pixels (2 km; 128 km) | Jan. a mar. de 2023; temperatura de brilho do canal 13 do ABI ($10{,}3\,\mu\text{m}$), com intervalo mínimo de 90 minutos |
| OISST [NOAA/NCEI 2026] | 9 (três por regime de corrente no Atlântico) | $32\times32$ pixels ($0{,}25^\circ$; $8^\circ$, $\approx 880$ km no equador) | 2015 a 2024; temperatura diária da superfície do mar |

*Tabela 3. Produtos atmosféricos e oceânicos incluídos na análise exploratória.*

| Sigla ou produto | Significado |
| --- | --- |
| NDVI | *Normalized Difference Vegetation Index* (índice de vegetação por diferença normalizada) |
| LST | *Land Surface Temperature* (temperatura da superfície terrestre) |
| GPP | *Gross Primary Productivity* (produtividade primária bruta) |
| LAI | *Leaf Area Index* (índice de área foliar) |
| MODIS | *Moderate Resolution Imaging Spectroradiometer* (sensor dos satélites Terra e Aqua) |
| Landsat 8 e 9 | Satélites da NASA e do USGS (Coleção 2, nível 2: refletância de superfície) |
| Sentinel-1 | Satélites de radar de abertura sintética (SAR) em banda C do programa Copernicus |
| Sentinel-2 | Satélites ópticos multiespectrais do programa Copernicus |
| RTC | *Radiometric Terrain Correction* (correção radiométrica do relevo) |
| $\gamma^0$ | Retroespalhamento normalizado pela geometria de observação |
| VH e VV | Polarizações de radar (VH: emissão vertical e recepção horizontal; VV: emissão e recepção verticais) |
| CBERS/WFI | *China-Brazil Earth Resources Satellite* com a câmera *Wide Field Imager* |
| GOES-16 | *Geostationary Operational Environmental Satellite* 16, da NOAA |
| ABI | *Advanced Baseline Imager* (imageador do GOES-16) |
| OISST | *Optimum Interpolation Sea Surface Temperature* (temperatura da superfície do mar por interpolação ótima) |

*Tabela 4. Glossário de siglas, sensores e produtos.*

## 2. Preparo das séries

Nos produtos terrestres, cada composto mensal reúne até oito cenas do próprio mês, priorizadas pela menor fração mascarada no recorte. O valor de cada pixel é o quantil de 25% das observações aprovadas pelo controle de qualidade. O composto torna-se disponível ao fim do mês e serve como observação de referência $y_t$, antes do preenchimento e da suavização. Como a quantidade de cenas válidas pode influenciar o quantil, a sensibilidade a sombra, bruma e disponibilidade de cenas será examinada em dados anteriores ao teste. Na LST e no Sentinel-1, adota-se o mesmo quantil para padronizar a composição mensal entre produtos.

A entrada $x_t$ é obtida pelo preenchimento de lacunas com a última observação válida do pixel (LOCF, *last observation carried forward*), e as posições anteriores à primeira observação permanecem ausentes. Nas séries mensais, aplica-se o filtro causal de Savitzky-Golay com janela de cinco meses e polinômio de grau dois, avaliado na extremidade final da janela [Savitzky e Golay 1964]. O preparo do GOES-16 e do OISST preserva suas grades temporais e aplica o controle de qualidade específico de cada produto.

O Sentinel-1 e a banda vermelha do Sentinel-2 são reamostrados de 10 m para 20 m por média ponderada com filtro triangular $4\times4$, única etapa do preparo que atua sobre o *speckle* do Sentinel-1. O alvo preserva a unidade física original, e a elegibilidade na análise é definida pelo suporte observável de cada cubo (Seção 6).

Define-se **origem** como o último passo disponível para prever o instante seguinte. A **persistência** repete a última observação, enquanto o *naive* sazonal utiliza a observação de um ciclo anterior. A calibração e a avaliação empregam a observação limpa aprovada pelo controle de qualidade ($y_t$), ao passo que o ajuste utiliza a entrada preparada ($x_t$).

### 2.1. Partição cronológica e protocolo

A Figura 3 resume a partição cronológica e a sequência de busca, reajuste e avaliação. Cada série é dividida em aproximadamente 70% para treino, 15% para validação e 15% para teste. Na validação, o prefixo de ajuste encerra-se ao fim do treino; após a seleção de hiperparâmetros, reajustam-se a base, a CNN e os pesos prequenciais nos 85% iniciais. Na avaliação de um passo à frente no teste retido, o histórico do pixel é atualizado a cada origem, com parâmetros fixos.

![Etapas do protocolo experimental e divisão cronológica das séries](figures/diagrama_protocolo.png)

*Figura 3. Preparo, seleção na validação, reajuste e avaliação no teste retido, com a divisão cronológica das séries.*

## 3. Arquitetura e ajuste do SPARC-Net

Zhang (2003) aplicou correção neural aos resíduos de um ARIMA em séries univariadas, enquanto Benson et al. (2024) investigaram o papel da vizinhança na previsão de NDVI pelo Contextformer, que modela variações a partir da última observação válida. O SPARC-Net examina o uso da vizinhança em outra etapa: na correção do erro remanescente após a previsão do SARIMA *pooled* e a correção sazonal.

O compartilhamento de parâmetros permite ajustar um único SARIMA por região e preservar o estado individual de cada pixel. Sobre essa previsão, soma-se um termo baseado no resíduo do ciclo anterior, e a CNN utiliza os mapas do resíduo restante para estimar a segunda correção (Figura 4).

![Arquitetura do modelo híbrido SPARC-Net](figures/diagrama_sparcnet.png)

*Figura 4. Arquitetura do SPARC-Net. À previsão do SARIMA pooled somam-se o termo sazonal e a correção convolucional do resíduo restante, ponderados por região. As séries e os mapas são representações esquemáticas.*

### 3.1. Base e resíduos prequenciais

Para gerar a sequência residual em um prefixo de ajuste, estima-se o SARIMA *pooled* na primeira metade desse prefixo e, com os parâmetros congelados, prevê-se um passo de cada vez na metade restante. O resíduo prequencial é $e_t = x_t - \widehat{x}^{B}_{t\mid t-1}$, com a previsão registrada antes da observação de $x_t$. A base utilizada na previsão final é reajustada com todo o prefixo.

O termo sazonal é $s_t = e_{t-m}$ quando o resíduo defasado é observado e finito, e zero nos demais casos. O período nominal é $m = 12$ nas séries mensais, $m = 16$ no GOES-16 (ciclo diário nominal em passos de 90 minutos) e $m = 365$ no OISST (ciclo anual aproximado em passos diários). Após ponderar o termo sazonal, o alvo da CNN é $u_t = e_t - a_s s_t$.

### 3.2. Entrada e busca da CNN

A rede estima o mapa seguinte de resíduos a partir de $L$ mapas anteriores, o que totaliza $3L + 1$ canais de entrada (Tabela 5).

| Canais | Conteúdo |
| --- | --- |
| $L$ | Mapas de $u$ divididos pela raiz do valor quadrático médio dos resíduos de treino (divisor 1 se essa quantidade for nula) |
| $L$ | Máscaras de validade temporal |
| $L$ | Máscaras que distinguem valores observados de valores preenchidos |
| 1 | Máscara do domínio válido do recorte (como a superfície oceânica elegível no OISST) |

*Tabela 5. Composição dos canais de entrada da CNN.*

A perda quadrática média é calculada sobre o resíduo normalizado em posições observadas, finitas e pertencentes ao domínio. O alvo residual deriva de $x_t$ (já suavizado nos produtos mensais), e a saída da rede é reconvertida à unidade original do produto antes da composição com a base e o termo sazonal. O espaço de busca de hiperparâmetros consta na Tabela 6.

| Hiperparâmetro | Valores |
| --- | --- |
| Janela $L$ | 6 ou 12 |
| Núcleo espacial $k\times k$ | $k \in \{3, 5, 7\}$ |
| Camadas ocultas | 1 a 4, com ou sem dilatação |
| Canais ocultos | 8 a 64 |
| Taxa de aprendizado | $10^{-4}$ a $3\times10^{-3}$ (escala logarítmica) |
| Decaimento de pesos | $10^{-6}$ a $10^{-2}$ (escala logarítmica) |

*Tabela 6. Espaço de busca de hiperparâmetros da CNN.*

Verifica-se a compatibilidade de cada configuração candidata em relação ao tamanho do recorte. Na ablação espacial ($A$), todas as convoluções utilizam núcleo $1\times1$, inclusive a de saída, com o mesmo orçamento de busca e os demais graus de liberdade. Como essa ablação também reduz o número de parâmetros, a interpretação da QP2 considera essa diferença de capacidade.

### 3.3. Janelas e calibração dos pesos

As primeiras $\max(L, m)$ posições residuais fornecem contexto às janelas, e as origens restantes são divididas cronologicamente em cerca de 40% para treino, 30% para parada antecipada e 30% para calibração, com mínimo de três janelas por etapa. Como $m = 12$ nas séries mensais, os valores candidatos de $L$ compartilham o mesmo suporte estrutural. A Tabela 7 apresenta as contagens nominais derivadas das séries completas; a quantidade efetiva de alvos depende das máscaras de cada cubo.

| Produto | Meses | Treino / parada / calibração antes da validação | Treino / parada / calibração antes do teste |
| --- | ---: | ---: | ---: |
| GPP | 70 | 5 / 4 / 4 | 8 / 5 / 5 |
| Landsat e CBERS | 82 | 7 / 5 / 5 | 9 / 7 / 7 |
| LST e LAI | 94 | 9 / 6 / 6 | 12 / 8 / 8 |
| Sentinel-2 | 136 | 14 / 11 / 11 | 18 / 14 / 14 |
| Sentinel-1 (VH e VH/VV) | 144 | 16 / 11 / 11 | 19 / 15 / 15 |
| NDVI MODIS | 320 | 40 / 30 / 30 | 50 / 37 / 37 |

*Tabela 7. Contagens nominais de janelas por etapa nas séries terrestres.*

Para evitar vazamento durante o ajuste da rede, adota-se um peso sazonal interno por origem nas janelas de treino e parada: em cada origem, esse peso é calibrado apenas com alvos anteriores a ela, segundo a escala MASE do prefixo de ajuste, e aplicado ao histórico e ao alvo da janela. A última camada da rede é inicializada com correção zero, estado preservado caso nenhuma época melhore a perda de parada em relação ao preditor nulo.

Concluído o ajuste da CNN, os pesos finais $a_s$ e $a_c$ empregados na inferência são calibrados por região na partição de calibração (30% finais dos resíduos), na grade $\{0;\,0{,}25;\,0{,}5;\,1\}$, pelo MASE calculado sobre $y$ nos mesmos pares pixel–origem. Seleciona-se primeiro $a_s$ pelo menor MASE; com esse valor fixo, adota-se $a_c > 0$ somente quando a CNN reduz o MASE em relação a $a_c = 0$, com preferência pelo menor peso em caso de empate. A previsão de um passo é dada por

$$
\widehat{y}^P_{t+1\mid t} = \widehat{x}^B_{t+1\mid t} + a_s s_{t+1} + a_c \widehat{u}_{t+1\mid t}.
$$

Com $a_c = 0$, a previsão coincide com a da ablação sazonal ($S$). Assim, a QP1 avalia a política que ativa ou não a CNN em função da calibração. Nas séries mais curtas (como GPP, Landsat e CBERS), o número reduzido de janelas temporais pode levar a calibração a manter $a_c = 0$ com maior frequência, o que gera empates ($D_g = 0$) capazes de reduzir o poder efetivo do teste de troca de sinais. O efeito no teste será estimado em todas as regiões elegíveis, e a distribuição dos pesos — incluída a fração de regiões com $a_c = 0$ — será relatada por produto e semente. A análise restrita às regiões em que a CNN foi ativada tem caráter exploratório.

## 4. Seleção de ordens e hiperparâmetros

No ARIMA, no SARIMA e no STARIMA, a seleção de ordens ocorre no prefixo de ajuste. Emprega-se o teste KPSS para $d$ e a força sazonal para $D$ quando aplicável, com votação em até 128 séries; as demais ordens são escolhidas por busca em escada [Hyndman e Khandakar 2008], com $p, q \leq 3$ e $P, Q \leq 1$ na parte sazonal.

No SARIMA *pooled*, os coeficientes autorregressivos, de médias móveis, sazonais e de intercepto são compartilhados na região, enquanto cada pixel mantém seu próprio estado. O ajuste minimiza a soma condicional de quadrados em uma subgrade regular com passo dois nas linhas e nas colunas. Seja $\mathcal{P}_r$ o conjunto de pixels de ajuste na região $r$ e $\mathcal{T}_i$ o conjunto de posições observadas do pixel $i$ após as defasagens iniciais; a função objetivo é

$$
\widehat{\theta}_r = \arg\min_{\theta} \sum_{i\in\mathcal{P}_r}\sum_{t\in\mathcal{T}_i} \bigl(x_{i,t} - \widehat{x}_{i,t\mid t-1}(\theta)\bigr)^2.
$$

As ordens candidatas são comparadas no mesmo suporte, e os parâmetros selecionados são aplicados a todos os pixels elegíveis da região. Com $\mathrm{SQ}$ como a soma de quadrados dos resíduos e $n$ como o número de parcelas elegíveis, o critério regional é

$$
\mathrm{AICc} = n\ln\!\left[\max\!\left(\frac{\mathrm{SQ}}{n}, 10^{-12}\right)\right] + 2k + \frac{2k(k+1)}{n - k - 1}.
$$

No cálculo do AICc, $k$ inclui a variância residual comum além dos coeficientes do modelo, de modo que $k = p + q + 2$ para o ARIMA e $k = p + q + P + Q + 2$ para o SARIMA com intercepto regional, com a restrição $n > k + 1$. O critério baseia-se na aproximação gaussiana condicional com variância comum e serve apenas para ordenar candidatos no mesmo suporte; a inferência estatística utiliza grupos espaciais (Seção 7).

Nos modelos com busca de hiperparâmetros, emprega-se o amostrador TPE do Optuna [Akiba et al. 2019], com até 30 tentativas por braço e região e até 32 pixels sorteados por região. Nos modelos de mapa, a amostragem restringe as posições avaliadas na busca, mas preserva os pixels de contexto. Cada tentativa é ajustada no treino e avaliada na validação, com as sementes 42, 52 e 62 nos métodos estocásticos. Os resultados do teste são obtidos com a configuração congelada.

## 5. Modelos e comparações

Os objetivos específicos da pesquisa organizam-se nas três questões de pesquisa a seguir:

* **QP1 (confirmatória):** estimar, por produto terrestre, a diferença de erro entre o SPARC-Net ($P$), cuja CNN pode ser ativada pela calibração regional, e a variante com apenas a correção sazonal ($S$), em todas as regiões elegíveis (inclusive as que recebem $a_c = 0$).
* **QP2 (confirmatória):** comparar, por produto terrestre, o erro do SPARC-Net ($P$) com o da ablação com convoluções $1\times1$ ($A$) para investigar a contribuição da vizinhança espacial, considerada a diferença de capacidade entre as arquiteturas.
* **QP3 (exploratória):** examinar a contribuição do termo sazonal residual no contraste entre $S$ e a base SARIMA *pooled* ($B$) e comparar o SPARC-Net, suas variantes e as referências quanto a erro, cobertura, falhas e custo computacional, incluindo GOES-16 e OISST.

As questões QP1 e QP2 compõem uma família de 18 contrastes confirmatórios bilaterais (dois por produto terrestre), detalhados na Seção 7. A avaliação reúne 13 modelos e duas referências auxiliares (Tabela 8).

| Papel na avaliação | Modelos |
| --- | --- |
| Modelo proposto | SPARC-Net ($P$) |
| Ablações | Correção sazonal com $a_c = 0$ ($S$) e SPARC-Net com convoluções $1\times1$ ($A$) |
| Base | SARIMA *pooled* ($B$) |
| Referências estatísticas | *Naive* sazonal, ARIMA *pooled* e STARIMA *pooled* |
| Variante exploratória | SPARC-Net linear (apenas a convolução de saída) |
| Referências diretas | LightGBM [Ke et al. 2017], LSTM [Hochreiter e Schmidhuber 1997] e DLinear [Zeng et al. 2023] |
| Referências espaço-temporais | Earthformer [Gao et al. 2022] e CorrDiff adaptado [Mardani et al. 2025] (U-Net com difusão residual) |
| Auxiliares | Persistência e U-Net (referências auxiliares fora dos postos principais) |

*Tabela 8. Modelos avaliados e seu papel no protocolo.*

Earthformer e CorrDiff são adaptados à previsão de um passo e entram na ordenação principal caso a razão entre o MASE médio regional da melhor tentativa e o da persistência, nos mesmos pixels de validação, seja de até $1{,}10$. Esse filtro aplica-se a adaptações concebidas para tarefas de mapa com maior volume de dados; ainda assim, seus resultados constam nas tabelas descritivas mesmo quando o critério não é atendido, e eventuais falhas técnicas são registradas separadamente. A Tabela 9 sintetiza as comparações exploratórias da QP3.

| Comparação exploratória | Interpretação |
| --- | --- |
| $S \times B$ | Efeito do termo sazonal residual |
| SARIMA $\times$ ARIMA | Efeito da sazonalidade na base |
| STARIMA $\times$ ARIMA | Diferenças associadas à vizinhança e ao tratamento do intercepto |
| SPARC-Net $\times$ referências e variante linear | Desempenho relativo em erro, disponibilidade de previsão e custo |

*Tabela 9. Comparações exploratórias previstas na QP3.*

## 6. Métricas, cobertura e custo

### 6.1. Erro e suporte pareado

Para cada pixel, $\mathcal{E}$ reúne os pares de posições consecutivas do prefixo de ajuste com ambas as observações válidas. A escala $q$ e o MASE do modelo $K$ são definidos por

$$
q = \frac{1}{\vert\mathcal{E}\vert}\sum_{v\in\mathcal{E}}\vert y_v - y_{v-1}\vert, \qquad \mathrm{MASE}_K = \frac{1}{\vert\mathcal{O}\vert\,q}\sum_{t\in\mathcal{O}} \left\vert y_{t+1} - \widehat{y}^K_{t+1\mid t}\right\vert.
$$

Exigem-se ao menos 12 pares para a escala, $q$ positivo e finito e, no mínimo, quatro origens em $\mathcal{O}$ com alvo observado e previsão válida em ambos os modelos do par. Pixels com escala nula ou indefinida são inelegíveis para todos os braços. Nos métodos estocásticos, toma-se a média dos erros absolutos entre as sementes por pixel e origem. Pixels elegíveis recebem peso igual no centro, e centros recebem peso igual no produto. A análise primária utiliza o suporte de cada par, enquanto a interseção de previsões válidas dos modelos disponíveis serve à análise de sensibilidade (Tabela 10).

| Métrica | Interpretação |
| --- | --- |
| MASE [Hyndman e Koehler 2006] | Erro escalonado pela variação média entre observações adjacentes do prefixo de ajuste |
| MAE | Erro absoluto médio na unidade do produto |
| Cobertura e falhas | Fração de alvos observados com previsão e número de cubos sem previsão válida |
| Custo | Tempo de parede de busca, ajuste e previsão |
| Ganho frente à persistência | $1 - (\text{MAE do modelo} / \text{MAE da persistência})$, no mesmo suporte |
| Posto médio de MASE [Demšar 2006] | Ordenação descritiva dos métodos entre produtos |

*Tabela 10. Métricas de avaliação e sua interpretação.*

Um MASE igual a 1 indica erro de mesma magnitude que a variação média adjacente do ajuste; já o empate com a persistência no teste corresponde a ganho nulo na comparação direta, quando o denominador é positivo. A ausência de previsão é contabilizada na cobertura e nas falhas, enquanto o erro considera apenas as previsões válidas no suporte pareado.

### 6.2. Erro e custo

O tempo de parede é medido no mesmo hardware por região e por etapa (busca, ajuste e previsão). A fronteira de Pareto reúne, por produto, o MASE na interseção de previsões válidas e o tempo total no mesmo conjunto de regiões, incluído o custo da base no caso de modelos híbridos. Um método domina outro quando melhora um critério e mantém ou melhora o outro. A fronteira é interpretada em conjunto com a cobertura e as falhas para identificar em quais produtos uma alternativa de menor custo domina o SPARC-Net; havendo múltiplas alternativas não dominadas, a escolha depende do compromisso entre erro e tempo.

## 7. Análise estatística

### 7.1. Grupos espaciais e medida de efeito

A unidade de reamostragem é o grupo espacial, formado por um centro isolado ou por centros cujos recortes se sobrepõem (inclusive por meio de um recorte intermediário). Nos contrastes terrestres há até 14 grupos elegíveis. Sendo $\overline{\mathrm{MASE}}_P$ e $\overline{\mathrm{MASE}}_K$ as médias regionais dos dois métodos no suporte do par, o ganho relativo é

$$
G_{PK} = 1 - \frac{\overline{\mathrm{MASE}}_P}{\overline{\mathrm{MASE}}_K}.
$$

Valores positivos favorecem $P$. Quando o MASE do comparador for nulo ou indefinido, o ganho é registrado como indefinido, e relata-se a diferença absoluta sempre que calculável.

### 7.2. Teste bilateral de troca de sinais

Seja $D_g$ a soma das diferenças de MASE das regiões elegíveis do grupo $g$, com $n$ grupos e $N_R$ regiões elegíveis. A troca de um sinal por grupo preserva o peso igual por região. Com até 16 grupos, enumeram-se as $2^n$ combinações, e o valor de $p$ é

$$
p = \frac{1}{2^n}\sum_{\varepsilon\in\{-1,+1\}^n} \mathbf{1}\!\left[ \left\vert\frac{1}{N_R}\sum_g \varepsilon_g D_g\right\vert \ge \left\vert\frac{1}{N_R}\sum_g D_g\right\vert \right].
$$

A validade do teste requer que a distribuição conjunta das diferenças sob $H_0$ seja invariável às trocas de sinais [Canay et al. 2017], condição satisfeita pela independência entre grupos e pela simetria das diferenças. A plausibilidade dessas premissas será verificada na validação; parte da dependência é mitigada pela separação geográfica e pelo agrupamento por sobreposição.

Sem empates adicionais no extremo da distribuição, o menor $p$ bilateral é $2/2^n$: com três grupos, o mínimo é $0{,}25$; com 14, é $2/2^{14} \approx 0{,}00012$. O primeiro limiar de Holm na família de 18 contrastes é $0{,}05/18 \approx 0{,}0028$, atingível a partir de 10 grupos. O número efetivo de grupos será relatado junto a cada contraste.

### 7.3. Intervalo de confiança

O intervalo de confiança (IC) de 95% de $G_{PK}$ emprega 2.000 réplicas de *bootstrap* hierárquico pareado, inspirado na reamostragem temporal em blocos [Künsch 1989]. Em cada réplica sorteiam-se, com reposição, grupos espaciais e blocos não sobrepostos de origens dentro dos grupos (o último bloco pode ser mais curto). O sorteio é compartilhado entre os modelos e os centros do mesmo grupo, por posição do bloco, com peso igual por região sorteada.

O comprimento do bloco é $b = \max\bigl\{2,\, \lceil(\max_r n_{\mathrm{val},r})^{1/3}\rceil\bigr\}$, em que $n_{\mathrm{val},r}$ é o número de passos de validação da região $r$; a regra e os metadados são fixados antes do teste, o que resulta em blocos de três ou quatro origens mensais nas séries terrestres completas. Os limites do IC correspondem aos percentis 2,5% e 97,5% das réplicas. Caso alguma réplica gere ganho relativo indefinido, o IC relativo é registrado como indefinido. O ajuste por multiplicidade incide sobre os valores de $p$, enquanto os ICs permanecem individuais por contraste.

### 7.4. Regra de decisão, sensibilidade e auditoria

O procedimento de Holm (1979) ajusta os 18 valores de $p$ da família confirmatória. A regra de decisão combina três desfechos para contrastes avaliáveis [Jones e Tukey 2000] à exigência de concordância entre o teste e o IC (Tabela 11).

| Desfecho | Condição |
| --- | --- |
| SPARC-Net melhor | $p$ ajustado $< 0{,}05$ e IC de $G_{PK}$ inteiramente acima de zero |
| SPARC-Net pior | $p$ ajustado $< 0{,}05$ e IC de $G_{PK}$ inteiramente abaixo de zero |
| Inconclusivo | Contraste avaliável sem evidência suficiente para concluir pela direção do efeito |

*Tabela 11. Regra de decisão para os contrastes confirmatórios.*

Declarações direcionais exigem plano congelado antes do teste, família confirmatória completa e pelo menos dois grupos elegíveis. Contrastes com ganho, IC ou valor de $p$ indefinidos são registrados como não avaliáveis, acompanhados do motivo e da diferença absoluta quando disponível. O ganho e seu IC informam a magnitude e a incerteza do efeito [Arcuri e Briand 2011; Wasserstein e Lazar 2016]; demonstrar equivalência exigiria um procedimento próprio com margem prática predefinida.

As análises de sensibilidade têm caráter descritivo e repetem os contrastes excluindo um grupo por vez e na interseção de previsões válidas. Na QP3, os postos médios também são recalculados com Earthformer e CorrDiff incluídos independentemente do filtro de validação.

Para fins de auditoria, serão preservados o identificador da versão do código, o hash da configuração, as partições, as origens, as máscaras de elegibilidade, as sementes, os hiperparâmetros, as previsões, as falhas, os tempos de execução e a descrição do ambiente. A configuração, a família de contrastes e as regras de análise permanecem congeladas antes do acesso único ao teste.

## 8. STARIMA e variante linear

### 8.1. STARIMA *pooled*

No STARIMA [Pfeifer e Deutsch 1980], o vetor $\mathbf{z}_t$ dos pixels da região, após $d$ diferenças, é modelado por

$$
\mathbf{z}_t = \sum_{k=1}^{p}(\phi_{k0}\mathbf{I} + \phi_{k1}\mathbf{W})\mathbf{z}_{t-k} + \sum_{k=1}^{q}(\theta_{k0}\mathbf{I} + \theta_{k1}\mathbf{W})\boldsymbol{\varepsilon}_{t-k} + \boldsymbol{\varepsilon}_t.
$$

A matriz $\mathbf{W}$ calcula a média dos vizinhos válidos de primeira ordem nas quatro direções ortogonais e recorre ao valor do próprio pixel na ausência de vizinhos válidos. As ordens espaciais AR e MA ($\lambda$ e $\mu$) assumem 0 ou 1 em todas as defasagens temporais e fixam em zero os coeficientes espaciais do respectivo termo quando nulas. Para $d = 0$, centra-se cada pixel pela média do histórico de ajuste, que é reposta na previsão.

O ajuste por soma condicional de quadrados compartilha os parâmetros na região sob restrições de estacionariedade e invertibilidade. Como a média por pixel é tratada como parte fixa do preparo, a especificação prescinde de intercepto. A busca em escada utiliza o AICc com $k = p(1 + \lambda) + q(1 + \mu) + 1$, incluída a variância residual comum.

### 8.2. Variante linear

A variante linear mantém apenas a convolução de saída do corretor e conta com busca própria de hiperparâmetros. Sua comparação exploratória com o SPARC-Net verifica se a adição de camadas ocultas e ativações melhora o desempenho em relação à correção espacial linear.

## Referências

A lista a seguir reúne as fontes adicionais citadas neste suplemento; as demais referências constam no artigo principal.

* Akiba, T., Sano, S., Yanase, T., Ohta, T. e Koyama, M. (2019). Optuna: A next-generation hyperparameter optimization framework. *Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining*, 2623–2631.
* Arcuri, A. e Briand, L. (2011). A practical guide for using statistical tests to assess randomized algorithms in software engineering. *Proceedings of the 33rd International Conference on Software Engineering*, 1–10.
* IBGE (2026). [Biomas e sistema costeiro-marinho do Brasil](https://www.ibge.gov.br/geociencias/informacoes-ambientais/vegetacao/15842-biomas.html). Acesso em 19 de outubro de 2026.
* INPE (2026). [CBERS/WFI: Level-4-SR, Data Cube](https://data.inpe.br/bdc/stac/v1/collections/CBERS-WFI-8D-1). Acesso em 19 de outubro de 2026.
* MapBiomas (2026). [Metodologia MapBiomas: visão geral](https://brasil.mapbiomas.org/iniciativas-e-produtos/metodologia-mapbiomas/visao-geral/). Acesso em 19 de outubro de 2026.
* NOAA/NCEI (2026). [Optimum Interpolation Sea Surface Temperature (OISST) v2.1](https://www.ncei.noaa.gov/products/optimum-interpolation-sst). Acesso em 19 de outubro de 2026.
* NOAA/NESDIS (2026). [Advanced Baseline Imager (ABI)](https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/advanced-baseline-imager-abi). Acesso em 19 de outubro de 2026.
* Savitzky, A. e Golay, M. J. E. (1964). Smoothing and differentiation of data by simplified least squares procedures. *Analytical Chemistry*, 36(8), 1627–1639.
* Wasserstein, R. L. e Lazar, N. A. (2016). The ASA's statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133.
