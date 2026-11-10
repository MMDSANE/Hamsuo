import requests
from django.conf import settings


class ZarinPalService:
    CONNECT_TIMEOUT = 10
    REQUEST_TIMEOUT = 15

    CODE_SUCCESS = 100
    CODE_ALREADY_VERIFIED = 101

    @classmethod
    def get_start_pay_url(cls) -> str:
        return settings.ZARINPAL_START_PAY_URL

    @classmethod
    def request_payment(
        cls,
        amount: int,
        description: str,
        callback_url: str,
        mobile: str | None = None,
        email: str | None = None,
        order_id: str | None = None,
    ) -> dict:
        payload = {
            "merchant_id": settings.ZARINPAL_MERCHANT_ID,
            "amount": amount,
            "description": description,
            "callback_url": callback_url,
            "metadata": {
                "mobile": mobile or "",
                "email": email or "",
                "order_id": order_id or "",
            },
        }

        try:
            response = requests.post(
                settings.ZARINPAL_PAYMENT_URL,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=(
                    cls.CONNECT_TIMEOUT,
                    cls.REQUEST_TIMEOUT,
                ),
            )

            response.raise_for_status()
            result = response.json()

        except requests.RequestException:
            return {
                "success": False,
                "message": (
                    "عدم دسترسی به درگاه پرداخت. "
                    "لطفاً چند لحظه دیگر تلاش کنید."
                ),
            }

        except ValueError:
            return {
                "success": False,
                "message": "پاسخ نامعتبر از درگاه پرداخت دریافت شد.",
            }

        code = result.get("data", {}).get("code")

        if code == cls.CODE_SUCCESS:
            authority = result["data"]["authority"]

            return {
                "success": True,
                "authority": authority,
                "payment_url": (
                    f"{settings.ZARINPAL_START_PAY_URL}"
                    f"{authority}"
                ),
            }

        return {
            "success": False,
            "message": (
                result.get("errors", {}).get("message")
                or "خطا در ایجاد تراکنش زرین‌پال."
            ),
        }

    @classmethod
    def verify_payment(
        cls,
        amount: int,
        authority: str,
    ) -> dict:
        payload = {
            "merchant_id": settings.ZARINPAL_MERCHANT_ID,
            "amount": amount,
            "authority": authority,
        }

        try:
            response = requests.post(
                settings.ZARINPAL_VERIFY_URL,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=(
                    cls.CONNECT_TIMEOUT,
                    cls.REQUEST_TIMEOUT,
                ),
            )

            response.raise_for_status()
            result = response.json()

        except requests.RequestException:
            return {
                "success": False,
                "message": (
                    "عدم دسترسی به درگاه پرداخت "
                    "برای تایید تراکنش."
                ),
            }

        except ValueError:
            return {
                "success": False,
                "message": "پاسخ نامعتبر از درگاه پرداخت دریافت شد.",
            }

        code = result.get("data", {}).get("code")

        if code in (
            cls.CODE_SUCCESS,
            cls.CODE_ALREADY_VERIFIED,
        ):
            data = result.get("data", {})

            return {
                "success": True,
                "ref_id": data.get("ref_id"),
                "card_pan": data.get("card_pan"),
                "card_hash": data.get("card_hash"),
                "fee": data.get("fee", 0),
                "already_verified": (
                    code == cls.CODE_ALREADY_VERIFIED
                ),
            }

        return {
            "success": False,
            "message": (
                result.get("errors", {}).get("message")
                or "تایید پرداخت ناموفق بود."
            ),
        }