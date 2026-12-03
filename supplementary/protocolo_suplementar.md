# SPARC-Net — protocolo suplementar V5

**Artigo associado:** *Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite*.

**Versão:** V5, 3 de dezembro de 2026. **Natureza:** protocolo de experimento, sem resultados de eficácia.

Esta versão incorpora a revisão do parecer V4 e a conferência do código e das configurações. O artigo apresenta o desenho em até seis páginas; este suplemento especifica as operações, as decisões analíticas e seus limites. As regras abaixo descrevem a execução V5, formada pelo código de referência e pelas correções locais incluídas no pacote. Elas não devem ser atribuídas retroativamente a execuções anteriores.

## 1. Escopo, questões e versões

A QP1 avalia a disponibilização da correção adaptativa por CNN após a correção sazonal: SPARC-Net ($P$) versus SARIMA *pooled* com termo sazonal ($S$). Como a calibração pode fixar $a_c=0$, a questão avalia uma política que pode desativar a CNN. A QP2 compara $P$ com a variante de convoluções $1\times1$ ($A$), sob o mesmo orçamento de busca. Alterar o núcleo também altera a capacidade; uma diferença entre os braços não identifica isoladamente o efeito causal da vizinhança.

A família confirmatória permanece com **18 contrastes**, dois por cada um dos nove produtos terrestres. A correção sazonal isolada ($S$ versus base $B$), a variante residual linear, as referências, GOES-16 e OISST pertencem à QP3 exploratória. O objetivo de custo é caracterizar compromissos entre erro e tempo, sem impor um limiar econômico universal.

| Componente | Referência desta revisão |
|---|---|
| Fontes do artigo recebido | `Artigo_ESE_SPARC-Net_final.zip`, confrontado com `artigo_revisado.zip`; diferenças de redação incorporadas à revisão, com bibliografia e templates de origem idênticos |
| Suplemento e ativos de origem | `jvataidee/ESE_PARC-NET`, commit `53b8e9866b72993bf79303e062d1ea310a690689`; suplemento com blob `7a06786965850b661bf57dfedde46c8ad17ee344` |
| Código e configurações auditados | `jvataidee/sits-forecasting-v2`, commit `7b0980503329c2e774da59f75e6046bcb757cc75` |
| Adequações V5 | Patch e fontes revisadas em `adequacao_pipeline/` no ZIP; revisão de método 6 |
| Configuração final | Demo desativada; sementes 42, 52 e 62; HPO regional explícito; alvo `observed_clear` |

O pacote contém as correções, mas não registra sua aplicação ao repositório remoto nem uma execução integral dos modelos. O protocolo só poderá sustentar resultados V5 após integrar essas alterações, verificar os dados e congelar a configuração executada. Os identificadores e hashes completos estão no manifesto do pacote. A referência bibliográfica da V5 identifica o suplemento entregue com o artigo; não afirma que esta versão já foi depositada sob um DOI.

## 2. Dados e seleção dos centros

A Amazônia foi escolhida porque o monitoramento por satélite já orienta a fiscalização ambiental na região e porque o bioma reúne contextos de uso da terra com dinâmicas distintas. A Figura 1 mostra os locais do estudo.

![Mapa das áreas de estudo](figures/mapa_biomas.png)

*Figura 1. (a) Os 14 centros terrestres na Amazônia, por contexto de uso da terra. (b) Recortes do GOES-16 na Amazônia e no Cerrado e do OISST no Atlântico.*

As coordenadas terrestres estão em [br_biomes_points.csv](regions/br_biomes_points.csv), nas 14 linhas com `biome = amazonia`. As linhas dos outros biomas vêm de uma amostragem anterior e ficam fora deste estudo. As coordenadas do GOES-16 estão em [atmospheric_points.csv](regions/atmospheric_points.csv) e as do OISST em [ocean_points.csv](regions/ocean_points.csv).

**Escolha dos centros.** A seleção histórica é dirigida, com desempates determinados pela semente 42. O arquivo de coordenadas congelado é a referência para reproduzir os locais deste estudo. O suplemento de origem atribui o limite da Amazônia ao IBGE e as classes de cobertura à Coleção 11 do MapBiomas, em 30 m; as fontes institucionais constam ao final. Para cada contexto, o bioma é dividido em células de 0,05° (cerca de 5,5 km), e cada célula recebe a contagem dos pixels que atendem ao critério da tabela abaixo. As células são ordenadas da maior para a menor contagem, com empates desfeitos por uma ordem fixa derivada da semente. Em cada célula, o candidato é o centroide desses pixels, deslocado para o pixel da classe mais próximo, e é descartado se ficar a menos de 20 km de um centro já aceito, de qualquer contexto. Os dois primeiros candidatos aceitos tornam-se os centros do contexto. Com isso, cada centro fica onde o fenômeno é mais intenso, e não num ponto típico do bioma, o que limita a generalização dos resultados.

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

A seleção é retrospectiva: parte das séries começa antes dos anos usados para escolher os centros. Isso não equivale a alimentar o previsor com um alvo futuro, mas condiciona a amostra a características conhecidas posteriormente. As conclusões não estimam o desempenho médio em toda a Amazônia. A distância mínima de 20 km também não elimina sobreposição de recortes de 32 km nem comprova independência espacial.

Os parâmetros atuais do gerador de pontos diferem dos metadados do CSV: incluem anos de referência posteriores e um contexto adicional. Reexecutar esses valores atuais não reproduz necessariamente a seleção histórica. A V5 conserva as coordenadas e seus hashes, sem regenerá-las silenciosamente.

### 2.1. Produtos, cadências e recortes

Cada par centro–produto define um cubo, cuja região é denotada por $r$. São nove produtos nos 14 centros terrestres: **126 cubos previstos**. Os seis recortes GOES-16 e nove OISST elevam o desenho a **141 cubos previstos**. Essa contagem não certifica aquisição concluída, ausência de falhas ou elegibilidade de todos os cubos.

Os recortes da tabela vêm de `experiment.yaml` e prevalecem sobre valores genéricos de `datasets.yaml`. As datas mensais são as da receita de preparo, que podem começar depois da data inicial do catálogo.

| Produto | Intervalo configurado para modelagem | Cadência da série | Recorte | Período sazonal m |
|---|---|---|---|---:|
| Landsat NDVI | janeiro de 2020 a outubro de 2026 | mensal | 64 × 64 pixels de 30 m; lado de 1,92 km | 12 |
| Sentinel-2 NDVI | julho de 2015 a outubro de 2026 | mensal | 64 × 64 pixels de 20 m; lado de 1,28 km | 12 |
| MODIS NDVI | março de 2000 a outubro de 2026 | mensal | 64 × 64 pixels de 250 m; lado de 16 km | 12 |
| MODIS LST | janeiro de 2019 a outubro de 2026 | mensal | 32 × 32 pixels de 1 km; lado de 32 km | 12 |
| MODIS GPP | janeiro de 2021 a outubro de 2026 | mensal | 32 × 32 pixels de 500 m; lado de 16 km | 12 |
| MODIS LAI | janeiro de 2019 a outubro de 2026 | mensal | 32 × 32 pixels de 500 m; lado de 16 km | 12 |
| Sentinel-1 VH | novembro de 2014 a outubro de 2026 | mensal | 64 × 64 pixels de 20 m; lado de 1,28 km | 12 |
| Sentinel-1 VH/VV | novembro de 2014 a outubro de 2026 | mensal | 64 × 64 pixels de 20 m; lado de 1,28 km | 12 |
| CBERS WFI NDVI | janeiro de 2020 a outubro de 2026 | mensal | 64 × 64 pixels de 64 m; lado de 4,096 km | 12 |
| GOES-16 ABI C13 | 1º de janeiro a 31 de março de 2023 | varreduras selecionadas com intervalo mínimo de 90 minutos | 64 × 64 pixels de 2 km; lado de 128 km | 16 |
| OISST v2.1 SST | 1º de janeiro de 2015 a 31 de dezembro de 2024 | diária | 32 × 32 pixels de 0,25°; lado de 8° | 365 |

O código calcula o período sazonal a partir da receita e do catálogo: m = 12 nas grades mensais; m = 16 no GOES, explicitamente configurado para o ciclo diurno nominal; e m = 365 no OISST diário. Esses valores substituem o período nominal 12 presente na configuração genérica dos modelos. O ciclo de 365 passos do OISST é uma aproximação anual e não um alinhamento exato das datas de calendário em anos bissextos.

