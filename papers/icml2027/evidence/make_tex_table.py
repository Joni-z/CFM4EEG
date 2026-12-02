"""Write main-table.tex from main-table.csv: per model, the initialization with the higher mean."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLS = [('tuev', r'TUEV $\kappa$'), ('tusz', 'TUSZ AUC-PR'), ('iiic', r'IIIC $\kappa$'),
        ('isruc', r'ISRUC $\kappa$'), ('chbmit', 'CHB-MIT AUC-PR')]
best = {}
for t in csv.DictReader((HERE / 'main-table.csv').open(encoding='utf-8-sig')):
    if t['comparison_use'] != 'descriptive comparison':
        continue
    k = t['model'], t['dataset'].lower().replace('-', '').replace('_', '')
    if k not in best or float(t['primary_mean']) > float(best[k]['primary_mean']):
        best[k] = t
models = ['EEGNet', 'EEGConformer', 'SPaRCNet', 'ContraWR', 'CNN-Transformer', 'FFCL', 'ST-Transformer',
          'BIOT', 'LaBraM', 'CBraMod', 'EEGPT', 'CSBrain', 'REVE', 'TFM-Tokenizer']
assert set(models) == {m for m, _ in best if not m.startswith('CfFT')}
top = {d: max(float(t['primary_mean']) for (m, x), t in best.items() if x == d) for d, _ in COLS}


def cell(m, d):
    t = best.get((m, d))
    if t is None:
        return '--'
    v = f"{float(t['primary_mean']):.3f}"
    v = rf'\textbf{{{v}}}' if float(t['primary_mean']) == top[d] else v
    v += r'$^\dagger$' if t['initialization'] == 'pretrained' else ''
    return v + (rf" {{\scriptsize$\pm${float(t['primary_sd']):.3f}}}" if t['primary_sd'] else '')


lines = [r'\begin{tabular}{l' + 'c' * len(COLS) + '}', r'\toprule', 'Model & ' + ' & '.join(c for _, c in COLS) + r'\\', r'\midrule']
lines += [m + ' & ' + ' & '.join(cell(m, d) for d, _ in COLS) + r'\\' for m in models]
ours = next(m for m, _ in best if m.startswith('CfFT'))
lines += [r'\midrule', 'CfFT & ' + ' & '.join(cell(ours, d) for d, _ in COLS) + r'\\', r'\bottomrule', r'\end{tabular}']
(HERE / 'main-table.tex').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
