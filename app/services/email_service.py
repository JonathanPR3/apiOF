"""
Servicio de envío de correos electrónicos con yagmail
"""

import yagmail
import os
from typing import Optional
from dotenv import load_dotenv
from fastapi import HTTPException, status

load_dotenv()


class EmailServiceException(Exception):
    """Excepción personalizada para errores del servicio de email"""
    pass


class EmailService:
    """Servicio para enviar correos electrónicos"""

    def __init__(self):
        """Inicializa el servicio de correo con credenciales desde .env"""
        self.email_user = os.getenv('EMAIL_USER')
        self.email_password = os.getenv('EMAIL_PASSWORD')
        self.email_enabled = os.getenv('EMAIL_ENABLED', 'false').lower() == 'true'

        if not self.email_user or not self.email_password:
            print("ADVERTENCIA: EMAIL_USER o EMAIL_PASSWORD no configurado en .env")
            print("El envío de correos estará deshabilitado")
            self.email_enabled = False

    def send_verification_code(self, to_email: str, verification_code: str, user_name: str) -> bool:
        """
        Envía un código de verificación por correo electrónico

        Args:
            to_email: Email del destinatario
            verification_code: Código de verificación de 6 dígitos
            user_name: Nombre del usuario

        Returns:
            bool: True si se envió correctamente

        Raises:
            EmailServiceException: Si hay un error al enviar el correo
        """
        if not self.email_enabled:
            print(f"[MODO DESARROLLO] Código de verificación para {to_email}: {verification_code}")
            return True

        try:
            # Crear instancia de yagmail
            yag = yagmail.SMTP(self.email_user, self.email_password)

            # Asunto del correo
            subject = "Código de Verificación - Sistema de Vigilancia"

            # Cuerpo del correo en HTML
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <h2 style="color: #2c3e50; text-align: center;">Bienvenido al Sistema de Vigilancia</h2>

                        <p>Hola <strong>{user_name}</strong>,</p>

                        <p>Gracias por registrarte en nuestro sistema. Para completar tu registro, por favor verifica tu correo electrónico usando el siguiente código:</p>

                        <div style="background-color: #f8f9fa; padding: 20px; text-align: center; margin: 20px 0; border-radius: 5px;">
                            <h1 style="color: #3498db; letter-spacing: 8px; margin: 0; font-size: 36px;">{verification_code}</h1>
                        </div>

                        <p><strong>Este código expirará en 10 minutos.</strong></p>

                        <p>Si no solicitaste este registro, puedes ignorar este correo de manera segura.</p>

                        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">

                        <p style="font-size: 12px; color: #7f8c8d; text-align: center;">
                            Este es un correo automático, por favor no respondas a este mensaje.
                        </p>
                    </div>
                </body>
            </html>
            """

            # Enviar correo
            yag.send(
                to=to_email,
                subject=subject,
                contents=body
            )

            print(f"Correo de verificación enviado exitosamente a {to_email}")
            return True

        except Exception as e:
            error_message = str(e).lower()
            print(f"Error al enviar correo a {to_email}: {e}")

            # Identificar el tipo de error
            if "authentication" in error_message or "username and password not accepted" in error_message:
                raise EmailServiceException("Las credenciales del servidor de correo son inválidas. Por favor, contacte al administrador.")
            elif "recipient" in error_message or "address" in error_message:
                raise EmailServiceException(f"La dirección de correo '{to_email}' no es válida o no existe.")
            elif "network" in error_message or "connection" in error_message or "timeout" in error_message:
                raise EmailServiceException("No se pudo conectar al servidor de correo. Por favor, intente más tarde.")
            else:
                raise EmailServiceException(f"Error al enviar el correo de verificación: {str(e)}")

    def send_password_reset_code(self, to_email: str, reset_code: str, user_name: str) -> bool:
        """
        Envía un código para restablecer contraseña

        Args:
            to_email: Email del destinatario
            reset_code: Código de restablecimiento
            user_name: Nombre del usuario

        Returns:
            bool: True si se envió correctamente

        Raises:
            EmailServiceException: Si hay un error al enviar el correo
        """
        if not self.email_enabled:
            print(f"[MODO DESARROLLO] Código de restablecimiento para {to_email}: {reset_code}")
            return True

        try:
            yag = yagmail.SMTP(self.email_user, self.email_password)

            subject = "Código de Restablecimiento de Contraseña - Sistema de Vigilancia"

            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <h2 style="color: #e74c3c; text-align: center;">Restablecimiento de Contraseña</h2>

                        <p>Hola <strong>{user_name}</strong>,</p>

                        <p>Recibimos una solicitud para restablecer la contraseña de tu cuenta. Usa el siguiente código:</p>

                        <div style="background-color: #f8f9fa; padding: 20px; text-align: center; margin: 20px 0; border-radius: 5px;">
                            <h1 style="color: #e74c3c; letter-spacing: 8px; margin: 0; font-size: 36px;">{reset_code}</h1>
                        </div>

                        <p><strong>Este código expirará en 10 minutos.</strong></p>

                        <p style="color: #e74c3c;"><strong>Si no solicitaste este restablecimiento, ignora este correo y tu contraseña permanecerá sin cambios.</strong></p>

                        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">

                        <p style="font-size: 12px; color: #7f8c8d; text-align: center;">
                            Este es un correo automático, por favor no respondas a este mensaje.
                        </p>
                    </div>
                </body>
            </html>
            """

            yag.send(
                to=to_email,
                subject=subject,
                contents=body
            )

            print(f"Correo de restablecimiento enviado exitosamente a {to_email}")
            return True

        except Exception as e:
            error_message = str(e).lower()
            print(f"Error al enviar correo a {to_email}: {e}")

            # Identificar el tipo de error
            if "authentication" in error_message or "username and password not accepted" in error_message:
                raise EmailServiceException("Las credenciales del servidor de correo son inválidas. Por favor, contacte al administrador.")
            elif "recipient" in error_message or "address" in error_message:
                raise EmailServiceException(f"La dirección de correo '{to_email}' no es válida o no existe.")
            elif "network" in error_message or "connection" in error_message or "timeout" in error_message:
                raise EmailServiceException("No se pudo conectar al servidor de correo. Por favor, intente más tarde.")
            else:
                raise EmailServiceException(f"Error al enviar el correo de restablecimiento: {str(e)}")


# Instancia singleton del servicio
email_service = EmailService()
