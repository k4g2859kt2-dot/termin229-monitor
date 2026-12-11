
import os
import re
import time
import requests
from datetime import datetime
from playwright.sync_api import sync_playwright

URL = "https://landkreis-rostock.konsentas.de/modules/ota_public/form/1/?signup_new=1"

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("Telegram secrets are not configured.")
        return

    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        response = requests.post(
            api,
            data={"chat_id": CHAT_ID, "text": message},
            timeout=20
        )
        response.raise_for_status()
        print("Telegram notification sent.")
    except Exception as error:
        print("Telegram error:", error)


def check_appointments():
    print("Checking Landkreis Rostock appointments...")
    print(datetime.now().isoformat())

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page(
            locale="de-DE",
            viewport={"width": 1280, "height": 900}
        )

        try:
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(12000)

            # Collect text from the main page and its frames
            all_text = page.locator("body").inner_text(timeout=15000)

            for frame in page.frames:
                if frame == page.main_frame:
                    continue
                try:
                    all_text += "\n" + frame.locator("body").inner_text(timeout=5000)
                except Exception:
                    pass

            print("PAGE TITLE:", page.title())
            print("PAGE CONTENT:")
            print(all_text[:10000])

            # Find potentially available appointment elements
            green_elements = page.evaluate("""
                () => {
                    const elements = [];
                    const candidates = document.querySelectorAll(
                        'button, a, [role="button"], td, [class*="calendar"], [class*="date"]'
                    );

                    for (const el of candidates) {
                        const style = getComputedStyle(el);
                        const bg = style.backgroundColor;
                        const rect = el.getBoundingClientRect();

                        if (
                            rect.width > 0 &&
                            rect.height > 0 &&
                            (
                                bg.includes("0, 128") ||
                                bg.includes("0, 150") ||
                                bg.includes("46, 204") ||
                                bg.includes("40, 167") ||
                                bg.includes("76, 175")
                            )
                        ) {
                            elements.push({
                                text: (el.innerText || "").trim(),
                                aria: el.getAttribute("aria-label"),
                                color: bg,
                                tag: el.tagName
                            });
                        }
                    }

                    return elements;
                }
            """)

            print("GREEN ELEMENTS:", green_elements)

            # This is a preliminary detection, not confirmed availability.
            availability_words = [
                "freie termine",
                "freier termin",
                "termin verfügbar",
                "termine verfügbar",
                "verfügbare termine"
            ]

            found_text = any(
                word in all_text.lower()
                for word in availability_words
            )

            found_green = len(green_elements) > 0

            if found_text or found_green:
                message = (
                    "🔔 Landkreis Rostock – mögliche Terminverfügbarkeit!\n\n"
                    "Bitte sofort die Buchungsseite öffnen und prüfen:\n"
                    + URL
                )

                send_telegram(message)
                print("Potential availability detected.")

            else:
                print("No confirmed availability detected.")

        except Exception as error:
            print("Monitoring error:", error)

        finally:
            browser.close()


if __name__ == "__main__":
    check_appointments()
