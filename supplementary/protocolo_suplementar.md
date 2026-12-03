# Materiais complementares do protocolo

Este material reúne detalhes do protocolo que não couberam no artigo *Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite* e segue a mesma notação. O estudo ainda não tem resultados, e as seções a seguir descrevem o que está planejado.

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

A escolha também é retrospectiva. Os mapas e alertas de 2019 a 2024 são posteriores ao início de várias séries e, em alguns produtos, contemporâneos dos trechos de validação e teste. Nenhum modelo recebe essa informação, mas a amostra reúne locais escolhidos depois dos fatos, e as conclusões valem para esses contextos e recortes, e não para a Amazônia como um todo. A distância mínima de 20 km também não impede que recortes de até 32 km se sobreponham, e por isso recortes sobrepostos formam um só grupo na análise (Seção 7). Nos centros escolhidos, a menor distância entre dois pontos é de cerca de 102 km, maior que o maior recorte, e os 14 centros formam 14 grupos em todos os produtos terrestres.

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

Cada mês usa até oito cenas, escolhidas entre as menos cobertas pela máscara de nuvem, que faz o controle de qualidade de cada produto. Um mês só usa cenas do próprio mês, e o seu valor só existe depois que ele termina. O valor mensal é o quantil de 25% das observações aprovadas, a mesma estatística em todos os produtos. Ele foi escolhido para não depender de uma única cena, como o máximo. O seu efeito sobre a sombra e a bruma que a máscara deixa passar depende do produto e do sensor e será medido pelo script de auditoria do projeto, com dados anteriores ao teste. No LST e no Sentinel-1 não há motivo físico para o quantil baixo, porque a LST não tem valor sob nuvem e o radar não é afetado por ela, e a escolha segue só a uniformidade entre os produtos. O quantil de n cenas também desce quando n cresce, e o valor do mês depende em parte do número de cenas limpas. O artigo registra essa dependência como ameaça de construto, e o mesmo script a mede.

A entrada é suavizada por um filtro de Savitzky-Golay causal [Savitzky and Golay 1964], com janela de cinco meses e polinômio de grau 2, que usa só o mês corrente e os anteriores. GOES-16 e OISST não passam por agregação mensal nem por suavização.

O Sentinel-1 e a banda vermelha do Sentinel-2 passam de 10 para 20 m por média ponderada, com filtro triangular 4×4. No Sentinel-1, essa reamostragem já reduz o *speckle*: o número equivalente de *looks*, medido em oito cenas, sobe de 6,5 para 15.

O preparo não inclui transformação do alvo, filtro de cena, dilatação da máscara nem filtro de *speckle* próprio. Também não há limite de qualidade por região, e todas as regiões entram no estudo.

## 3. Componentes do SPARC-Net

A Figura 3 mostra o fluxo do SPARC-Net, da entrada à previsão final.

![Diagrama do SPARC-Net](figures/diagrama_sparcnet.png)

*Figura 3. SARIMA pooled, resíduos prequenciais, termo sazonal, CNN sobre o resíduo restante e composição da previsão.*

**Base.** Na validação, o corte fica no fim do treino (70% da série). No teste, passa ao fim da validação (85%), e a base, a CNN e os pesos são reajustados. Para gerar os resíduos, o SARIMA *pooled* é ajustado uma vez na metade inicial do trecho anterior ao corte e, depois, prevê um passo de cada vez com os parâmetros congelados. Como essas previsões são feitas antes de se conhecer o valor previsto, seus resíduos são prequenciais.

**Entrada, resíduo e alvo.** A série preparada $`x_t`$ (com LOCF e suavização) é a entrada de todos os modelos, e a observação limpa $`y_t`$ é o alvo de todas as métricas. A base é ajustada em $`x`$, e o resíduo $`e_t = x_t - \widehat{x}^{B}_{t\mid t-1}`$ também é calculado sobre $`x`$. A perda da CNN só usa as posições em que $`x_t`$ veio de uma observação, e não de LOCF, mas o valor dessas posições ainda é o suavizado. A calibração dos pesos e a avaliação comparam a previsão com $`y_{t+1}`$. Sem transformação de escala, as duas séries têm a mesma unidade, o que não as torna iguais.

