from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
import re
import shutil
import time
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait, Select

URL = "https://www.thomann.co.uk/sennheiser_hd_25_reviews.htm"
KART = ".js-review[data-rating-id]"

# Site açıkça otomatik erişimi yasaklıyorsa devam etme.
try:
    robots = requests.get("https://www.thomann.co.uk/robots.txt", timeout=8)
    if robots.status_code == 200:
        rp = RobotFileParser()
        rp.parse(robots.text.splitlines())
        if not rp.can_fetch("*", URL):
            raise SystemExit("robots.txt bu sayfaya otomatik erişimi yasaklıyor.")
    elif robots.status_code != 404:
        print("Uyarı: robots.txt doğrulanamadı; site izinlerini kontrol edin.")
except requests.RequestException:
    print("Uyarı: robots.txt doğrulanamadı; site izinlerini kontrol edin.")

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1920,1080")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
chrome = shutil.which("google-chrome") or shutil.which("chromium")
if chrome:
    options.binary_location = chrome

driver = webdriver.Chrome(options=options)
driver.set_page_load_timeout(40)
wait = WebDriverWait(driver, 30)
yorumlar = []
gorulen = set()

def kartlar():
    return driver.find_elements(By.CSS_SELECTOR, KART)

def kimlikler():
    return driver.execute_script("return Array.from(document.querySelectorAll(arguments[0]), e => e.dataset.ratingId)", KART)

def kaydir(eleman):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", eleman)

try:
    driver.get(URL)
    for buton in driver.find_elements(By.XPATH, "//button[normalize-space()='Reject cookies']"):
        if buton.is_displayed():
            buton.click()
            break

    wait.until(lambda d: len(kartlar()) > 0)
    for sayfa in (1, 2):
        for kart in kartlar():
            kaydir(kart)
            kimlik = kart.get_attribute("data-rating-id")
            if kimlik in gorulen:
                continue

            metin = kart.find_element(By.CSS_SELECTOR, ".js-text-original")
            tam_metin = metin.find_elements(By.CSS_SELECTOR, ".fx-text-collapsible__fallback")
            yazi = (tam_metin[0] if tam_metin else metin).get_attribute("textContent")
            yazi = " ".join(yazi.split())
            stil = kart.find_element(By.CSS_SELECTOR, ".review-intro .fx-rating-stars__filler").get_attribute("style")
            eslesme = re.search(r"width:\s*([\d.]+)%", stil)
            if not yazi or not eslesme:
                raise RuntimeError("Yorum veya puan okunamadı.")

            puan = float(eslesme.group(1)) / 20
            yorumlar.append({"Sıra": len(yorumlar) + 1, "Puan": f"{puan:g}/5", "Yorum": yazi})
            gorulen.add(kimlik)
            if len(yorumlar) == 20:
                break

        if sayfa == 1 and len(yorumlar) < 20:
            onceki = kimlikler()
            sonraki = wait.until(lambda d: d.find_element(
                By.CSS_SELECTOR, ".fx-pagination__show-more-button button"))
            kaydir(sonraki)
            time.sleep(1)
            for buton in driver.find_elements(By.XPATH, "//button[normalize-space()='Reject cookies']"):
                if buton.is_displayed():
                    buton.click()
                    break
            kaydir(sonraki)
            sonraki.click()
            wait.until(lambda d: len(kimlikler()) >= 10 and kimlikler() != onceki)

except (TimeoutException, ElementClickInterceptedException):
    print("Sonraki yorumlar yüklenemedi.")
finally:
    print("Toplanan yorum sayısı:", len(yorumlar), flush=True)
    print("Sayfadaki yorum sayısı:", len(kartlar()), flush=True)
    driver.quit()

print(pd.DataFrame(yorumlar, columns=["Sıra", "Puan", "Yorum"]).to_string(index=False))
print(f"Toplam: {len(yorumlar)} / 20 yorum")
if len(yorumlar) != 20:
    print("Mevcut yorumlar listelendi.")