O GOES é amostrado a partir das varreduras disponíveis; o seletor exige intervalo de pelo menos 90 minutos, mas não insere automaticamente uma grade regular nos intervalos sem leitura. O OISST dispõe de uma checagem de cobertura que rejeita perdas extensas, sem exigir que todo dia esteja presente. Por isso, m é implementado como defasagem em passos. A interpretação como ciclo diário ou anual depende da conferência dos timestamps nos cubos finais. Não se infere a quantidade efetiva de passos apenas das datas configuradas.

A máscara estática entregue à CNN é denominada **máscara de domínio elegível**. Ela marca as coordenadas admitidas na região e não deve ser interpretada como uma exigência universal de superfície terrestre. No OISST, o domínio corresponde às células oceânicas válidas; valores inválidos sobre terra ou gelo ficam fora do domínio apropriado. Os arquivos de coordenadas contêm seis centros atmosféricos e nove oceânicos.

NDVI é o índice de vegetação por diferença normalizada; LST, a temperatura da superfície terrestre; GPP, a produtividade primária bruta; LAI, o índice de área foliar; e SST, a temperatura da superfície do mar. No GOES-16, o alvo é a temperatura de brilho do canal 13 do ABI (10,3 micrômetros). No Sentinel-1 RTC, os alvos são o retroespalhamento VH e a razão VH/VV em dB. Os produtos são modelados separadamente, sem fusão entre sensores.

## 3. Preparo causal, entrada e alvo observado

Seja $y_{i,t}$ a observação aprovada pelo controle de qualidade, na unidade física do produto, para o pixel $i$ e o passo $t$. Nos produtos terrestres mensais, $y_{i,t}$ é o composto mensal antes de imputação e suavização. Ele não representa uma cena bruta individual. Seja $x_{i,t}$ a série preparada para alimentar os modelos.

O preparo seleciona até oito cenas candidatas de cada mês, priorizando as com menor fração mascarada no recorte. O composto mensal é o quantil de 25% dos valores aprovados em cada pixel. A QA define quais observações entram; o quantil resume as observações admitidas. Um quantil baixo não garante eliminar sombra ou bruma: se a contaminação reduzir o valor da variável, ele pode até favorecê-la. A adequação dessa estatística depende do produto, da distribuição dos valores e da quantidade de cenas válidas. A escolha uniforme constitui uma limitação de construto, a ser examinada por análises de desenvolvimento previamente especificadas, como comparação com mediana ou média, sem escolher a receita a partir do teste.

Cada composto mensal usa as cenas recebidas durante todo o mês. O rótulo temporal armazenado na grade identifica o mês e não implica disponibilidade no seu primeiro dia. A previsão mensal considera como disponíveis apenas os compostos de meses já encerrados e prevê o passo seguinte. Essa convenção separa data de referência do composto e instante em que ele pode entrar no histórico.

Após preservar a observação sem suavização, as ausências na entrada são preenchidas pela última observação limpa do próprio pixel, por LOCF. As posições anteriores à primeira observação permanecem ausentes. Nos produtos mensais, aplica-se Savitzky–Golay causal, com janela de cinco meses e polinômio de grau dois, avaliado na extremidade final da janela. Os quatro primeiros passos de cada segmento conservam a série preenchida sem filtragem. Para um pixel cuja primeira observação é tardia, uma cópia de trabalho repete esse primeiro valor para calcular a borda do filtro; as saídas anteriores à primeira observação são restauradas como ausentes.

GOES e OISST conservam a cadência própria do produto e não recebem a composição mensal nem esse filtro Savitzky–Golay. A QA permanece específica de cada fonte: no GOES são relevantes a qualidade radiométrica e a faixa de temperatura de brilho; no OISST, a validade do campo de SST. Nuvens na temperatura de brilho são parte do sinal atmosférico e não devem ser confundidas com a máscara de nuvens usada para produtos terrestres.

Não há transformação de escala no desenho atual. Isso preserva a unidade física, mas não torna $x$ e $y$ iguais: o preenchimento e a suavização podem modificar os valores. A CNN é treinada sobre resíduos de $x$ nas posições elegíveis, enquanto a calibração dos pesos e a avaliação final usam $y$. Essa diferença define a quantidade aprendida e deve ser considerada na interpretação dos resultados.

**Controle explícito adotado na V5.** A configuração de avaliação usa `metric_mask.target: observed_clear`. Esse modo exige a observação preservada e sua QA; a ausência desses campos impede a execução, evitando que um cubo legado substitua silenciosamente $y$ pela série preparada. A configuração auditada anterior usava `observed`; portanto essa opção é uma alteração de protocolo e entra na nova identidade da execução. Os cubos finais precisam ser preparados e conferidos sob essa configuração antes do HPO e do teste.

O Sentinel-1 e a banda vermelha do Sentinel-2 são reamostrados de 10 para 20 m com filtro triangular de $4\times4$. Não se apresenta nesta versão uma medida empírica de redução de *speckle*, pois ela exigiria as cenas e o registro de medição. O desenho não aplica transformação do alvo, dilatação da máscara ou filtro específico de *speckle*. Os limiares de exclusão de cenas estão desativados; isso não desativa a QA por pixel. Ausência de filtro de qualidade por região não dispensa os critérios de elegibilidade da análise.

## 4. Base regional, estimador e seleção de ordens

### 4.1. Parâmetros compartilhados e função objetivo

Para cada região e condição experimental, os modelos ARIMA e SARIMA compartilham os coeficientes temporais e um único intercepto regional. As trajetórias históricas e as inovações são individuais por pixel. Denotando por $x_{i,t}$ a série preparada causalmente, o SARIMA pooled é

$$
\phi(B)\Phi(B^m)(1-B)^d(1-B^m)^D x_{i,t}
=c+\theta(B)\Theta(B^m)e_{i,t},
$$

com $\phi(B)=1-\sum_{j=1}^p\phi_jB^j$, $\Phi(B^m)=1-\sum_{j=1}^P\Phi_jB^{jm}$ e convenção de sinal positivo nos polinômios MA. O ARIMA corresponde à ausência dos fatores sazonais. O intercepto $c$ é comum à região; não se estimam interceptos específicos de cada pixel nesses dois modelos. As ordens de diferenciação são definidas antes da busca das demais ordens.

O ajuste minimiza a soma de quadrados condicional regional, expressa como média das parcelas elegíveis:

$$
\widehat{\vartheta}=\arg\min_{\vartheta}
\frac{1}{n}\sum_{i\in\mathcal P_{\rm fit}}\sum_{t<t_{\rm corte}}
w_{i,t}e_{i,t}(\vartheta)^2,
\qquad n=\sum_{i\in\mathcal P_{\rm fit}}\sum_{t<t_{\rm corte}}w_{i,t}.
$$

O peso binário $w_{i,t}$ combina a elegibilidade histórica da recursão, o descarte das condições iniciais e a máscara de alvos observados. Cada observação elegível tem o mesmo peso; pixels com mais alvos elegíveis contribuem com mais parcelas. Trata-se de otimização conjunta dos parâmetros compartilhados, não de ajuste separado de cada pixel seguido de média dos coeficientes. Não se modela uma matriz de covariância residual entre pixels.

Na configuração `fit_stride=4`, $\mathcal P_{\rm fit}$ é uma subgrade espacial regular com passo dois em linhas e colunas, intersectada com o domínio válido; sua cardinalidade é aproximadamente um quarto dos pixels, podendo variar com a geometria e as máscaras. Se a interseção estiver vazia, o código seleciona cada quarto elemento da lista de pixels. Os parâmetros estimados são aplicados a todos os pixels do domínio na previsão. No STARIMA, pixels fora da subgrade continuam disponíveis como contexto de vizinhança, mas não contribuem diretamente para a perda de ajuste.

### 4.2. Máscara de ajuste e estados individuais