**Período sazonal.** O termo sazonal usa $`m = 12`$ nos produtos mensais, $`m = 16`$ no GOES-16 (ciclo diário em passos de 90 minutos) e $`m = 365`$ no OISST (ciclo anual em passos diários).

**Entrada da CNN.** A rede recebe 3L + 1 canais:

| Canais | Conteúdo |
|---|---|
| L | mapas do resíduo restante, divididos pela raiz do valor quadrático médio dos resíduos de treino (ou por 1, se ela for nula) |
| L | máscaras de validade temporal |
| L | máscaras de valor observado ou preenchido |
| 1 | máscara de domínio, com os pixels que têm valor no recorte (no OISST, o mar) |

A perda é o erro quadrático médio sobre os alvos observados do domínio.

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

**Treino e pesos.** As janelas de resíduo anteriores ao corte são divididas em ordem de tempo, com 40% para treino, 30% para parada antecipada e 30% para calibrar os pesos $`a_s`$ e $`a_c`$, e a parada e a calibração têm ao menos três janelas cada. As primeiras $`\max(L, m)`$ posições só servem de entrada, de modo que as duas janelas da busca ($`L`$ = 6 ou 12) usam a mesma partição. Em caso de empate entre pesos, prevalece o menor. No treino e na parada, o termo sazonal de cada data usa só datas anteriores e vale zero quando não há data anterior. A última camada começa zerada, e a correção permanece nula quando nenhuma época supera o preditor nulo. O SPARC-Net e a ablação sem a CNN usam o mesmo $`a_s`$, e com $`a_c = 0`$ a previsão do SPARC-Net é exatamente a da ablação. Por isso, no trecho de calibração, o SPARC-Net não fica pior que essa ablação. Fora desse trecho a garantia deixa de valer, e cabe ao teste decidir. A distribuição de $`a_s`$ e $`a_c`$ entre regiões, incluída a fração de regiões com $`a_c = 0`$, será relatada por produto e semente. Como $`a_c`$ é escolhido na calibração, uma análise restrita às regiões com a CNN ativa seria apenas exploratória.

A tabela abaixo dá o número de janelas mensais de cada trecho, pelas regras de corte acima, com as séries completas até outubro de 2026. O GPP, a série mais curta, ainda tem cinco janelas de treino na validação e oito no teste, cada uma com o mapa inteiro da região.

| Produto | Meses | Treino, parada e calibração (validação) | Treino, parada e calibração (teste) |
|---|---|---|---|
| GPP | 70 | 5, 4 e 4 | 8, 5 e 5 |
| Landsat e CBERS | 82 | 7, 5 e 5 | 9, 7 e 7 |
| LST e LAI | 94 | 9, 6 e 6 | 12, 8 e 8 |
| Sentinel-2 | 136 | 14, 11 e 11 | 18, 14 e 14 |
| Sentinel-1 (VH e VH/VV) | 144 | 16, 11 e 11 | 19, 15 e 15 |
| NDVI MODIS | 320 | 40, 30 e 30 | 50, 37 e 37 |

**Ablação 1×1.** Todas as convoluções, inclusive a de saída, são 1×1, de modo que a rede deixa de ver os vizinhos. A busca é a mesma do SPARC-Net, sem o tamanho do núcleo. Como a rede 1×1 também tem menos parâmetros, a QP2 compara as duas arquiteturas e não isola o efeito da vizinhança.

## 4. Ordens e hiperparâmetros

A família ARIMA (SARIMA, ARIMA e STARIMA) dispensa busca separada, porque a ordem é escolhida dentro de cada ajuste, só com os dados desse ajuste. A diferenciação `d` é escolhida pelo teste KPSS, e a sazonal `D`, pela força sazonal, por votação em até 128 séries. As demais ordens saem da busca em escada [Hyndman and Khandakar 2008], com tetos p, q ≤ 3 e P, Q ≤ 1.

