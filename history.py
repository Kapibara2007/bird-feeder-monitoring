import argparse
from datetime import datetime, timezone
from crypto import load_cipher
from storage import ROOT, connect, get_measurements


def utc(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec='microseconds')


def show():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', action='store_true')
    parser.add_argument('--sensor', type=int, default=1)
    parser.add_argument('--start', type=utc)
    parser.add_argument('--end', type=utc)
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('Лимит должен быть положительным')
    if args.start and args.end and args.start >= args.end:
        parser.error('Начало периода должно предшествовать концу')
    with connect() as db:
        if args.raw:
            if args.start or args.end or args.all:
                parser.error('Для просмотра периода уберите --raw')
            for name in ('users', 'feeders', 'sensors', 'measurements'):
                print(f'{name:15}', db.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0])
            print('  ID  Датчик  Дата и время UTC               encrypted_data (начало BLOB)')
            rows = db.execute('SELECT * FROM measurements WHERE sensor_id=? ORDER BY id DESC LIMIT ?',
                              (args.sensor, args.limit or 5)).fetchall()
            for i, sensor, stamp, token in reversed(rows):
                print(f'{i:4}  {sensor:6}  {stamp[:26]}     {token[:36].decode("ascii", "replace")}...')
            return
        rows = get_measurements(db, load_cipher(ROOT), args.sensor, args.start, args.end,
                                not (args.all or args.start or args.end))
        if args.limit:
            rows = rows[-args.limit:]
        print('  ID  Сеанс     Дата и время UTC       Сек   После АЦП   Среднее   Запас')
        for r in rows:
            print(f"{r['id']:4}  {r['session'][:8]}  {r['measured_at'][:19]}  {r['time_s']:4.0f}"
                  f"   {r['quantized_g']:7.2f} г {r['mean_g']:7.2f} г {r['level_pct']:6.2f}%")
        print('Показано записей:', len(rows))


if __name__ == '__main__':
    try:
        show()
    except ValueError as exc:
        raise SystemExit(str(exc))
