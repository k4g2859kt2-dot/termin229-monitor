
from playwright.sync_api import sync_playwright
import json

URL = "https://landkreis-rostock.konsentas.de/modules/ota_public/form/1/?signup_new=1"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        print("Открываем Landkreis Rostock...")
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(8000)

        print("\nЗАГОЛОВОК:")
        print(page.title())

        print("\nТЕКСТ СТРАНИЦЫ:")
        print(page.locator("body").inner_text()[:10000])

        print("\nКНОПКИ:")
        buttons = page.locator("button").all()
        for button in buttons:
            try:
                print(button.inner_text())
            except Exception:
                pass

        print("\nЭЛЕМЕНТЫ С ЗЕЛЁНЫМ ЦВЕТОМ:")
        green = page.locator(
            "button, a, [role='button'], div"
        ).evaluate_all("""els => els.filter(el => {
            const c = getComputedStyle(el).backgroundColor;
            return c.includes('rgb(') &&
              (c.includes('128, ') ||
               c.includes('76,') ||
               c.includes('100,'));
        }).map(el => ({
            text: el.innerText,
            color: getComputedStyle(el).backgroundColor
        })).slice(0, 100)""")

        print(json.dumps(green, ensure_ascii=False, indent=2))
        browser.close()

if __name__ == "__main__":
    main()
=