**Estimador *pooled*.** Na região $`r`$, os coeficientes $`\theta_r`$ (AR, MA, sazonais e um intercepto) são comuns a todos os pixels, e cada pixel guarda o próprio estado, isto é, suas defasagens e resíduos passados. Os coeficientes minimizam a soma condicional de quadrados nos pixels de ajuste,

```math
\widehat{\theta}_r = \arg\min_{\theta} \sum_{i \in \mathcal{P}_r} \sum_{t \in \mathcal{T}_i} \left( x_{i,t} - \widehat{x}_{i,t\mid t-1}(\theta) \right)^2 ,
```

em que $`\mathcal{P}_r`$ é uma grade regular com um pixel a cada quatro (passo 2 nas linhas e nas colunas) e $`\mathcal{T}_i`$ reúne as datas observadas do pixel $`i`$ depois das defasagens iniciais, no mesmo suporte para todos os candidatos. A previsão cobre todos os pixels da região. A ordem é a de menor AICc regional, um só para a região,

```math
\mathrm{AICc} = n \ln\!\left(\frac{\mathrm{SQ}}{n}\right) + 2k + \frac{2k(k+1)}{n-k-1},
```

em que SQ é a soma de quadrados acima, $`n`$ o número de parcelas dessa soma e $`k = p + q + P + Q + 1`$. Essa é a verossimilhança gaussiana condicional do conjunto, que trata os resíduos dos pixels como independentes. O AICc serve, portanto, para ordenar candidatos no mesmo suporte, e não como medida absoluta de ajuste.

Nos demais modelos, os hiperparâmetros são selecionados pelo Optuna [Akiba et al. 2019], com amostrador TPE, em até 30 tentativas por modelo, cada uma em até 32 pixels sorteados por região. Cada tentativa é ajustada no treino e avaliada na validação, sem acesso ao teste. Como o erro de validação fica otimista pela seleção, as conclusões virão apenas do teste.

## 5. Modelos comparados

| Papel | Modelos |
|---|---|
| Método proposto | SPARC-Net ($`P`$) |
| Ablações | SPARC-Net sem a CNN, com $`a_c=0`$ ($`S`$), que equivale ao SARIMA *pooled* com termo sazonal, e SPARC-Net 1×1 ($`A`$) |
| Base | SARIMA *pooled* sem correção |
| Referências estatísticas | naive sazonal, ARIMA *pooled* e STARIMA *pooled* |
| Variante exploratória | SPARC-Net só com a convolução de saída (CNN linear) |
| Referências diretas, sem base estatística | LightGBM [Ke et al. 2017], LSTM [Hochreiter and Schmidhuber 1997] e DLinear [Zeng et al. 2023] |
| Referências espaço-temporais | Earthformer [Gao et al. 2022] e CorrDiff adaptado [Mardani et al. 2025], com U-Net seguida de difusão no resíduo |
| Auxiliares, fora dos ranks | persistência e U-Net |

São 13 modelos comparados, os da Tabela 2 do artigo, e dois auxiliares. Earthformer e CorrDiff entram nos ranks se, na validação, o MASE da melhor tentativa não ultrapassar 1,10 vez o da persistência nos mesmos pixels. O filtro vale só para eles porque são os únicos modelos de mapa sem base estatística, feitos para conjuntos grandes, que podem não aprender a tarefa com poucas janelas mensais. Os modelos que excederem o limite continuarão nas tabelas e nos contrastes descritivos, fora dos ranks, e os ranks também serão calculados sem o filtro, como sensibilidade. Uma falha técnica (cubo sem previsão válida) é relatada à parte do não cumprimento desse critério. Os dois modelos foram adaptados à previsão de um passo, e seus resultados não reproduzem os dos artigos originais, cujas tarefas são outras.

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

