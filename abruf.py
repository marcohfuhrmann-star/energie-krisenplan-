from pathlib import Path
from datetime import datetime, date, timedelta
import re,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
def number(t):
    return float(t.replace('−','-').replace(',','.'))
def metric(page,label,pattern):
    loc=page.get_by_text(label,exact=True).first
    for n in range(1,5):
        txt=loc.locator('xpath='+'/'.join(['..']*n)).inner_text(timeout=5000)
        if len(txt)>350: break
        m=re.search(pattern,txt,re.I)
        if m:return number(m.group(1)),txt
    raise ValueError('Kennzahl nicht eindeutig: '+label)
def run():
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
        page=browser.new_page(locale='de-DE')
        page.goto('https://gasspeicherstand.de/',wait_until='domcontentloaded',timeout=90000)
        page.wait_for_timeout(12000)
        page.get_by_text('Aktueller Füllstand',exact=True).first.wait_for(timeout=20000)
        gas,txt=metric(page,'Aktueller Füllstand',r'([0-9]{1,3}(?:[,.][0-9]+)?)\s*%')
        m=re.search(r'\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b',txt)
        if not m: raise ValueError('Kein eindeutiges Datum am Speicherwert')
        day=date(int(m[3]),int(m[2]),int(m[1]))
        if not 0<=gas<=100 or not date.today()-timedelta(days=4)<=day<=date.today():raise ValueError('Speicherwert oder Datum unplausibel')
        try: draw=-metric(page,'Nettoänderung (Ø 7 Tage)',r'Trend/Tag:\s*([+−-]?[0-9]+(?:[,.][0-9]+)?)\s*(?:%-?P|Prozentpunkt)')[0]
        except Exception: draw=None
        if draw is not None and not -3<=draw<=3: raise ValueError('Speicherentnahme unplausibel')
        try: imp=metric(page,'Nettoimporte (Ø 7 Tage)',r'([0-9]+(?:[,.][0-9]+)?)\s*TWh')[0]
        except Exception: imp=None
        if imp is not None and not 0<=imp<=10: raise ValueError('Nettoimporte unplausibel')
        browser.close()
        return dict(gas=gas,draw=draw,imp=imp,date=day.isoformat(),fetched=datetime.now().astimezone().isoformat(timespec='seconds'))
try:
    data=run()
except Exception as e:
    data={'error':str(e)[:300],'fetched':datetime.now().astimezone().isoformat(timespec='seconds')}
    print(data['error'])
tmp=ROOT/'versorgung.tmp';tmp.write_text('window.versorgung='+json.dumps(data,ensure_ascii=True)+';',encoding='utf8');tmp.replace(ROOT/'versorgung.js')
