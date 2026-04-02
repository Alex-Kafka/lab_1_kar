#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт пересоздания базы данных с корректной схемой
"""

from models import db
from app import create_app
import os
import sys

# Добавляем текущую папку в путь для импорта
sys.path.insert(0, os.path.dirname(__file__))


def recreate_db():
    """Удалить и создать новую БД"""
    app = create_app()

    with app.app_context():
        # Удаляем все таблицы
        print("Удаление старых таблиц...")
        db.drop_all()

        # Создаём новые таблицы
        print("Создание новых таблиц...")
        db.create_all()

        print("✓ База данных успешно пересоздана!")


if __name__ == '__main__':
    recreate_db()
