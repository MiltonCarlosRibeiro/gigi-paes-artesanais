"""Gerador de PIX "Copia e Cola" (BR Code / EMV QRCPS-MPM) 100% offline.

Gera o payload TLV com CRC16-CCITT (norma do Banco Central) e o QR Code
em PNG, sem nenhuma API de gateway. Basta configurar a chave PIX.
"""
from __future__ import annotations

import io
import unicodedata


def _sem_acento(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _campo(tag: str, valor: str) -> str:
    return f"{tag}{len(valor):02d}{valor}"


def crc16_ccitt(data: str) -> str:
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def gerar_payload_pix(chave: str, nome: str, cidade: str, valor: float,
                      txid: str = "***", descricao: str = "") -> str:
    """Monta o payload EMV do PIX copia-e-cola conforme o padrao BR Code."""
    nome = _sem_acento(nome).upper()[:25]
    cidade = _sem_acento(cidade).upper()[:15]

    conta = (
        _campo("00", "br.gov.bcb.pix") +
        _campo("01", chave.strip())
        + (_campo("02", descricao[:40]) if descricao else "")
    )
    merchant = _campo("59", nome) + _campo("60", cidade)
    valor_str = f"{valor:.2f}"
    payload = (
        _campo("00", "01") +            # Payload Format Indicator
        _campo("26", conta) +           # Merchant Account Information (Pix)
        _campo("52", "0000") +          # Merchant Category Code
        _campo("53", "986") +           # Moeda BRL
        _campo("54", valor_str) +       # Valor da transacao
        _campo("58", "BR") +            # Pais
        merchant +
        _campo("62", _campo("05", txid[:25]))  # Reference label (TXID)
    )
    payload += "6304"
    payload += crc16_ccitt(payload)
    return payload


def gerar_qr_png(payload: str, tamanho: int = 320) -> bytes:
    """Gera a imagem PNG do QR Code do payload."""
    import qrcode
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=12, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#2B2118", back_color="#FFFFFF").convert("RGB")
    img = img.resize((tamanho, tamanho), resample=0)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
