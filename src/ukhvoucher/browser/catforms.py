# -*- coding: utf-8 -*-

import json
import uvclight
import datetime

from ukhvoucher import CREATED
from ukhvoucher.apps import UserRoot
from ukhvoucher.models import Voucher, Generation
from ukhvoucher.models import EHAbweichung
from ukhvoucher.interfaces import IUserLayer
from ukhvoucher.interfaces import K1, K2, K3, K4, K5, K6, K7, K8, K9, K10, K11, K13

from dolmen.forms.base.markers import FAILURE
from dolmen.forms.base import Action, SuccessMarker, Actions

from sqlalchemy.sql.functions import max
from cromlech.sqlalchemy import get_session
from .. import resources

from dolmen.forms.base.errors import Error


FEHLER01a = u"""
<h2> Ihre Angaben sind nicht plausibel. </h2>
<h3> Bitte prüfen Sie Ihre Angaben hinsichtlich der </h3>
<h3> - Anzahl der Beschäftigten </h3>
<h3> - Anzahl der angegebenen Standorte </h3>
<h3> Bitte beachten Sie, dass nur die Standorte zu berücksichtigen sind, </h3>
<h3> an denen gleichzeitig mindestens zwei Beschäftigte tätig sind. </h3>
<h3> Bei Fragen zur Antragsstellung wenden Sie sich bitte an das Service-Telefon </h3>
<h3> (069 29972-440, montags bis freitags von 7:30 bis 18:00 Uhr E-Mail: erste-hilfe@ukh.de).</h3>
"""

FEHLER01b = u"""
<h2> Ihre Angaben sind nicht plausibel. </h2>
<h3> Bitte prüfen Sie Ihre Angaben hinsichtlich der </h3>
<h3> - Anzahl der Kindergruppen </h3>
<h3> - Anzahl der angegebenen Kita Standorte </h3>
<h3> Die Anzahl der Standorte darf nicht größer sein als die Anzahl der Gruppen. </h3>
"""

FEHLER01c = u"""
<h2> Ihre Angaben sind nicht plausibel. </h2>
<h3> Bitte prüfen Sie Ihre Angaben hinsichtlich der </h3>
<h3> - Anzahl der Einsatzkräfte </h3>
<h3> - Anzahl der Betreuer </h3>
<h3> Die Anzahl der Betreuer darf nicht größer sein als die Anzahl der Einsatzkräfte. </h3>
"""

FEHLER02 = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Bitte bestätigen Sie die Richtigkeit ihrer Angabe! </h3>
"""

FEHLER03 = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Bitte bestätigen Sie die Richtigkeit ihrer Angaben! </h3>
"""

FEHLER04 = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Eine Zahl ist kleiner oder gleich "0" </h3>
<h3> Bitte prüfen Sie Ihre Angaben! </h3>
"""

FEHLER04a = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Anzahl Beschäftigte / Standorte Verwaltung und </h3>
<h3> Anzahl Beschäftigte / Standorte Technischer Bereich,</h3>
<h3> beide Bereiche wurden mit "0" angegeben.</h3>
<h3> Bitte prüfen Sie Ihre Angaben! </h3>
"""

