# -*- coding: utf-8 -*-
from datetime import datetime
from decimal import Decimal

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func

from config import PLATFORMS
from models import (
    Klient,
    Kvartira,
    Rajon,
    TochkaPublikacii,
    Ulitsa,
    YuridicheskayaInf,
    Zayavka,
    Gorod,
    db,
)

main_bp = Blueprint('main', __name__)

OWNERSHIP_TYPES = [
    'Частная собственность',
    'Долевая',
    'Общая совместная',
]

DOC_TYPES = [
    'Свидетельство о праве собственности',
    'Договор купли-продажи',
    'Выписка из ЕГРН',
    'Договор социального найма',
    'Договор дарения',
]


# ===================== УТИЛИТЫ =====================

def get_zayavka_or_redirect(zayavka_id):
    z = Zayavka.query.get(zayavka_id)
    if not z:
        flash('Заявка не найдена.', 'error')
        return None
    return z


def parse_bool(value):
    return str(value).strip().lower() in {'1', 'true', 'on', 'да', 'yes'}


def raschet_stoimosti(kvartira):
    """Упрощённый предварительный расчёт: коэффициент * комнаты * площадь * состояние."""
    baza = 85000
    k_komnat = {
        1: 1.0,
        2: 1.15,
        3: 1.32,
        4: 1.48,
        5: 1.62,
    }.get(kvartira.kolvo_komnat, 1.2)
    k_sost = {
        'требует ремонта': 0.72,
        'хорошее': 1.0,
        'отличное': 1.2,
        'евроремонт': 1.28,
    }.get((kvartira.sostoyanie or '').strip().lower(), 1.0)

    stoimost_za_m2 = int(baza * k_komnat * k_sost)
    summa = int(float(kvartira.ploshad) * stoimost_za_m2)
    return summa, stoimost_za_m2


# ===================== ГЛАВНАЯ СТРАНИЦА И СТАТИСТИКА =====================

@main_bp.route('/')
def index():
    all_clients = Klient.query.count()
    all_kvartiry = Kvartira.query.count()
    all_zayavki = Zayavka.query.count()
    all_points = TochkaPublikacii.query.count()

    active_zayavki = Zayavka.query.filter_by(status='Активна').count()
    completed_zayavki = Zayavka.query.filter_by(status='Завершена').count()

    return render_template(
        'admin/dashboard.html',
        all_clients=all_clients,
        all_kvartiry=all_kvartiry,
        all_zayavki=all_zayavki,
        all_points=all_points,
        active_zayavki=active_zayavki,
        completed_zayavki=completed_zayavki,
    )


# ===================== УПРАВЛЕНИЕ КЛИЕНТАМИ =====================

@main_bp.route('/admin/clients')
def admin_clients():
    page = request.args.get('page', 1, type=int)
    klients = Klient.query.order_by(Klient.fio).paginate(page=page, per_page=12)
    return render_template('admin/clients_list.html', klients=klients)


@main_bp.route('/admin/client/<int:client_id>')
def admin_client_detail(client_id):
    klient = Klient.query.get_or_404(client_id)
    zayavki = klient.zayavki.order_by(Zayavka.data_sozdaniya.desc()).all()
    kvartiry = [z.kvartira for z in zayavki]
    return render_template('admin/client_detail.html', klient=klient, kvartiry=kvartiry, zayavki=zayavki)


@main_bp.route('/admin/client/new', methods=['GET', 'POST'])
def admin_client_new():
    if request.method == 'GET':
        return render_template('admin/client_form.html')

    fio = request.form.get('fio', '').strip()
    telefon = request.form.get('telefon', '').strip()
    email = request.form.get('email', '').strip()
    pasport = request.form.get('pasport', '').strip()

    if not all([fio, telefon, pasport]):
        flash('Заполните обязательные поля.', 'error')
        return redirect(url_for('main.admin_client_new'))

    try:
        klient = Klient(fio=fio, telefon=telefon, email=email or None, pasport=pasport)
        db.session.add(klient)
        db.session.commit()
        flash('Клиент добавлен.', 'success')
        return redirect(url_for('main.admin_client_detail', client_id=klient.kod))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.admin_client_new'))


