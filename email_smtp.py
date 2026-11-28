"""Notificacao por e-mail quando chega pedido novo (Gmail via SMTP).

Seguranca: NAO use a senha de login do Gmail aqui. Com 2FA ativo, gere uma
"Senha de app" de 16 digitos em myaccount.google.com/apppasswords e coloque
em EMAIL_APP_PASSWORD no .env. Se nao configurar, o envio vira no-op e o
pedido nao quebra.
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage


def notificar_pedido(pedido: dict, itens: list) -> bool:
    user = os.getenv("EMAIL_SMTP_USER", "").strip()
    senha_app = os.getenv("EMAIL_APP_PASSWORD", "").strip()
    destino = os.getenv("EMAIL_CONTATO", user).strip()
    if not user or not senha_app or not destino:
        return False  # nao configurado -> silencioso

    linhas = "\n".join(f"  • {i['qtd']}x {i['nome']} — R$ {i['preco']*i['qtd']:.2f}" for i in itens)
    corpo = (
        f"Novo pedido: {pedido['codigo']}\n\n"
        f"Cliente: {pedido['nome']}\n"
        f"WhatsApp: {pedido['whatsapp']}\n"
        f"Tipo: {pedido['tipo']}\n"
        f"Endereco: {pedido.get('endereco','')} {pedido.get('bairro','')}\n"
        f"Obs: {pedido.get('observacao','')}\n\n"
        f"Itens:\n{linhas}\n\n"
        f"Total: R$ {pedido['total']:.2f} (PIX)\n"
        f"Acompanhar: {os.getenv('SITE_URL','')}/acompanhar/{pedido['codigo']}\n"
    )
    msg = EmailMessage()
    msg["Subject"] = f"🍞 Novo pedido {pedido['codigo']} — R$ {pedido['total']:.2f}"
    msg["From"] = user
    msg["To"] = destino
    msg.set_content(corpo)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(user, senha_app)
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"[email] falha ao notificar (pedido segue normal): {e}")
        return False
