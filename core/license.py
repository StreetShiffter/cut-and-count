import hashlib
import json
import os
import random
import string
import subprocess
import winreg
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SECRET_SALT = os.getenv("SECRET_SALT")
if not SECRET_SALT:
    raise ValueError("SECRET_SALT не найден в .env!")

TRIAL_DAYS = 7

# Точки хранения лицензии
LICENSE_FILE_HOME = Path.home() / ".cut_and_count_license.json"
LICENSE_FILE_PROGRAMDATA = Path(os.environ.get("PROGRAMDATA", "C:\\ProgramData")) / ".cut_and_count_license.dat"
REGISTRY_KEY = r"Software\CutAndCount"


def get_hwid() -> str:
    """Получает уникальный ID компьютера (UUID материнской платы)."""
    try:
        result = subprocess.run(
            ["wmic", "csproduct", "get", "UUID"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.split("\n"):
            line = line.strip()
            if line and line != "UUID" and len(line) > 10:
                return line.strip()
    except:
        pass
    return f"{os.getlogin()}@{os.environ.get('COMPUTERNAME', 'unknown')}"


def get_user_hwid() -> str:
    """Возвращает HWID для отображения пользователю."""
    return get_hwid()


def save_license_to_all(end_date: datetime, hwid: str, used_key: str = None):
    """Сохраняет лицензию во все точки хранения."""
    existing_data = load_license_from_all()
    used_keys = existing_data.get("used_keys", []) if existing_data else []

    if used_key and used_key not in used_keys:
        used_keys.append(used_key)

    data = {
        "end_date": end_date.strftime("%Y%m%d"),
        "hwid": hwid,
        "used_keys": used_keys,
        "created": datetime.now().strftime("%Y%m%d%H%M%S")
    }
    json_data = json.dumps(data)

    try:
        LICENSE_FILE_HOME.write_text(json_data)
    except:
        pass

    try:
        LICENSE_FILE_PROGRAMDATA.write_text(json_data)
    except:
        pass

    try:
        key_reg = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY)
        winreg.SetValueEx(key_reg, "License", 0, winreg.REG_SZ, json_data)
        winreg.CloseKey(key_reg)
    except:
        pass


def load_license_from_all() -> dict | None:
    """Читает лицензию из всех точек, возвращает самую свежую."""
    licenses = []

    if LICENSE_FILE_HOME.exists():
        try:
            data = json.loads(LICENSE_FILE_HOME.read_text())
            licenses.append(data)
        except:
            pass

    if LICENSE_FILE_PROGRAMDATA.exists():
        try:
            data = json.loads(LICENSE_FILE_PROGRAMDATA.read_text())
            licenses.append(data)
        except:
            pass

    try:
        key_reg = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY)
        value, _ = winreg.QueryValueEx(key_reg, "License")
        winreg.CloseKey(key_reg)
        data = json.loads(value)
        licenses.append(data)
    except:
        pass

    if not licenses:
        return None

    return max(licenses, key=lambda x: x.get("end_date", ""))


def generate_key(days: int = 30, hwid: str = None) -> str:
    """
    Генерирует УНИКАЛЬНЫЙ ключ на N дней.
    Каждый вызов даёт разный ключ благодаря случайному nonce.
    """
    days_str = f"{days:04d}"
    nonce = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))

    if hwid:
        hwid_short = hashlib.md5(hwid.encode()).hexdigest()[:6].upper()
        raw_data = f"{days_str}{nonce}{hwid_short}{SECRET_SALT}"
        hash_str = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()
        return f"CUT-{days_str}-{nonce}-{hwid_short}-{hash_str}"
    else:
        raw_data = f"{days_str}{nonce}{SECRET_SALT}"
        hash_str = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()
        return f"CUT-{days_str}-{nonce}-{hash_str}"


def verify_key(key: str, current_hwid: str = None) -> int | None:
    """
    Проверяет ключ. Возвращает количество дней (int) или None.
    """
    parts = key.strip().split("-")

    if len(parts) == 4:
        if parts[0] != "CUT":
            return None
        days_str = parts[1]
        nonce = parts[2]
        checksum = parts[3]
        raw_data = f"{days_str}{nonce}{SECRET_SALT}"
        expected_hash = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()

    elif len(parts) == 5:
        if parts[0] != "CUT":
            return None
        days_str = parts[1]
        nonce = parts[2]
        hwid_hash = parts[3]
        checksum = parts[4]

        if current_hwid:
            expected_hwid_hash = hashlib.md5(current_hwid.encode()).hexdigest()[:6].upper()
            if hwid_hash != expected_hwid_hash:
                return None

        raw_data = f"{days_str}{nonce}{hwid_hash}{SECRET_SALT}"
        expected_hash = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()

    else:
        return None

    if checksum != expected_hash:
        return None

    try:
        days = int(days_str)
        if days <= 0 or days > 3650:
            return None
        return days
    except ValueError:
        return None


def check_license() -> dict:
    """Проверяет лицензию."""
    current_hwid = get_hwid()
    license_data = load_license_from_all()

    if license_data is None:
        end_date = datetime.now() + timedelta(days=TRIAL_DAYS)
        save_license_to_all(end_date, current_hwid)
        return {
            "status": "trial",
            "days_left": TRIAL_DAYS,
            "hwid": current_hwid
        }

    stored_hwid = license_data.get("hwid")
    if stored_hwid and stored_hwid != current_hwid:
        return {
            "status": "expired",
            "days_left": 0,
            "hwid": current_hwid
        }

    try:
        end_date = datetime.strptime(license_data["end_date"], "%Y%m%d")
        days_left = (end_date - datetime.now()).days

        if days_left > 0:
            return {
                "status": "active",
                "days_left": days_left,
                "hwid": current_hwid
            }
        else:
            return {
                "status": "expired",
                "days_left": 0,
                "hwid": current_hwid
            }
    except:
        return {
            "status": "expired",
            "days_left": 0,
            "hwid": current_hwid
        }


def activate_key(key: str) -> dict:
    """
    Активирует ключ. Возвращает {"success": True/False, "reason": "..."}
    """
    current_hwid = get_hwid()
    days = verify_key(key, current_hwid)

    if days is None:
        return {"success": False, "reason": "invalid"}

    current_license = load_license_from_all()
    used_keys = current_license.get("used_keys", []) if current_license else []

    if key in used_keys:
        return {"success": False, "reason": "used"}

    end_date = datetime.now() + timedelta(days=days)
    save_license_to_all(end_date, current_hwid, used_key=key)
    return {"success": True}


def set_license_manually(days: int):
    """Ручная установка лицензии (для разработчика)."""
    end_date = datetime.now() + timedelta(days=days)
    current_hwid = get_hwid()
    save_license_to_all(end_date, current_hwid)
    return end_date