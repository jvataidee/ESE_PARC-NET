# SPARC-Net — Projeto Final

Materiais complementares do artigo **Protocolo experimental de avaliação do SPARC-Net para previsão em séries temporais de imagens de satélite**.

O SPARC-Net (*Seasonal Pooled ARIMA Residual Correction Network*) combina um SARIMA com parâmetros compartilhados por região, um termo sazonal sobre os resíduos prequenciais e uma rede convolucional que prevê o resíduo restante a partir de mapas da vizinhança.

- [Mapa das áreas de estudo](supplementary/figures/mapa_biomas.png)
- [Diagrama do SPARC-Net](supplementary/figures/diagrama_sparcnet.png)
- [Dados geográficos e máscaras](supplementary/regions/)
- [Scripts das figuras](supplementary/scripts/)
- [Detalhes do protocolo experimental](supplementary/protocolo_suplementar.md)

O mapa conserva o estilo original e apresenta os centros de amostragem e os recortes GOES-16/OISST. Os arquivos de `regions/` foram extraídos do pacote fornecido com o projeto. Para reproduzir o mapa a partir do script original, são necessárias as configurações e dependências do projeto principal `sits-forecasting`. O diagrama é gerado por `supplementary/scripts/generate_sparcnet_flow.py`, que depende só de `numpy` e `matplotlib`.

**DOI (Zenodo):** https://doi.org/10.5281/zenodo.24094117 (versão anterior, com o PARC-Net)
