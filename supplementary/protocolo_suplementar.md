# Materiais complementares do protocolo

Este material reúne detalhes do protocolo que não couberam no artigo *Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite* e segue a mesma notação. O estudo ainda não tem resultados; as seções a seguir descrevem o que está planejado.

1. [Dados](#1-dados)
2. [Preparo](#2-preparo)
3. [Componentes do SPARC-Net](#3-componentes-do-sparc-net)
4. [Ordens e hiperparâmetros](#4-ordens-e-hiperparâmetros)
5. [Modelos comparados](#5-modelos-comparados)
6. [Métricas](#6-métricas)
7. [Testes estatísticos](#7-testes-estatísticos)
8. [STARIMA e variante linear](#8-starima-e-variante-linear)

## 1. Dados

A Amazônia foi escolhida porque o monitoramento por satélite já orienta a fiscalização ambiental na região e porque o bioma reúne contextos de uso da terra com dinâmicas distintas. A Figura 1 mostra os locais do estudo.

![Mapa das áreas de estudo](figures/mapa_biomas.png)

*Figura 1. (a) Os 14 centros terrestres na Amazônia, por contexto de uso da terra. (b) Recortes do GOES-16 na Amazônia e no Cerrado e do OISST no Atlântico.*

As coordenadas terrestres estão em [br_biomes_points.csv](regions/br_biomes_points.csv), nas 14 linhas com `biome = amazonia`. As linhas dos outros biomas vêm de uma amostragem anterior e ficam fora deste estudo. As coordenadas do GOES-16 estão em [atmospheric_points.csv](regions/atmospheric_points.csv) e as do OISST em [ocean_points.csv](regions/ocean_points.csv).

**Escolha dos centros.** A seleção é dirigida e reprodutível, feita pelo script de preparo de pontos do projeto com semente 42. O limite da Amazônia vem do IBGE [IBGE 2026], e as classes de cobertura vêm da Coleção 11 do MapBiomas [MapBiomas 2026], em 30 m. Para cada contexto, o bioma é dividido em células de 0,05° (cerca de 5,5 km), e cada célula recebe a contagem dos pixels que atendem ao critério da tabela abaixo. As células são ordenadas da maior para a menor contagem, com empates desfeitos por uma ordem fixa derivada da semente. Em cada célula, o candidato é o centroide desses pixels, deslocado para o pixel da classe mais próximo, e é descartado se ficar a menos de 20 km de um centro já aceito, de qualquer contexto. Os dois primeiros candidatos aceitos tornam-se os centros do contexto. Com isso, cada centro fica onde o fenômeno é mais intenso, e não num ponto típico do bioma, o que limita a generalização dos resultados.

| Contexto | Critério da contagem por célula | Período |
|---|---|---|
| Desmatamento | alertas do MapBiomas Alerta, com o centroide dos alertas como candidato | 2019 a 2024 |
| Agricultura | pixels de lavoura temporária (soja, cana, arroz, algodão e outras) | 2024 |
| Vegetação nativa | pixels de formações naturais (florestal, savânica, campestre, alagadas e outras) | 2024 |
| Fogo recorrente | pixels queimados em pelo menos 2 dos anos, ancorados em vegetação nativa de 2022 | 2019 a 2022 |
| Pastagem | pixels de pastagem em todos os anos, excluindo células com fogo recorrente | 2019 a 2022 |
| Expansão urbana | pixels que passaram a área urbana entre o primeiro e o último ano | 2019 a 2022 |
| Mineração | pixels que passaram a mineração entre o primeiro e o último ano | 2019 a 2022 |

A Figura 2 resume essas etapas.

![Fluxograma da escolha dos centros](figures/fluxo_escolha_centros.png)

*Figura 2. Escolha dos centros terrestres. Os laços tracejados levam ao próximo candidato ou ao próximo contexto.*

As [máscaras de estrato](regions/strata_masks/) registram por que cada centro entrou na amostra. Cada uma cobre um quadrado de 32 km em torno do ponto, na grade de 30 m do MapBiomas. O arquivo `.npz` guarda a máscara compactada por `np.packbits` (`mask_packed`), o tamanho original (`mask_shape`), os limites oeste, sul, leste e norte em WGS84 (`bounds`), o critério, os códigos de classe e o número de anos usados. Os dois centros de desmatamento não têm máscara, porque o seu critério vem dos polígonos do MapBiomas Alerta, e não de uma classe do mapa de cobertura.

**Produtos.** Cada par de centro e produto define um cubo, isto é, a série de imagens de um recorte em torno do centro. Esse recorte é a região $`r`$ do artigo, sobre a qual o SARIMA *pooled* compartilha parâmetros. Os nove produtos terrestres de cada centro são:

| Alvo | Produto | Série desde |
|---|---|---|
| NDVI | Landsat 8 e 9 (Coleção 2, nível 2) | jan. 2020 |
| NDVI | Sentinel-2 | jul. 2015 |
| NDVI | CBERS/WFI [INPE 2026] | jan. 2020 |
| NDVI | MODIS | mar. 2000 |
| LST | MODIS (1 km, Terra) | jan. 2019 |
| GPP | MODIS | jan. 2021 |
| LAI | MODIS | jan. 2019 |
| Retroespalhamento γ⁰ VH | Sentinel-1 RTC | nov. 2014 |
| Razão VH/VV, em dB | Sentinel-1 RTC | nov. 2014 |

São 126 cubos terrestres, totalizando 141 com os seis recortes GOES-16 e os nove OISST.

As séries mensais vão até outubro de 2026. Conforme o produto, cada região é um quadrado de 1,3 km (Sentinel-1 e Sentinel-2) a 32 km (LST) de lado, com o centro da janela até um pixel a sudoeste do ponto. Como a LST não tem valor sob nuvem, cerca de 6% das suas posições mensais ficam vazias.

| Produto | Recortes | Período |
|---|---|---|
| GOES-16 [NOAA/NESDIS 2026] | 6 (três na Amazônia e três no Cerrado) | jan. a mar. 2023 |
| OISST [NOAA/NCEI 2026] | 9 (três por regime de corrente no Atlântico) | 2015 a 2024 |

Os recortes GOES-16 e OISST usam coordenadas fixas, escolhidas para representar cada regime (convecção tropical e continental no GOES-16 e três regimes de corrente no Atlântico no OISST). No GOES-16, o alvo é a temperatura de brilho do canal 13 (10,3 µm) do imageador ABI, a cada 90 minutos, e no OISST, a temperatura diária da superfície do mar.

**Termos do protocolo.** A *observação limpa* (valor aprovado pela máscara de nuvem, sem LOCF nem suavização) é o alvo de todas as métricas. A *origem* é o último instante disponível quando se prevê o passo seguinte. A *persistência* repete o último valor observado, e o *naive* sazonal repete o valor de um ciclo antes.

**Siglas dos produtos.**

| Sigla | Significado |
|---|---|
| NDVI | *Normalized Difference Vegetation Index*, índice de vegetação por diferença normalizada |
| LST | *Land Surface Temperature*, temperatura da superfície terrestre |
| GPP | *Gross Primary Productivity*, produtividade primária bruta |
| LAI | *Leaf Area Index*, índice de área foliar |
| MODIS | *Moderate Resolution Imaging Spectroradiometer*, sensor dos satélites Terra e Aqua (NASA) |
| Landsat 8 e 9 | satélites da NASA e do USGS. A Coleção 2, nível 2, traz a refletância de superfície |
| Sentinel-1 | satélites de radar de abertura sintética (SAR) em banda C do programa Copernicus (ESA) |
| Sentinel-2 | satélites ópticos multiespectrais do programa Copernicus (ESA) |
| RTC | *Radiometric Terrain Correction*, correção radiométrica do relevo no Sentinel-1 |
| γ⁰ | retroespalhamento normalizado pela área iluminada |
| VH e VV | polarizações do radar. VH emite na vertical e recebe na horizontal, e VV emite e recebe na vertical |
| CBERS/WFI | *China-Brazil Earth Resources Satellite*, câmera de campo largo (*Wide Field Imager*) |
| GOES-16 | *Geostationary Operational Environmental Satellite* 16 (NOAA), satélite geoestacionário |
| ABI | *Advanced Baseline Imager*, imageador do GOES-16 |
| OISST | *Optimum Interpolation Sea Surface Temperature* (NOAA), temperatura da superfície do mar por interpolação ótima |

## 2. Preparo

Cada mês usa até oito cenas, escolhidas entre as menos cobertas pela máscara de nuvem, que faz o controle de qualidade de cada produto. O valor mensal é o quantil de 25% das observações aprovadas, escolhido para descartar a sombra e a bruma que a máscara deixa passar. A entrada é suavizada por um filtro de Savitzky-Golay causal [Savitzky and Golay 1964], com janela de cinco meses e polinômio de grau 2.

O Sentinel-1 e a banda vermelha do Sentinel-2 passam de 10 para 20 m por média ponderada, com filtro triangular 4×4. No Sentinel-1, essa reamostragem já reduz o *speckle*: o número equivalente de *looks*, medido em oito cenas, sobe de 6,5 para 15.

O preparo não inclui transformação do alvo, filtro de cena, dilatação da máscara nem filtro de *speckle* próprio. Também não há limite de qualidade por região, e todas as regiões entram no estudo.

## 3. Componentes do SPARC-Net

A Figura 3 mostra o fluxo do SPARC-Net, da entrada à previsão final.

![Diagrama do SPARC-Net](figures/diagrama_sparcnet.png)

*Figura 3. SARIMA pooled, resíduos prequenciais, termo sazonal, CNN sobre o resíduo restante e composição da previsão.*

**Base.** Na validação, o corte fica no fim do treino (70% da série). No teste, passa ao fim da validação (85%), e a base, a CNN e os pesos são reajustados. Para gerar os resíduos, o SARIMA *pooled* é ajustado uma vez na metade inicial do trecho anterior ao corte e, depois, prevê um passo de cada vez com os parâmetros congelados. Como essas previsões são feitas antes de se conhecer o valor previsto, seus resíduos são prequenciais.

**Entrada da CNN.** A rede recebe 3L + 1 canais:

| Canais | Conteúdo |
|---|---|
| L | mapas do resíduo restante, divididos pelo desvio do treino |
| L | máscaras de validade temporal |
| L | máscaras de valor observado ou preenchido |
| 1 | máscara de terra |

A perda considera apenas os alvos observados em terra.

**Busca de hiperparâmetros da CNN.**

| Hiperparâmetro | Valores |
|---|---|
| Janela L | 6 ou 12 |
| Núcleo k | 3, 5 ou 7 |
| Camadas ocultas | 1 a 4, com ou sem dilatação |
| Canais ocultos | 8 a 64 |
| Taxa de aprendizado | 10⁻⁴ a 3×10⁻³ (escala log) |
| Decaimento de pesos | 10⁻⁶ a 10⁻² (escala log) |

As combinações que não cabem no menor recorte são descartadas.

**Treino e pesos.** Os resíduos anteriores ao corte são divididos em ordem de tempo, com 40% para treino, 30% para parada antecipada e 30% para calibrar os pesos $`a_s`$ e $`a_c`$. Em caso de empate entre pesos, prevalece o menor. No treino e na parada, o termo sazonal de cada data usa só datas anteriores e vale zero quando não há data anterior. A última camada começa zerada, e a correção permanece nula quando nenhuma época supera o preditor nulo. Por isso, no trecho de calibração, o SPARC-Net não fica pior que a ablação sazonal. Fora desse trecho a garantia deixa de valer, e cabe ao teste decidir.

**Ablação 1×1.** Todas as convoluções, inclusive a de saída, são 1×1, de modo que a rede deixa de ver os vizinhos. A busca é a mesma do SPARC-Net, sem o tamanho do núcleo.

## 4. Ordens e hiperparâmetros

A família ARIMA (SARIMA, ARIMA e STARIMA) dispensa busca separada, porque a ordem é escolhida dentro de cada ajuste, só com os dados desse ajuste. A diferenciação `d` é escolhida pelo teste KPSS, e a sazonal `D`, pela força sazonal, por votação em até 128 séries. As demais ordens saem da busca em escada [Hyndman and Khandakar 2008], com o AICc somado sobre todos os pixels da região e tetos p, q ≤ 3 e P, Q ≤ 1.

Nos demais modelos, os hiperparâmetros são selecionados pelo Optuna [Akiba et al. 2019], com amostrador TPE, em até 30 tentativas por modelo, cada uma em até 32 pixels sorteados por região. Cada tentativa é ajustada no treino e avaliada na validação, sem acesso ao teste. Como o erro de validação fica otimista pela seleção, as conclusões virão apenas do teste. A influência desses limites será examinada por análise de sensibilidade.

## 5. Modelos comparados

| Papel | Modelos |
|---|---|
| Método proposto | SPARC-Net ($`P`$) |
| Ablações | SPARC-Net sem a CNN, com $`a_c=0`$ ($`S`$), que equivale ao SARIMA *pooled* com termo sazonal, e SPARC-Net 1×1 ($`A`$) |
| Base | SARIMA *pooled* sem correção |
| Referências estatísticas | naive sazonal, ARIMA *pooled* e STARIMA *pooled* |
| Referências diretas, sem base estatística | LightGBM [Ke et al. 2017], LSTM [Hochreiter and Schmidhuber 1997], DLinear [Zeng et al. 2023] e CNN linear |
| Referências espaço-temporais | Earthformer [Gao et al. 2022] e CorrDiff adaptado [Mardani et al. 2025], com U-Net seguida de difusão no resíduo |
| Auxiliares, fora dos ranks | persistência e U-Net |

A CNN linear não consta da Tabela 2 do artigo. Earthformer e CorrDiff entram nos ranks se, na validação, o MASE da melhor tentativa não ultrapassar 1,10 vez o da persistência nos mesmos pixels. Os modelos que excederem esse limite continuarão nas tabelas, mas fora dos ranks.

As comparações abaixo são descritivas, sem ajuste por múltiplos testes:

| Comparação | O que mostra |
|---|---|
| SARIMA com e sem termo sazonal | efeito da correção sazonal |
| SARIMA × ARIMA | efeito da parte sazonal da base |
| STARIMA × ARIMA | efeito dos vizinhos na base (os dois também diferem no intercepto) |
| SPARC-Net × cada referência | posição do método, inclusive frente à CNN linear |

## 6. Métricas

**MASE.** Para cada pixel e cada modelo $`K`$ (aqui, qualquer modelo), a escala q e o MASE são

```math
q = \frac{1}{\lvert\mathcal{E}\rvert} \sum_{v\in\mathcal{E}} \left\lvert y_v - y_{v-1} \right\rvert,
\qquad
\mathrm{MASE}_K = \frac{1}{\lvert\mathcal{O}\rvert\, q} \sum_{t\in\mathcal{O}} \left\lvert y_{t+1} - \widehat{y}^{K}_{t+1\mid t} \right\rvert,
```

em que $`\mathcal{E}`$ reúne os pares consecutivos observados do ajuste (no mínimo 12) e $`\mathcal{O}`$ as datas com alvo observado comum aos modelos comparados (no mínimo 4). Nos modelos com sementes, usa-se a média das três sementes por pixel. MASE igual a 1 indica erro igual à variação média entre datas vizinhas do ajuste, o que não equivale a empatar com a persistência no teste. Esse empate é medido pela melhora frente à persistência (tabela abaixo).

| Métrica | Por que usar |
|---|---|
| MASE [Hyndman and Koehler 2006] | é escalonado e permite juntar NDVI, temperatura e retroespalhamento |
| MAE | mostra o mesmo erro na unidade do produto |
| Cobertura e falhas | um erro menor obtido sobre menos alvos não estabelece vantagem |
| Custo (tempo de busca, ajuste e previsão) | responde se o ganho compensa |
| Melhora frente à persistência (1 − MAE/MAE da persistência) | zero indica empate com repetir o último valor, e valores positivos indicam erro menor |
| Ranks médios do MASE [Demšar 2006] | ordenam os modelos entre produtos, de forma descritiva |

Para auditoria, ficam registrados partições, máscaras, datas, hiperparâmetros, sementes, previsões, falhas, custos e ambiente.

## 7. Testes estatísticos

**Bootstrap em blocos.** O ganho $`G_{PK} = 1 - \overline{\mathrm{MASE}}_P / \overline{\mathrm{MASE}}_K`$ é positivo quando o SPARC-Net erra menos que a ablação $`K`$. O intervalo de confiança de 95% de $`G_{PK}`$ vem de um *bootstrap* em blocos [Künsch 1989] com bloco de tamanho $`b = \max(2, \lceil n_{\mathrm{val}}^{1/3} \rceil)`$, em que $`n_{\mathrm{val}}`$ é o número de datas de validação da região. O tamanho é fixado antes do teste, e os blocos são os mesmos para todos os modelos comparados.

**Troca de sinais.** Para cada centro $`c`$, $`D_c`$ é a diferença de MASE entre os dois modelos. O valor $`p`$ [Canay et al. 2017] é a fração das trocas de sinal cuja média é tão extrema quanto a observada:

```math
p = \frac{1}{2^n} \sum_{\varepsilon\in\lbrace -1,+1\rbrace^n} \mathbf{1}\!\left[\, \left\lvert \tfrac{1}{n}\textstyle\sum_{c} \varepsilon_c D_c \right\rvert \ge \left\lvert \tfrac{1}{n}\textstyle\sum_{c} D_c \right\rvert \,\right]
```

Recortes sobrepostos contam como um só grupo. Com 14 centros, o menor $`p`$ possível é 2/16.384, mas com 3 grupos ele sobe para 0,25, e o teste não rejeita a 0,05 com dado algum. Por isso, o OISST, com um grupo por regime, é tratado como exploratório. A simetria das diferenças, que o teste supõe, será verificada na validação.

**Regra de decisão.** Cada contraste tem três desfechos possíveis.

| Desfecho | Condição |
|---|---|
| SPARC-Net melhor | todo o IC de $`G_{PK}`$ acima de zero e $`p`$ ajustado por Holm menor que 0,05 |
| SPARC-Net pior | todo o IC de $`G_{PK}`$ abaixo de zero e $`p`$ ajustado menor que 0,05 |
| Inconclusivo | qualquer outro caso, inclusive IC que contém zero |

Um desfecho só é declarado quando todos os contrastes foram calculados, o plano foi congelado antes do teste e há ao menos dois grupos espaciais. O protocolo não exige ganho mínimo; $`G_{PK}`$ e seu IC são relatados qualquer que seja o desfecho.

**Origem da regra.** A regra combina convenções da literatura com uma escolha própria deste protocolo. Os três desfechos vêm da formulação de Jones e Tukey [2000], em que o teste conclui pelo sinal da diferença, em um sentido ou no outro, ou se abstém de concluir. Relatar o tamanho do efeito junto do $`p`$ segue a recomendação de Arcuri e Briand [2011] para comparações de algoritmos em engenharia de software e a declaração da ASA de que o $`p`$ não mede o tamanho nem a importância de um efeito [Wasserstein and Lazar 2016]. O nível de 0,05, o IC de 95% e o ajuste de Holm [Holm 1979] para os 18 contrastes são convenções usuais. A escolha própria do protocolo está em exigir que dois procedimentos de natureza diferente concordem. O teste de troca de sinais [Canay et al. 2017] supõe apenas a simetria das diferenças entre centros, e o *bootstrap* em blocos [Künsch 1989] preserva a dependência temporal. Com poucos centros, os dois podem discordar, e exigir a concordância torna a regra mais conservadora.

## 8. STARIMA e variante linear

**STARIMA.** O STARIMA [Pfeifer and Deutsch 1980] é um ARIMA que também considera os vizinhos. Para o vetor $`\mathbf{z}_t`$ dos pixels da região, depois de $`d`$ diferenças,

```math
\mathbf{z}_t = \sum_{k=1}^{p} \left(\phi_{k0}\mathbf{I} + \phi_{k1}\mathbf{W}\right) \mathbf{z}_{t-k} + \sum_{k=1}^{q} \left(\theta_{k0}\mathbf{I} + \theta_{k1}\mathbf{W}\right) \boldsymbol{\varepsilon}_{t-k} + \boldsymbol{\varepsilon}_t ,
```

em que $`\mathbf{W}`$ faz a média dos vizinhos de torre válidos (cima, baixo, esquerda e direita). Sem vizinho válido, o pixel usa o próprio valor. As ordens espaciais valem 0 ou 1, uma para a parte AR ($`\phi_{k1}`$) e outra para a MA ($`\theta_{k1}`$), e, quando valem 0, esses coeficientes são nulos. O modelo não tem intercepto. Com $`d=0`$, cada pixel é centrado na média do próprio treino. Os parâmetros são comuns à região e estimados por soma condicional de quadrados, com estacionariedade e invertibilidade impostas.

Em relação à formulação original, a ordem vem da busca em escada pelo AICc, no lugar da análise das autocorrelações espaço-temporais, e as ordens espaciais são as mesmas em todas as defasagens.

**CNN linear.** É o SPARC-Net reduzido à camada de saída, sem camadas ocultas nem ativação, e serve para separar o ganho de ver os vizinhos do ganho de aprender com eles uma relação não linear. Tem busca própria e é exploratória.

## Referências

Esta lista traz só as obras não citadas no artigo. As demais constam das referências do artigo.

Akiba, T., Sano, S., Yanase, T., Ohta, T., and Koyama, M. (2019). Optuna: A next-generation hyperparameter optimization framework. In Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining, pages 2623–2631.

Arcuri, A. and Briand, L. (2011). A practical guide for using statistical tests to assess randomized algorithms in software engineering. In Proceedings of the 33rd International Conference on Software Engineering (ICSE), pages 1–10. ACM.

IBGE (2026). Biomas e sistema costeiro-marinho do Brasil. https://www.ibge.gov.br/geociencias/informacoes-ambientais/vegetacao/15842-biomas.html. Acesso em: 19 out. 2026.

INPE (2026). CBERS/WFI: Level-4-SR, Data Cube. https://data.inpe.br/bdc/stac/v1/collections/CBERS-WFI-8D-1. Acesso em: 19 out. 2026.

MapBiomas (2026). Metodologia MapBiomas: visão geral. https://brasil.mapbiomas.org/iniciativas-e-produtos/metodologia-mapbiomas/visao-geral/. Acesso em: 19 out. 2026.

NOAA/NCEI (2026). Optimum Interpolation Sea Surface Temperature (OISST) v2.1. https://www.ncei.noaa.gov/products/optimum-interpolation-sst. Acesso em: 19 out. 2026.

NOAA/NESDIS (2026). Advanced Baseline Imager (ABI). https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/advanced-baseline-imager-abi. Acesso em: 19 out. 2026.

Savitzky, A. and Golay, M. J. E. (1964). Smoothing and differentiation of data by simplified least squares procedures. Analytical Chemistry, 36(8):1627–1639.

Wasserstein, R. L. and Lazar, N. A. (2016). The ASA's statement on p-values: Context, process, and purpose. The American Statistician, 70(2):129–133.

