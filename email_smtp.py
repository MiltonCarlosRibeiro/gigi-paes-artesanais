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
        print("[email] EMAIL_SMTP_USER/EMAIL_APP_PASSWORD nao configurados no .env - notificacao nao enviada")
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


FRASES_MOTIVACIONAIS = [
    "Cada pão que sai da nossa fornada carrega um pouco da história da vó Amélia. Obrigado por fazer parte disso! 🥖",
    "Pão de verdade, feito à mão, com a receita de família. Você acabou de escolher algo feito com amor. ❤️",
    "A fornada das 6h tem um tempero especial: a memória da vó Amélia e as mãos carinhosas da nossa família. Aproveite! ✨",
    "Obrigado por apoiar o pequeno produtor! Cada pedido faz a diferença para manter viva essa tradição. 🌾",
]


def enviar_rastreio_cliente(pedido: dict, itens: list) -> bool:
    """Envia e-mail ao cliente com o código de rastreio do pedido + frase motivacional.
    Só envia se o cliente cadastrou e-mail e o SMTP estiver configurado."""
    email_cliente = (pedido.get("email") or "").strip()
    if not email_cliente or "@" not in email_cliente:
        return False
    user = os.getenv("EMAIL_SMTP_USER", "").strip()
    senha_app = os.getenv("EMAIL_APP_PASSWORD", "").strip()
    if not user or not senha_app:
        print("[email-rastreio] EMAIL_SMTP_USER/EMAIL_APP_PASSWORD nao configurados no .env - rastreio nao enviado ao cliente")
        return False

    import random
    frase = random.choice(FRASES_MOTIVACIONAIS)
    linhas = "\n".join(f"  • {i['qtd']}x {i['nome']} — R$ {i['preco']*i['qtd']:.2f}" for i in itens)
    tipo_txt = "🛵 Entrega" if pedido.get("tipo") == "entrega" else "🛍️ Retirada no local"
    end_txt = pedido.get("endereco_completo") or ""
    if pedido.get("tipo") == "retirada":
        end_txt = os.getenv("ENDERECO_RETIRADA", "Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP")
    data_txt = f"📅 Data: {pedido.get('data_entrega','')} " if pedido.get("data_entrega") else ""
    horario_txt = f"· Horário: {pedido.get('horario_entrega')}" if pedido.get("horario_entrega") else ""

    corpo = (
        f"Olá, {pedido['nome']}! 🥖\n\n"
        f"Seu pedido na GIGI Pães Artesanais foi registrado com sucesso!\n\n"
        f"📦 CÓDIGO DE RASTREIO: {pedido['codigo']}\n"
        f"Acompanhe em: {os.getenv('SITE_URL','')}/acompanhar/{pedido['codigo']}\n\n"
        f"{tipo_txt}\n"
        f"📍 {end_txt}\n"
        f"{data_txt}{horario_txt}\n\n"
        f"Itens do pedido:\n{linhas}\n\n"
        f"Total: R$ {pedido.get('total_pago', pedido['total']):.2f} (PIX)\n\n"
        f"{frase}\n\n"
        f"Muito obrigado por escolher a GIGI!\n"
        f"Com carinho,\n"
        f"Equipe GIGI Pães Artesanais 🌾\n"
    )
    msg = EmailMessage()
    msg["Subject"] = f"🥖 Seu pedido {pedido['codigo']} foi confirmado — código de rastreio"
    msg["From"] = user
    msg["To"] = email_cliente
    msg.set_content(corpo)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(user, senha_app)
            smtp.send_message(msg)
        print(f"[email] rastreio enviado para {email_cliente} ({pedido['codigo']})")
        return True
    except Exception as e:
        print(f"[email] falha ao enviar rastreio para cliente (pedido segue normal): {e}")
        return False
