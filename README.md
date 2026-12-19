# Уличные кормушки для птиц · ЛР № 4 · Вариант 1

Программа получает показания модели датчика веса, обрабатывает их и сохраняет историю в SQLite. Данные измерений шифруются до записи. Для построения графиков достаточно базы и соответствующего ключа.

## Первый запуск на Windows

Откройте папку с main.py в VS Code. В PowerShell с активным виртуальным окружением выполните команды по очереди.

```powershell
python -m pip install -r requirements.txt
python main.py --fast
python history.py --raw
python history.py --limit 5
python test_lab.py
python plot.py
```

Если окружение ещё не создано, выполните `python -m venv .venv` и используйте `.\.venv\Scripts\python.exe` вместо `python` в каждой команде. SQLite входит в стандартную библиотеку Python. Отдельный сервер не требуется.

Команда `python main.py` проводит минутный сеанс с интервалом в одну секунду. Параметр --fast убирает ожидание. В обоих режимах время измерения вычисляется от начала сеанса в UTC с шагом 1 с. В быстром режиме это модельное время, поэтому интервалы двух запусков могут пересекаться. Сеансы различаются по уникальному идентификатору.

## Проверка хранения и чтения

1. Первый запуск создаёт data/feeder.db и secrets/feeder.key. В базу добавляются один пользователь, одна кормушка, один датчик и 61 измерение. При повторном полном запуске будет 122 измерения.
2. Команда `python history.py --raw` выводит число строк в каждой таблице и начала пяти последних зашифрованных записей. Для этого ключ не требуется.
3. Команда `python history.py --limit 5` расшифровывает последние пять записей текущей выборки. Сравните идентификаторы ID в обоих выводах.
4. Команда `python history.py` показывает последний сеанс датчика 1. Предупреждение в модели действует с 37-й по 44-ю секунду. На 45-й секунде запас снова выше 20 %.
5. Команда `python history.py --all --sensor 1` выводит все сеансы этого датчика. Для выборки за период подставьте свои даты в команду ниже. Начало включается, конец исключается. Если смещение не задано, используется UTC.

```powershell
python history.py --sensor 1 --start 2026-12-19T00:00:00 --end 2026-12-20T00:00:00
```

6. Команда `python plot.py` строит results/signal.png и results/level.png по последнему сеансу датчика 1. Новые графики заменяют предыдущие. История в базе сохраняется.
7. Команда `python test_lab.py` запускает 23 теста. Проверки хранилища используют отдельные временные папки и не меняют рабочую базу.

## Как устроена система

Модель sensor.py формирует сигнал. В receiver.py и adc.py он дискретизируется с частотой 1 Гц и преобразуется в 12-разрядный код. integrity.py проверяет CRC32 при передаче. processing.py усредняет до пяти последних отсчётов. Параметры кормушки программа получает из SQLite.

В schema.sql описаны таблицы users, feeders, sensors и measurements. В storage.py реализованы создание базы, запись, чтение и выборка по датчику и периоду. Функции crypto.py используют Fernet. В encrypted_data помещаются исходная и восстановленная масса, код АЦП, CRC32, среднее, запас, состояние, параметры кормушки и идентификатор сеанса. После расшифровки номер датчика и время сверяются с открытыми полями записи.

## Ключ и резервная копия

Шифруется содержимое измерений. Справочники, идентификаторы и время записи открыты. Вывод терминала и графики содержат расшифрованные данные. Доступ к файлу ключа даёт возможность прочитать измерения, поэтому храните его резервную копию отдельно от базы. Если ключ утрачен, новый ключ не восстановит историю. При наличии записей программа не создаёт новый ключ взамен потерянного.

Не публикуйте data, secrets и results. Они исключены в .gitignore. Для переноса истории на другой компьютер закройте программу, сохраните базу и перенесите ключ отдельно по защищённому каналу.

## Схемы

- [Структурная схема](docs/system.png) и [исходник для Draw.io](docs/system.drawio).
- [Связи таблиц](docs/erd.png) и [описание DBML для dbdiagram.io](docs/schema.dbml).
- [Схема приёма сигнала из ЛР № 3](docs/receiver.png).
- [Открыть схему в dbdiagram.io](https://dbdiagram.io/embed#c=VGFibGUgdXNlcnMgewogIGlkIGludGVnZXIgW3BrXQogIG5hbWUgdGV4dCBbbm90IG51bGxdCn0KClRhYmxlIGZlZWRlcnMgewogIGlkIGludGVnZXIgW3BrXQogIHVzZXJfaWQgaW50ZWdlciBbbm90IG51bGwsIHJlZjogPiB1c2Vycy5pZF0KICBsb2NhdGlvbiB0ZXh0IFtub3QgbnVsbF0KICBjYXBhY2l0eV9nIGludGVnZXIgW25vdCBudWxsLCBkZWZhdWx0OiA1MDBdCiAgdGhyZXNob2xkX3BjdCBpbnRlZ2VyIFtub3QgbnVsbCwgZGVmYXVsdDogMjBdCn0KClRhYmxlIHNlbnNvcnMgewogIGlkIGludGVnZXIgW3BrXQogIGZlZWRlcl9pZCBpbnRlZ2VyIFtub3QgbnVsbCwgcmVmOiA%2BIGZlZWRlcnMuaWRdCiAgc2VyaWFsX25vIHRleHQgW3VuaXF1ZSwgbm90IG51bGxdCn0KClRhYmxlIG1lYXN1cmVtZW50cyB7CiAgaWQgaW50ZWdlciBbcGtdCiAgc2Vuc29yX2lkIGludGVnZXIgW25vdCBudWxsLCByZWY6ID4gc2Vuc29ycy5pZF0KICBtZWFzdXJlZF9hdCBkYXRldGltZSBbbm90IG51bGxdCiAgZW5jcnlwdGVkX2RhdGEgYmxvYiBbbm90IG51bGxdCn0K)