@main_bp.route('/admin/client/<int:client_id>/edit', methods=['GET', 'POST'])
def admin_client_edit(client_id):
    klient = Klient.query.get_or_404(client_id)

    if request.method == 'GET':
        return render_template('admin/client_form.html', klient=klient)

    klient.fio = request.form.get('fio', '').strip()
    klient.telefon = request.form.get('telefon', '').strip()
    klient.email = request.form.get('email', '').strip() or None
    klient.pasport = request.form.get('pasport', '').strip()

    if not all([klient.fio, klient.telefon, klient.pasport]):
        flash('Заполните обязательные поля.', 'error')
        return redirect(url_for('main.admin_client_edit', client_id=client_id))

    try:
        db.session.commit()
        flash('Клиент обновлён.', 'success')
        return redirect(url_for('main.admin_client_detail', client_id=client_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.admin_client_edit', client_id=client_id))


@main_bp.route('/admin/client/<int:client_id>/delete', methods=['POST'])
def admin_client_delete(client_id):
    klient = Klient.query.get_or_404(client_id)
    try:
        db.session.delete(klient)
        db.session.commit()
        flash('Клиент удалён.', 'success')
        return redirect(url_for('main.admin_clients'))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка удаления: {e}', 'error')
        return redirect(url_for('main.admin_client_detail', client_id=client_id))


# ===================== УПРАВЛЕНИЕ КВАРТИРАМИ =====================

@main_bp.route('/admin/apartments')
def admin_apartments():
    page = request.args.get('page', 1, type=int)
    gorod = request.args.get('gorod', None, type=int)

    query = Kvartira.query
    if gorod:
        query = query.join(Ulitsa).join(Rajon).filter(Rajon.kod_goroda == gorod)

    kvartiry = query.order_by(Kvartira.kod.desc()).paginate(page=page, per_page=12)
    gorody = Gorod.query.order_by(Gorod.nazvanie).all()
    return render_template('admin/apartments_list.html', kvartiry=kvartiry, gorody=gorody, selected_gorod=gorod)


@main_bp.route('/admin/apartment/<int:apt_id>')
def admin_apartment_detail(apt_id):
    kv = Kvartira.query.get_or_404(apt_id)
    zayavki = kv.zayavki.order_by(Zayavka.data_sozdaniya.desc()).all()
    yurid_info = kv.yuridicheskaya_info
    points = kv.tochki_publikacii.order_by(TochkaPublikacii.kod.desc()).all()
    summa, stoimost_za_m2 = raschet_stoimosti(kv)
    return render_template(
        'admin/apartment_detail.html',
        kvartira=kv,
        zayavki=zayavki,
        yurid_info=yurid_info,
        points=points,
        summa=summa,
        stoimost_za_m2=stoimost_za_m2,
    )


@main_bp.route('/admin/apartment/new', methods=['GET', 'POST'])
def admin_apartment_new():
    if request.method == 'GET':
        gorody = Gorod.query.order_by(Gorod.nazvanie).all()
        return render_template(
            'admin/apartment_form.html',
            gorody=gorody,
            ownership_types=OWNERSHIP_TYPES,
            doc_types=DOC_TYPES,
        )

    kod_ulicy = request.form.get('kod_ulicy', type=int)
    kolvo_komnat = request.form.get('kolvo_komnat', type=int)
    ploshad = request.form.get('ploshad', type=float)
    etazh = request.form.get('etazh', type=int)
    kolvo_etazhey_doma = request.form.get('kolvo_etazhey_doma', type=int)
    balkon = parse_bool(request.form.get('balkon', '0'))
    sostoyanie = request.form.get('sostoyanie', '').strip()
    opisanie = request.form.get('opisanie', '').strip()

    tip_sobstvennosti = request.form.get('tip_sobstvennosti', '').strip()
    tip_dokumenta = request.form.get('tip_dokumenta', '').strip()

    required = [kod_ulicy, kolvo_komnat, ploshad, etazh, kolvo_etazhey_doma, sostoyanie, tip_sobstvennosti, tip_dokumenta]
    if not all(required):
        flash('Заполните обязательные поля квартиры и юридической информации.', 'error')
        return redirect(url_for('main.admin_apartment_new'))

    try:
        kv = Kvartira(
            kod_ulicy=kod_ulicy,
            kolvo_komnat=kolvo_komnat,
            ploshad=ploshad,
            etazh=etazh,
            kolvo_etazhey_doma=kolvo_etazhey_doma,
            balkon=balkon,
            sostoyanie=sostoyanie,
            opisanie=opisanie or None,
        )
        db.session.add(kv)
        db.session.flush()

        yinf = YuridicheskayaInf(
            kod_kvartiry=kv.kod,
            tip_sobstvennosti=tip_sobstvennosti,
            tip_dokumenta_pravoobladaniya=tip_dokumenta,
        )
        db.session.add(yinf)

        db.session.commit()
        flash('Квартира добавлена.', 'success')
        return redirect(url_for('main.admin_apartment_detail', apt_id=kv.kod))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.admin_apartment_new'))


@main_bp.route('/admin/apartment/<int:apt_id>/edit', methods=['GET', 'POST'])
def admin_apartment_edit(apt_id):
    kv = Kvartira.query.get_or_404(apt_id)

    if request.method == 'GET':
        gorody = Gorod.query.order_by(Gorod.nazvanie).all()
        return render_template(
            'admin/apartment_form.html',
            kvartira=kv,
            gorody=gorody,
            ownership_types=OWNERSHIP_TYPES,
            doc_types=DOC_TYPES,
        )

    kv.kod_ulicy = request.form.get('kod_ulicy', type=int)
    kv.kolvo_komnat = request.form.get('kolvo_komnat', type=int)
    kv.ploshad = request.form.get('ploshad', type=float)
    kv.etazh = request.form.get('etazh', type=int)
    kv.kolvo_etazhey_doma = request.form.get('kolvo_etazhey_doma', type=int)
    kv.balkon = parse_bool(request.form.get('balkon', '0'))
    kv.sostoyanie = request.form.get('sostoyanie', '').strip()
    kv.opisanie = request.form.get('opisanie', '').strip() or None

    tip_sobstvennosti = request.form.get('tip_sobstvennosti', '').strip()
    tip_dokumenta = request.form.get('tip_dokumenta', '').strip()

    if not all([
        kv.kod_ulicy,
        kv.kolvo_komnat,
        kv.ploshad,
        kv.etazh,
        kv.kolvo_etazhey_doma,
        kv.sostoyanie,
        tip_sobstvennosti,
        tip_dokumenta,
    ]):
        flash('Заполните обязательные поля.', 'error')
        return redirect(url_for('main.admin_apartment_edit', apt_id=apt_id))

    try:
        yinf = kv.yuridicheskaya_info
        if not yinf:
            yinf = YuridicheskayaInf(kod_kvartiry=kv.kod)
            db.session.add(yinf)

        yinf.tip_sobstvennosti = tip_sobstvennosti
        yinf.tip_dokumenta_pravoobladaniya = tip_dokumenta

        db.session.commit()
        flash('Квартира обновлена.', 'success')
        return redirect(url_for('main.admin_apartment_detail', apt_id=apt_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.admin_apartment_edit', apt_id=apt_id))


@main_bp.route('/admin/apartment/<int:apt_id>/delete', methods=['POST'])
def admin_apartment_delete(apt_id):
    kv = Kvartira.query.get_or_404(apt_id)
    try:
        db.session.delete(kv)
        db.session.commit()
        flash('Квартира удалена.', 'success')
        return redirect(url_for('main.admin_apartments'))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка удаления: {e}', 'error')
        return redirect(url_for('main.admin_apartment_detail', apt_id=apt_id))


# ===================== УПРАВЛЕНИЕ ЗАЯВКАМИ =====================

@main_bp.route('/admin/requests')
def admin_requests():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', None)

    query = Zayavka.query
    if status_filter:
        query = query.filter_by(status=status_filter)

    zayavki = query.order_by(Zayavka.data_sozdaniya.desc()).paginate(page=page, per_page=12)
    return render_template('admin/requests_list.html', zayavki=zayavki, status_filter=status_filter)


@main_bp.route('/admin/request/<int:req_id>')
def admin_request_detail(req_id):
    zayavka = Zayavka.query.get_or_404(req_id)
    summa, stoimost_za_m2 = raschet_stoimosti(zayavka.kvartira)
    yurid_info = zayavka.kvartira.yuridicheskaya_info
    points = zayavka.kvartira.tochki_publikacii.order_by(TochkaPublikacii.kod.desc()).all()
    total_cost = sum((p.cena_razmeshcheniya or 0) for p in points)

    return render_template(
        'admin/request_detail.html',
        zayavka=zayavka,
        summa=summa,
        stoimost_za_m2=stoimost_za_m2,
        yurid_info=yurid_info,
        points=points,
        total_cost=total_cost,
    )


@main_bp.route('/admin/request/<int:req_id>/edit', methods=['GET', 'POST'])
def admin_request_edit(req_id):
    zayavka = Zayavka.query.get_or_404(req_id)

    if request.method == 'GET':
        return render_template('admin/request_form.html', zayavka=zayavka)

    status = request.form.get('status', '').strip()
    kommentarij = request.form.get('kommentarij', '').strip()

    if not status:
        flash('Выберите статус заявки.', 'error')
        return redirect(url_for('main.admin_request_edit', req_id=req_id))

    zayavka.status = status
    zayavka.kommentarij = kommentarij or None

    try:
        db.session.commit()
        flash('Заявка обновлена.', 'success')
        return redirect(url_for('main.admin_request_detail', req_id=req_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.admin_request_edit', req_id=req_id))


@main_bp.route('/admin/request/<int:req_id>/delete', methods=['POST'])
def admin_request_delete(req_id):
    zayavka = Zayavka.query.get_or_404(req_id)
    try:
        db.session.delete(zayavka)
        db.session.commit()
        flash('Заявка удалена.', 'success')
        return redirect(url_for('main.admin_requests'))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка удаления: {e}', 'error')
        return redirect(url_for('main.admin_request_detail', req_id=req_id))


@main_bp.route('/admin/announcements')
def admin_announcements_legacy():
    flash('Раздел объявлений заменён данными о публикациях в карточках заявок.', 'info')
    return redirect(url_for('main.admin_requests'))


# ===================== ОТЧЁТЫ И СТАТИСТИКА =====================

@main_bp.route('/admin/reports')
def admin_reports():
    gorody_stats = (
        db.session.query(
            Gorod.nazvanie,
            func.count(func.distinct(Kvartira.kod)).label('kvartiry_count'),
            func.count(func.distinct(Zayavka.kod)).label('zayavki_count'),
        )
        .outerjoin(Rajon, Rajon.kod_goroda == Gorod.kod)
        .outerjoin(Ulitsa, Ulitsa.kod_rajona == Rajon.kod)
        .outerjoin(Kvartira, Kvartira.kod_ulicy == Ulitsa.kod)
        .outerjoin(Zayavka, Zayavka.kod_kvartiry == Kvartira.kod)
        .group_by(Gorod.kod, Gorod.nazvanie)
        .all()
    )

    zayavki_by_status = (
        db.session.query(Zayavka.status, func.count(Zayavka.kod).label('count'))
        .group_by(Zayavka.status)
        .all()
    )

    points_by_platform = (
        db.session.query(
            TochkaPublikacii.nazvanie_ploshadki,
            func.count(TochkaPublikacii.kod).label('count'),
            func.sum(TochkaPublikacii.cena_razmeshcheniya).label('total_cost'),
        )
        .group_by(TochkaPublikacii.nazvanie_ploshadki)
        .order_by(func.count(TochkaPublikacii.kod).desc())
        .all()
    )

    ownership_stats = (
        db.session.query(
            YuridicheskayaInf.tip_sobstvennosti,
            func.count(YuridicheskayaInf.kod).label('count'),
        )
        .group_by(YuridicheskayaInf.tip_sobstvennosti)
        .all()
    )

    return render_template(
        'admin/reports.html',
        gorody_stats=gorody_stats,
        zayavki_by_status=zayavki_by_status,
        points_by_platform=points_by_platform,
        ownership_stats=ownership_stats,
    )


# ===================== API МАРШРУТЫ =====================

@main_bp.route('/api/rajony/<int:gorod_id>')
def api_rajony(gorod_id):
    rajony = Rajon.query.filter_by(kod_goroda=gorod_id).order_by(Rajon.nazvanie).all()
    return jsonify([{'kod': r.kod, 'nazvanie': r.nazvanie} for r in rajony])


@main_bp.route('/api/ulicy/<int:rajon_id>')
def api_ulicy(rajon_id):
    ulicy = Ulitsa.query.filter_by(kod_rajona=rajon_id).order_by(Ulitsa.nazvanie).all()
    return jsonify([{'kod': u.kod, 'nazvanie': u.nazvanie} for u in ulicy])


# ===================== КЛИЕНТСКИЙ СЦЕНАРИЙ =====================

@main_bp.route('/zayavka/new', methods=['GET', 'POST'])
def zayavka_new():
    if request.method == 'GET':
        klients = Klient.query.order_by(Klient.fio).all()
        kvartiry = Kvartira.query.order_by(Kvartira.kod.desc()).all()

        return render_template(
            'zayavka_form.html',
            klients=klients,
            kvartiry=kvartiry,
        )

    kod_klienta = request.form.get('kod_klienta', type=int)
    kod_kvartiry = request.form.get('kod_kvartiry', type=int)
    kommentarij = request.form.get('kommentarij', '').strip()

    if not all([kod_klienta, kod_kvartiry]):
        flash('Выберите существующих клиента и квартиру.', 'error')
        return redirect(url_for('main.zayavka_new'))

    klient = Klient.query.get(kod_klienta)
    if not klient:
        flash('Выбранный клиент не найден.', 'error')
        return redirect(url_for('main.zayavka_new'))

    kvartira = Kvartira.query.get(kod_kvartiry)
    if not kvartira:
        flash('Выбранная квартира не найдена.', 'error')
        return redirect(url_for('main.zayavka_new'))

    try:
        zayavka = Zayavka(
            kod_klienta=klient.kod,
            kod_kvartiry=kvartira.kod,
            status='Активна',
            kommentarij=kommentarij or 'Заявка создана через веб-форму',
        )
        db.session.add(zayavka)

        db.session.commit()
        flash('Заявка создана. Переходим к расчёту стоимости.', 'success')
        return redirect(url_for('main.zayavka_cost', zayavka_id=zayavka.kod))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка сохранения: {e}', 'error')
        return redirect(url_for('main.zayavka_new'))


@main_bp.route('/zayavka/<int:zayavka_id>/cost')
def zayavka_cost(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))
    summa, stoimost_za_m2 = raschet_stoimosti(z.kvartira)
    return render_template('cost.html', zayavka=z, summa=summa, stoimost_za_m2=stoimost_za_m2)


@main_bp.route('/zayavka/<int:zayavka_id>/similar')
def zayavka_similar(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))

    kv = z.kvartira
    kod_rajona = kv.ulitsa.kod_rajona

    similar = (
        Kvartira.query.join(Ulitsa)
        .filter(Ulitsa.kod_rajona == kod_rajona, Kvartira.kod != kv.kod)
        .filter(Kvartira.kolvo_komnat >= kv.kolvo_komnat - 1, Kvartira.kolvo_komnat <= kv.kolvo_komnat + 1)
        .limit(10)
        .all()
    )
    return render_template('similar.html', zayavka=z, similar=similar)


@main_bp.route('/zayavka/<int:zayavka_id>/decision', methods=['POST'])
def zayavka_decision(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))

    action = request.form.get('action')
    if action == 'refuse':
        z.status = 'Отменена'
        z.kommentarij = ((z.kommentarij or '') + ' Клиент отказался после оценки.').strip()
        db.session.commit()
        flash('Заявка отменена.', 'info')
        return redirect(url_for('main.index'))

    if action == 'agree':
        return redirect(url_for('main.zayavka_platforms', zayavka_id=z.kod))

    flash('Неизвестное действие.', 'error')
    return redirect(url_for('main.zayavka_cost', zayavka_id=z.kod))


@main_bp.route('/zayavka/<int:zayavka_id>/platforms', methods=['GET', 'POST'])
def zayavka_platforms(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))

    existing = {p.nazvanie_ploshadki for p in z.kvartira.tochki_publikacii.all()}

    if request.method == 'GET':
        return render_template(
            'platforms.html',
            zayavka=z,
            platforms=PLATFORMS,
            selected_platforms=existing,
        )

    selected = request.form.getlist('platform')
    if not selected:
        flash('Выберите хотя бы одну площадку публикации.', 'error')
        return redirect(url_for('main.zayavka_platforms', zayavka_id=z.kod))

    try:
        TochkaPublikacii.query.filter_by(kod_kvartiry=z.kvartira.kod).delete()

        platform_prices = {name: price for name, price in PLATFORMS}
        for name in selected:
            if name not in platform_prices:
                continue
            db.session.add(
                TochkaPublikacii(
                    kod_kvartiry=z.kvartira.kod,
                    nazvanie_ploshadki=name,
                    cena_razmeshcheniya=int(Decimal(str(platform_prices[name]))),
                )
            )

        db.session.commit()
        flash('Площадки сохранены.', 'success')
        return redirect(url_for('main.zayavka_publish', zayavka_id=z.kod))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {e}', 'error')
        return redirect(url_for('main.zayavka_platforms', zayavka_id=z.kod))


@main_bp.route('/zayavka/<int:zayavka_id>/publish', methods=['GET', 'POST'])
def zayavka_publish(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))

    tochki = z.kvartira.tochki_publikacii.order_by(TochkaPublikacii.kod.desc()).all()
    yurid_info = z.kvartira.yuridicheskaya_info
    if not tochki:
        flash('Сначала выберите точки публикации.', 'error')
        return redirect(url_for('main.zayavka_platforms', zayavka_id=z.kod))

    total_cost = sum((t.cena_razmeshcheniya or 0) for t in tochki)

    if request.method == 'POST':
        try:
            z.status = 'Завершена'
            z.kommentarij = 'Публикация подтверждена.'
            db.session.commit()
            flash('Заявка завершена и привязана к площадкам публикации.', 'success')
            return redirect(url_for('main.success', zayavka_id=z.kod))
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка: {e}', 'error')

    return render_template(
        'publish.html',
        zayavka=z,
        yurid_info=yurid_info,
        tochki=tochki,
        total_cost=total_cost,
    )


@main_bp.route('/zayavka/<int:zayavka_id>/document')
def zayavka_document(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))

    summa, stoimost_za_m2 = raschet_stoimosti(z.kvartira)
    yurid_info = z.kvartira.yuridicheskaya_info
    tochki = z.kvartira.tochki_publikacii.order_by(TochkaPublikacii.kod.desc()).all()
    total_cost = sum((t.cena_razmeshcheniya or 0) for t in tochki)

    return render_template(
        'announcement_document.html',
        zayavka=z,
        yurid_info=yurid_info,
        tochki=tochki,
        total_cost=total_cost,
        summa=summa,
        stoimost_za_m2=stoimost_za_m2,
        generated_at=datetime.now(),
    )


@main_bp.route('/zayavka/<int:zayavka_id>/success')
def success(zayavka_id):
    z = get_zayavka_or_redirect(zayavka_id)
    if not z:
        return redirect(url_for('main.index'))
    return render_template('success.html', zayavka=z)