em que $`\mathcal{E}`$ reúne os pares consecutivos observados do ajuste (no mínimo 12) e $`\mathcal{O}`$ as datas com alvo observado comum aos modelos comparados (no mínimo 4). Nos modelos com sementes, usa-se a média das três sementes por pixel. O pixel com menos de 12 pares fica fora da avaliação de todos os modelos, e uma escala nula, que só ocorre em série constante, é trocada por 10⁻⁸, como no MASE usual. O suporte principal de cada contraste é o do par comparado, e o suporte comum a todos os modelos entra como sensibilidade. Previsão ausente reduz a cobertura e nunca conta como erro zero, e o cubo sem nenhuma previsão válida conta como falha. MASE igual a 1 indica erro igual à variação média entre datas vizinhas do ajuste, o que não equivale a empatar com a persistência no teste. Esse empate é medido pela melhora frente à persistência (tabela abaixo).

| Métrica | Por que usar |
|---|---|
| MASE [Hyndman and Koehler 2006] | é escalonado e permite juntar NDVI, temperatura e retroespalhamento |
| MAE | mostra o mesmo erro na unidade do produto |
| Cobertura e falhas | um erro menor obtido sobre menos alvos não estabelece vantagem |
| Custo (tempo de busca, ajuste e previsão) | mostra quanto custa cada redução de erro |
| Fronteira de Pareto entre MASE e tempo | aponta, por produto, os modelos não dominados em erro e custo |
| Melhora frente à persistência (1 − MAE/MAE da persistência) | zero indica empate com repetir o último valor, e valores positivos indicam erro menor |
| Ranks médios do MASE [Demšar 2006] | ordenam os modelos entre produtos, de forma descritiva |

**Erro e custo.** Um modelo domina outro quando não é pior em MASE nem em tempo e é melhor em ao menos um dos dois. A fronteira de Pareto de cada produto reúne os modelos que nenhum outro domina, com tempo total de busca, ajuste e previsão no mesmo hardware e MASE no suporte comum. O tempo de um híbrido inclui o da sua base. Cobertura e falhas acompanham a fronteira, e ela descreve compromissos sem impor um limiar de custo. Num produto, a correção não compensa quando um modelo mais barato domina o SPARC-Net. Quando o SPARC-Net não é dominado, a escolha depende de quanto o usuário aceita pagar pelo ganho.

Para auditoria, ficam registrados o commit do código, o hash da configuração, partições, máscaras, datas, hiperparâmetros, sementes, previsões, falhas, custos e ambiente, e a configuração, os contrastes e as regras de análise são congelados antes da abertura do teste.

## 7. Testes estatísticos

**Bootstrap em blocos.** O ganho $`G_{PK} = 1 - \overline{\mathrm{MASE}}_P / \overline{\mathrm{MASE}}_K`$ é positivo quando o SPARC-Net erra menos que a ablação $`K`$. O intervalo de confiança de 95% de $`G_{PK}`$ vem de um *bootstrap* hierárquico e pareado [Künsch 1989]. Cada uma das 2.000 réplicas sorteia, com reposição, os grupos espaciais e, dentro de cada grupo, os blocos contíguos de origens, que não se sobrepõem e são os mesmos para todas as regiões do grupo e todos os modelos. O bloco tem tamanho $`b = \max(2, \lceil n_{\mathrm{val}}^{1/3} \rceil)`$, em que $`n_{\mathrm{val}}`$ é o número de datas de validação da região (3 ou 4 meses nos produtos terrestres), fixado antes do teste. Cada região pesa igual na média, e o IC vai do percentil 2,5% ao 97,5% das réplicas. Nos produtos terrestres, cada grupo tem uma só região, e o estimando, o *bootstrap* e o teste usam os mesmos pesos. Num grupo com várias regiões, como pode ocorrer no GOES-16 e no OISST, a diferença do grupo é a média das suas regiões. Os ICs são individuais por contraste, e o ajuste de Holm vale só para os $`p`$.

**Troca de sinais.** Para cada grupo espacial $`g`$, $`D_g`$ é a diferença de MASE entre os dois modelos, e $`n`$ é o número de grupos. O valor $`p`$ [Canay et al. 2017] é a fração das trocas de sinal cuja média é tão extrema quanto a observada:

