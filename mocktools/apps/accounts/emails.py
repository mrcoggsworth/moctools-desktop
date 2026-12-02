"""
MockTools — Email helpers using Django's EmailMultiAlternatives.
Routes through SendGrid SMTP backend configured in settings.
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings


def send_welcome_email(user, verify_url: str):
    subject = "Welcome to MockTools — Please verify your email"
    context = {'user': user, 'verify_url': verify_url, 'site_url': settings.SITE_URL}
    msg = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string('emails/welcome.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(render_to_string('emails/welcome.html', context), "text/html")
    msg.send(fail_silently=False)


def send_password_reset_email(user, reset_url: str):
    subject = "MockTools — Password Reset Request"
    context = {'user': user, 'reset_url': reset_url, 'site_url': settings.SITE_URL}
    msg = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string('emails/password_reset.txt', context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(render_to_string('emails/password_reset.html', context), "text/html")
    msg.send(fail_silently=False)
