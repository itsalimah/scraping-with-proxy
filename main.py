"""
Entry point for the Cita Previa Extranjeria Monitor.

https://github.com/kpliuta/cita-previa-extranjeria-monitor/blob/main/src/main.py
"""
import os
from datetime import datetime


from selenium import webdriver
from selenium.webdriver.firefox.options import Options

from selenium.webdriver.common.by import By
from termux_web_scraper.error_hook import ScreenshotErrorHook, NotificationErrorHook
from termux_web_scraper.helpers import select_option_by_text, random_sleep, click_element, send_keys, \
    get_optional_element, save_screenshot
from termux_web_scraper.notifier import TelegramNotifier
from termux_web_scraper.scraper_builder import ScraperBuilder

from config import SCRAPER_OUTPUT_DIR, TELEGRAM_API_URL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, PROVINCE, OFFICE, \
    PROCEDURE, PROCEDURE1, NIE, FULL_NAME, NATIONALITY


# 1. Configure your proxy details
PROXY_HOST = "194.224.186.253"
PROXY_PORT = 8000  # Must be an integer

# 2. Wrap webdriver.Firefox so ScraperBuilder inherits your proxy options
_original_firefox = webdriver.Firefox

def proxied_firefox(*args, **kwargs):
    options = kwargs.get("options") or Options()
    options.set_preference("network.proxy.type", 1)
    options.set_preference("network.proxy.http", PROXY_HOST)
    options.set_preference("network.proxy.http_port", PROXY_PORT)
    options.set_preference("network.proxy.ssl", PROXY_HOST)
    options.set_preference("network.proxy.ssl_port", PROXY_PORT)

    # Uncomment below if using a SOCKS5 proxy instead of HTTP:
    #options.set_preference("network.proxy.socks", PROXY_HOST)
    #options.set_preference("network.proxy.socks_port", PROXY_PORT)
    #options.set_preference("network.proxy.socks_version", 5)
    kwargs["options"] = options
    return _original_firefox(*args, **kwargs)

webdriver.Firefox = proxied_firefox

def main():
    """
    Main function to run the Cita Previa Extranjeria Monitor.

    This function configures the scraper with defined steps and error hooks, and then runs the scraping process.
    """
    startup_time: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"Starting up at: {startup_time}")

    # Build and run the application using the framework
    scraper = (
        ScraperBuilder()
        .with_error_hook(ScreenshotErrorHook(os.path.join(SCRAPER_OUTPUT_DIR, "screenshots")))
        .with_step("Checking IP",check_ip)
        .with_step("Navigating to the appointment website", navigate_to_website)
        .with_step("accepting cockkies", accept_cookie)
        .with_step("Select Province", select_province)
        .with_step("Select Office and Procedure", select_office_and_procedure)
        .with_step("Navigate through warning page", navigate_through_warning_page)
        .with_step("Fill in Personal Data", fill_in_personal_data)
        .with_step("Request Appointment", request_appointment)
        .with_step("Verify Response", verify_response)
        .build()
    )

    scraper.run()


def check_ip(driver, state, notify):
    return
    driver.get("https://ipify.org")
    ip = get_optional_element(driver, (By.CLASS_NAME, "language-bash"))
    if ip:
        print(f"Scraper is using IP: {ip.text}")

def navigate_to_website(driver, state, notify):
    driver.get('https://icp.administracionelectronica.gob.es/icpplustieb/index.html')

def accept_cookie(driver,state,notify):
    return
    random_sleep(3000, 5000)
    click_element(driver, (By.ID, 'cookie_action_close_header'))
    random_sleep(3000, 5000)

def select_province(driver, state, notify):
    select_option_by_text(driver, (By.NAME, 'form'), PROVINCE)
    random_sleep(3000, 5000)
    click_element(driver, (By.ID, "btnAceptar"))


def select_office_and_procedure(driver, state, notify):
    select_option_by_text(driver, (By.NAME, 'sede'), OFFICE)
    random_sleep(1000, 2000)
    #select_option_by_text(driver, (By.NAME, 'tramiteGrupo[0]'), PROCEDURE)
    #random_sleep(3000, 5000)
    select_option_by_text(driver, (By.NAME, 'tramiteGrupo[1]'), PROCEDURE1)
    random_sleep(3000, 5000)

    driver.execute_script("envia()")


def navigate_through_warning_page(driver, state, notify):
    random_sleep(3000, 5000)
    driver.execute_script("document.forms[0].submit()")


def fill_in_personal_data(driver, state, notify):
    send_keys(driver, (By.NAME, "txtIdCitado"), NIE)
    random_sleep(1000, 2000)
    send_keys(driver, (By.NAME, "txtDesCitado"), FULL_NAME)
    random_sleep(1000, 2000)
    select_option_by_text(driver, (By.NAME, 'txtPaisNac'), NATIONALITY)
    random_sleep(3000, 5000)
    driver.execute_script("envia()")


def request_appointment(driver, state, notify):
    random_sleep(3000, 5000)
    driver.execute_script("enviar('solicitud')")


def verify_response(driver, state, notify):
    error_message_element = get_optional_element(driver, (By.CLASS_NAME, "mf-msg__info"))
    if error_message_element and 'En este momento no hay citas disponibles' in error_message_element.text:
        print("No appointment slots available at the moment...")
    else:
        print("Appointment slot found!")
        # notify("Cita Previa Extranjeria Monitor: Appointment slot found!")
        save_screenshot(driver, os.path.join(SCRAPER_OUTPUT_DIR, "screenshots"))


if __name__ == "__main__":
    main()