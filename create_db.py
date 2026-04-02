#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Создание базы данных RealEstateDB на основе файла init_db.sql.

Перед запуском:
  1. Убедитесь, что установлен и запущен сервер MySQL.
  2. Установите пакет PyMySQL:

        pip install PyMySQL

  3. При необходимости укажите параметры подключения (HOST, USER, PASSWORD).
"""

import os
from typing import List

import pymysql


HOST = os.environ.get("MYSQL_HOST", "localhost")
USER = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
PORT = int(os.environ.get("MYSQL_PORT", "3306"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQL_FILE = os.path.join(BASE_DIR, "init_db.sql")


def load_sql_statements(path: str) -> List[str]:
    """Грубое разбиение файла init_db.sql на отдельные операторы по ';'."""
    with open(path, "r", encoding="utf-8") as f:
        sql = f.read()

    statements: List[str] = []
    buffer: List[str] = []

    for line in sql.splitlines():
        stripped = line.strip()
        # Пропускаем пустые строки и комментарии
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(buffer))
            buffer = []

    if buffer:
        statements.append("\n".join(buffer))

    return statements


def main() -> None:
    if not os.path.exists(SQL_FILE):
        raise SystemExit(f"Не найден файл SQL: {SQL_FILE}")

    statements = load_sql_statements(SQL_FILE)
    print(f"Прочитано SQL-операторов: {len(statements)}")
    print(f"Подключение к MySQL: host={HOST}, user={USER}, port={PORT}")

    # Подключаемся без указания конкретной базы (CREATE DATABASE есть в скрипте)
    conn = pymysql.connect(
        host=HOST,
        user=USER,
        password=PASSWORD,
        port=PORT,
        charset="utf8mb4",
        autocommit=True,
    )

    try:
        with conn.cursor() as cur:
            for idx, stmt in enumerate(statements, start=1):
                print(f"Выполняю {idx}/{len(statements)}...")
                cur.execute(stmt)
        print("База данных RealEstateDB успешно создана и заполнена.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

