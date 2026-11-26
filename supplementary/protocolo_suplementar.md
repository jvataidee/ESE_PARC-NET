# Materiais complementares: detalhes do protocolo

Complemento do artigo "Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de
imagens de satélite". Reúne detalhes retirados do corpo do artigo para respeitar o limite de 6 páginas. O conteúdo
vem do protocolo do artigo e da configuração do estudo. Nada aqui acrescenta resultado.

## S1. Alvos, produtos e períodos

Estão previstos até 155 cubos: 140 terrestres (dez alvos por centro), seis recortes GOES-16 na Amazônia e no
Cerrado (três por regime) e nove OISST no Atlântico (três por regime). Nos produtos terrestres, cada ponto vira
uma região de 1,3 km (Sentinel-1 e Sentinel-2) a 32 km (LST do MODIS) de lado, conforme o produto, e o centro da
janela fica até um pixel a sudoeste do ponto.

Alvos terrestres por centro (dez):

1. NDVI do Landsat 8 e 9 (Coleção 2, nível 2).
2. NDVI de Sentinel-2.
3. NDVI de CBERS.
4. NDVI de Amazônia-1.
5. NDVI de MODIS.
6. LST do MODIS (1 km, Terra, sem valor sob nuvem: cerca de um quinto das posições fica sem valor por construção).
7. GPP do MODIS.
8. LAI do MODIS.
9. Retroespalhamento γ⁰ VH do Sentinel-1 RTC.
10. Razão VH/VV do Sentinel-1 RTC, em decibéis: 10 log10(VH/VV).

Os períodos mensais vão do início de cada produto até outubro de 2026:

| Início | Produtos |
|---|---|
| março de 2000 | NDVI do MODIS |
| novembro de 2014 | Sentinel-1 |
| julho de 2015 | Sentinel-2 |
| janeiro de 2019 | LST e LAI |
| janeiro de 2020 | Landsat e CBERS |
| janeiro de 2021 | GPP |
| abril de 2024 | Amazônia-1 |

GOES-16 cobre de janeiro a março de 2023, e OISST, de 2015 a 2024.

## S2. Preparo e métricas sobre alvos observados

Nos produtos terrestres, o preparo forma uma grade mensal. O valor de cada mês, por pixel, é o quantil 0,25 das
observações que o controle de qualidade (QA) do produto aprovou, com até oito cenas por mês (as de menor fração
reprovada pela QA). O quantil baixo descarta o resto de sombra e bruma que a QA deixa passar. Como ele desce quando
o número de cenas cresce, o valor do mês depende em parte da contagem de cenas limpas, o que é tratado como ameaça
de construto. Cada mês usa só as próprias cenas, de modo que a composição é causal.

O mês sem observação limpa repete o último mês observado (LOCF), sem acesso a valores futuros. A entrada dos
modelos passa ainda por uma suavização de Savitzky-Golay causal, com janela de cinco meses e polinômio de grau 2.
Não há transformação do alvo, filtro de cena, dilatação da máscara nem filtro de *speckle* do projeto. O
Sentinel-1 e a banda vermelha do Sentinel-2 passam de 10 para 20 m por uma média ponderada (filtro triangular
4 × 4), que já reduz o *speckle* (ENL de 6,5 para 15 numa medição em oito cenas do Sentinel-1). GOES-16 e OISST
não têm grade mensal nem suavização e seguem a cadência do próprio produto.

As métricas usam só a observação limpa, na escala original, sem imputação nem suavização. Posições sem observação
limpa não são avaliadas. Nenhum limite de qualidade por região é declarado, e todas as regiões e imagens entram.

## S3. Definição do SPARC-Net

O SPARC-Net (*Seasonal Pooled ARIMA Residual Correction Network*) prevê, no pixel p e no passo t + 1,

    ŷ(p, t+1) = b(p, t+1) + a_s · s(p, t+1) + a_c · c(p, t+1)

- **Base:** b é a previsão de um passo do SARIMA *pooled*, com parâmetros compartilhados na região e estado
  por pixel. O resíduo r = y − b é prequencial, porque cada previsão da base é feita antes de o alvo ser visto.
- **Termo sazonal:** s(p, t) = r(p, t − m) quando esse resíduo foi observado, e 0 caso contrário. O período m
  sai do passo da grade temporal (12 na grade mensal).
- **Resíduo restante:** u = r − a_s · s.
- **Correção da CNN:** c é a previsão da CNN a partir de L mapas anteriores de u e das máscaras de observação,
  com L ∈ {6, 12} escolhido na seleção interna.
- **Pesos:** a_s e a_c vêm de {0; 0,25; 0,5; 1}. Cada um é escolhido por região, pelo menor MASE médio nas
  origens de calibração anteriores ao corte, e o empate favorece o menor peso.
  - O a_s do trecho avaliado é o da ablação SARIMA *pooled* com correção sazonal (mesma partição, mesmas origens
    e mesma regra), e o mesmo a_s entra na calibração de a_c. Por isso, com a_c = 0, a previsão é exatamente a
    dessa ablação, tanto na calibração quanto no trecho avaliado.
  - Nas janelas de treino e de parada da CNN, o peso sazonal de cada origem t é escolhido só com as origens
    anteriores a t (0 sem origem anterior). Assim, o peso que gera o resíduo de uma janela nunca vê o alvo dela.
- **Quando cada correção pode ajudar:**
  - o termo sazonal, quando o resíduo da base conserva correlação positiva no atraso m (em erro quadrático, o
    peso ótimo é a autocorrelação do resíduo nesse atraso);
  - a CNN, quando os vizinhos informam o resíduo restante além do próprio pixel.
