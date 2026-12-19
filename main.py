import argparse
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sensor import read_weight
from receiver import Receiver, ticks
from processing import analyse
from storage import ROOT, connect, writer_cipher, save_measurement


def run(count=61, live=True, folder=ROOT, source=read_weight):
    device = Receiver(source)
    session = uuid4().hex
    with connect(folder, create=True) as db:
        cipher = writer_cipher(db, folder)
        capacity, threshold = db.execute(
            'SELECT capacity_g, threshold_pct FROM feeders JOIN sensors '
            'ON feeders.id=sensors.feeder_id WHERE sensors.id=1').fetchone()
        start = datetime.now(timezone.utc)
        saved = 0
        print('Время   Датчик    Код    После АЦП   Среднее    Запас    Состояние')
        for t in ticks(count, live):
            sample = device.receive(t)
            if sample is None:
                print(f'{t:4.0f} с   Ошибка измерения, отсчёт пропущен')
                continue
            x, code, q, crc = sample
            avg, level, low = analyse(device.buffer, capacity, threshold)
            stamp = (start + timedelta(seconds=t)).isoformat(timespec='microseconds')
            record = dict(sensor_id=1, measured_at=stamp, session=session, time_s=t,
                          raw_g=x, code=code, quantized_g=q, crc32=f'{crc:08X}',
                          mean_g=avg, level_pct=level, low=low, capacity_g=capacity,
                          threshold_pct=threshold)
            save_measurement(db, cipher, record)
            saved += 1
            status = 'Пора пополнить кормушку' if low else 'Корма достаточно'
            print(f'{t:3.0f} с {x:7.2f} г  {code:4d}   {q:7.2f} г {avg:7.2f} г  {level:5.2f}%   {status}', flush=True)
        total = db.execute('SELECT count(*) FROM measurements').fetchone()[0]
        print(f'Сеанс {session[:8]}  |  Новых записей: {saved}  |  Всего в БД: {total}')
        print(folder / 'data' / 'feeder.db')
    return session


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fast', action='store_true')
    parser.add_argument('--count', type=int, default=61)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('Нужно хотя бы одно измерение')
    try:
        run(args.count, not args.fast)
    except ValueError as exc:
        raise SystemExit(str(exc))
