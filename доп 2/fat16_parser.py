#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Простой парсер для чтения файлов из дампа FAT16
"""

import os
import struct

print("╔══════════════════════════════════════════════════════════╗")
print("║              Чтение текстовых файлов и дампа             ║")
print("║                     v1.0 - 2025                          ║")
print("╚══════════════════════════════════════════════════════════╝")
print()
def read_fat16_dump(dump_path):
    """Читает дамп FAT16 и извлекает файлы"""

    # Запрашиваем путь к дампу
    print("\n" + "=" * 60)
    print(" ЧТЕНИЕ ДАМПА FAT16")
    print("=" * 60)

    if not os.path.exists(dump_path):
        print(f" Файл не найден: {dump_path}")
        return None

    # Читаем весь дамп
    print(" Загрузка дампа...")
    with open(dump_path, 'rb') as f:
        data = f.read()

    print(f" Загружено {len(data):,} байт")

    # Парсим загрузочный сектор
    print("\n Анализ структуры...")

    if len(data) < 512:
        print(" Дамп слишком мал")
        return None

    # Читаем параметры FAT16
    try:
        bytes_per_sector = struct.unpack_from('<H', data, 11)[0]
        sectors_per_cluster = data[13]
        reserved_sectors = struct.unpack_from('<H', data, 14)[0]
        num_fats = data[16]
        root_entries = struct.unpack_from('<H', data, 17)[0]
        sectors_per_fat = struct.unpack_from('<H', data, 22)[0]

        print(f"   • Байт/сектор: {bytes_per_sector}")
        print(f"   • Зарезервировано секторов: {reserved_sectors}")
        print(f"   • Записей в корневом каталоге: {root_entries}")

        # Вычисляем смещения
        fat_offset = reserved_sectors * bytes_per_sector
        root_dir_offset = fat_offset + (num_fats * sectors_per_fat * bytes_per_sector)
        data_offset = root_dir_offset + (root_entries * 32)

        print(f"   • Смещение каталога: 0x{root_dir_offset:X}")
        print(f"   • Смещение данных: 0x{data_offset:X}")

    except Exception as e:
        print(f" Ошибка чтения структуры: {e}")
        # Используем значения по умолчанию
        bytes_per_sector = 512
        root_dir_offset = 0x2600  # Типичное для FAT16
        data_offset = 0x4200
        root_entries = 512

    # Читаем корневой каталог
    print("\n Чтение файлов...")
    files = []

    for i in range(root_entries):
        offset = root_dir_offset + (i * 32)

        if offset + 32 > len(data):
            break

        entry = data[offset:offset + 32]

        # Конец каталога
        if entry[0] == 0x00:
            break

        # Удаленный файл
        if entry[0] == 0xE5:
            continue

        # Читаем имя
        filename = entry[0:8].decode('ascii', errors='ignore').strip()
        ext = entry[8:11].decode('ascii', errors='ignore').strip()

        if not filename:
            continue

        # Атрибуты
        attr = entry[11]
        if attr & 0x10:  # Каталог
            continue
        if attr & 0x08:  # Метка тома
            continue

        # Номер первого кластера и размер
        first_cluster = struct.unpack_from('<H', entry, 26)[0]
        file_size = struct.unpack_from('<I', entry, 28)[0]

        if file_size == 0:
            continue

        # Формируем имя
        if ext:
            name = f"{filename}.{ext}"
        else:
            name = filename

        name = name.rstrip()

        # Читаем содержимое файла
        content = None
        if first_cluster >= 2:
            cluster_size = bytes_per_sector * sectors_per_cluster
            file_offset = data_offset + ((first_cluster - 2) * cluster_size)

            if file_offset < len(data):
                end_offset = min(file_offset + file_size, len(data))
                content = data[file_offset:end_offset]

        files.append({
            'name': name,
            'size': file_size,
            'cluster': first_cluster,
            'content': content,
            'offset': offset
        })

    return files


def interactive_mode():
    """Интерактивный режим работы"""

    # Запрашиваем путь к дампу
    while True:
        print("\n" + "=" * 60)
        print(" ВВЕДИТЕ ПУТЬ К ФАЙЛУ ДАМПА")
        print("=" * 60)
       
        print()

        path = input("Путь: ").strip()

        # Убираем кавычки
        if (path.startswith('"') and path.endswith('"')) or \
                (path.startswith("'") and path.endswith("'")):
            path = path[1:-1]

        if os.path.exists(path):
            break
        else:
            print(f"\n Файл не найден: {path}")

    # Читаем дамп
    files = read_fat16_dump(path)

    if not files:
        print("\nФайлы не найдены в дампе")
        return

    print(f"\n Найдено {len(files)} файлов")

    # Показываем список файлов
    while True:
        print("\n" + "=" * 60)
        print(" СПИСОК ФАЙЛОВ:")
        print("=" * 60)

        for i, file in enumerate(files):
            size_mb = file['size'] / 1024 / 1024
            size_str = f"{file['size']:,} байт"
            if size_mb >= 1:
                size_str = f"{size_mb:.1f} MB"

            print(f"{i + 1:3}. {file['name']:<30} {size_str:>15}")

        print("\n" + "-" * 60)
        print("Команды:")
        print("  номер - прочитать файл")
        print("  s номер - сохранить файл")
        print("  q - выход")
        print("-" * 60)

        cmd = input("\nВведите команду: ").strip().lower()

        if cmd == 'q':
            print("\n Выход...")
            break

        elif cmd.startswith('s '):
            # Сохранение файла
            try:
                num = int(cmd[2:]) - 1
                if 0 <= num < len(files):
                    file = files[num]

                    # Предлагаем имя файла
                    default_name = file['name']
                    save_name = input(f"Имя файла [{default_name}]: ").strip()
                    if not save_name:
                        save_name = default_name

                    if file['content']:
                        with open(save_name, 'wb') as f:
                            f.write(file['content'])
                        print(f" Файл сохранен как '{save_name}'")
                    else:
                        print(" Содержимое файла недоступно")
                else:
                    print(" Неверный номер файла")
            except:
                print(" Ошибка ввода")

        else:
            # Чтение файла
            try:
                num = int(cmd) - 1
                if 0 <= num < len(files):
                    file = files[num]

                    print("\n" + "=" * 60)
                    print(f" ФАЙЛ: {file['name']}")
                    print(f" Размер: {file['size']:,} байт")
                    print(f" Кластер: {file['cluster']}")
                    print("=" * 60)

                    if file['content']:
                        # Пробуем декодировать как текст
                        try:
                            text = file['content'].decode('utf-8')
                            is_text = True
                        except:
                            try:
                                text = file['content'].decode('ascii', errors='ignore')
                                is_text = True
                            except:
                                text = file['content'][:100].hex(' ')
                                is_text = False

                        if is_text:
                            print("\n ТЕКСТОВОЕ СОДЕРЖИМОЕ:")
                            print("-" * 40)
                            # Ограничиваем вывод
                            if len(text) > 2000:
                                print(text[:2000])
                                print(f"\n... [показано 2000 из {len(text)} символов] ...")
                            else:
                                print(text)
                        else:
                            print("\n БИНАРНЫЕ ДАННЫЕ (первые 100 байт):")
                            print("-" * 40)
                            print(text)
                    else:
                        print("\n Содержимое файла не может быть прочитано")

                    input("\n↵ Нажмите Enter для продолжения...")
                else:
                    print(" Неверный номер файла")
            except ValueError:
                print(" Введите номер файла или команду")


if __name__ == "__main__":
    interactive_mode()