```math
p = \frac{1}{2^n} \sum_{\varepsilon\in\lbrace -1,+1\rbrace^n} \mathbf{1}\!\left[\, \left\lvert \tfrac{1}{n}\textstyle\sum_{g} \varepsilon_g D_g \right\rvert \ge \left\lvert \tfrac{1}{n}\textstyle\sum_{g} D_g \right\rvert \,\right]
```

Recortes sobrepostos contam como um só grupo, e até 16 grupos os $`2^n`$ padrões de sinal são enumerados, com $`p`$ exato. O teste supõe que, sob $`H_0`$, a distribuição conjunta das diferenças não muda quando se trocam os sinais de qualquer subconjunto de grupos [Canay et al. 2017], o que pede diferenças simétricas e grupos aproximadamente independentes. A distância mínima e o agrupamento reduzem a dependência entre grupos, sem eliminá-la. A simetria e a dependência espacial serão examinadas na validação, o que não garante a validade do teste nos dados de teste.

Com $`n`$ grupos, o menor $`p`$ possível é $`2/2^n`$, ou 2/16.384 com 14 grupos. Com 3 grupos ele sobe para 0,25, e o teste não rejeita a 0,05 com dado algum. Por isso, o OISST, com um grupo por regime, é tratado como exploratório. Na família de 18 contrastes, o primeiro limiar de Holm é 0,05/18 ≈ 0,0028, e só com 10 grupos ou mais (2/1.024 ≈ 0,0020) um contraste pode passar por ele. Nos produtos terrestres, os 14 grupos (Seção 1) põem o menor $`p`$ possível, 2/16.384 ≈ 0,00012, abaixo desse limiar. O número de grupos de cada produto será relatado com o contraste.

**Regra de decisão.** Cada contraste tem três desfechos possíveis.

| Desfecho | Condição |
|---|---|
| SPARC-Net melhor | todo o IC de $`G_{PK}`$ acima de zero e $`p`$ ajustado por Holm menor que 0,05 |
| SPARC-Net pior | todo o IC de $`G_{PK}`$ abaixo de zero e $`p`$ ajustado menor que 0,05 |
| Inconclusivo | qualquer outro caso, inclusive IC que contém zero |

Um desfecho só é declarado quando todos os contrastes foram calculados, o plano foi congelado antes do teste e há ao menos dois grupos espaciais. O protocolo não exige ganho mínimo, e $`G_{PK}`$ e seu IC são relatados qualquer que seja o desfecho. Um resultado inconclusivo indica falta de evidência sobre o sinal da diferença, e não equivalência, que exigiria uma margem prática fixada antes do teste.

**Sensibilidade.** Antes do teste, ficam declaradas três análises de sensibilidade, todas descritivas e fora da família confirmatória:

- cada contraste refeito sem um grupo espacial de cada vez, para medir o peso de cada grupo
- os contrastes no suporte comum a todos os modelos, além do suporte do par
- os ranks da QP3 sem o filtro de 1,10 vez a persistência.

**Origem da regra.** A regra combina convenções da literatura com uma escolha própria deste protocolo. Os três desfechos vêm da formulação de Jones e Tukey [2000], em que o teste conclui pelo sinal da diferença, em um sentido ou no outro, ou se abstém de concluir. Relatar o tamanho do efeito junto do $`p`$ segue a recomendação de Arcuri e Briand [2011] para comparações de algoritmos em engenharia de software e a declaração da ASA de que o $`p`$ não mede o tamanho nem a importância de um efeito [Wasserstein and Lazar 2016]. O nível de 0,05, o IC de 95% e o ajuste de Holm [Holm 1979] para os 18 contrastes são convenções usuais. A escolha própria do protocolo está em exigir que dois procedimentos de natureza diferente concordem. O teste de troca de sinais [Canay et al. 2017] não depende da forma da distribuição das diferenças, mas supõe que seus sinais possam ser trocados sob $`H_0`$, e o *bootstrap* em blocos [Künsch 1989] preserva a dependência temporal. Com poucos grupos, os dois podem discordar, e exigir a concordância torna a regra mais conservadora.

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
