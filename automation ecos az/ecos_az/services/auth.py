"""Autenticação SSO + OTP + Captcha no portal LG."""

import io
import os
from time import sleep

import cv2 as cv
import pyautogui as pyt
import pytesseract
from PIL import Image
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ecos_az.config.settings import PATH_IMAGENS, PATH_PYTESSERACT, carregar_credenciais
from ecos_az.infra.browser import switch

pytesseract.pytesseract.tesseract_cmd = os.path.join(PATH_PYTESSERACT, "tesseract.exe")


def _resolver_captcha(driver, matricula, nascimento):
    """Preenche matrícula, nascimento e resolve o captcha via OCR."""
    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//*[@id='bizidE']"))
    ).send_keys(matricula)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//*[@id='pcodeE']"))
    ).send_keys(nascimento)

    sleep(0.7)

    imagemcaptcha = driver.find_element(
        By.XPATH, "//*[@id='photo_imageE']"
    ).screenshot_as_png

    img = Image.open(io.BytesIO(imagemcaptcha))
    img.save(PATH_IMAGENS + "captcha.png")
    sleep(1)

    imagemc = cv.imread(PATH_IMAGENS + "captcha.png", cv.IMREAD_GRAYSCALE)
    text = pytesseract.image_to_string(imagemc)
    text = text.lower().replace(" ", "")

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//*[@id='answerE']"))
    ).send_keys(text)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((
            By.XPATH,
            "/html/body/form[1]/div[2]/table/tbody/tr[7]/td/input[1]"
        ))
    ).click()

    sleep(2)


def _obter_otp(driver):
    """Lê o OTP gerado na aba temporária e fecha as abas auxiliares."""
    switch(driver, 3)

    otp = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((
            By.XPATH,
            "/html/body/div[2]/table/tbody/tr[4]/td/font/div/b"
        ))
    ).text

    print("OTP obtido.")

    driver.close()
    switch(driver, 2)
    driver.close()
    switch(driver, 1)
    driver.close()
    switch(driver, 0)

    return otp


def realizar_login(driver):
    """Executa o fluxo completo de autenticação SSO + OTP + Captcha."""
    usuario, senha, matricula, nascimento = carregar_credenciais()

    # ── Acesso ao SSO ─────────────────────────────────────────────────────────
    driver.get("https://sso.lge.com/")
    WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "USER"))
    ).send_keys(usuario)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "LDAPPASSWORD"))
    ).send_keys(senha)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "OTP"))
    ).click()

    sleep(2)

    # ── Segunda aba: senha ─────────────────────────────────────────────────────
    switch(driver, 1)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//*[@id='pw']"))
    ).send_keys(senha)

    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, '//*[@id="myButton"]'))
    ).click()

    sleep(3.5)

    # ── Terceira aba: solicitar OTP temporário ─────────────────────────────────
    switch(driver, 1)
    sleep(4)

    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((
            By.XPATH, "//*[contains(text(), 'Temporary OTP Reqeust')]"
        ))
    ).click()

    sleep(7)

    # ── Quarta aba: captcha em loop até sucesso ────────────────────────────────
    switch(driver, 2)

    while True:
        try:
            sleep(3.5)
            _resolver_captcha(driver, matricula, nascimento)
            sleep(1)
            switch(driver, 3)
            break
        except Exception:
            sleep(1.5)
            pyt.press("enter")
            driver.refresh()

    # ── Coleta OTP e fecha abas auxiliares ─────────────────────────────────────
    otp = _obter_otp(driver)

    # ── Submete OTP na aba principal ───────────────────────────────────────────
    sleep(2)
    driver.find_element(By.ID, "OTPPASSWORD").send_keys(otp)
    sleep(2)
    driver.find_element(By.ID, "loginSsobtn").click()
    sleep(2)

    print("Login realizado com sucesso.")
