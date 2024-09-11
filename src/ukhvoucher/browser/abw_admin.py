# -*- coding: utf-8 -*-

import uvclight
import transaction
import datetime
from ukhvoucher import CREATED
from ukhvoucher.models import Voucher, Generation
from ukhvoucher.models import JournalEntry
from ul.auth import require
from zope import schema, interface
from ukhvoucher.utils import send_mail
from ukhvoucher.resources import ukhcss
from ukhvoucher.resources import suche_js
from dolmen.forms import base
from ukhvoucher.models import EHAbweichung
from ukhvoucher.models import Address, AddressEinrichtung, AddressTraeger, Account
from ukhvoucher.models import JournalEntry
from cromlech.sqlalchemy import get_session
from ukhvoucher.browser.catforms import getEHABWData
from cromlech.browser import getSession
from ukhvoucher.models import get_ukh_config


TABLENAMES = get_ukh_config()

MT1 = u"""Guten Tag,

vielen Dank für Ihre Geduld.

Ihre Berechtigungsscheine stehen ab sofort zum Download bereit.

Für Fragen nehmen Sie bitte Kontakt mit uns auf. Sie erreichen uns telefonisch unter 069 29972-440, über den Kontaktbutton im Erste-Hilfe-Portal oder unter Portal-Erste-Hilfe@ukh.de.

Freundliche Grüße

Ihr Erste-Hilfe-Team
"""


MT2 = u"""Guten Tag,

vielen Dank für Ihre Geduld.

Der Antrag für die Berechtigungsscheine wurde zurückgesetzt. Sie können ab sofort einen neuen Antrag stellen.

Sollten Sie noch keine persönliche Rückmeldung zu Ihrem Antrag erhalten haben, nehmen Sie bitte unter 069 29972-440 Kontakt mit uns auf und lassen sich mit dem Fachbereich Erste Hilfe der Abteilung Prävention verbinden.

Freundliche Grüße

Ihr Erste-Hilfe-Team
"""


def getEHABWAdminAll():
    session = get_session('ukhvoucher')
    q = session.query(EHAbweichung).order_by(EHAbweichung.datum.desc())
    return q.all()


def getEHABWAdminDataList():
    session = get_session('ukhvoucher')
    q = session.query(EHAbweichung).filter(
        EHAbweichung.aktion == 'antrag'
    )
    return q.all()


def getEHABWAdminDataList():
    session = get_session('ukhvoucher')
    q = session.query(EHAbweichung).filter(
        EHAbweichung.aktion == 'antrag'
    )
    return q.all()


def getEHABWAdresse(oid):
    session = get_session('ukhvoucher')
    q = session.query(Address).filter(
        Address.oid == oid
    )
    if q.count() != 0:
        return q.one()
    q = session.query(AddressEinrichtung).filter(
        AddressEinrichtung.oid == oid
    )
    if q.count() != 0:
        return q.one()
    q = session.query(AddressTraeger).filter(
        AddressTraeger.oid == oid
    )
    if q.count() != 0:
        return q.one()
    return None


def getEHABWUser(oid):
    session = get_session('ukhvoucher')
    q = session.query(Account).filter(
         Account.oid == oid,
         Account.az == 'eh'
    )
    if q.count() == 1:
        return q.one()
    return None


class ABWAdminHistorie(uvclight.Form):
    uvclight.context(interface.Interface)
    require('manage.vouchers')
    template = uvclight.get_template('abwadminhistorie.cpt', __file__)

    def update(self):
        suche_js.need()
        ukhcss.need()

    @property
    def entries(self):
        return getEHABWAdminAll()


class ABWAdminView(uvclight.Form):
    uvclight.context(interface.Interface)
    require('manage.vouchers')
    template = uvclight.get_template('abwadminview.cpt', __file__)

    def update(self):
        suche_js.need()
        ukhcss.need()

    @property
    def entries(self):
        return getEHABWAdminDataList()


