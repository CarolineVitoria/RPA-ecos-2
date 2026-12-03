"""Helpers de automação de tela via pyautogui.

Centraliza as funções de localização de imagens na tela que antes estavam
duplicadas em ben.py, npdm.py e email_sender.py.
"""

import pyautogui as pyt


def is_image_present(image_path, conf):
    """Retorna True se a imagem for encontrada na tela."""
    try:
        location = pyt.locateOnScreen(image_path, confidence=conf)
        return location is not None
    except pyt.ImageNotFoundException:
        return False


def isnt_image_present(image_path, conf):
    """Retorna True se a imagem NÃO for encontrada na tela."""
    return not is_image_present(image_path, conf)


def localizar(img, confidence):
    """Localiza a imagem na tela e clica no centro dela."""
    centro = pyt.locateCenterOnScreen(img, confidence=confidence)
    pyt.moveTo(centro)
    pyt.click()


def deve_fechar(img, confidence):
    """Retorna 'fecha' se a imagem estiver presente (sinal para fechar janela)."""
    try:
        centro = pyt.locateCenterOnScreen(img, confidence=confidence)
        if centro is not None:
            return "fecha"
    except Exception:
        pass
    return None
