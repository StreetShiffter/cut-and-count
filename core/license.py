import hashlib
import json
import os
import random
import string
import subprocess
import winreg
from datetime import datetime, timedelta
from pathlib import Path

# === ЗАШИТАЯ СОЛЬ ===
_SALT_HEX = "DEMO_SALT_NOT_FOR_PRODUCTION"
SECRET_SALT = bytes.fromhex(_SALT_HEX).decode('utf-8')
# ==================

TRIAL_DAYS = 7

LICENSE_FILE_HOME = Path.home() / ".cut_and_count_license.json"
LICENSE_FILE_PROGRAMDATA = Path(os.environ.get("PROGRAMDATA", "C:\\ProgramData")) / ".cut_and_count_license.dat"
REGISTRY_KEY = r"Software\CutAndCount"


def get_hwid() -> str:
    try:
        result = subprocess.run(["wmic", "csproduct", "get", "UUID"], capture_output=True, text=True, timeout=5)
        for line in result.stdout.split("\n"):
            line = line.strip()
            if line and line != "UUID" and len(line) > 10:
                return line.strip()
    except:
        pass
    return f"{os.getlogin()}@{os.environ.get('COMPUTERNAME', 'unknown')}"


def get_user_hwid() -> str:
    return get_hwid()


def hash_key(key: str) -> str:
    """Вычисляет SHA-256 хеш ключа для безопасного хранения."""
    return hashlib.sha256(key.encode()).hexdigest()


def save_license_to_all(end_date: datetime, hwid: str, used_key: str = None):
    existing_data = load_license_from_all()
    used_keys = existing_data.get("used_keys", []) if existing_data else []

    if used_key:
        key_hash = hash_key(used_key)
        if key_hash not in used_keys:
            used_keys.append(key_hash)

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
    licenses = []
    if LICENSE_FILE_HOME.exists():
        try:
            licenses.append(json.loads(LICENSE_FILE_HOME.read_text()))
        except:
            pass
    if LICENSE_FILE_PROGRAMDATA.exists():
        try:
            licenses.append(json.loads(LICENSE_FILE_PROGRAMDATA.read_text()))
        except:
            pass
    try:
        key_reg = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY)
        value, _ = winreg.QueryValueEx(key_reg, "License")
        winreg.CloseKey(key_reg)
        licenses.append(json.loads(value))
    except:
        pass

    if not licenses: return None
    return max(licenses, key=lambda x: x.get("end_date", ""))


def generate_key(days: int, start_date: datetime, hwid: str, is_extension: bool = False) -> str:
    nonce = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    hwid_hash = hashlib.md5(hwid.encode()).hexdigest()[:6].upper()

    if is_extension:
        time_str = start_date.strftime("%Y%m%d%H%M")
        prefix = "EXT"
        raw_data = f"{prefix}{time_str}{days:04d}{hwid_hash}{nonce}{SECRET_SALT}"
        hash_str = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()
        return f"{prefix}-{time_str}-{days:04d}-{hwid_hash}-{nonce}-{hash_str}"
    else:
        date_str = start_date.strftime("%Y%m%d")
        prefix = "CUT"
        raw_data = f"{prefix}{date_str}{days:04d}{hwid_hash}{nonce}{SECRET_SALT}"
        hash_str = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()
        return f"{prefix}-{date_str}-{days:04d}-{hwid_hash}-{nonce}-{hash_str}"


def verify_key(key: str, current_hwid: str) -> dict | None:
    parts = key.strip().split("-")
    if len(parts) != 6: return None

    prefix, time_or_date, days_str, hwid_hash, nonce, checksum = parts
    if prefix not in ["CUT", "EXT"]: return None

    expected_hwid = hashlib.md5(current_hwid.encode()).hexdigest()[:6].upper()
    if hwid_hash != expected_hwid: return None

    raw_data = f"{prefix}{time_or_date}{days_str}{hwid_hash}{nonce}{SECRET_SALT}"
    expected_hash = hashlib.sha256(raw_data.encode()).hexdigest()[:8].upper()
    if checksum != expected_hash: return None

    try:
        days = int(days_str)
        now = datetime.now()

        if prefix == "CUT":
            start_date = datetime.strptime(time_or_date, "%Y%m%d")
            end_date = start_date + timedelta(days=days)
            if end_date < now: return None
            return {"type": "CUT", "end_date": end_date}

        elif prefix == "EXT":
            creation_time = datetime.strptime(time_or_date, "%Y%m%d%H%M")
            if abs((now - creation_time).total_seconds()) > 300:
                return None
            return {"type": "EXT", "days": days}

    except ValueError:
        return None


def check_license() -> dict:
    current_hwid = get_hwid()
    license_data = load_license_from_all()

    if license_data is None:
        end_date = datetime.now() + timedelta(days=TRIAL_DAYS)
        save_license_to_all(end_date, current_hwid)
        return {"status": "trial", "days_left": TRIAL_DAYS, "hwid": current_hwid}

    stored_hwid = license_data.get("hwid")
    if stored_hwid and stored_hwid != current_hwid:
        return {"status": "expired", "days_left": 0, "hwid": current_hwid}

    try:
        end_date = datetime.strptime(license_data["end_date"], "%Y%m%d")
        days_left = (end_date - datetime.now()).days
        status = "active" if days_left > 0 else "expired"
        return {"status": status, "days_left": max(0, days_left), "hwid": current_hwid}
    except:
        return {"status": "expired", "days_left": 0, "hwid": current_hwid}


def activate_key(key: str) -> dict:
    current_hwid = get_hwid()
    parts = key.strip().split("-")

    if len(parts) == 6 and parts[0] == "EXT":
        current_license = load_license_from_all()
        if not current_license or "end_date" not in current_license:
            return {"success": False, "reason": "ext_no_license"}

        try:
            current_end = datetime.strptime(current_license["end_date"], "%Y%m%d")
            if current_end < datetime.now():
                return {"success": False, "reason": "ext_license_expired"}
        except:
            return {"success": False, "reason": "ext_license_expired"}

    validation = verify_key(key, current_hwid)

    if validation is None:
        if len(parts) == 6 and parts[0] == "EXT":
            try:
                creation_time = datetime.strptime(parts[1], "%Y%m%d%H%M")
                if abs((datetime.now() - creation_time).total_seconds()) > 300:
                    return {"success": False, "reason": "ext_time_expired"}
            except:
                pass
        return {"success": False, "reason": "invalid"}

    current_license = load_license_from_all()
    used_keys = current_license.get("used_keys", []) if current_license else []

    key_hash = hash_key(key)
    if key_hash in used_keys:
        return {"success": False, "reason": "used"}

    if validation["type"] == "CUT":
        new_end_date = validation["end_date"]
    else:
        current_end = datetime.strptime(current_license["end_date"], "%Y%m%d")
        new_end_date = current_end + timedelta(days=validation["days"])

    save_license_to_all(new_end_date, current_hwid, used_key=key)
    return {"success": True, "new_end_date": new_end_date}