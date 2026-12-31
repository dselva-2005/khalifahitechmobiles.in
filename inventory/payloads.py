from django.http import QueryDict


PHOTO_KEYS = ("photo", "photo2", "photo3", "photo4", "photo5")
EMI_MONTHS = (3, 6, 9, 12, 18, 24)


def post_string(post_data: QueryDict, key, default=None):
    value = post_data.get(key)

    if not isinstance(value, str):
        return default

    value = value.strip()

    if not value or value.lower() == "null":
        return default

    return value


def post_float(post_data: QueryDict, key):
    value = post_string(post_data, key)

    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class ProductPayload:
    PHOTO_KEYS = PHOTO_KEYS
    EMI_MONTHS = EMI_MONTHS

    @staticmethod
    def build_base_fields(post_data):
        emi_enabled = post_string(post_data, "emi", "no") == "yes"

        data = {
            "brand": post_string(post_data, "brand"),
            "model": post_string(post_data, "model"),
            "description": post_string(post_data, "description"),
            "Color": post_string(post_data, "color"),
            "processor": post_string(post_data, "processor"),
            "rearcamera": post_string(post_data, "rearcamera"),
            "frontcamera": post_string(post_data, "frontcamera"),
            "display": post_string(post_data, "display"),
            "battery": post_string(post_data, "battery"),
            "ram1": post_string(post_data, "ram1"),
            "ram1mrp": post_float(post_data, "ram1mrp"),
            "ram1khalifa": post_float(post_data, "ram1khalifa"),
            "ram2": post_string(post_data, "ram2"),
            "ram2mrp": post_float(post_data, "ram2mrp"),
            "ram2khalifa": post_float(post_data, "ram2khalifa"),
            "ram3": post_string(post_data, "ram3"),
            "ram3mrp": post_float(post_data, "ram3mrp"),
            "ram3khalifa": post_float(post_data, "ram3khalifa"),
            "instantterms": post_string(post_data, "instantterms"),
            "cashbackterms": post_string(post_data, "cashbackterms"),
            "emi": "yes" if emi_enabled else "no",
            "mrptext": post_float(post_data, "mrptext"),
            "pricetext": post_float(post_data, "pricetext"),
        }

        for months in EMI_MONTHS:
            data[f"{months}mi"] = (
                post_string(post_data, f"{months}mi")
                if emi_enabled else None
            )
            data[f"{months}memi"] = (
                post_float(post_data, f"{months}memi")
                if emi_enabled else None
            )

        return data

    @staticmethod
    def apply_category_rules(data, category, map_simple_price_from_ram1):
        if category is None:
            return data

        if category != "Mobile":
            data["Color"] = None
            data["processor"] = None
            data["rearcamera"] = None
            data["frontcamera"] = None
            data["display"] = None
            data["battery"] = None

            data["ram1"] = None
            data["ram2"] = None
            data["ram2mrp"] = None
            data["ram2khalifa"] = None
            data["ram3"] = None
            data["ram3mrp"] = None
            data["ram3khalifa"] = None

            if map_simple_price_from_ram1:
                data["mrptext"] = data["ram1mrp"]
                data["pricetext"] = data["ram1khalifa"]
            else:
                data["ram1mrp"] = None
                data["ram1khalifa"] = None

        else:
            data["mrptext"] = None
            data["pricetext"] = None

        return data