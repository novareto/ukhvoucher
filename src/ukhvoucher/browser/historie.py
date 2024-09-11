# -*- coding: utf-8 -*-

import uvclight
from ukhvoucher.models import JournalEntry
from ul.auth import require
from zope import schema, interface
from ukhvoucher.resources import ukhcss
from ukhvoucher.resources import suche_js
from cromlech.sqlalchemy import get_session


def getHistorie(von, bis):
    session = get_session('ukhvoucher')
    q = session.query(JournalEntry).filter(
        JournalEntry.date >= von,
        JournalEntry.date <= bis,
    ).order_by(JournalEntry.jid.desc())
    return q.all()


class Historie(uvclight.Form):
    uvclight.context(interface.Interface)
    require('manage.vouchers')
    template = uvclight.get_template('historie.cpt', __file__)
    ZYKLUS = []

    def update(self):
        suche_js.need()
        ukhcss.need()

    @uvclight.action(u'2016-2018', identifier="20162018")
    def handle_cancel(self):
        von = "2016-01-01"
        bis = "2018-12-31"
        self.ZYKLUS = getHistorie(von, bis)

    @uvclight.action(u'2019-2020', identifier="20192020")
    def handle_cancel(self):
        von = "2019-01-01"
        bis = "2020-12-31"
        self.ZYKLUS = getHistorie(von, bis)

    @uvclight.action(u'2021-2022', identifier="20212022")
    def handle_cancel(self):
        von = "2021-01-01"
        bis = "2022-12-31"
        self.ZYKLUS = getHistorie(von, bis)

    @uvclight.action(u'2023-2024', identifier="20232024")
    def handle_cancel(self):
        von = "2023-01-01"
        bis = "2024-12-31"
        self.ZYKLUS = getHistorie(von, bis)