A série fornecida ao estimador é `region.values`, isto é, $x$ após preparação causal, e a validade histórica é `region.history_valid`. A opção `training_mask=observed` restringe as posições que entram na perda; ela não substitui os valores de $x$ por um alvo limpo $y$ nem altera a máscara usada na recursão. Assim, um valor preenchido por LOCF após a primeira observação pode participar do contexto e da atualização da inovação quando é historicamente válido, ainda que sua posição não entre como alvo de ajuste. As inovações anteriores ao início elegível de cada série e aquelas sem suporte histórico válido são inicializadas ou mantidas em zero.

Em cada origem de previsão, os coeficientes ajustados permanecem fixos e o histórico causal disponível até a origem é utilizado para reconstruir os estados individuais. Na propagação para o futuro, as inovações ainda não observadas têm expectativa zero. Atualizar os estados com novos valores históricos não equivale a reestimar parâmetros. Essa distinção deve ser preservada na descrição de ajuste e avaliação.

### 4.3. AICc regional da V5

Com $\mathrm{RSS}=\sum_{i,t}w_{i,t}e_{i,t}^2$ e variância residual comum $\widehat\sigma^2=\mathrm{RSS}/n$, a seleção das ordens usa

$$
\mathrm{AICc}=n\log\!\left[\max(\mathrm{RSS}/n,10^{-12})\right]
+2k+\frac{2k(k+1)}{n-k-1}.
$$

O termo gaussiano aditivo $n[1+\log(2\pi)]$ é omitido na comparação entre candidatos com o mesmo suporte. A contagem $k$ inclui uma variância residual comum, além de todos os coeficientes estimados: $k=p+q+2$ no ARIMA e $k=p+q+P+Q+2$ no SARIMA, pois ambos incluem um intercepto regional. Os graus de diferenciação fixados previamente não são contados como parâmetros contínuos. Para os modelos com covariáveis, acrescenta-se o número de coeficientes exógenos.

O AICc é computado uma única vez sobre os resíduos agregados da subgrade de ajuste. Não se somam AICcs individuais, nem se contam novamente os coeficientes compartilhados a cada pixel. O número $n$ é o total de resíduos que efetivamente entram na perda, após máscaras e descarte inicial; não é o número de pixels, o comprimento bruto do cubo nem o número de unidades independentes da análise inferencial. Candidatos com perda não finita, sem resíduos elegíveis ou com $n-k-1\leq0$ são inelegíveis. A comparação adota o mesmo início de acumulação da perda para as ordens candidatas; após a seleção, o ajuste final utiliza o suporte elegível da ordem escolhida.

Essa expressão corresponde ao critério gaussiano condicional sob a hipótese de trabalho de variância comum e independência das parcelas residuais. A dependência espacial não é estimada por esse critério; por isso seu valor não fundamenta uma afirmação de independência espacial nem substitui a inferência entre regiões. A aplicação ao STARIMA é condicional à centralização previamente fixada de suas séries. Não se utiliza o AICc para comparar diretamente famílias com pré-processamentos ou suportes diferentes.

A contagem da variância segue a formulação usual do AICc para ARIMA [Hyndman e Athanasopoulos 2021]. O código de origem a omitia; o patch V5 acrescenta esse parâmetro tanto na busca quanto no diagnóstico final. A alteração pode mudar a ordem selecionada e exige novos resultados, não a renomeação de execuções anteriores.

### 4.4. Busca e elegibilidade das ordens

A diferenciação não sazonal é escolhida por voto majoritário de testes KPSS de nível, com limiar de 5%, entre séries elegíveis com ao menos oito observações válidas. No SARIMA, primeiro se escolhe $D\in\{0,1\}$ pela força sazonal, exigindo mais de 50% de votos favoráveis à diferenciação e força superior a 0,64; cada série votante deve conter ao menos dois ciclos sem lacunas após sua primeira observação. Depois se escolhe $d\in\{0,1\}$ sobre as séries sazonalmente diferenciadas. Em seguida, a busca em escada avalia as demais ordens, com teto de 94 ajustes, $p,q\leq3$ e $P,Q\leq1$. A força sazonal é obtida por STL com janela sazonal 11 e grau sazonal zero.

Na V5 corrigida, a amostra de votação é determinística, com índices espaçados por $s=\max\{1,\lceil N/128\rceil\}$, onde $N$ é o número de séries recebido pelo estimador. Antes dos filtros de elegibilidade, ela contém no máximo 128 séries; após os filtros pode conter menos. A divisão inteira por piso do commit-base não garantia esse teto. O número não é uma cota de exatamente 128 séries. Por exemplo, $N=129$ passa a produzir 65 índices e $N=257$ produz 86. A alteração do conjunto votante pode alterar $d$ ou $D$.

Nos modelos ARIMA/SARIMA sem entrada espacial, a votação recebe as séries da subgrade de ajuste. O STARIMA recebe o domínio completo para preservar vizinhanças; sua votação usa essa entrada, enquanto a perda é restrita pela subgrade. O mecanismo sazonal também reduz os tetos $P,Q$ a zero quando o prefixo não deixa pelo menos um ciclo residual além do maior atraso exigido. O período $m$ deve ser o aplicado pelo adaptador do dataset; o valor 12 no YAML é um padrão, não evidência de sazonalidade mensal para todos os dados.

### 4.5. Restrições e particularidades do STARIMA

Nos ARIMA/SARIMA, os coeficientes de cada fator AR e MA são obtidos por uma transformação de autocorrelações parciais, limitadas por $0{,}95\tanh(u)$. As restrições se aplicam aos fatores estacionários/invertíveis; os fatores de diferenciação continuam representando raízes unitárias. No ajuste, os coeficientes AR são inicializados por regressão pooled quando há termos autorregressivos; os coeficientes MA e sazonais partem de zero, assim como as inovações condicionais iniciais. O limite configurado é de 50 iterações por candidato e 200 no ajuste final, com tolerância $10^{-6}$. Perda finita e convergência por tolerância são diagnósticos distintos: o código não exige `converged=True` para que um candidato com AICc finito participe da seleção.

O STARIMA usa vizinhança de torre de primeira ordem, normalizada pela quantidade de vizinhos válidos em cada instante. Na ausência de vizinho válido, o próprio valor do pixel é utilizado. O modelo configurado é não sazonal e sem intercepto. Quando $d=0$, subtrai-se a média histórica de cada pixel, calculada no prefixo `history_valid`, e essa média é somada novamente às previsões; para $d>0$, não se faz essa centralização. A contagem corrigida do AICc é $k=p(1+\lambda)+q(1+\mu)+1$, em que $\lambda,\mu\in\{0,1\}$ indicam as ordens espaciais e o último termo representa a variância comum. As médias previamente calculadas são tratadas como parte fixa do pré-processamento, não como coeficientes da busca condicional.

A parametrização do STARIMA impõe as restrições temporais nos extremos espectrais $\omega=\pm1$. O próprio código limita a garantia para todo o intervalo espectral a fatores de ordem até dois; a configuração permite ordens três. Além disso, a normalização da vizinhança acompanha as máscaras no tempo. Portanto, não cabe afirmar uma garantia geral de estacionariedade espacial para todos os candidatos configurados. O contraste com ARIMA também incorpora diferenças de centralização e intercepto; deve ser descrito como comparação entre modelos estatísticos, e não como ablação que isola exclusivamente a vizinhança.

## 5. Correção residual, CNN e pesos adaptativos

![Diagrama conceitual do SPARC-Net](figures/diagrama_sparcnet.png)

*Figura 3. Fluxo conceitual da entrada preparada, da base regional e das correções até a avaliação sobre observações preservadas. A normalização RMS é interna à rede; não há transformação inversa do alvo. Savitzky–Golay é aplicado somente aos produtos mensais. O esquema não mostra resultados medidos.*

### 5.1. Alvo residual, canais e perda

A base estatística usa $x$. Para a previsão de um passo, define-se

$$
e_{i,t}=x_{i,t}-\widehat b_{i,t\mid t-1}.
$$

O indicador $o_{i,t}$ marca que o alvo residual é finito e que a posição não foi preenchida. A correção sazonal disponível na data $t$ é

$$
s_{i,t}=
\begin{cases}
e_{i,t-m},&\text{se o resíduo em }t-m\text{ é observado e finito};\\
0,&\text{caso contrário}.
\end{cases}
$$

Para uma origem de treino ou parada $t$, o peso sazonal $a_s(t)$ usa erros de calibração de origens anteriores a $t$. O resíduo restante nessa janela é

