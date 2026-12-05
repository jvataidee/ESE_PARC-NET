"""Exporta o protocolo experimental em PNG na pasta figures."""

from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle


FIG_W, FIG_H = 8.6, 2.18
INK, SUB, EDGE, FILL = '0.08', '0.25', '0.35', '0.975'
plt.rcParams.update({
    'font.family': 'STIXGeneral',
    'mathtext.fontset': 'stix',
    'font.size': 8,
})

fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor='white')
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, FIG_W), ylim=(0, FIG_H))
ax.set_axis_off()

left, right = 0.12, 8.48
gap, box_y, box_h = 0.20, 0.92, 1.03
stages = [
    ('preparo causal', ['observações e máscaras', 'agregação mensal dos terrestres', 'LOCF, com suavização nos mensais']),
    ('busca e seleção', ['ordem da base por AICc', 'ajuste das tentativas no treino', 'seleção na validação']),
    ('reajuste', ['base, corretor e pesos', 'ajuste nos 85% iniciais', 'configuração fixada para o teste']),
    ('teste retido', ['previsões de um passo', 'parâmetros fixos', 'MASE pareado e cobertura']),
]
box_w = (right - left - (len(stages) - 1) * gap) / len(stages)
for i, (title, lines) in enumerate(stages):
    x = left + i * (box_w + gap)
    middle = x + box_w / 2
    ax.add_patch(Rectangle((x, box_y), box_w, box_h, facecolor=FILL,
                           edgecolor=EDGE, linewidth=0.65))
    ax.text(middle, 1.78, title, ha='center', va='center', fontsize=8,
            fontweight='bold', color=INK)
    for j, line in enumerate(lines):
        ax.text(middle, 1.51 - 0.20 * j, line, ha='center', va='center',
                fontsize=7.8, color=SUB)
    if i < len(stages) - 1:
        ax.add_patch(FancyArrowPatch((x + box_w, 1.43), (x + box_w + gap, 1.43),
                                     arrowstyle='-|>', mutation_scale=8.5,
                                     linewidth=0.75, color='0.28', shrinkA=0, shrinkB=0))

# A largura dos segmentos corresponde à fração temporal de cada partição.
ax.text(left, 0.69, 'partição cronológica de cada série', ha='left', va='center',
        fontsize=8, fontweight='bold', color=INK)
partitions = [
    ('Treino (70%)', 0.70, '0.94', INK),
    ('Validação (15%)', 0.15, '0.81', INK),
    ('Teste (15%)', 0.15, '0.34', 'white'),
]
x = left
for label, fraction, fill, color in partitions:
    width = (right - left) * fraction
    ax.add_patch(Rectangle((x, 0.22), width, 0.33, facecolor=fill,
                           edgecolor=EDGE, linewidth=0.65))
    ax.text(x + width / 2, 0.385, label, ha='center', va='center', fontsize=8,
            color=color)
    x += width

out = Path(__file__).resolve().parent.parent / 'figures'
out.mkdir(parents=True, exist_ok=True)
path = out / 'diagrama_protocolo.png'
fig.savefig(path, dpi=600, facecolor='white')
print(path)
plt.close(fig)
