from selenium import webdriver
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
from pathlib import Path
from html import escape
import time
import re

URL = 'https://www.trendyol.com/guess/kulak-ustu-bluetooth-kulaklik-guess-lisansli-pu-deri-ayarlanabilir-tasarim-kahverengi-p-775774824/yorumlar'

def puan_bul(kart):
    for eleman in kart.select('[aria-label], [title]'):
        deger = eleman.get('aria-label') or eleman.get('title') or ''
        eslesme = re.search(r'([1-5])\s*(?:yıldız|stars?|/\s*5)', deger, re.I)
        if eslesme:
            return int(eslesme.group(1))
    yildizlar = kart.select('.full, .star-w, .filled-star')
    if 1 <= len(yildizlar) <= 5:
        return len(yildizlar)
    return None

def yorumlari_al(html):
    soup = BeautifulSoup(html, 'html.parser')
    sonuc = []
    for kart in soup.select('.rnr-com-w, .review-card, [data-testid="review-card"]'):
        metin = kart.select_one('.rnr-com-tx, .review-comment, .review-text, [data-testid="review-comment"]')
        puan = puan_bul(kart)
        if metin and puan is not None and metin.get_text(strip=True):
            sonuc.append((metin.get_text(' ', strip=True), puan))
    return sonuc

def kaydet(yorumlar):
    satirlar = ''.join(f'<tr><td>{i}</td><td>{escape(metin)}</td><td>{puan}/5</td></tr>' for i,(metin,puan) in enumerate(yorumlar,1))
    Path('yorumlar.html').write_text(f'''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Ürün yorumları</title><style>body{{font:16px Arial;background:#f5f5f5;margin:40px}}table{{border-collapse:collapse;background:white;width:100%}}td,th{{padding:12px;border:1px solid #ddd;text-align:left}}th{{background:#b94b00;color:white}}</style><h1>Ürün yorumları</h1><p>Toplanan yorum: {len(yorumlar)}</p><table><tr><th>No</th><th>Yorum</th><th>Puan</th></tr>{satirlar}</table></html>''', encoding='utf-8')

def main():
    driver = webdriver.Chrome()
    yorumlar = []
    try:
        driver.get(URL)
        time.sleep(4)
        for _ in range(12):
            for yorum in yorumlari_al(driver.page_source):
                if yorum not in yorumlar:
                    yorumlar.append(yorum)
            if len(yorumlar) >= 20:
                break
            driver.execute_script('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(2)
            for buton in driver.find_elements(By.XPATH, '//button[contains(., "Daha Fazla") or contains(., "Sonraki Sayfa")]'):
                if buton.is_displayed() and buton.is_enabled():
                    buton.click()
                    time.sleep(2)
                    break
        yorumlar = yorumlar[:20]
        for i, (metin, puan) in enumerate(yorumlar, 1):
            print(f'{i}. {puan}/5 | {metin}')
        kaydet(yorumlar)
        if len(yorumlar) < 20:
            print('20 yorum alınamadı. Sayfa yapısını ve erişim koşullarını kontrol edin.')
    finally:
        driver.quit()

if __name__ == '__main__':
    main()