$$
u^{(t)}_{i,v}=e_{i,v}-a_s(t)s_{i,v},
\qquad v=t-L,\ldots,t.
$$

O mesmo $a_s(t)$ é aplicado ao histórico e ao alvo de cada janela. Na calibração final e no bloco avaliado, utiliza-se o peso $a_s$ escolhido no bloco de calibração, que também é o do braço sazonal $S$.

A CNN recebe $3L+1$ canais:

| Quantidade | Conteúdo |
|---:|---|
| L | Mapas do resíduo restante divididos pela escala RMS do treino; posições inválidas recebem zero numérico |
| L | Máscaras de resíduo finito dentro do domínio |
| L | Máscaras de observação, distinguindo posições observadas e preenchidas |
| 1 | Máscara estática do domínio elegível |

A normalização usa a raiz da média dos quadrados, e não o desvio-padrão. Seja $\mathcal X_{\mathrm{tr}}$ o conjunto com multiplicidade de valores finitos presentes nas entradas das janelas de treino e dentro do domínio. Então,

$$
\rho=\sqrt{\frac{1}{|\mathcal X_{\mathrm{tr}}|}
              \sum_{z\in\mathcal X_{\mathrm{tr}}}z^2}.
$$

Se não houver valores válidos ou $\rho$ não superar a precisão de máquina, usa-se $\rho=1$. A configuração não subtrai a média dos resíduos. O mesmo valor $\rho$ normaliza entradas e alvos e é mantido na parada, na calibração e na previsão. A saída da rede é multiplicada por $\rho$, retornando à unidade do resíduo. Valores preenchidos podem participar do contexto e do cálculo dessa escala, mas não viram alvos da perda.

Se $M_{i,t}$ indica domínio válido, alvo residual finito e posição observada, a perda é

$$
\mathcal L(\theta)=
\frac{\sum_{t,i}M_{i,t}
   \left[f_\theta(Z_t)_i-u^{(t)}_{i,t}/\rho\right]^2}
{\max\left(\sum_{t,i}M_{i,t},10^{-12}\right)}.
$$

A redução usa o total de posições supervisionadas do lote. Substituir NaN por zero no tensor do alvo é apenas uma operação numérica: a máscara remove sua contribuição da soma e do denominador. Durante o HPO, a máscara da perda também limita os alvos aos pixels sorteados, preservando o restante do mapa como contexto.

A arquitetura é uma pilha de convoluções 2D com ReLU e preenchimento de bordas por zeros para preservar as dimensões. Quando a dilatação está ativa, as camadas ocultas usam fatores $1,2,4,\ldots$; a camada de saída usa dilatação 1. O protocolo fixa `norm: none`, sem normalização por grupos, e não usa o valor futuro da base como canal adicional. A camada de saída começa com pesos e viés nulos.

O ajuste usa AdamW, até 100 épocas, paciência de 10 épocas e corte da norma do gradiente em 1. A configuração usa um lote com todas as janelas de treino do cubo. A melhor época é escolhida pela MSE mascarada do bloco de parada. O estado inicial de correção zero é preservado se nenhuma época reduzir essa perda em mais de $10^{-8}$.

A busca considera $L\in\{6,12\}$, núcleos $k\in\{3,5,7\}$, uma a quatro camadas ocultas, oito a 64 canais e presença ou ausência de dilatação. A taxa de aprendizado varia de $10^{-4}$ a $3\times10^{-3}$, e o decaimento de pesos, de $10^{-6}$ a $10^{-2}$, em escala logarítmica. Combinações incompatíveis com o tamanho do recorte são inelegíveis. A variante pontual usa núcleo $1\times1$ em todas as camadas e busca própria, sem escolher o núcleo. A variante linear mantém apenas a convolução de saída, sem camadas ocultas nem ativação.

### 5.2. Calibração e interpretação da QP1

Os pesos são escolhidos na grade $\{0,0{,}25,0{,}5,1\}$. Primeiro calibra-se $a_s$, depois $a_c$ sobre a previsão já corrigida sazonalmente. A escala $q_i$ do MASE segue a mesma regra da avaliação: diferenças entre observações consecutivas elegíveis no prefixo de ajuste, exigindo o número mínimo de pares configurado.

Para cada candidato a peso, calcula-se a média dos erros absolutos escalonados dos pixels elegíveis em cada origem; o objetivo é a média dessas quantidades entre as origens de calibração. Todos os candidatos são comparados nos mesmos pares pixel–origem. Um candidato sem previsão em qualquer par desse suporte é desqualificado; empates favorecem o menor peso.

O peso sazonal e a previsão de $S$ são compartilhados pela decomposição do SPARC-Net. Quando $a_c=0$, o SPARC-Net produz exatamente a previsão sazonal $S$. A presença de zero na grade implica erro de calibração não superior ao de $S$, segundo esse objetivo e suporte. Essa propriedade não se estende ao teste. A comparação confirmatória avalia a política que pode ativar ou desativar a CNN, e não uma CNN obrigatoriamente ativa em todas as regiões.

Serão relatados $a_s$, $a_c$, proporção de regiões com $a_c=0$, frequência do estado de rede nula e variação entre produtos e sementes. Análises restritas às regiões em que a CNN ficou ativa são exploratórias, pois esse subconjunto foi determinado pela calibração.

**Alcance da causalidade interna.** Os alvos usados para escolher $a_s(t)$ nas janelas de treino e parada são anteriores a $t$. Contudo, a implementação fixa $q_i$ com todo o prefixo disponível para o ajuste. Essa escala pode incorporar datas posteriores a uma origem interna de treino. O procedimento não lê o teste, mas também não corresponde a recalcular uma escala estritamente prequencial $q_i(t)$ em cada origem. A documentação preserva essa distinção; não atribui ao código uma regra $q_i(t)$ que ele não implementa.

A composição final é, na unidade física do produto,

$$
\widehat y^P_{i,t+1\mid t}=\widehat x^B_{i,t+1\mid t}
  +a_s s_{i,t+1}+a_c\widehat u_{i,t+1\mid t}.
$$

No ajuste final, a base é reestimada com todo o prefixo disponível; os resíduos usados para treinar a CNN foram produzidos pela base ajustada na primeira metade desse prefixo. Essa diferença de ajuste é parte do procedimento e não deve ser descrita como uma única base ajustada no futuro para gerar retrospectivamente todos os resíduos.

## 6. Cronologia, janelas e busca de hiperparâmetros

### 6.1. Cortes e janelas estruturais

O horizonte é um passo, com atualização do histórico a cada origem e parâmetros congelados dentro do bloco avaliado. A divisão cronológica usa aproximadamente 70% para treino, 15% para validação e 15% para teste. Para $T$ passos, a implementação calcula

$$
n_{\mathrm{val}}=n_{\mathrm{teste}}
=\max\!\left(1,\operatorname{round}_{Py}(0{,}15T)\right),
$$
$$
F_{\mathrm{val}}=T-n_{\mathrm{val}}-n_{\mathrm{teste}},
\qquad
F_{\mathrm{teste}}=T-n_{\mathrm{teste}}.
$$

O arredondamento é o de Python, que leva empates ao inteiro par; as proporções não são exatas em séries curtas. Na validação, o ajuste termina em $F_{\mathrm{val}}$. Depois de escolher os hiperparâmetros e congelar o plano, base, CNN e pesos são reajustados usando o prefixo até $F_{\mathrm{teste}}$, sem mudar os hiperparâmetros com dados do teste.

Para gerar resíduos prequenciais num prefixo de comprimento $F$, a base é ajustada até $k=\lfloor F/2\rfloor$. Com um único bloco prequencial, mantém seus coeficientes nas previsões de um passo das posições $k,\ldots,F-1$, atualizando o histórico individual dos pixels. Há $R=F-k$ posições residuais.

O primeiro alvo da CNN requer $B=\max(L,m)$ posições anteriores de contexto. As $W=R-B$ origens disponíveis são separadas em ordem temporal:

$$
n_{\mathrm{cal}}=\max(3,\operatorname{round}_{Py}(0{,}3W)),
$$
$$
n_{\mathrm{parada}}=\max(3,\operatorname{round}_{Py}(0{,}3W)),
\qquad
n_{\mathrm{treino}}=W-n_{\mathrm{cal}}-n_{\mathrm{parada}}.
$$

