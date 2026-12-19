import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from sensor import read_weight
from main import ROOT, run
from processing import THRESHOLD, CAPACITY
from adc import STEP

BLUE, GREEN, RED = '#386698', '#007768', '#BA501D'
OUT = ROOT / 'results'


def axes(title, ylabel='Масса, г'):
    fig, ax = plt.subplots(figsize=(10, 4.7), layout='constrained')
    ax.set_title(title, loc='left', fontsize=15, pad=14)
    ax.set(xlabel='Время, с', ylabel=ylabel)
    ax.grid(axis='y', alpha=.23)
    ax.spines[['top', 'right']].set_visible(False)
    return ax


def save(ax, name):
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.16), ncol=3, frameon=False)
    ax.figure.savefig(OUT / name, dpi=200)
    plt.close(ax.figure)
    print('Сохранено:', OUT / name)


def plot():
    path = OUT / 'measurements.csv'
    if not path.exists():
        run(live=False)
    with path.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    if not rows or 'quantized_g' not in rows[0]:
        raise SystemExit('Сначала запустите python main.py --fast')
    t, raw, q, avg = [[float(r[k]) for r in rows]
                      for k in ('time_s', 'raw_g', 'quantized_g', 'mean_g')]
    n = sum(v <= t[0] + 12 for v in t)
    grid = [t[0] + i / 100 for i in range(round((t[n-1]-t[0])*100)+1)]
    ax = axes('Дискретизация сигнала с частотой 1 Гц')
    ax.plot(grid, [read_weight(v) for v in grid], color=BLUE, label='Модель датчика')
    ax.scatter(t[:n], raw[:n], color=GREEN, s=48, edgecolor='white', zorder=3,
               label='Отсчёты раз в секунду')
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    save(ax, 'sampling.png')

    ax = axes('Квантование сигнала на 12-разрядном АЦП')
    n = min(4, len(t))
    ax.plot(t[:n], raw[:n], 'o--', color=BLUE, label='До преобразования')
    ax.plot(t[:n], q[:n], 's-', color=GREEN, label='После квантования')
    ax.vlines(t[:n], raw[:n], q[:n], colors=RED, lw=2, label='Ошибка квантования')
    ax.set_xticks(t[:n])
    ax.set_yticks([q[0]+k*STEP for k in range(-2, 5)] if t[:n] == list(range(n)) else q[:n])
    ax.ticklabel_format(axis='y', useOffset=False)
    save(ax, 'quantization.png')

    ax = axes('Масса корма до и после сглаживания')
    ax.plot(t, q, 'o-', ms=3, color=BLUE, label='После АЦП')
    ax.plot(t, avg, color=GREEN, lw=2.5, label='Среднее по 5 измерениям')
    ax.axhline(CAPACITY * THRESHOLD / 100, color=RED, ls='--', label='Порог 100 г')
    for event, label in [(15, 'Посадка птицы'), (45, 'Пополнение')]:
        if event in t:
            ax.annotate(label, (event, q[t.index(event)]), xytext=(-18, -3),
                        textcoords='offset points', ha='right', arrowprops=dict(arrowstyle='->'))
    save(ax, 'signal.png')


if __name__ == '__main__':
    plot()
