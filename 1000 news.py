# pip install selenium pandas openpyxl webdriver-manager

import os
import time
import pandas as pd
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://www.khabaronline.ir"
SCROLL_PAUSE_TIME = 2

# دسته‌بندی‌ها و لینک‌هایشان
categories = {
    "Health": "/service/health",  # تغییر این خط
    "Politics": "/service/Politics",
    "Economy": "/service/Economy",
    "Sports": "/service/sport",
    "Culture": "/service/culture"
}

def create_driver(headless=True):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scroll_to_bottom(driver):
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE_TIME)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

def scrape_category(driver, category_name, category_url, limit, seen_links):
    print(f"🎯 شروع استخراج از دسته: {category_name}")

    news_list = []
    page = 1
    current_url = urljoin(BASE_URL, category_url)

    while len(news_list) < limit and current_url:
        try:
            print(f"📄 صفحه {page} - {category_name}")
            driver.get(current_url)
            time.sleep(3)

            # کلیک روی دکمه "بیشتر" اگر وجود دارد
            try:
                more_btn = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "a.more"))
                )
                more_btn.click()
                time.sleep(2)
            except:
                pass

            scroll_to_bottom(driver)
            time.sleep(2)

            # پیدا کردن کارت‌های خبر
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li.News"))
                )
                cards = driver.find_elements(By.CSS_SELECTOR, "li.News")
                print(f"📊 پیدا شد: {len(cards)} کارت خبری")

            except:
                print("⚠️ کارت خبری پیدا نشد")
                break

            # پردازش کارت‌ها
            for card in cards:
                if len(news_list) >= limit:
                    break

                try:
                    a = card.find_element(By.CSS_SELECTOR, "div.desc h3 a")
                    link = urljoin(BASE_URL, a.get_attribute("href"))

                    if link in seen_links:
                        continue
                    seen_links.add(link)

                    title = a.text.strip()

                    # تاریخ
                    try:
                        dt = card.find_element(By.CSS_SELECTOR, "div.desc time a").text.strip()
                    except:
                        dt = ""

                    # تصویر
                    try:
                        img = card.find_element(By.CSS_SELECTOR, "figure img").get_attribute("src")
                    except:
                        img = ""

                    # خلاصه
                    try:
                        summary = card.find_element(By.CSS_SELECTOR, "div.desc p").text.strip()
                    except:
                        summary = ""

                    news_list.append({
                        "category": category_name,
                        "title": title,
                        "url": link,
                        "datetime": dt,
                        "image": img,
                        "summary": summary
                    })

                except Exception as e:
                    print(f"⚠️ خطا در پردازش کارت: {e}")
                    continue

            # پیدا کردن لینک صفحه بعد
            next_page_url = None
            try:
                pagination = driver.find_element(By.CSS_SELECTOR, "ul.pagination")
                pages = pagination.find_elements(By.CSS_SELECTOR, "li.page-item a.page-link")

                for p in pages:
                    text = p.text.strip()
                    if text == "بعدی":
                        next_page_url = urljoin(BASE_URL, p.get_attribute("href"))
                        break
                    elif text.isdigit() and int(text) == page + 1:
                        next_page_url = urljoin(BASE_URL, p.get_attribute("href"))
                        break

            except Exception as e:
                print(f"⚠️ خطا در پیدا کردن pagination: {e}")
                next_page_url = None

            current_url = next_page_url
            page += 1

            if not current_url:
                print(f"⏹️ صفحه بعدی پیدا نشد برای {category_name}")
                break

        except Exception as e:
            print(f"❌ خطای کلی در صفحه {page}: {e}")
            break

    print(f"✅ {category_name}: {len(news_list)} خبر جمع‌آوری شد")
    return news_list


if __name__ == "__main__":
    driver = create_driver(headless=False)
    all_news = []
    seen_links = set()
    per_category_limit = 200
    total_limit = 1000

    try:
        for cat_name, cat_url in categories.items():
            if len(all_news) >= total_limit:
                print(f"🎯 به حد نصاب {total_limit} خبر رسیدیم!")
                break

            remaining = min(per_category_limit, total_limit - len(all_news))
            if remaining <= 0:
                break

            print(f"\n{'=' * 50}")
            print(f"🚀 شروع دسته: {cat_name} (هدف: {remaining} خبر)")
            print(f"{'=' * 50}")

            news = scrape_category(driver, cat_name, cat_url, remaining, seen_links)
            all_news.extend(news)

            print(f"📊 جمع کل تاکنون: {len(all_news)} خبر")

            if len(news) < remaining:
                print(f"ℹ️ دسته {cat_name} فقط {len(news)} خبر داشت")

    except Exception as e:
        print(f"❌ خطای اصلی: {e}")

    finally:
        driver.quit()

        if all_news:
            # حذف تکراری‌ها (برای اطمینان)
            unique_news = []
            seen_urls = set()
            for news in all_news:
                if news['url'] not in seen_urls:
                    seen_urls.add(news['url'])
                    unique_news.append(news)

            print(f"\n🔍 بررسی تکراری‌ها: {len(all_news)} -> {len(unique_news)}")

            # ذخیره فایل
            desktop = os.path.join(os.environ['USERPROFILE'], 'Desktop')
            output_path = os.path.join(desktop, "khabaronline_news.xlsx")

            if os.path.exists(output_path):
                os.remove(output_path)

            df = pd.DataFrame(unique_news)
            df.to_excel(output_path, index=False)

            print(f"\n✅ ذخیره شد: {output_path}")
            print(f"📊 تعداد کل اخبار: {len(unique_news)}")

            # آمار دسته‌ها
            category_counts = df['category'].value_counts()
            print("\n📈 آمار دسته‌ها:")
            for cat, count in category_counts.items():
                print(f"   {cat}: {count} خبر")

        else:
            print("⚠️ هیچ خبری جمع‌آوری نشد!")