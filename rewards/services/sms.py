
import os

import requests


class SmsService:
    @staticmethod
    def send_otp(mobile: str, otp: str) -> bool:
        api_url = os.getenv("SMS_API_URL", "").strip()
        user = os.getenv("SMS_API_USER", "").strip()
        key = os.getenv("SMS_API_KEY", "").strip()

        if not all((api_url, user, key)):
            return False

        payload = {
            "user": user,
            "key": key,
            "mobile": mobile,
            "message": (
                f"Dear User, Welcome To Khalifa Hi Tech Mobiles. "
                f"Your Login OTP {otp}. "
                "Khalifa Hitech Mobiles,Madurai"
            ),
            "senderid": os.getenv("SMS_SENDER_ID", ""),
            "accusage": os.getenv("SMS_ACC_USAGE", "1"),
            "entityid": os.getenv("SMS_ENTITY_ID", ""),
            "tempid": os.getenv("SMS_TEMP_ID", ""),
        }

        try:
            response = requests.post(
                api_url,
                data=payload,
                timeout=(10, 20),
            )
            return response.status_code == 200
        except requests.RequestException:
            return False

