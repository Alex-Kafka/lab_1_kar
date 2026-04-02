# -*- coding: utf-8 -*-
from datetime import date

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, Column, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship


db = SQLAlchemy()


class Gorod(db.Model):
    __tablename__ = 'Город'

    kod = Column('Код_города', Integer, primary_key=True, autoincrement=True)
    nazvanie = Column('Название_города', String(100), nullable=False)

    rajony = relationship('Rajon', backref='gorod', lazy='dynamic')

    def __repr__(self):
        return f'<Город {self.nazvanie}>'

    def kvartir_count(self):
        return sum(r.kvartir_count() for r in self.rajony)


class Rajon(db.Model):
    __tablename__ = 'Район'

    kod = Column('Код_района', Integer, primary_key=True, autoincrement=True)
    nazvanie = Column('Название_района', String(100), nullable=False)
    kod_goroda = Column('Код_города', Integer, ForeignKey('Город.Код_города'), nullable=False)

    ulicy = relationship('Ulitsa', backref='rajon', lazy='dynamic')

    def __repr__(self):
        return f'<Район {self.nazvanie}>'

    def kvartir_count(self):
        return sum(u.kvartiry.count() for u in self.ulicy)


class Ulitsa(db.Model):
    __tablename__ = 'Улица'

    kod = Column('Код_улицы', Integer, primary_key=True, autoincrement=True)
    nazvanie = Column('Название_улицы', String(150), nullable=False)
    kod_rajona = Column('Код_района', Integer, ForeignKey('Район.Код_района'), nullable=False)

    kvartiry = relationship('Kvartira', backref='ulitsa', lazy='dynamic')

    def __repr__(self):
        return f'<Улица {self.nazvanie}>'


class Kvartira(db.Model):
    __tablename__ = 'Квартира'

    kod = Column('Код_квартиры', Integer, primary_key=True, autoincrement=True)
    kod_ulicy = Column('Код_улицы', Integer, ForeignKey('Улица.Код_улицы'), nullable=False)
    kolvo_komnat = Column('Кол_во_комнат', Integer, nullable=False)
    ploshad = Column('Площадь', Numeric(10, 2), nullable=False)
    etazh = Column('Этаж', Integer, nullable=False)
    kolvo_etazhey_doma = Column('Кол_во_этажей_дома', Integer, nullable=False)
    balkon = Column('Балкон', Boolean)
    sostoyanie = Column('Состояние', String(50), nullable=False)
    opisanie = Column('Описание', String(200))

    zayavki = relationship('Zayavka', backref='kvartira', lazy='dynamic')
    yuridicheskaya_info = relationship('YuridicheskayaInf', backref='kvartira', uselist=False)
    tochki_publikacii = relationship('TochkaPublikacii', backref='kvartira', lazy='dynamic')

    def __repr__(self):
        return f'<Квартира {self.kod}>'

    @property
    def obshaya_ploshad(self):
        """Совместимость со старыми шаблонами/роутами."""
        return self.ploshad

    @obshaya_ploshad.setter
    def obshaya_ploshad(self, value):
        self.ploshad = value

    @property
    def etazhnost_doma(self):
        """Совместимость со старыми шаблонами/роутами."""
        return self.kolvo_etazhey_doma

    @etazhnost_doma.setter
    def etazhnost_doma(self, value):
        self.kolvo_etazhey_doma = value

    @property
    def balkon_label(self):
        return 'Да' if self.balkon else 'Нет'

    @property
    def adres(self):
        u = self.ulitsa
        if not u:
            return ''
        r = u.rajon
        g = r.gorod if r else None
        parts = [g.nazvanie if g else '', r.nazvanie if r else '', u.nazvanie]
        return ', '.join(p for p in parts if p)


class Klient(db.Model):
    __tablename__ = 'Клиент'

    kod = Column('Код_клиента', Integer, primary_key=True, autoincrement=True)
    fio = Column('ФИО_клиента', String(200), nullable=False)
    telefon = Column('Телефон', String(20), nullable=False)
    email = Column('email', String(100))
    pasport = Column('Паспорт', String(50), nullable=False, unique=True)

    zayavki = relationship('Zayavka', backref='klient', lazy='dynamic')

    def __repr__(self):
        return f'<Клиент {self.fio}>'

    def kvartiry_count(self):
        return self.zayavki.count()


class Zayavka(db.Model):
    __tablename__ = 'Заявка'

    kod = Column('Код_заявки', Integer, primary_key=True, autoincrement=True)
    kod_klienta = Column('Код_клиента', Integer, ForeignKey('Клиент.Код_клиента'), nullable=False)
    kod_kvartiry = Column('Код_квартиры', Integer, ForeignKey('Квартира.Код_квартиры'), nullable=False)
    data_sozdaniya = Column('Дата_создания_заявки', Date, nullable=False, default=date.today)
    status = Column('Статус_заявки', String(50), nullable=False)
    kommentarij = Column('Комментарии', String(150))

    def __repr__(self):
        return f'<Заявка {self.kod}>'


class YuridicheskayaInf(db.Model):
    __tablename__ = 'Юридическая_инф'

    kod = Column('Код_юридической_инф', Integer, primary_key=True, autoincrement=True)
    kod_kvartiry = Column('Код_квартиры', Integer, ForeignKey('Квартира.Код_квартиры'), nullable=False)
    tip_sobstvennosti = Column('Тип_собственности', String(100), nullable=False)
    tip_dokumenta_pravoobladaniya = Column('Тип_документа_правообладания', String(100), nullable=False)

    def __repr__(self):
        return f'<Юридическая_инф {self.kod}>'


class TochkaPublikacii(db.Model):
    __tablename__ = 'Точка_публикации'

    kod = Column('Код_точки_публикации', Integer, primary_key=True, autoincrement=True)
    kod_kvartiry = Column('Код_квартиры', Integer, ForeignKey('Квартира.Код_квартиры'), nullable=False)
    nazvanie_ploshadki = Column('Название_площадки', String(100), nullable=False)
    cena_razmeshcheniya = Column('Цена_размещения', Integer, nullable=False)

    def __repr__(self):
        return f'<Точка_публикации {self.nazvanie_ploshadki}>'
