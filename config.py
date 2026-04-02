# -*- coding: utf-8 -*-
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    # По умолчанию используем SQLite-файл в instance/
    # Примеры:
    #   SQLite: sqlite:///realty.db
    #   MySQL:  mysql+pymysql://user:password@localhost/RealEstateDB
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///realty.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {}


# Справочник доступных площадок публикации (название, цена размещения)
PLATFORMS = [
    ('Avito.ru', 15000),
    ('Cian.ru', 12000),
    ('Yandex.Nedvizhimost', 11000),
    ('Domofond.ru', 10000),
]