O código exige ao menos três janelas de treino. A expressão “40/30/30” é uma aproximação para essas origens de janela, após reservar o contexto inicial. Não se aplica a divisão à série residual bruta antes de construir as janelas. O histórico de uma janela pode conter datas de um bloco anterior, desde que anteriores ao seu alvo.

A tabela calcula as janelas estruturais para as grades mensais declaradas. Como $m=12$, $B=12$ tanto para $L=6$ quanto para $L=12$.

| Produto | Passos T | Corte de ajuste na validação | Resíduos prequenciais | Janelas disponíveis | Treino / parada / calibração |
|---|---:|---:|---:|---:|---|
| Landsat NDVI | 82 | 58 | 29 | 17 | 7 / 5 / 5 |
| Sentinel-2 NDVI | 136 | 96 | 48 | 36 | 14 / 11 / 11 |
| MODIS NDVI | 320 | 224 | 112 | 100 | 40 / 30 / 30 |
| MODIS LST | 94 | 66 | 33 | 21 | 9 / 6 / 6 |
| MODIS GPP | 70 | 50 | 25 | 13 | 5 / 4 / 4 |
| MODIS LAI | 94 | 66 | 33 | 21 | 9 / 6 / 6 |
| Sentinel-1 VH | 144 | 100 | 50 | 38 | 16 / 11 / 11 |
| Sentinel-1 VH/VV | 144 | 100 | 50 | 38 | 16 / 11 / 11 |
| CBERS WFI NDVI | 82 | 58 | 29 | 17 | 7 / 5 / 5 |

No GPP, 70 passos geram 10 para validação e 10 para teste, deixando 50 no treino. Dos 25 resíduos prequenciais, 12 servem de contexto e sobram 13 origens, distribuídas em 5/4/4. Logo a janela de 12 meses não é estruturalmente inviável sob essa implementação, embora o número de mapas de treino seja reduzido. Isso não prova que haja alvos observados suficientes em todos os mapas ou pixels.

Para o reajuste anterior ao teste, as contagens nominais de treino/parada/calibração são: Landsat e CBERS, 9/7/7; Sentinel-2, 18/14/14; MODIS NDVI, 50/37/37; LST e LAI, 12/8/8; GPP, 8/5/5; e os dois produtos Sentinel-1, 19/15/15. Elas também são iguais para $L=6$ e $L=12$ neste desenho. Os números descrevem janelas de mapas, não amostras espaciais independentes.

Se o prefixo não comportar os mínimos estruturais, a configuração é inelegível e o motivo é registrado; não se reduz a janela após consultar o teste. Uma rede que não melhora a perda de parada pode manter a correção nula; isso é diferente de uma execução ausente ou de uma falha técnica. Quantidades observadas de alvos e máscaras precisam ser verificadas por cubo, além dessas contagens nominais.

### 6.2. HPO e sementes

O HPO principal ajusta as tentativas até $F_{\mathrm{val}}$ e seleciona hiperparâmetros pelo MASE na validação seguinte. Usa TPE, até 30 tentativas por braço e por região, e até 32 pixels sorteados para supervisionar/avaliar cada região. Nos modelos de mapa, os pixels de contexto são preservados. O escopo regional é o valor efetivo do parser; a V5 o declara explicitamente para evitar depender de um valor implícito.

Nos corretores CNN, o HPO avalia a correção com $a_c=1$. A configuração selecionada passa depois pelo ajuste completo, parada interna e calibração adaptativa de $a_c$. A referência com peso zero serve de diagnóstico da busca e não substitui o objetivo usado para selecionar hiperparâmetros.

Há uma busca auxiliar de prefixo para bases de híbridos que disponham de espaço de HPO. Ela usa somente dados anteriores ao primeiro corte prequencial $k$, reservando 30% desse prefixo para avaliar as tentativas e 70% para ajustá-las. Com $k$ próximo de 35% da série, isso corresponde aproximadamente a 24,5% e 10,5% do total. Essa busca auxiliar não descreve o HPO principal e não produz a divisão geral 49%/21%. No SARIMA configurado, não há HPO separado de hiperparâmetros: a seleção de ordens ocorre dentro de cada ajuste usando os dados daquele ajuste.

O estudo completo usa sementes 42, 52 e 62 para os braços estocásticos; os determinísticos são executados uma vez. Os erros são agregados por pixel entre sementes antes das análises de suporte e inferência, sem transformar sementes em unidades independentes. Falha em uma réplica carregada marca a falha do braço naquele pixel; ausência em parte das réplicas impede sua pontuação completa. O manifesto de completude também compara execuções carregadas com todas as sementes e braços previstos, bloqueando conclusão confirmatória quando uma execução esperada está ausente.

A demo usa uma única semente e um subconjunto de centros. Seus resultados e identidades não devem compor o estudo completo. Desativar a demo, fixar a configuração V5 e registrar versões e hashes são etapas de preparação do experimento, sem implicar que o experimento já tenha sido executado.

O mesmo número de tentativas não implica o mesmo tempo, qualidade de otimização ou quantidade de parâmetros. Serão registrados por braço e cubo o espaço pesquisado, tentativas concluídas/prunadas/falhas, pixels usados, parâmetros treináveis, campo receptivo, configuração escolhida e custo. Resultados sem HPO, que usem parâmetros padrão por ausência de busca, serão identificados e não apresentados como se tivessem recebido o orçamento completo.

## 7. Matriz dos braços e comparabilidade

| Papel | Nome no texto | Identificador de execução |
|---|---|---|
| Método proposto | SPARC-Net ($P$) | `pooled_sarima+seasonal_cnn` |
| Ablação da CNN, QP1 | SARIMA *pooled* + sazonal ($S$) | `pooled_sarima+seasonal` |
| Arquitetura pontual, QP2 | SPARC-Net $1\times1$ ($A$) | `pooled_sarima+seasonal_cnn[pointwise]` |
| Variante residual exploratória | SPARC-Net linear | `pooled_sarima+seasonal_cnn[linear]` |
| Base | SARIMA *pooled* ($B$) | `pooled_sarima` |
| Referência estatística | *Naive* sazonal | `seasonal_naive` |
| Referência estatística | ARIMA *pooled* | `pooled_arima` |
| Referência estatística espacial | STARIMA *pooled* | `pooled_starima` |
| Referência direta | LightGBM | `lightgbm` |
| Referência direta | LSTM | `lstm` |
| Referência direta | DLinear | `dlinear` |
| Referência espaço-temporal adaptada | Earthformer | `earthformer` |
| Referência espaço-temporal adaptada | CorrDiff | `unet+diffusion` |
| Auxiliar | Persistência da entrada preparada | `naive` |
| Auxiliar | Base neural do CorrDiff | `unet` |

São **13 identidades de interesse e dois auxiliares**. A variante linear é uma correção residual sobre a base sazonal, não um previsor direto sem base. Compará-la com a CNN completa informa diferenças entre relações lineares e não lineares nas configurações pesquisadas; não iguala capacidade nem orçamento efetivo de computação. STARIMA versus ARIMA também altera centralização e intercepto, além da vizinhança.

A persistência auxiliar repete o último valor **preparado** disponível na origem; ele pode ter sido preenchido ou suavizado. O *naive* sazonal repete o valor de um ciclo antes, segundo o período do produto. Não confundir persistência preparada com um braço que repetisse a última observação limpa sem suavização.

Earthformer e CorrDiff são adaptações à previsão de um passo. O Earthformer utiliza atenção em cuboides para prever diretamente o próximo mapa. O CorrDiff combina uma U-Net regional com difusão sobre os resíduos dessa rede, sem usar SARIMA; a previsão pontual agrega amostras da difusão. As implementações, resoluções, históricos e recursos de ajuste deste estudo não reproduzem automaticamente as condições ou resultados dos trabalhos originais [Gao et al. 2022; Mardani et al. 2025]. As configurações congeladas e os metadados de ajuste devem acompanhar cada resultado.

## 8. Métricas, suporte e falhas

### 8.1. MASE e agregação

Para pixel $i$ da região $r$, sejam $\mathcal E_{ri}$ os pares adjacentes do eixo temporal com ambas as observações aprovadas no prefixo de ajuste. Não se ligam duas observações separadas por passos ausentes. Define-se