FEHLER04b = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Eine Zahl Anzahl Beschäftigte / Standorte Verwaltung ist kleiner oder gleich "0" </h3>
<h3> Bitte prüfen Sie Ihre Angaben! </h3>
"""

FEHLER04c = u"""
<h2> Es ist ein Fehler aufgetreten. </h2>
<h3> Eine Zahl Anzahl Beschäftigte / Standorte Technischer Bereich ist kleiner oder gleich "0" </h3>
<h3> Bitte prüfen Sie Ihre Angaben! </h3>
"""

class KontingentValidator(object):

    def __init__(self, fields, form):
        self.form = form
        self.fields = fields
        self.errors = []

    def validate(self, data):
        if data.get('bestaetigung') is False:
            if len(data) == 2:
                self.errors.append(Error(FEHLER02, identifier="form",),)
            else:
                self.errors.append(Error(FEHLER03, identifier="form",),)
        if data.get('bestaetigung') is True:
            # Nulleingabe
            # K11
            # Nulleingabe in beiden Bereichen K11
            verwaltung = True
            technik = True
            if data.get('ma_verwaltung') == 0  and data.get('st_verwaltung') == 0:
                verwaltung = False
            if data.get('ma_technik') == 0  and data.get('st_technik') == 0:
                technik = False
            if  verwaltung == False and technik == False:
                self.errors.append(Error(FEHLER04a, identifier="form",),)
                return self.errors
            # Nulleingabe Verwaltung K11
            if verwaltung == True:
                for x in ['ma_verwaltung', 'st_verwaltung']:
                    if data.get(x) is not None:
                        if data.get(x) == 0:
                            self.errors.append(Error(FEHLER04b, identifier="form",),)
                            return self.errors
            # Nulleingabe Technik K11
            if technik == True:
                for x in ['ma_technik', 'st_technik']:
                    if data.get(x) is not None:
                        if data.get(x) == 0:
                            self.errors.append(Error(FEHLER04c, identifier="form",),)
                            return self.errors
            # Nulleingabe die anderen Kontingente
            for x in ['mitarbeiter', 'standorte', 'kitas', 'gruppen', 'kolonne', 'lehrkraefte',
                      'schulstandorte', 'einsatzkraefte', 'betreuer']:
                if data.get(x) is not None:
                    if data.get(x) <= 0:
                        self.errors.append(Error(FEHLER04, identifier="form",),)
                        return self.errors
            if len(data) == 3:
                # K1 und K2
                if data.get('mitarbeiter'):
                    mitarbeiter = data.get('mitarbeiter')
                    standorte = data.get('standorte')
                    if str(mitarbeiter).isdigit() and str(standorte).isdigit():
                        mitarbeiter = mitarbeiter / 2
                        if mitarbeiter < standorte:
                            self.errors.append(Error(FEHLER01a, identifier="form",),)
                            return self.errors
                # K3 / K13 ???
                if data.get('kitas'):
                    kitas = data.get('kitas')
                    gruppen = data.get('gruppen')
                    if str(kitas).isdigit() and str(gruppen).isdigit():
                        if int(gruppen) < int(kitas):
                            self.errors.append(Error(FEHLER01b, identifier="form",),)
                            return self.errors
                # K10
                if data.get('einsatzkraefte'):
                    ek = data.get('einsatzkraefte')
                    bt = data.get('betreuer')
                    if str(ek).isdigit() and str(bt).isdigit():
                        if int(ek) < int(bt):
                            self.errors.append(Error(FEHLER01c, identifier="form",),)
                            return self.errors

            # K11
            if len(data) == 5:
                if data.get('ma_verwaltung'):
                    z = 0
                    for i in range(2):
                        if z == 0:
                            mitarbeiter = data.get('ma_verwaltung')
                            standorte = data.get('st_verwaltung')
                        if z == 1:
                            mitarbeiter = data.get('ma_technik')
                            standorte = data.get('st_technik')
                        if str(mitarbeiter).isdigit() and str(standorte).isdigit():
                            mitarbeiter = mitarbeiter / 2
                            if mitarbeiter < standorte:
                                if len(self.errors) < 1:
                                    self.errors.append(Error(FEHLER01a, identifier="form",),)
                                    return self.errors
                        z = z + 1
        return self.errors


class CancelAction(Action):

    def __call__(self, form):
        url = form.application_url()
        return SuccessMarker('Aborted', True, url=url)


class CalculateInsert(Action):

    def __call__(self, form):
        data, errors = form.extractData()
        if 'merkmal' in data:
            # Das hier, ist für die Merkmale in K5 und K6 zuständig...
            z = 0
            s = data['merkmal']
            a = [ x for x in iter(s) ]
            merkmal = u'Beschäftigte: '
            for i in a:
                if len(a) > 1:
                    merkmal = merkmal + a[z] + ', '
                else:
                    merkmal = merkmal + a[z]
                z = z + 1
            data['merkmal'] = merkmal
        if errors:
            for x in errors:
                if x.title == "There were errors.":
                    x.title = "Es sind Fehler aufgetreten!"
                if x.title == "Missing required value.":
                    x.title = "Bitte tragen Sie zur Berechnung in diesem Feld eine Zahl ein!"
            form.submissionError = errors
            return FAILURE

        def insert(form, amount):
            now = datetime.datetime.now()
            # TEST2021 #####################################################################################
            #now = datetime.datetime(2021,02,02)
            # ##############################################################################################
            principal = form.request.principal
            session = get_session('ukhvoucher')
            kat = form._iface.getName()
            cat_vouchers = principal.getVouchers(cat=kat)
            if len(cat_vouchers) > 0:
                form.flash(u'Die Berechtigungsscheine wurde für diese Kategorie bereits erzeugt.', type="info")
                url = form.application_url()
                return SuccessMarker('Success', True, url=url)
            try:
                oid = int(session.query(max(Voucher.oid)).one()[0]) + 1
            except:
                oid = 100000

            try:
                p = int(session.query(max(Generation.oid)).one()[0]) + 1
            except:
                p=1
            user_oid, login, az = principal.get_user_info
            # geändert !!! es wurde die user_oid geschrieben, das hat zu fehlern im pdf geführt... 05.11.2018 mseibert
            if az == 'eh':
                userid = login
            else:
                userid = principal.id
            ###################################
            generation = Generation(
                oid=p,
                date=now.strftime('%Y-%m-%d'),
                type=form._iface.getName(),
                data=json.dumps(data),
                user=user_oid,
                autor=userid,  # geändert !!! es wurde die user_oid geschrieben, das hat zu fehlern im pdf geführt... 05.11.2018 mseibert
                user_az=az,
                user_login=login,
                uoid=oid
            )

            for i in range(amount):
                oid += 1
                voucher = Voucher(
                    oid = oid,
                    creation_date = now.strftime('%Y-%m-%d'),
                    status = CREATED,
                    cat = form._iface.getName(),
                    user_id = user_oid,
                    user_az = az,
                    user_login = login,
                    generation_id = p,
                    )
                session.add(voucher)

            session.add(generation)
        amount = form.calculate(**data)
        #########################################################################
        # NEU 01.07.2024
        # Abweichungsprüfung
        # ABW = True == Prüfung
        #########################################################################
        ABW = False
        principal = form.request.principal
        kat = form._iface.getName()
        cat_oldvouchers = principal.getOldVouchers(cat=kat)
        if cat_oldvouchers:
        # ACHTUNG !!! Wenn Vorjahr nichts? Was dann...??? Testen
            vorjahr = len(cat_oldvouchers)
            if vorjahr > 0:
                grundlage = cat_oldvouchers[0].displayData
            #print "Vorjahr -->", len(cat_oldvouchers) , "Grundlage", grundlage
            #print "Aktuell -->", amount, "Grundlage", data
            #import pdb; pdb.set_trace()
            abweichung = (amount *100 / vorjahr) - 100
            abweichung = int(abweichung)
            print "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
            print "Abweichung: ", abweichung
            print "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
            ### Sollten unterschiedliche Abweichungen möglich sein, erfolgt die Prüfung ab hier...
            if kat == 'K1':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K2':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K3':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K4':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K5':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K6':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K7':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K8':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K9':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K11':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            elif kat == 'K13':
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
            else:
                if abweichung >= 10 or abweichung <= -10:
                    ABW = True
        if ABW is True:
            daten = {}
            daten['kat'] = kat
            daten['vorjahr_anz'] = vorjahr
            daten['vorjahr_dat'] = grundlage
            daten['aktuell_anz'] = amount
            daten['aktuell_dat'] = data
            daten['abweichung'] = abweichung
            daten['actionurl'] = form.action_url
            #print kat
            #print "ABWEICHNUNG"
            #print 'rechnung', abweichung
            session = getSession()
            session['abw'] = json.dumps(daten)
            form.redirect(form.url(form.context, 'abweichung'))
        else:
            insert(form, amount)
            form.flash(u'Wir haben %s Berechtigungsscheine erzeugt.', type="info")
            url = form.application_url()
            ### INVALIDATION
            principal = uvclight.utils.current_principal()
            principal.getVouchers()
            return SuccessMarker('Success', True, url=url)
        #########################################################################
        #insert(form, amount)
        #form.flash(u'Wir haben %s Berechtigungsscheine erzeugt.', type="info")
        #url = form.application_url()
        #### INVALIDATION
        #principal = uvclight.utils.current_principal()
        #principal.getVouchers()
        #return SuccessMarker('Success', True, url=url)


from zope.interface import Interface

class KGBaseForm(uvclight.Form):
    #uvclight.context(UserRoot)
    #uvclight.layer(IUserLayer)
    uvclight.context(Interface)
    uvclight.auth.require('users.access')
    #template = uvclight.get_template('catform.cpt', __file__)
    uvclight.baseclass()

    actions = Actions(
        CalculateInsert(u'Berechnen und eintragen', identifier="calculate"),
        CancelAction(u'Abbrechen')
    )

    @property
    def fields(self):
        fields = uvclight.Fields(self._iface)
        if 'bestaetigung' in fields.keys():
            fields['bestaetigung'].mode = "checkbox"
        return fields

    @property
    def formErrors(self):
        return [x for x in self.errors if x.identifier == "form"]

    def getErrorField(self, error):
        return ""
        field_name = error.identifier.split('.')[-1:][0]
        field = self.fields.get(field_name)
        return field.title


class K1Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 1 (K1) - Verwaltung, Büro                                 #
    # # Berechnung:                                                                #
    # # 5% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!     #
    # # + 1 pro zusätzlichem Standort                                              #
    # # Standorte -1 (Der Hauptsitz wird abgezogen!)                               #
    # # mindestens 2 * Standorte                                                   #
    # ##############################################################################
    _iface = K1
    label = u""
    dataValidators = [KontingentValidator]

    #@property
    #def fields(self):
    #    fields = uvclight.Fields(self._iface)
    #    fields['mitarbeiter'].htmlAttributes = {'max': 999}
    #    #    fields['mitarbeiter'].htmlAttributes['max'] = 999
    #    #    #fields['mitarbeiter'].htmlAttributes['maxlength'] = 3
    #    return fields

    def calculate(self, mitarbeiter, standorte, bestaetigung):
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


class K2Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 2 (K2) - Sonstige Betriebe                                #
    # # Berechnung:                                                                #
    # # 10% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!    #
    # # + 1 pro zusätzlichem Standort                                              #
    # # Standorte -1 (Der Hauptsitz wird abgezogen!)                               #
    # # mindestens 2 * Standorte                                                   #
    # ##############################################################################
    _iface = K2
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, mitarbeiter, standorte, bestaetigung):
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


class K3Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 3 (K3) - Kindertageseinrichtungen                         #
    # # Berechnung:                                                                #
    # # Gruppen + Kitas                                                            #
    # # mindestens 2 * Standorte                                                   #
    # ##############################################################################
    _iface = K3
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, gruppen, kitas, bestaetigung):
        ergebniseingabe = int(gruppen) + int(kitas)
        return ergebniseingabe
        mindestmenge_2_je_standort = kitas * 2
        kontingent = ergebniseingabe
        if mindestmenge_2_je_standort > kontingent:
            kontingent = mindestmenge_2_je_standort
        return kontingent


class K4Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 4 (K4) - Bauhof Entsorgung                                #
    # # Berechnung:                                                                #
    # # Kolonnen: Eingabe = Ausgabe                                                #
    # ##############################################################################
    _iface = K4
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, kolonne, bestaetigung):
        return kolonne


class K5Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 5 (K5) - Erhöhte Gefährdung                               #
    # # Berechnung:                                                                #
    # # 50% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!    #
    # ##############################################################################
    _iface = K5
    label = u""
    dataValidators = [KontingentValidator]

    #def calculate(self, merkmal, mitarbeiter, bestaetigung):
    def calculate(self, mitarbeiter, bestaetigung):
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


class K6Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 6 (K6) - Besonders hohe Gefährdung                        #
    # # Berechnung:                                                                #
    # # Kolonnen: Eingabe = Ausgabe                                                #
    # ##############################################################################
    _iface = K6
    label = u""
    dataValidators = [KontingentValidator]

    #def calculate(self, merkmal, mitarbeiter, bestaetigung):
    def calculate(self, mitarbeiter, bestaetigung):
        return mitarbeiter


class K7Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 7 (K7) - Lehrkräfte                                       #
    # # Berechnung:                                                                #
    # # 15% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!    #
    # ##############################################################################
    _iface = K7
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, lehrkraefte, bestaetigung):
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


class K8Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 8 (K8) - Schulstandorte                                   #
    # # Berechnung:                                                                #
    # # Standort: Eingabe = Ausgabe                                                #
    # ##############################################################################
    _iface = K8
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, schulstandorte, bestaetigung):
        return schulstandorte


class K9Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 9 (K9) - Schulbetreuung                                   #
    # # Berechnung:                                                                #
    # # Gruppen: Eingabe = Ausgabe                                                 #
    # ##############################################################################
    _iface = K9
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, gruppen, bestaetigung):
        return gruppen


class K10Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 10 (K10) - Freiwillige Feuerwehren                        #
    # # Berechnung:                                                                #
    # # Einsatzkräfte: 10% (immer aufrunden !!!) KEIN Mathematisches runden!       #
    # # Betreuer/innen: Eingabe = Ausgabe                                          #
    # ##############################################################################
    _iface = K10
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, einsatzkraefte, betreuer, bestaetigung):
        mitarbeiter = einsatzkraefte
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
        # mitarbeiter + betreuer
        return mitarbeiter + betreuer


class K11Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 11 (K11) - Gesundheitsdienste                             #
    # # Berechnung Verwaltung:                                                     #
    # # 5% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!     #
    # # + 1 pro zusätzlichem Standort                                              #
    # # Standorte -1 (Der Hauptsitz wird abgezogen!)                               #
    # # Berechnung Technische Bereiche:                                            #
    # # 10% der Beschäftigten (immer aufrunden !!!) KEIN Mathematisches runden!    #
    # # + 1 pro zusätzlichem Standort                                              #
    # # Standorte -1 (Der Hauptsitz wird abgezogen!)                               #
    # ##############################################################################
    _iface = K11
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, ma_verwaltung, st_verwaltung, ma_technik, st_technik, bestaetigung):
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


class K13Form(KGBaseForm):
    # ##############################################################################
    # # Kontingentgruppe 13 (K13) - Kindertageseinrichtungen                       #
    # # Berechnung:                                                                #
    # # Gruppen: Eingabe = Ausgabe                                                 #
    # ##############################################################################
    _iface = K13
    label = u""
    dataValidators = [KontingentValidator]

    def calculate(self, gruppen, bestaetigung):
        return gruppen


#########################################################################
# NEU 01.07.2024
# Abweichungsprüfung
#########################################################################
#import pdb; pdb.set_trace()

from uvc.api import api
from ul.auth import require
from ..apps import UserRoot
from zope import interface, schema
from ..interfaces import IUserLayer
from cromlech.browser import getSession
from dolmen.forms.base import NO_VALUE


class IABW(interface.Interface):

    begr = schema.TextLine(
        title=u"Begründung",
        required=True,
    )


def getEHABWData(oid, kat, zyklus):
    session = get_session('ukhvoucher')
    q = session.query(EHAbweichung).filter(
        EHAbweichung.oid == str(oid),
        EHAbweichung.kat == kat,
        EHAbweichung.zyklus == zyklus,
        EHAbweichung.aktion == 'antrag'
    )
    if q.count() == 1:
        return q.one()
    return None


class ABWD(api.Form):
    """ Page Already THERE"""
    uvclight.layer(IUserLayer)
    uvclight.context(UserRoot)
    require('users.access')

    template = uvclight.get_template('abweichungdisplay.cpt', __file__)

    def update(self):
        session = getSession()
        dat = json.loads(session['abw_adat'])
        anfrage = getEHABWData(dat['oid'], dat['kat'], dat['zyklus'])
        daten = {}
        try:
            datum = anfrage.datum1
            datum = datum.replace("-", ".")
            daten['antragsdatum'] = datum
            daten['kat'] = anfrage.kat
            daten['vjaz'] = anfrage.vjaz
            daten['vj01'] = anfrage.vj01
            daten['vj02'] = anfrage.vj02
            daten['vj03'] = anfrage.vj03
            daten['vj04'] = anfrage.vj04
            daten['ajaz'] = anfrage.ajaz
            daten['aj01'] = anfrage.aj01
            daten['aj02'] = anfrage.aj02
            daten['aj03'] = anfrage.aj03
            daten['aj04'] = anfrage.aj04
            daten['abw'] = anfrage.abw
            daten['grund'] = anfrage.grund
            daten['status'] = anfrage.aktion
            self.data = daten
        except:
            self.redirect(self.url(self.context, ''))


    @api.action(u'Zurück zur Startseite', identifier="cancel")
    def handle_cancel(self):
        data, errors = self.extractData()
        self.redirect(self.url(self.context, ''))


class ABWEICHUNG(api.Form):
    uvclight.layer(IUserLayer)
    uvclight.context(UserRoot)
    require('users.access')
    label = u"Abweichungsprüfung"

    @property
    def fields(self):
        fields = uvclight.Fields(IABW)
        fields['begr'].htmlAttributes = {'maxlength': 250}
        return fields

    @property
    def template(self):
        return uvclight.get_template('abweichung.cpt', __file__)

    def update(self):
        session = getSession()
        dat = json.loads(session['abw'])
        from ukhvoucher.vocabularies import get_default_abrechnungszeitraum
        default_zeitraum = get_default_abrechnungszeitraum()
        zyklus = default_zeitraum.von.strftime('%Y') + default_zeitraum.bis.strftime('%Y')
        anfrage = getEHABWData(self.request.principal.oid, dat['kat'], zyklus)
        adat = {'oid': self.request.principal.oid, 'kat': dat['kat'], 'zyklus': zyklus}
        session['abw_adat'] = json.dumps(adat)
        if anfrage:
            self.redirect(self.url(self.context, 'abwd'))
            return
        daten = {}
        daten['zyklus'] = zyklus
        daten['kat'] = dat['kat']
        daten['vjaz'] = dat['vorjahr_anz']
        daten['vj01'] = ''
        daten['vj02'] = ''
        daten['vj03'] = ''
        daten['vj04'] = ''
        daten['ajaz'] = dat['aktuell_anz']
        daten['aj01'] = ''
        daten['aj02'] = ''
        daten['aj03'] = ''
        daten['aj04'] = ''
        daten['abw'] = dat['abweichung']
        daten['korrektur'] = ''
        vj = dat['vorjahr_dat']
        vj = vj.split(";")
        print "##################################################"
        print vj
        print "##################################################"
        if vj[0] == "Manuelle Erzeugung":
            # K1 + K2
            if dat['kat'] == 'K1' or dat['kat'] == 'K2':
                daten['vj01'] = ''
                daten['vj02'] = ''
                daten['aj01'] = dat['aktuell_dat']['mitarbeiter']
                daten['aj02'] = dat['aktuell_dat']['standorte']
            # K3
            elif dat['kat'] == 'K3':
                daten['vj01'] = ''
                daten['vj02'] = ''
                daten['aj01'] = dat['aktuell_dat']['gruppen']
                daten['aj02'] = dat['aktuell_dat']['kitas']
            # K4
            elif dat['kat'] == 'K4':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['kolonne']
            # K5
            elif dat['kat'] == 'K5' or dat['kat'] == 'K6':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['mitarbeiter']
            # K7
            elif dat['kat'] == 'K7':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['lehrkraefte']
            # K8
            elif dat['kat'] == 'K8':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['schulstandorte']
            # K9
            elif dat['kat'] == 'K9':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['gruppen']
            # K11
            elif dat['kat'] == 'K11':
                daten['vj01'] = ''
                daten['vj02'] = ''
                daten['vj03'] = ''
                daten['vj04'] = ''
                daten['aj01'] = dat['aktuell_dat']['ma_verwaltung']
                daten['aj02'] = dat['aktuell_dat']['st_verwaltung']
                daten['aj03'] = dat['aktuell_dat']['ma_technik']
                daten['aj04'] = dat['aktuell_dat']['st_technik']
            # K13
            elif dat['kat'] == 'K13':
                daten['vj01'] = ''
                daten['aj01'] = dat['aktuell_dat']['gruppen']
        else:
            # K1 + K2
            if dat['kat'] == 'K1' or dat['kat'] == 'K2':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                AS = vj[2].split(":")
                daten['vj02'] = AS[1]
                daten['aj01'] = dat['aktuell_dat']['mitarbeiter']
                daten['aj02'] = dat['aktuell_dat']['standorte']
            # K3
            elif dat['kat'] == 'K3':
                AB = vj[2].split(":")
                daten['vj01'] = AB[1]
                AS = vj[1].split(":")
                daten['vj02'] = AS[1]
                daten['aj01'] = dat['aktuell_dat']['gruppen']
                daten['aj02'] = dat['aktuell_dat']['kitas']
            # K4
            elif dat['kat'] == 'K4':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                daten['aj01'] = dat['aktuell_dat']['kolonne']
            # K5
            elif dat['kat'] == 'K5' or dat['kat'] == 'K6':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                daten['aj01'] = dat['aktuell_dat']['mitarbeiter']
            # K7
            elif dat['kat'] == 'K7':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                daten['aj01'] = dat['aktuell_dat']['lehrkraefte']
            # K8
            elif dat['kat'] == 'K8':
                AS = vj[1].split(":")
                daten['vj01'] = AS[1]
                daten['aj01'] = dat['aktuell_dat']['schulstandorte']
            # K9
            elif dat['kat'] == 'K9':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                daten['aj01'] = dat['aktuell_dat']['gruppen']
            # K11
            elif dat['kat'] == 'K11':
                AB = vj[3].split(":")
                daten['vj01'] = AB[1]
                AS = vj[0].split(":")
                daten['vj02'] = AS[1]
                TB = vj[4].split(":")
                daten['vj03'] = TB[1]
                TS = vj[1].split(":")
                daten['vj04'] = TS[1]
                daten['aj01'] = dat['aktuell_dat']['ma_verwaltung']
                daten['aj02'] = dat['aktuell_dat']['st_verwaltung']
                daten['aj03'] = dat['aktuell_dat']['ma_technik']
                daten['aj04'] = dat['aktuell_dat']['st_technik']
            # K13
            elif dat['kat'] == 'K13':
                AB = vj[1].split(":")
                daten['vj01'] = AB[1]
                daten['aj01'] = dat['aktuell_dat']['gruppen']
        self.daten = daten


    @api.action(u'Abbrechen und Daten neu eintragen', identifier="cancel")
    def handle_cancel(self):
        data, errors = self.extractData()
        self.flash(u"Aktion abgebrochen.")
        self.redirect(self.url(self.context, ''))


    @api.action(u'Angaben sind korrekt, mit Begründung übernehmen', identifier="notcancel")
    def handle_save(self):
        data, errors = self.extractData()
        if data['begr'] is NO_VALUE or data['begr'].strip() == "":
            self.flash(u"Bitte geben Sie eine Begründung der Abweichung ein.")
            return
        oid=self.request.principal.oid
        benutzer=self.request.principal.id
        #import pdb; pdb.set_trace()
        session = get_session('ukhvoucher')
        abweintrag = EHAbweichung(
            datum=datetime.datetime.now().strftime('%Y-%m-%d'),
            datum1=datetime.datetime.now().strftime('%d-%m-%Y'),
            zyklus=self.daten['zyklus'],
            oid=oid,
            kat=self.daten['kat'],
            benutzer=benutzer,
            vjaz=self.daten['vjaz'],
            vj01=self.daten['vj01'],
            vj02=self.daten['vj02'],
            vj03=self.daten['vj03'],
            vj04=self.daten['vj04'],
            ajaz=self.daten['ajaz'],
            aj01=self.daten['aj01'],
            aj02=self.daten['aj02'],
            aj03=self.daten['aj03'],
            aj04=self.daten['aj04'],
            abw=self.daten['abw'],
            grund=data['begr'],
            aktion=u'antrag',
            korrektur=u'korrektur',
        )
        session.add(abweintrag)
        self.flash(u"Antrag erfolgt.")
        self.redirect(self.url(self.context, 'abwd'))