class IABWAdminChange(interface.Interface):

    adr1 = schema.TextLine(
        title=u"Name",
        required=False,
    )

    adr2 = schema.TextLine(
        title=u"Straße und Hausnummer",
        required=False,
    )

    adr3 = schema.TextLine(
        title=u"Postleitzahl und Ort",
        required=False,
    )

    oid = schema.TextLine(
        title=u"OID",
        required=False,
    )

    kontakt = schema.TextLine(
        title=u"Kontaktdaten",
        required=False,
    )

    dat1 = schema.TextLine(
        title=u"Antragsdatum, Kategorie und Zeitraum",
        required=False,
    )

    dat2 = schema.TextLine(
        title=u"Daten vorheriger Antrag",
        required=False,
    )

    dat3 = schema.TextLine(
        title=u"Daten aktueller Antrag und Abweichung in %",
        required=False,
    )

    dat4 = schema.TextLine(
        title=u"Grund der Abweichung",
        required=False,
    )


class ABWAdminChange(uvclight.Form):
    uvclight.context(interface.Interface)
    require('manage.vouchers')
    label = u"Abweichungsprüfung Anfrage bearbeiten"
    ignoreContent = False

    @property
    def fields(self):
        fields = uvclight.Fields(IABWAdminChange)
        fields['adr1'].readonly = True
        fields['adr2'].readonly = True
        fields['adr3'].readonly = True
        fields['oid'].readonly = True
        fields['kontakt'].readonly = True
        fields['dat1'].readonly = True
        fields['dat2'].readonly = True
        fields['dat3'].readonly = True
        fields['dat4'].readonly = True
        return fields


    def update(self):
        data = {}
        session = getSession()
        try:
            OID = self.request.GET['OID']
            KAT = self.request.GET['KAT']
            ZYKLUS = self.request.GET['ZYKLUS']
            abwadmindata = {'OID': OID, 'KAT': KAT, 'ZYKLUS': ZYKLUS}
            session['abwadmindata'] = abwadmindata
        except:
            abwadmindata = session['abwadmindata']
            OID = abwadmindata['OID']
            KAT = abwadmindata['KAT']
            ZYKLUS = abwadmindata['ZYKLUS']
        dat = getEHABWData(OID, KAT, ZYKLUS)
        if dat:
            adr = getEHABWAdresse(OID)
            usr = getEHABWUser(OID)
            data['adr1'] = adr.name1.strip() + ' ' + adr.name2.strip() + ' ' + adr.name3.strip()
            data['adr2'] = adr.street.strip() + ' ' + str(adr.number).strip()
            data['adr3'] = str(adr.zip_code).strip() + ' ' + adr.city.strip()
            data['oid'] = dat.oid
            k1 = usr.vname.strip() + u', ' + usr.nname.strip() + u', Tel.: ' + usr.vorwahl.strip() + u' - ' + usr.phone.strip()
            k2 = u', E-Mail: ' + usr.email.strip()
            data['kontakt'] = k1 + k2
            data['dat1'] = dat.datum1.replace('-', '.') + ' - ' + dat.kat.strip() + ' - ' + dat.zyklus[0:4] + ' / ' + dat.zyklus[4:8]
            if dat.kat.strip() == "K1" or dat.kat.strip() == "K2":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Mitarbeiter = " + dat.vj01.strip() + u" Standorte = " + dat.vj02.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Mitarbeiter = " + dat.aj01.strip() + u" Standorte = " + dat.aj02.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K3":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Gruppen = " + dat.vj01.strip() + u" Kitas = " + dat.vj02.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Gruppen = " + dat.aj01.strip() + u" Kitas = " + dat.aj02.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K4":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Kolonnen = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Kolonnen = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K5" or dat.kat.strip() == "K6":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Mitarbeiter = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Mitarbeiter = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K7":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Lehrkräfte = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Lehrkräfte = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K8":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Standorte = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Standorte = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K9" or dat.kat.strip() == "K13":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Gruppen = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Gruppen = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K11":
                d2a = u"B-Scheine = " + dat.vjaz.strip() + u" : MA-Verwaltung = " + dat.vj01.strip() + u" ST-Verwaltung = " + dat.vj02.strip()
                d2b = u" : MA-Technik = " + dat.vj03.strip() + u" ST-Technik = " + dat.vj04.strip()
                dat2a = d2a + d2b
                d3a = u"B-Scheine = " + dat.ajaz.strip() + u" : MA-Verwaltung = " + dat.aj01.strip() + u" ST-Verwaltung = " + dat.aj02.strip()
                d3b = u" : MA-Technik = " + dat.aj03.strip() + u" ST-Technik = " + dat.aj04.strip()
                dat3a = d3a + d3b
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            data['dat2'] = dat2a
            data['dat3'] = dat3a + dat3b
            data['dat4'] = dat.grund.strip()


            #import pdb; pdb.set_trace()


        #self.data = data
        self.setContentData(base.DictDataManager(data))
        ukhcss.need()


    @uvclight.action(u'Freigabe')
    def handle_save1(self):
        data, errors = self.extractData()
        session = getSession()
        abwadmindata = session['abwadmindata']
        OID = abwadmindata['OID']
        KAT = abwadmindata['KAT']
        ZYKLUS = abwadmindata['ZYKLUS']
        dat = getEHABWData(OID, KAT, ZYKLUS)
        now = datetime.datetime.now()
        #######################################################################
        # Berechtigungsscheine erstellen
        #######################################################################
        #
        # TEST2021 #####################################################################################
        #now = datetime.datetime(2021,02,02)
        # ##############################################################################################
        session = get_session("ukhvoucher")
        try:
            from sqlalchemy.sql.functions import max
            oid = int(session.query(max(Voucher.oid)).one()[0]) + 1
        except:
            self.flash(u'Es ist ein Fehler aufgetreten!')
            self.redirect(self.url(self.context, 'abwadminchange'))
            return
        try:
            p = int(session.query(max(Generation.oid)).one()[0]) + 1
        except:
            self.flash(u'Es ist ein Fehler aufgetreten!')
            self.redirect(self.url(self.context, 'abwadminchange'))
            return
        if KAT.strip() == 'K1' or KAT.strip() == 'K2':
            vdat = """{"bestaetigung": true, "mitarbeiter": %s, "standorte": %s}""" % (
                int(dat.aj01),
                int(dat.aj02),
                )
        if KAT.strip() == 'K3':
            vdat = """{"bestaetigung": true, "kitas": %s, "gruppen": %s}""" % (
                int(dat.aj02),
                int(dat.aj01),
                )
        if KAT.strip() == 'K4':
            vdat = """{"bestaetigung": true, "kolonne": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K5' or KAT.strip() == 'K6':
            vdat = """{"bestaetigung": true, "mitarbeiter": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K7':
            vdat = """{"bestaetigung": true, "lehrkraefte": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K8':
            vdat = """{"bestaetigung": true, "schulstandorte": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K9' or KAT.strip() == 'K13':
            vdat = """{"bestaetigung": true, "gruppen": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K11':
            vdat = """{"st_verwaltung": %s, "st_technik": %s, "bestaetigung": true, "ma_verwaltung": %s, "ma_technik": %s}""" %(
                int(dat.aj02),
                int(dat.aj04),
                int(dat.aj01),
                int(dat.aj03),
                )
        login = dat.benutzer[0:5]
        anzahl = int(dat.ajaz)
        #######################################################################
        generation = Generation(
            oid=p,
            date=now.strftime('%Y-%m-%d'),
            type=KAT,
            data=vdat,
            user=OID,
            autor=login,
            user_az='eh',
            user_login=login,
            uoid=oid
        )
        for i in range(anzahl):
            oid += 1
            voucher = Voucher(
                oid = oid,
                creation_date = now.strftime('%Y-%m-%d'),
                status = CREATED,
                cat = KAT,
                user_id = OID,
                user_az = u'eh',
                user_login = login,
                generation_id = p,
                )
            session.add(voucher)
        session.add(generation)
        session = get_session('ukhvoucher')
        #######################################################################
        # Antragssatz bearbeiten
        # Auf Freigabe stellen
        #######################################################################
        aktion = u'freigabe_'+ now.strftime('%Y%m%d%H%M%S')
        session = get_session('ukhvoucher')
        q = session.query(EHAbweichung).filter(
            EHAbweichung.aktion == 'antrag',
            EHAbweichung.oid == OID,
            EHAbweichung.kat == KAT,
            EHAbweichung.zyklus == ZYKLUS
        )
        record = q.one()
        record.aktion = aktion
        transaction.commit()
        #######################################################################
        # Mail senden
        #######################################################################
        usr = getEHABWUser(OID)
        #mailname = usr.vname.strip() + u' ' + usr.nname.strip()
        text = MT1 # % (mailname)
        umgebung = TABLENAMES["sqlbase"]
        if umgebung == "test":
            print "test"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
            print empfaenger
        if umgebung == "prod":
            print "prod"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
        send_mail('extranet@ukh.de', (empfaenger,), u"Antrag der Berechtigungsscheine für Erste Hilfe", text=text)
        # Fertig
        self.flash(u'Die Berechtigungsscheine wurden erstellt.')
        self.redirect(self.url(self.context, 'abwadminview'))


    @uvclight.action(u'Korrektur')
    def handle_save2(self):
        data, errors = self.extractData()
        self.redirect(self.url(self.context, 'abwadminchangevoucher'))


    @uvclight.action(u'Ablehnen')
    def handle_delete(self):
        data, errors = self.extractData()
        session = getSession()
        abwadmindata = session['abwadmindata']
        OID = abwadmindata['OID']
        KAT = abwadmindata['KAT']
        ZYKLUS = abwadmindata['ZYKLUS']
        now = datetime.datetime.now()
        #######################################################################
        # Antragssatz bearbeiten
        # Auf entfernt setzen
        #######################################################################
        aktion = u'entfernt_'+ now.strftime('%Y%m%d%H%M%S')
        session = get_session('ukhvoucher')
        q = session.query(EHAbweichung).filter(
            EHAbweichung.aktion == 'antrag',
            EHAbweichung.oid == OID,
            EHAbweichung.kat == KAT,
            EHAbweichung.zyklus == ZYKLUS
        )
        record = q.one()
        record.aktion = aktion
        transaction.commit()
        #######################################################################
        # Mail senden
        #######################################################################
        usr = getEHABWUser(OID)
        #mailname = usr.vname.strip() + u' ' + usr.nname.strip()
        text = MT2 # % (mailname)
        umgebung = TABLENAMES["sqlbase"]
        if umgebung == "test":
            print "test"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
            print empfaenger
        if umgebung == "prod":
            print "prod"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
        send_mail('extranet@ukh.de', (empfaenger,), u"Antrag der Berechtigungsscheine für Erste Hilfe", text=text)
        self.flash(u'Die Anfrage wurde gelöscht!')
        self.redirect(self.url(self.context, 'abwadminview'))


    @uvclight.action(u'Abbrechen')
    def handle_cancel(self):
        data, errors = self.extractData()
        self.redirect(self.url(self.context, 'abwadminview'))


class IABWAdminChangeVoucher(interface.Interface):

    kategorie = schema.TextLine(
        title=u"Kategorie",
        required=False,
    )

    aj01 = schema.TextLine(
        title=u"aj01",
        required=False,
    )

    aj02 = schema.TextLine(
        title=u"aj02",
        required=False,
    )

    aj03 = schema.TextLine(
        title=u"aj03",
        required=False,
    )

    aj04 = schema.TextLine(
        title=u"aj04",
        required=False,
    )


class ABWAdminChangeVoucher(uvclight.Form):
    uvclight.context(interface.Interface)
    require('manage.vouchers')
    label = u"Abweichungsprüfung Anfrage Korrigieren"
    ignoreContent = False

    @property
    def fields(self):
        session = getSession()
        fields1 = uvclight.Fields(IABWAdminChange)
        abwadmindata = session['abwadmindata']
        KAT = abwadmindata['KAT']
        fields1['adr1'].readonly = True
        fields1['adr2'].readonly = True
        fields1['adr3'].readonly = True
        fields1['oid'].readonly = True
        fields1['kontakt'].readonly = True
        fields1['dat1'].readonly = True
        fields1['dat2'].readonly = True
        fields1['dat3'].readonly = True
        fields1['dat4'].readonly = True
        if KAT.strip() == "K1" or KAT.strip() == "K2":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01', 'aj02')
            fields2['aj01'].title = u"Korrektur Mitarbeiter"
            fields2['aj02'].title = u"Korrektur Standorte"
        if KAT.strip() == "K3":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01', 'aj02')
            fields2['aj01'].title = u"Korrektur Gruppen"
            fields2['aj02'].title = u"Korrektur Standorte"
        if KAT.strip() == "K4":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01')
            fields2['aj01'].title = u"Korrektur Kolonnen"
        if KAT.strip() == "K5" or KAT.strip() == "K6":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01')
            fields2['aj01'].title = u"Korrektur Mitarbeiter"
        if KAT.strip() == "K7":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01')
            fields2['aj01'].title = u"Korrektur Lehrkräfte"
        if KAT.strip() == "K8":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01')
            fields2['aj01'].title = u"Korrektur Schulstandorte"
        if KAT.strip() == "K9" or KAT.strip() == "K13":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher).select('kategorie', 'aj01')
            fields2['aj01'].title = u"Korrektur Gruppen"
        if KAT.strip() == "K11":
            fields2 = uvclight.Fields(IABWAdminChangeVoucher)
            fields2['aj01'].title = u"Korrektur Mitarbeiter Verwaltung"
            fields2['aj02'].title = u"Korrektur Standorte Verwaltung"
            fields2['aj03'].title = u"Korrektur Mitarbeiter Technik"
            fields2['aj04'].title = u"Korrektur Standorte Technik"
        fields2['kategorie'].readonly = True
        fields = fields1 + fields2
        return fields

    def update(self):
        data = {}
        session = getSession()
        try:
            abwadmindata = session['abwadmindata']
            OID = abwadmindata['OID']
            KAT = abwadmindata['KAT']
            ZYKLUS = abwadmindata['ZYKLUS']
        except:
            print "FEHLER"
        dat = getEHABWData(OID, KAT, ZYKLUS)
        if dat:
            adr = getEHABWAdresse(OID)
            usr = getEHABWUser(OID)
            data['adr1'] = adr.name1.strip() + ' ' + adr.name2.strip() + ' ' + adr.name3.strip()
            data['adr2'] = adr.street.strip() + ' ' + str(adr.number).strip()
            data['adr3'] = str(adr.zip_code).strip() + ' ' + adr.city.strip()
            data['oid'] = dat.oid
            k1 = usr.vname.strip() + u', ' + usr.nname.strip() + u', Tel.: ' + usr.vorwahl.strip() + u' - ' + usr.phone.strip()
            k2 = u', E-Mail: ' + usr.email.strip()
            data['kontakt'] = k1 + k2
            data['dat1'] = dat.datum1.replace('-', '.') + ' - ' + dat.kat.strip() + ' - ' + dat.zyklus[0:4] + ' / ' + dat.zyklus[4:8]
            data['kategorie'] = dat.kat.strip()
            data['aj01'] = dat.aj01.strip()
            if dat.kat.strip() == "K1" or dat.kat.strip() == "K2":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Mitarbeiter = " + dat.vj01.strip() + u" Standorte = " + dat.vj02.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Mitarbeiter = " + dat.aj01.strip() + u" Standorte = " + dat.aj02.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
                data['aj02'] = dat.aj02.strip()
            if dat.kat.strip() == "K3":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Gruppen = " + dat.vj01.strip() + u" Kitas = " + dat.vj02.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Gruppen = " + dat.aj01.strip() + u" Kitas = " + dat.aj02.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
                data['aj02'] = dat.aj02.strip()
            if dat.kat.strip() == "K4":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Kolonnen = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Kolonnen = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K5" or dat.kat.strip() == "K6":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Mitarbeiter = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Mitarbeiter = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K7":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Lehrkräfte = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Lehrkräfte = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K8":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Standorte = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Standorte = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K9" or dat.kat.strip() == "K13":
                dat2a = u"B-Scheine = " + dat.vjaz.strip() + u" : Gruppen = " + dat.vj01.strip()
                dat3a = u"B-Scheine = " + dat.ajaz.strip() + u" : Gruppen = " + dat.aj01.strip()
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
            if dat.kat.strip() == "K11":
                d2a = u"B-Scheine = " + dat.vjaz.strip() + u" : MA-Verwaltung = " + dat.vj01.strip() + u" ST-Verwaltung = " + dat.vj02.strip()
                d2b = u" : MA-Technik = " + dat.vj03.strip() + u" ST-Technik = " + dat.vj04.strip()
                dat2a = d2a + d2b
                d3a = u"B-Scheine = " + dat.ajaz.strip() + u" : MA-Verwaltung = " + dat.aj01.strip() + u" ST-Verwaltung = " + dat.aj02.strip()
                d3b = u" : MA-Technik = " + dat.aj03.strip() + u" ST-Technik = " + dat.aj04.strip()
                dat3a = d3a + d3b
                dat3b = u" : Abweichung = " + dat.abw.strip() + u" %"
                data['aj02'] = dat.aj02.strip()
                data['aj03'] = dat.aj03.strip()
                data['aj04'] = dat.aj04.strip()
            data['dat2'] = dat2a
            data['dat3'] = dat3a + dat3b
            data['dat4'] = dat.grund.strip()
        self.setContentData(base.DictDataManager(data))


    @uvclight.action(u'Korrektur berechnen und Berechtigungsscheine erstellen')
    def handle_cancel(self):
        data, errors = self.extractData()
        session = getSession()
        abwadmindata = session['abwadmindata']
        OID = abwadmindata['OID']
        KAT = abwadmindata['KAT']
        kat = KAT.strip()
        ZYKLUS = abwadmindata['ZYKLUS']
        dat = getEHABWData(OID, KAT, ZYKLUS)
        if kat == 'K1':
            ret = calculateK1(int(data['aj01']), int(data['aj02']))
        if kat == 'K2':
            ret = calculateK2(int(data['aj01']), int(data['aj02']))
        if kat == 'K3':
            ret = calculateK3(int(data['aj01']), int(data['aj02']))
        if kat == 'K4':
            ret = calculateK4(int(data['aj01']))
        if kat == 'K5':
            ret = calculateK5(int(data['aj01']))
        if kat == 'K6':
            ret = calculateK6(int(data['aj01']))
        if kat == 'K7':
            ret = calculateK7(int(data['aj01']))
        if kat == 'K8':
            ret = calculateK8(int(data['aj01']))
        if kat == 'K9':
            ret = calculateK9(int(data['aj01']))
        if kat == 'K11':
            ret = calculateK11(int(data['aj01']), int(data['aj02']), int(data['aj03']), int(data['aj04']))
        if kat == 'K13':
            ret = calculateK13(int(data['aj01']))
        now = datetime.datetime.now()
        #######################################################################
        # Berechtigungsscheine erstellen
        #######################################################################
        #
        # TEST2021 #####################################################################################
        #now = datetime.datetime(2021,02,02)
        # ##############################################################################################
        session = get_session("ukhvoucher")
        try:
            from sqlalchemy.sql.functions import max
            oid = int(session.query(max(Voucher.oid)).one()[0]) + 1
        except:
            self.flash(u'Es ist ein Fehler aufgetreten!')
            self.redirect(self.url(self.context, 'abwadminchange'))
            return
        try:
            p = int(session.query(max(Generation.oid)).one()[0]) + 1
        except:
            self.flash(u'Es ist ein Fehler aufgetreten!')
            self.redirect(self.url(self.context, 'abwadminchange'))
            return
        if KAT.strip() == 'K1' or KAT.strip() == 'K2':
            vdat = """{"bestaetigung": true, "mitarbeiter": %s, "standorte": %s}""" % (
                int(data['aj01']),
                int(data['aj02']),
                )
            ndat = """{"bestaetigung": true, "mitarbeiter": %s, "standorte": %s}""" % (
                int(dat.aj01),
                int(dat.aj02),
                )
        if KAT.strip() == 'K3':
            vdat = """{"bestaetigung": true, "kitas": %s, "gruppen": %s}""" % (
                int(data['aj02']),
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "kitas": %s, "gruppen": %s}""" % (
                int(dat.aj02),
                int(dat.aj01),
                )
        if KAT.strip() == 'K4':
            vdat = """{"bestaetigung": true, "kolonne": %s}""" % (
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "kolonne": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K5' or KAT.strip() == 'K6':
            vdat = """{"bestaetigung": true, "mitarbeiter": %s}""" % (
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "mitarbeiter": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K7':
            vdat = """{"bestaetigung": true, "lehrkraefte": %s}""" % (
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "lehrkraefte": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K8':
            vdat = """{"bestaetigung": true, "schulstandorte": %s}""" % (
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "schulstandorte": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K9' or KAT.strip() == 'K13':
            vdat = """{"bestaetigung": true, "gruppen": %s}""" % (
                int(data['aj01']),
                )
            ndat = """{"bestaetigung": true, "gruppen": %s}""" % (
                int(dat.aj01),
                )
        if KAT.strip() == 'K11':
            vdat = """{"st_verwaltung": %s, "st_technik": %s, "bestaetigung": true, "ma_verwaltung": %s, "ma_technik": %s}""" %(
                int(data['aj02']),
                int(data['aj04']),
                int(data['aj01']),
                int(data['aj03']),
                )
            ndat = """{"st_verwaltung": %s, "st_technik": %s, "bestaetigung": true, "ma_verwaltung": %s, "ma_technik": %s}""" %(
                int(dat.aj02),
                int(dat.aj04),
                int(dat.aj01),
                int(dat.aj03),
                )
        login = dat.benutzer[0:5]
        anzahl = ret
        #######################################################################
        generation = Generation(
            oid=p,
            date=now.strftime('%Y-%m-%d'),
            type=KAT,
            data=vdat,
            user=OID,
            autor=login,
            user_az='eh',
            user_login=login,
            uoid=oid
        )
        for i in range(anzahl):
            oid += 1
            voucher = Voucher(
                oid = oid,
                creation_date = now.strftime('%Y-%m-%d'),
                status = CREATED,
                cat = KAT,
                user_id = OID,
                user_az = u'eh',
                user_login = login,
                generation_id = p,
                )
            session.add(voucher)
        session.add(generation)
        session = get_session('ukhvoucher')
        #######################################################################
        # Antragssatz bearbeiten
        # Auf Freigabe stellen
        #######################################################################
        aktion = u'korrektur_'+ now.strftime('%Y%m%d%H%M%S')
        korrektur = vdat
        session = get_session('ukhvoucher')
        q = session.query(EHAbweichung).filter(
            EHAbweichung.aktion == 'antrag',
            EHAbweichung.oid == OID,
            EHAbweichung.kat == KAT,
            EHAbweichung.zyklus == ZYKLUS
        )
        record = q.one()
        record.aktion = aktion
        record.korrektur = korrektur
        transaction.commit()
        #######################################################################
        # Journal Eintrag
        #######################################################################
        entry = JournalEntry(
            date=now.strftime('%Y-%m-%d'),
            # TEST2021 #####################################################################################
            #date='2021-03-03',
            # ##############################################################################################
            userid=self.request.principal.id,
            action=u"Abweichungsprüfung Korrektur",
            oid=OID,
            note=u'Antrag: ' + ndat + u' Korrektur: ' + vdat)
        session.add(entry)
        #######################################################################
        # Mail senden
        #######################################################################
        usr = getEHABWUser(OID)
        #mailname = usr.vname.strip() + u' ' + usr.nname.strip()
        text = MT1 # % (mailname)
        umgebung = TABLENAMES["sqlbase"]
        if umgebung == "test":
            print "test"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
            print empfaenger
        if umgebung == "prod":
            print "prod"
            #empfaenger = 'm.seibert@ukh.de'
            empfaenger = usr.email.strip()
        send_mail('extranet@ukh.de', (empfaenger,), u"Antrag der Berechtigungsscheine für Erste Hilfe", text=text)
        # Fertig
        self.flash(u'Die Berechtigungsscheine wurden erstellt.')
        self.redirect(self.url(self.context, 'abwadminview'))


    @uvclight.action(u'Abbrechen')
    def handle_cancel(self):
        data, errors = self.extractData()
        self.redirect(self.url(self.context, 'abwadminview'))


def calculateK1(mitarbeiter, standorte):
    originalstandorte = standorte
    standorte = standorte - 1
    # Immer Aufrunden !
    mitarbeiter = float(mitarbeiter)
    ma = mitarbeiter * 5 / 100
    mitarbeiter = str(ma)
    lma = len(mitarbeiter) - 2
    rundung = mitarbeiter[lma:]
    mitarbeiter = float(mitarbeiter)
    mitarbeiter = int(mitarbeiter)
    if rundung[:1] == '.':
        rundung = rundung[1:]
    if rundung != '0':
        mitarbeiter = mitarbeiter + 1
    # mitarbeiter + standorte
    ergebniseingabe = mitarbeiter + standorte
    mindestmenge_2_je_standort = originalstandorte * 2
    kontingent = ergebniseingabe
    if mindestmenge_2_je_standort > kontingent:
        kontingent = mindestmenge_2_je_standort
    return kontingent


def calculateK2(mitarbeiter, standorte):
    originalstandorte = standorte
    standorte = standorte - 1
    mitarbeiter = float(mitarbeiter)
    ma = mitarbeiter * 10 / 100
    mitarbeiter = str(ma)
    lma = len(mitarbeiter) - 2
    rundung = mitarbeiter[lma:]
    mitarbeiter = float(mitarbeiter)
    mitarbeiter = int(mitarbeiter)
    if rundung[:1] == '.':
        rundung = rundung[1:]
    if rundung != '0':
        mitarbeiter = mitarbeiter + 1
    # mitarbeiter + standorte
    ergebniseingabe = mitarbeiter + standorte
    mindestmenge_2_je_standort = originalstandorte * 2
    kontingent = ergebniseingabe
    if mindestmenge_2_je_standort > kontingent:
        kontingent = mindestmenge_2_je_standort
    return kontingent


def calculateK3(gruppen, kitas):
    ergebniseingabe = int(gruppen) + int(kitas)
    return ergebniseingabe
    mindestmenge_2_je_standort = kitas * 2
    kontingent = ergebniseingabe
    if mindestmenge_2_je_standort > kontingent:
        kontingent = mindestmenge_2_je_standort
    return kontingent


def calculateK4(kolonne):
    return kolonne


def calculateK5(mitarbeiter):
    # Immer Aufrunden !
    mitarbeiter = float(mitarbeiter)
    ma = mitarbeiter * 50 / 100
    mitarbeiter = str(ma)
    lma = len(mitarbeiter) - 2
    rundung = mitarbeiter[lma:]
    mitarbeiter = float(mitarbeiter)
    mitarbeiter = int(mitarbeiter)
    if rundung[:1] == '.':
        rundung = rundung[1:]
    if rundung != '0':
        mitarbeiter = mitarbeiter + 1
    return mitarbeiter


def calculateK6(mitarbeiter):
    return mitarbeiter


def calculateK7(lehrkraefte):
    mitarbeiter = lehrkraefte
    # Immer Aufrunden !!!!!!!!!!
    mitarbeiter = float(mitarbeiter)
    ma = mitarbeiter * 15 / 100
    mitarbeiter = str(ma)
    lma = len(mitarbeiter) - 2
    rundung = mitarbeiter[lma:]
    mitarbeiter = float(mitarbeiter)
    mitarbeiter = int(mitarbeiter)
    if rundung[:1] == '.':
        rundung = rundung[1:]
    if rundung != '0':
        mitarbeiter = mitarbeiter + 1
    return mitarbeiter


def calculateK8(schulstandorte):
    return schulstandorte


def calculateK9(gruppen):
    return gruppen


def calculateK11(ma_verwaltung, st_verwaltung, ma_technik, st_technik):
    ##############################################
    ### Verwaltung                             ###
    ##############################################
    if ma_verwaltung <= 0 and st_verwaltung <= 0:
        kontingent1 = 0
    else:
        mitarbeiter = ma_verwaltung
        standorte = st_verwaltung
        ##############################################
        originalstandorte = standorte
        standorte = standorte - 1
        # Immer Aufrunden !
        mitarbeiter = float(mitarbeiter)
        ma = mitarbeiter * 5 / 100
        mitarbeiter = str(ma)
        lma = len(mitarbeiter) - 2
        rundung = mitarbeiter[lma:]
        mitarbeiter = float(mitarbeiter)
        mitarbeiter = int(mitarbeiter)
        if rundung[:1] == '.':
            rundung = rundung[1:]
        if rundung != '0':
            mitarbeiter = mitarbeiter + 1
        # mitarbeiter + standorte
        ergebniseingabe = mitarbeiter + standorte
        mindestmenge_2_je_standort = originalstandorte * 2
        kontingent = ergebniseingabe
        if mindestmenge_2_je_standort > kontingent:
            kontingent = mindestmenge_2_je_standort
        kontingent1 = kontingent
        ##############################################

    ##############################################
    ### Technische Bereiche                    ###
    ##############################################
    if ma_technik <= 0 and st_technik <= 0:
        kontingent2 = 0
    else:
        mitarbeiter = ma_technik
        standorte = st_technik
        ##############################################
        originalstandorte = standorte
        standorte = standorte - 1
        # Immer Aufrunden !
        mitarbeiter = float(mitarbeiter)
        ma = mitarbeiter * 10 / 100
        mitarbeiter = str(ma)
        lma = len(mitarbeiter) - 2
        rundung = mitarbeiter[lma:]
        mitarbeiter = float(mitarbeiter)
        mitarbeiter = int(mitarbeiter)
        if rundung[:1] == '.':
            rundung = rundung[1:]
        if rundung != '0':
            mitarbeiter = mitarbeiter + 1
        # mitarbeiter + standorte
        ergebniseingabe = mitarbeiter + standorte
        mindestmenge_2_je_standort = originalstandorte * 2
        kontingent = ergebniseingabe
        if mindestmenge_2_je_standort > kontingent:
            kontingent = mindestmenge_2_je_standort
        kontingent2 = kontingent
    return kontingent1 + kontingent2


def calculateK13(gruppen):
    return gruppen