$$
q_{ri}=\frac{1}{|\mathcal E_{ri}|}\sum_{v\in\mathcal E_{ri}}|y_{ri,v}-y_{ri,v-1}|.
$$

O pixel precisa de pelo menos 12 pares e de $q_{ri}>0$ finito. Na V5, escala nula ou não finita torna o pixel **não avaliável** para todos os braços; não é substituída por um epsilon. Escalas positivas pequenas permanecem inalteradas, e sua distribuição será relatada com MAE e sensibilidade no desenvolvimento.

Para cada contraste, $\mathcal O_{ri}^{PK}$ reúne os alvos observados nas mesmas chaves de pixel, origem e horizonte dos dois braços, com previsões válidas. Exigem-se pelo menos quatro alvos comuns. Primeiro se promedia o erro de cada alvo entre as três sementes previstas para os braços estocásticos; depois se calcula

$$
M_{K,ri}=\frac{1}{|\mathcal O_{ri}^{PK}|}
  \sum_{t\in\mathcal O_{ri}^{PK}}\frac{|y_{ri,t+1}-\widehat y^K_{ri,t+1\mid t}|}{q_{ri}},
\quad
M_{K,r}=\frac{1}{|\mathcal P_r^{PK}|}\sum_{i\in\mathcal P_r^{PK}}M_{K,ri},
\quad
\overline M_K=\frac{1}{N_R}\sum_r M_{K,r}.
$$

Na expressão de $M_{K,ri}$, o erro já representa a média entre sementes quando aplicável. Não se calcula primeiro uma previsão média entre sementes para então tomar o erro absoluto. Pixels têm peso igual dentro da região, e regiões elegíveis têm peso igual no produto, mesmo quando diferem em número de pixels ou alvos. Sementes não aumentam o número de unidades inferenciais.

MASE igual a 1 significa erro igual à variação média adjacente do prefixo de ajuste. Não significa empate com a persistência no teste. Esse segundo significado é medido separadamente por $1-\mathrm{MAE}_K/\mathrm{MAE}_{\mathrm{persistência}}$, nos mesmos alvos. Referência zero torna essa razão indefinida.

### 8.2. Suporte primário e suporte global

O suporte **primário** é o do par $P,K$: pixels pontuados por ambos e alvos comuns finitos, com os mínimos acima. O suporte global é uma **sensibilidade secundária**, baseado na interseção dos braços efetivamente disponíveis; pode incluir persistência e U-Net embora esses auxiliares fiquem fora dos ranks. A lista dos modelos que define a interseção deve ser publicada com cada tabela. Dois contrastes podem ter suportes diferentes, que serão quantificados em vez de ocultados.

A rotina geral de pontuação limita o mínimo de alvos ao comprimento do bloco; isso não autoriza reduzir os quatro alvos comuns exigidos pela comparação confirmatória. Os cubos e blocos reais precisam comportar esse mínimo. Ausência de observação ou de escala válida é inelegibilidade do dado; previsão não finita sobre alvo elegível é falha do braço naquele pixel. Um pixel com falha sai do suporte dos contrastes que o incluem. Não se registra ausência como erro zero.

Falha em uma semente carregada torna o pixel falho; pares disponíveis em apenas parte das sementes não integram sua média completa. O manifesto verifica também uma semente inteiramente ausente, confrontando as execuções observadas com a lista esperada. Família ou execução incompleta bloqueia conclusão confirmatória. Um braço com algum pixel pontuado continua relatado; um braço sem suporte não desaparece do registro de falhas.

### 8.3. Efeitos, denominadores e relatórios

O efeito absoluto e o ganho relativo são

$$
\Delta_{PK}=\overline M_P-\overline M_K,
\qquad G_{PK}=1-\frac{\overline M_P}{\overline M_K}.
$$

Valores negativos de $\Delta$ e positivos de $G$ favorecem $P$. A razão é calculada após agregar as regiões; não é a média dos ganhos percentuais por região. Se o MASE do comparador for zero ou não finito, o ganho relativo é indefinido e a diferença absoluta permanece disponível. Se qualquer réplica de *bootstrap* tiver razão indefinida, todo o IC relativo é marcado como indefinido, com o número de réplicas inválidas registrado; não se descartam réplicas seletivamente para obter um intervalo finito.

Serão publicados MASE e MAE, cobertura de previsão entre os alvos elegíveis, retenção do suporte por contraste, exclusões por dado, falhas de previsão e execuções ausentes. As contagens terão denominadores explícitos por produto, região, braço e semente. A escala MASE, as máscaras de elegibilidade e os pares avaliados serão preservados para auditoria.

## 9. Inferência confirmatória

### 9.1. Grupos espaciais e pressupostos

Recortes com interseção de área positiva das caixas geográficas formam componentes conexos: se A sobrepõe B e B sobrepõe C, os três pertencem ao mesmo grupo. Apenas tocar a borda não basta. As caixas geográficas são obrigatórias e devem ser válidas. Os componentes são definidos a partir dos metadados disponíveis **antes** de filtrar o suporte do contraste; a V5 usa os mesmos componentes no teste e no *bootstrap*. Só os centros elegíveis de cada grupo contribuem para o efeito.

O agrupamento reduz a duplicação de informação por sobreposição, mas não demonstra ausência de dependência entre grupos sem interseção. O teste de sinais requer que, sob a hipótese nula, a distribuição conjunta das contribuições dos grupos seja invariável às trocas de sinais consideradas. Simetria marginal isolada e igualdade das médias não bastam. Grupos adequadamente independentes e simétricos são uma condição suficiente usual; a plausibilidade dessa aproximação será examinada na validação, sem tratá-la como prova de validade no teste [Canay et al. 2017]. A interpretação permanece condicionada aos centros e recortes selecionados.

### 9.2. Teste bilateral com o mesmo peso regional

Defina $D_r=M_{P,r}-M_{K,r}$ e $S_j=\sum_{r\in\mathcal G_j}D_r$, para os $g$ grupos espaciais. Com $N_R$ regiões elegíveis, a estatística observada e o valor $p$ são

$$
T_{\rm obs}=\left|\frac{1}{N_R}\sum_{j=1}^g S_j\right|,
\qquad
p=\frac{1}{2^g}\sum_{\varepsilon\in\{-1,+1\}^g}
\mathbf1\left\{\left|\frac{1}{N_R}\sum_{j=1}^g\varepsilon_jS_j\right|\ge T_{\rm obs}\right\}.
$$

Troca-se um sinal por grupo. Usar a **soma** das diferenças dentro do grupo mantém peso igual por região no efeito, no teste e na reamostragem, mesmo quando grupos têm tamanhos diferentes. A versão de origem usava médias de grupo sem essa ponderação; a V5 corrige essa diferença.

Com até 16 grupos, todos os padrões são enumerados; os contrastes terrestres previstos têm no máximo 14. O limite operacional de comparação numérica é $10^{-15}$. Se outro desenho exceder 16 grupos, a rotina usa 2.000 padrões sorteados e correção $(1+\text{excessos})/(2000+1)$; esse caso não é o desenho terrestre atual.

### 9.3. Bootstrap hierárquico pareado

O IC do ganho é percentil, com 2.000 réplicas e semente 42. O procedimento é uma escolha operacional deste protocolo, inspirada na reamostragem em blocos para dependência temporal [Künsch 1989]; não é uma implementação de blocos móveis sobrepostos.

1. Fixa-se o suporte pareado. Cada contribuição de um pixel recebe peso $1/n_i$, em que $n_i$ é seu número de alvos comuns, antes da reamostragem. Não se sorteiam pixels.
2. Define-se $b=\max\{2,\lceil(\max_r n_{\mathrm{val},r})^{1/3}\rceil\}$ com metadados de validação das regiões presentes no contraste. A regra e os metadados de validação são congelados; o comprimento efetivo é calculado e registrado por contraste na comparação, sem estimá-lo a partir dos erros de teste.
3. Em cada região, ordenam-se as origens avaliáveis e divide-se essa sequência em blocos não sobrepostos, não circulares, de até $b$ elementos. Mantém-se o último bloco, mesmo mais curto. Lacunas podem separar índices da grade dentro do mesmo bloco; não se pressupõem dias ou meses consecutivos.
4. Sorteiam-se $g$ grupos espaciais com reposição, sem estratificação por contexto. Em cada grupo sorteado, sorteiam-se com reposição tantos índices de blocos quantos estão disponíveis no grupo. O sorteio é compartilhado entre modelos e centros desse grupo.
5. Em cada centro, somam-se as contribuições dos blocos sorteados e normaliza-se pela soma de seus pesos. Depois se tira a média dos centros sorteados, cada ocorrência de centro com peso igual. Centro sem contribuição nos blocos selecionados é omitido daquela réplica. A sincronização é por posição do bloco, não por correspondência exata de datas entre eixos distintos.
6. Calculam-se $G_{PK}$ e $\Delta_{PK}$ em cada réplica. Os quantis 2,5% e 97,5% dão os ICs individuais de 95%, sujeitos à regra de denominadores da Seção 8.3.

