
import os
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()


class SupabaseClient:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL", "").rstrip("/")
        self.key = os.getenv("SUPABASE_KEY", "")
        self.table = os.getenv("SUPABASE_TABLE_PRODUCTS", "sku")

        if not self.url or not self.key:
            raise RuntimeError(
                "Supabase environment variables are not configured."
            )

        self.session = requests.Session()
        self.session.headers.update({
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Accept": "application/json",
        })

    def get(self, table, params=None):
        endpoint = f"{self.url}/rest/v1/{quote(table, safe='')}"

        response = self.session.get(
            endpoint,
            params=params or {},
            timeout=(10, 30),
        )
        response.raise_for_status()
        return response.json()

    def request(self, method, path, payload=None,
                prefer="return=representation"):
        """
        Generic Supabase REST request.

        Returns a structured response compatible with the
        existing PHP SupabaseClient response contract.
        """
        endpoint = f"{self.url}/rest/v1/{path.lstrip('/')}"

        headers = {
            "Prefer": prefer,
            "Content-Type": "application/json",
        }

        try:
            response = self.session.request(
                method=method.upper(),
                url=endpoint,
                headers=headers,
                json=payload,
                timeout=(10, 30),
            )

            try:
                data = response.json()
            except ValueError:
                data = None

            return {
                "ok": response.ok,
                "status": response.status_code,
                "body": response.text,
                "data": data,
                "error": None if response.ok else self._response_error(data),
            }

        except requests.RequestException as exc:
            return {
                "ok": False,
                "status": 0,
                "body": "",
                "data": None,
                "error": str(exc),
            }

    def authenticate(self, email, password):
        """
        Authenticate an admin using Supabase Auth password grant.
        """
        endpoint = f"{self.url}/auth/v1/token"

        try:
            response = requests.post(
                endpoint,
                params={"grant_type": "password"},
                headers={
                    "apikey": self.key,
                    "Content-Type": "application/json",
                },
                json={
                    "email": email,
                    "password": password,
                },
                timeout=(10, 30),
            )

            try:
                data = response.json()
            except ValueError:
                data = None

            return {
                "ok": response.ok,
                "status": response.status_code,
                "body": response.text,
                "data": data,
                "error": None if response.ok else self._response_error(data),
            }

        except requests.RequestException as exc:
            return {
                "ok": False,
                "status": 0,
                "body": "",
                "data": None,
                "error": str(exc),
            }

    @staticmethod
    def _response_error(data):
        if isinstance(data, dict):
            return (
                data.get("error_description")
                or data.get("message")
                or data.get("msg")
                or data.get("error")
            )

        return None

    @staticmethod
    def extract_error(response, fallback="Upstream request failed."):
        if response.get("error"):
            return str(response["error"])

        data = response.get("data")

        if isinstance(data, dict):
            for key in ("error_description", "message", "msg"):
                if data.get(key):
                    return str(data[key])

        return fallback

    def get_products(self, product_id=None):
        params = {
            "select": "*",
            "order": "created_at.desc",
        }

        if product_id is not None:
            params["id"] = f"eq.{product_id}"

        return self.get(self.table, params)

    def get_related_products(self, brand, exclude_id=None):
        params = {
            "select": "*",
            "brand": f"eq.{brand}",
            "limit": "4",
        }

        if exclude_id is not None:
            params["id"] = f"neq.{exclude_id}"

        return self.get(self.table, params)


supabase = SupabaseClient()
