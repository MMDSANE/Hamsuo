import os

import requests
from django.conf import settings


class BaleService:
    BASE_URL = "https://tapi.bale.ai/bot"

    @classmethod
    def send_otp(cls, code: str, mobile: str = "") -> bool:
        token = getattr(settings, "BALE_BOT_TOKEN", None)
        chat_id = getattr(settings, "BALE_OWNER_CHAT_ID", None)

        if not token or not chat_id:
            raise RuntimeError("Bale bot configuration is missing.")

        url = f"{cls.BASE_URL}{token}/sendMessage"

        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": (
                    "🔐 ورود به همسو | HAMSUO\n"
                    "━━━━━━━━━━━━━━━━━━\n"
                    f"📱 شماره تلفن: {mobile}\n"
                    f"🔢 کد تأیید: {code}\n"
                    "⏳ اعتبار کد: ۲ دقیقه\n"
                    "━━━━━━━━━━━━━━━━━━\n"
                    "⚠️ این کد را در اختیار دیگران قرار ندهید."
                ),
            },
            timeout=10,
        )
        response.raise_for_status()

        result = response.json()
        if not result.get("ok"):
            raise RuntimeError("Bale failed to send the OTP.")

        return True
