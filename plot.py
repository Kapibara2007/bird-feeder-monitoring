"""Запуск после main.py. Требуется matplotlib."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from main import ROOT
from processing import THRESHOLD, CAPACITY

folder = ROOT / 'results'
with (folder / 'measurements.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f, delimiter=';'))
t, raw, mean = [[float(r[k]) for r in rows] for k in ('time_s', 'raw_g', 'mean_g')]
fig, ax = plt.subplots(figsize=(11, 5.4), layout='constrained')
ax.set_title('Масса корма до и после сглаживания', loc='left', pad=16, size=17)
ax.plot(t, raw, '.-', color='#5279ab', label='Показания датчика')
ax.plot(t, mean, color='#087561', lw=2.6, label='Среднее по 5 измерениям')
ax.axhline(CAPACITY*THRESHOLD/100, ls='--', color='#b65529', label='Порог 100 г')
if t[-1] >= 60:
    ax.annotate('Посадка птицы', (15,raw[15]), (2,129), arrowprops={'arrowstyle':'->'})
    ax.annotate('Пополнение', (45,raw[45]), (33,126), arrowprops={'arrowstyle':'->'})
ax.set(xlabel='Время, с', ylabel='Масса, г', xlim=(0, max(1,t[-1])))
ax.spines[['top','right']].set_visible(False)
ax.grid(axis='y',alpha=.22)
ax.legend(loc='upper center', bbox_to_anchor=(.5,-.14), ncol=3, frameon=False)
fig.savefig(folder / 'signal.png', dpi=200)