Essa construção preserva o pareamento dos braços e a estrutura agrupada, sem garantir reprodução de toda dependência espaço-temporal. Não há correção BCa ou seleção do comprimento por busca no teste. O parâmetro legado de cinco blocos só atua quando não há comprimento definido e está inativo nesta configuração.

### 9.4. Multiplicidade e decisão

Holm [1979] ajusta os valores $p$ bilaterais da família de 18 contrastes no suporte primário. Ausências não reduzem a família: para o cálculo conservador, posições ausentes recebem $p=1$, e a família incompleta não autoriza conclusão confirmatória. O IC do *bootstrap* é individual por contraste; ajustar os valores $p$ por Holm não o transforma em IC simultâneo.

| Estado | Regra V5 |
|---|---|
| $P$ melhor | $p_{\mathrm{Holm}}<0{,}05$ e limite inferior do IC de $G$ acima de zero |
| $P$ pior | $p_{\mathrm{Holm}}<0{,}05$ e limite superior do IC de $G$ abaixo de zero |
| Inconclusivo | Efeito avaliável sem concordância direcional, ou falta de autorização confirmatória por plano/família incompletos |
| Não avaliável | Efeito relativo, IC relativo ou valor $p$ indefinido; registrar motivo, diferença absoluta quando possível e cobertura |

Os três primeiros são desfechos inferenciais para análises avaliáveis; o quarto registra ausência de estimativa válida e não equivale a empate. As declarações direcionais também exigem bloco externo de teste, evento de congelamento compatível, família e execuções completas e pelo menos dois grupos espaciais. Esse mínimo operacional não assegura poder adequado. Não há margem mínima de 5% nem outro limiar de relevância prática.

A estrutura de três decisões é compatível com Jones e Tukey [2000], mas exigir concordância entre IC do ganho e teste de sinais é uma escolha própria deste protocolo. Ela restringe declarações direcionais; não corrige automaticamente viés de seleção nem prova equivalência quando não rejeita. Efeito e IC serão relatados junto do $p$, pois significância não mede a importância do efeito [Arcuri e Briand 2011; Wasserstein e Lazar 2016].

### 9.5. Resolução e sensibilidade inferencial

Sem empates degenerados, o menor $p$ bilateral enumerável é $2/2^g$:

| Grupos efetivos $g$ | Menor $p$ | Atinge o primeiro limiar de Holm, $0{,}05/18$? |
|---:|---:|---|
| 3 | 0,25 | Não |
| 6 | 0,03125 | Não |
| 9 | 0,00390625 | Não |
| 10 | 0,001953125 | Sim, em princípio |
| 14 | 0,0001220703125 | Sim, em princípio |

São necessários pelo menos dez grupos para atingir o primeiro limiar de Holm nessa família, mas etapas posteriores podem ter limiares menos restritivos. Ter dez grupos não garante rejeição nem precisão. A tabela é um cálculo da resolução do teste, **não uma estimativa de poder empírico**. O número efetivo de grupos será publicado por produto e contraste. Diagnósticos de simetria, dependência espacial e sensibilidade a tamanhos de efeito devem usar desenvolvimento/validação; nenhum cálculo de poder com dados reais foi produzido nesta revisão.

## 10. Análises exploratórias, ranks e custo

### 10.1. Ranks e critérios de entrada

Earthformer e CorrDiff serão executados e relatados independentemente da entrada nos ranks. O HPO regional compara cada melhor tentativa com a persistência nos mesmos pixels e na mesma validação principal dos 15%. Para a entrada por cenário e braço, calcula-se a razão entre as médias regionais desses MASE, usando a última busca com veredito de cada região. A ordenação principal exige razão não superior a 1,10; não exige que cada região cumpra esse limite individualmente. A lista de regiões e os valores que formam as médias serão registrados. O filtro foi reservado a essas adaptações para distinguir configurações que conseguem aprender a tarefa dentro do orçamento; ele é assimétrico e pode favorecer a ordenação dos demais braços. Por isso, serão mostrados ranks com e sem o filtro, quando houver suporte comum suficiente.

Na V5, ausência de veredito não significa aprovação. Reprovação por esse critério é distinta de falha técnica. O registro de entrada é por cenário e braço; os detalhes regionais e a configuração selecionada ficam nos registros de HPO. Persistência e U-Net não entram nos ranks principais, mas permanecem nas tabelas e podem integrar o suporte global.

Para ranks entre cenários, o código retém modelos com escore em todos os cenários da tabela definida: um modelo sem escore em algum deles é retirado da ordenação global. Não se imputa escore ausente nem se faz a média do rank de cada modelo em uma coleção diferente de produtos. A tabela deve explicitar quais cenários e modelos restaram. As ordenações da QP3 são descritivas; saídas exploratórias adicionais de Friedman/Nemenyi, se apresentadas, não integram a família confirmatória [Demšar 2006].

### 10.2. Pareto por produto e medição do custo

Serão construídas fronteiras por produto, minimizando MASE e tempo no mesmo conjunto de regiões e alvos comparáveis. Um modelo domina outro quando não é pior nas duas dimensões e é estritamente melhor em pelo menos uma. Falhas, cobertura, número de regiões e filtro de entrada acompanham cada ponto; menor erro obtido pela perda de alvos não basta para estabelecer vantagem.

Serão separadas duas perspectivas: custo de desenvolvimento (HPO, ajuste e previsão) e custo de uso (ajuste e previsão com configuração já escolhida). Os tempos serão apresentados por região e agregados para o mesmo conjunto de regiões, mantendo a média entre sementes. Um resumo por produto pode apresentar tempo médio por região, com o total e o número de regiões como apoio. Comparar totais de conjuntos de tamanhos diferentes não é uma comparação de eficiência do método.

Cada medição identificará CPU/GPU, memória, versões de bibliotecas, número de processos/threads, precisão numérica e tamanho do recorte. No desenho existente há uma medição por execução e semente, sem repetições dedicadas com aquecimento; a variação entre sementes não é uma estimativa isolada de ruído de cronometragem. Busca, ajuste, previsão e persistência/verificação dos artefatos serão separados quando disponíveis. Memória de pico e uso do acelerador não são métricas já implementadas.

Para os híbridos, a tabela distinguirá o custo incremental do corretor e o custo de execução independente, que inclui a base. Reutilizar a base entre braços é possível na execução da pesquisa, mas esse compartilhamento deve ser identificado; não se apresentará apenas o tempo da CNN como custo completo do SPARC-Net. O total da campanha contará uma base compartilhada uma vez, enquanto o custo independente de cada braço incluirá sua base. HPO e geração dos resíduos prequenciais também precisam ser identificados na contabilização.

O gráfico agregado de Pareto do código de origem combina cenários disponíveis por modelo e, sozinho, não satisfaz essa comparação por produto e suporte comum. A V5 especifica a análise a produzir a partir dos registros finais; não apresenta uma fronteira medida nem afirma que o gráfico antigo já implementa esta regra. Pareto caracteriza compromissos e não determina uma preferência universal entre tempo e erro.

### 10.3. Sensibilidades predefinidas