- **Garantia e limite:** a camada de saída da CNN começa com pesos zero. Se nenhuma época supera o preditor nulo
  no bloco de parada, a correção fica nula e a escolha volta a a_c = 0. A garantia de não piorar a ablação vale
  só nas origens de calibração, e fora delas o ganho é empírico.
- **Ablação espacial:** é a mesma rede com núcleo 1 × 1 em todas as convoluções, inclusive a de saída. Base,
  termo sazonal, a_s, partições, origens, máscaras, épocas e sementes são os do SPARC-Net. A busca de
  hiperparâmetros é própria, com o mesmo orçamento e o mesmo espaço, sem o tamanho do núcleo. Como a rede 1 × 1
  também tem menos parâmetros, o contraste não isola só a vizinhança.

## S4. Seleção de ordens e busca de hiperparâmetros

- A ordem (p, d, q)(P, D, Q) do SARIMA e do ARIMA *pooled* sai de cada ajuste, só com os dados dele, pela busca em
  escada de Hyndman e Khandakar (2008) com AICc calculado no pool:
  - d é escolhido por votação de KPSS e D por votação da força sazonal, em até 128 séries;
  - os tetos são p, q ≤ 3 e P, Q ≤ 1.
  Por isso, essa família não passa pela busca de hiperparâmetros.
- Nos demais braços, Optuna/TPE realiza até 30 tentativas, com até 32 pixels sorteados por região, avaliadas no
  trecho final (30 %) do ajuste, antes do corte. A influência desses limites é examinada por sensibilidade.
- Após o diagnóstico, os modelos são reajustados nos 85 % iniciais com as configurações escolhidas, mantendo os
  15 % finais reservados. Durante o teste, somente históricos e estados são atualizados.
- Os preditores diretos usam as 12 últimas observações. A CNN usa janelas de resíduos prequenciais para treino,
  parada e calibração.

## S5. Bootstrap em blocos

A dependência temporal é tratada por *bootstrap* em blocos (Künsch, 1989), com L = max(2, ⌈n_val^(1/3)⌉), em que
n_val é o número de origens do bloco de validação de cada região. Os blocos são contados no eixo de datas da
própria região. O comprimento e o uso dos centros como grupos são fixados antes do teste e avaliados por
sensibilidade, com blocos idênticos nos modelos pareados.

## S6. Medidas adicionais e registro para auditoria

Além do MASE, são medidos o MAE, o ganho em relação à persistência, as falhas e os tempos de seleção, ajuste e
inferência de cada braço. Partições, máscaras, origens, hiperparâmetros, sementes (42, 52 e 62), previsões, falhas,
custos e ambiente são registrados para auditoria.

## S7. Modelos comparados e contrastes

| Papel | Braços |
|---|---|
| Método | SPARC-Net |
| Ablações | SARIMA *pooled* com correção sazonal (SPARC-Net com a_c = 0); SARIMA *pooled*; SPARC-Net com convoluções 1 × 1 |
| Referências | naive sazonal; ARIMA *pooled* (a mesma base sem a parte sazonal); LightGBM, LSTM e DLinear (preditores diretos, 12 observações) |
| Literatura | Earthformer; CorrDiff adaptado (U-Net seguida de difusão no resíduo) |
| Auxiliares, fora dos ranks | persistência; U-Net (primeiro estágio do CorrDiff) |

Earthformer e CorrDiff entram nos ranks se, na seleção interna, o MASE não passar de 1,10 vez o da persistência.

Os contrastes confirmatórios são dois, nos dez produtos terrestres, o que forma uma família de 20 testes com Holm:

- **QP1:** SPARC-Net × SARIMA *pooled* com correção sazonal (efeito da CNN);
- **QP2:** SPARC-Net × SPARC-Net com convoluções 1 × 1 (efeito da vizinhança).

São descritivos, sem ajuste de multiplicidade:
- o efeito da correção sazonal (ablação sazonal × SARIMA *pooled*);
- o efeito da parte sazonal da base (SARIMA *pooled* × ARIMA *pooled*);
- as comparações do SPARC-Net com cada referência.

GOES-16 e OISST são exploratórios. As referências originais de cada modelo estão no arquivo `references.bib` do
artigo.

## S8. Definição formal do MASE

No pixel p da região r, seja A(r,p) o conjunto de pares válidos do ajuste usados na escala e O(r,p) o conjunto
de origens com alvos observados comuns aos modelos. A escala e o MASE são:

    s(r,p)    = (1 / |A(r,p)|) · Σ_{u ∈ A(r,p)} | y_u − y_{u−1} |

    MASE(r,p) = (1 / ( |O(r,p)| · s(r,p) )) · Σ_{t ∈ O(r,p)} | y_{t+1} − ŷ_{t+1|t} |

A escala é calculada somente no ajuste, com pelo menos 12 pares válidos e quatro alvos comuns por contraste.
Exclusões, escalas nulas e cobertura são documentadas, pois o erro isolado não informa quantos alvos foram
previstos.

## S9. Teste de troca de sinais

Para cada contraste, a diferença de MASE entre os dois braços é calculada em cada centro, como média das
diferenças dentro de um grupo espacial quando os recortes se sobrepõem. O valor *p* bilateral é a fração dos 2^n
padrões de sinais cuja média absoluta é pelo menos a observada. Com os 14 centros, há 16 384 padrões e o menor *p*
possível é 2/16 384. A hipótese de simetria das diferenças sob a nula será verificada nos resíduos da validação. Com
poucos grupos, o teste não consegue rejeitar (o menor *p* é 0,25 com três grupos), e por isso os cenários de OISST,
com um grupo espacial por regime, são exploratórios.
