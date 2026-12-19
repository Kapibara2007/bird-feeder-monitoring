import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from storage import ROOT, connect, get_measurements
from crypto import load_cipher


def plot(folder=ROOT):
    with connect(folder) as db:
        rows = get_measurements(db, load_cipher(folder), latest=True)
    if not rows:
        raise ValueError('Нет данных датчика 1')
    output = folder / 'results'
    output.mkdir(exist_ok=True)
    times = [r['time_s'] for r in rows]
    threshold = rows[0]['threshold_pct']
    limit = threshold * rows[0]['capacity_g'] / 100
    for filename, title, unit, bound in [
            ('signal', 'Масса корма до и после сглаживания', 'Масса, г', limit),
            ('level', 'Наполненность кормушки', 'Запас, %', threshold)]:
        fig, ax = plt.subplots(figsize=(10, 4.7), layout='constrained')
        ax.set_title(title, loc='left', fontsize=16, pad=12)
        ax.set(xlabel='Время от начала сеанса, с', ylabel=unit)
        ax.grid(axis='y', alpha=.24)
        ax.spines[['top', 'right']].set_visible(False)
        if filename == 'signal':
            ax.plot(times, [r['quantized_g'] for r in rows], 'o-', color='#426994',
                    ms=3, label='После АЦП')
            ax.plot(times, [r['mean_g'] for r in rows], '.-', color='#007768',
                    lw=2.4, label='Скользящее среднее')
        else:
            levels = [r['level_pct'] for r in rows]
            ax.plot(times, levels, '.-', color='#007768', lw=2.4, label='Запас корма')
            ax.fill_between(times, levels, bound, where=[r['low'] for r in rows],
                            interpolate=True, color='#ffcfaa', label='Ниже порога')
        ax.axhline(bound, color='#BA501D', ls='--', label=f'Порог {bound:g} {unit[-1]}')
        ax.legend(loc='upper center', bbox_to_anchor=(.5, -.16), ncol=3, frameon=False)
        path = output / (filename + '.png')
        fig.savefig(path, dpi=180)
        plt.close(fig)
        print(path)


if __name__ == '__main__':
    try:
        plot()
    except ValueError as exc:
        raise SystemExit(str(exc))