| Tema | Análise e interpretação |
|---|---|
| Suporte | Repetir os contrastes no suporte global, identificando auxiliares e perdas de cobertura; análise secundária |
| Dependência e poucos grupos | Excluir um grupo por vez e mostrar a mudança do efeito e do IC; relatar resultados por contexto sem tratar dois centros como replicação ampla |
| Blocos temporais | Repetir com $b_-=\max(2,\lceil b/2\rceil)$ e $b_+=2b$, fixados a partir da validação; não substituir a análise primária pelo resultado mais favorável |
| Composição e suavização | Comparar Q25 com mediana e preparo com/sem SG no desenvolvimento, mantendo QA; qualquer mudança da receita principal deve preceder congelamento e teste |
| Escalas pequenas | Relatar quantis de $q$, MAE e observações que geram MASE extremo; sem piso ou exclusão escolhidos após ver o teste |
| Pesos adaptativos | Distribuições de $a_s,a_c$, rede nula e fração com $a_c=0$; subconjunto ativo é exploratório |
| Busca e recursos | Relatar configuração, parâmetros e custo de cada braço; verificar sensibilidade de orçamento apenas no desenvolvimento |
| Filtro de ranks | Ordenações com e sem o filtro de 1,10, em suporte comparável |

Essas análises não acrescentam hipóteses à família primária de 18. Elas devem ser identificadas como secundárias ou de desenvolvimento, com seus próprios limites. Resultados inconclusivos não demonstram equivalência; uma análise de equivalência exigiria margem prática e procedimento próprios definidos previamente.

## 11. Congelamento, rastreabilidade e verificações de dados

A V5 inclui correções locais da contagem do AICc, limite da votação de ordens, escalas MASE, ganhos indefinidos, ponderação espacial, decisões bilaterais, entrada nos ranks e identificação do plano congelado. Inclui também as configurações finais com demo desativada, HPO regional explícito e alvo observado estrito. A revisão de método 6 distingue essas execuções das anteriores. O plano narrativo foi atualizado para as QP1–QP3 e os 18 contrastes, preservando a versão anterior pelo identificador do commit de origem.

Antes de executar a análise definitiva, o registro de cada cubo deve conter: coordenadas e caixa geográfica; hashes das fontes e do cubo; datas e diferenças entre timestamps; passos efetivos; cenas válidas por mês; campos de observação preservada e QA; máscara de domínio; resíduos e alvos supervisionados por janela; contagens nos blocos de treino, parada e calibração; pixels com escala MASE válida; origens avaliáveis; motivos de exclusão; e as execuções esperadas por braço e semente.

O evento de abertura do teste deverá apontar para código, configurações, família confirmatória, filtros, regras de falha e plano analítico congelados. Mudar a revisão do método ou o plano invalida o reaproveitamento do evento antigo. Artefatos de demo, piloto ou versões anteriores não serão renomeados como resultados V5. Se uma verificação revelar incompatibilidade antes do teste, o plano e a versão serão atualizados com justificativa; o teste não será usado para escolher a correção.

A revisão verificou documentos, fontes e casos matemáticos controlados. Não treinou os modelos, não acessou cubos preparados, não executou HPO nem abriu o teste. Por isso, os 141 cubos são o desenho previsto e as contagens temporais são nominais. A existência de dados elegíveis, as métricas de desempenho, a validade empírica dos pressupostos e as fronteiras de custo continuam sendo etapas do experimento, não resultados desta revisão.

## 12. Referências e fontes

As fontes de implementação abaixo se referem ao commit auditado; as mudanças V5 estão no patch entregue:

- [Código e configuração de referência](https://github.com/jvataidee/sits-forecasting-v2/tree/7b0980503329c2e774da59f75e6046bcb757cc75).
- [Ativos e coordenadas do suplemento de origem](https://github.com/jvataidee/ESE_PARC-NET/tree/53b8e9866b72993bf79303e062d1ea310a690689/supplementary).
- Documentos de conferência, fontes revisadas, testes e manifesto: diretórios `verificacao/` e `adequacao_pipeline/` do ZIP V5.

Akiba, T., Sano, S., Yanase, T., Ohta, T. e Koyama, M. (2019). Optuna: A next-generation hyperparameter optimization framework. *Proceedings of KDD*, 2623–2631. DOI: [10.1145/3292500.3330701](https://doi.org/10.1145/3292500.3330701).

Arcuri, A. e Briand, L. (2011). A practical guide for using statistical tests to assess randomized algorithms in software engineering. *Proceedings of ICSE*, 1–10. DOI: [10.1145/1985793.1985795](https://doi.org/10.1145/1985793.1985795).

Canay, I. A., Romano, J. P. e Shaikh, A. M. (2017). Randomization tests under an approximate symmetry assumption. *Econometrica*, 85(3), 1013–1030. DOI: [10.3982/ECTA13081](https://doi.org/10.3982/ECTA13081).

Demšar, J. (2006). Statistical comparisons of classifiers over multiple data sets. *Journal of Machine Learning Research*, 7, 1–30. [Texto e metadados](https://jmlr.org/papers/v7/demsar06a.html).

Gao, Z., Shi, X., Wang, H. et al. (2022). Earthformer: Exploring space-time transformers for Earth system forecasting. *Advances in Neural Information Processing Systems*, 35, 25390–25403. DOI: [10.52202/068431-1841](https://doi.org/10.52202/068431-1841).

Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. [Registro](https://www.jstor.org/stable/4615733).

Hyndman, R. J. e Athanasopoulos, G. (2021). *Forecasting: Principles and Practice*. 3. ed. OTexts. [Seção 9.6, estimação e seleção de ordens](https://otexts.com/fpp3/arima.html#estimation-and-order-selection).

Hyndman, R. J. e Khandakar, Y. (2008). Automatic time series forecasting: The forecast package for R. *Journal of Statistical Software*, 27(3), 1–22. DOI: [10.18637/jss.v027.i03](https://doi.org/10.18637/jss.v027.i03).

Hyndman, R. J. e Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting*, 22(4), 679–688. DOI: [10.1016/j.ijforecast.2006.03.001](https://doi.org/10.1016/j.ijforecast.2006.03.001).

Jones, L. V. e Tukey, J. W. (2000). A sensible formulation of the significance test. *Psychological Methods*, 5(4), 411–414. DOI: [10.1037/1082-989X.5.4.411](https://doi.org/10.1037/1082-989X.5.4.411).

Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics*, 17(3), 1217–1241. DOI: [10.1214/aos/1176347265](https://doi.org/10.1214/aos/1176347265).

Mardani, M., Brenowitz, N., Cohen, Y. et al. (2025). Residual corrective diffusion modeling for km-scale atmospheric downscaling. *Communications Earth & Environment*, 6, 124. DOI: [10.1038/s43247-025-02042-5](https://doi.org/10.1038/s43247-025-02042-5).

Pfeifer, P. E. e Deutsch, S. J. (1980). A three-stage iterative procedure for space-time modeling. *Technometrics*, 22(1), 35–47. DOI: [10.2307/1268381](https://doi.org/10.2307/1268381).

Savitzky, A. e Golay, M. J. E. (1964). Smoothing and differentiation of data by simplified least squares procedures. *Analytical Chemistry*, 36(8), 1627–1639. DOI: [10.1021/ac60214a047](https://doi.org/10.1021/ac60214a047).

Wasserstein, R. L. e Lazar, N. A. (2016). The ASA's statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133. DOI: [10.1080/00031305.2016.1154108](https://doi.org/10.1080/00031305.2016.1154108).

**Fontes institucionais dos dados, conforme registradas no material de origem:** [IBGE — biomas](https://www.ibge.gov.br/geociencias/informacoes-ambientais/vegetacao/15842-biomas.html); [MapBiomas — metodologia](https://brasil.mapbiomas.org/iniciativas-e-produtos/metodologia-mapbiomas/visao-geral/); [INPE — CBERS/WFI](https://data.inpe.br/bdc/stac/v1/collections/CBERS-WFI-8D-1); [NOAA/NCEI — OISST](https://www.ncei.noaa.gov/products/optimum-interpolation-sst); [NOAA/NESDIS — ABI](https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/advanced-baseline-imager-abi). As datas de acesso de 19 de outubro de 2026 pertencem ao registro anterior; esta revisão não certifica uma nova aquisição dessas fontes.

**Uso de IA.** O Claude (Anthropic) foi utilizado como apoio à redação e à revisão textual. O autor mantém a responsabilidade pelo conteúdo, pelo método, pela execução e pelas decisões científicas.

**Licenças.** Mantêm-se as licenças declaradas nos materiais de origem: CC BY 4.0 para texto, figuras e dados do suplemento; MIT para os scripts, observadas as licenças das dependências.
