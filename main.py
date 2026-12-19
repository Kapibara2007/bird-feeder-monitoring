import argparse
import csv
from pathlib import Path
from sensor import read_weight
from receiver import Receiver, ticks
from processing import analyse

ROOT = Path(__file__).resolve().parent


def run(count=61, live=True, folder=ROOT / 'results', source=read_weight):
    folder.mkdir(parents=True, exist_ok=True)
    device = Receiver(source)
    path = folder / 'measurements.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(['sensor_id', 'time_s', 'raw_g', 'code', 'quantized_g', 'crc32', 'mean_g', 'level_pct', 'low'])
        print('Время     Датчик    Код    После АЦП   Среднее     Запас     Состояние')
        for t in ticks(count, live):
            sample = device.receive(t)
            if sample is None:
                print(f'{t:4.0f} с    Ошибка измерения, отсчёт пропущен')
                continue
            x, code, q, crc = sample
            avg, level, low = analyse(device.buffer)
            status = 'Пора пополнить кормушку' if low else 'Корма достаточно'
            print(f'{t:4.0f} с  {x:7.2f} г  {code:4d}   {q:7.2f} г  {avg:7.2f} г   {level:5.2f}%    {status}', flush=True)
            writer.writerow([1, t, x, code, q, f"{crc:08X}", avg, level, int(low)])
    print('Данные сохранены:', path)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Мониторинг уличной кормушки')
    parser.add_argument('--fast', action='store_true', help='без ожидания между отсчётами')
    parser.add_argument('--count', type=int, default=61, help='количество отсчётов')
    args = parser.parse_args()
    if args.count < 1:
        parser.error('Количество отсчётов должно быть положительным')
    run(args.count, not args.fast)
