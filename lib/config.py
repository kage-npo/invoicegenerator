"""自社情報・アプリ設定（JSON）の読み書き。"""
import json
import os
from pathlib import Path

from lib.models import CompanyProfile

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
CREDENTIALS_DIR = BASE_DIR / "credentials"

COMPANY_PROFILE_PATH = DATA_DIR / "company_profile.json"
APP_CONFIG_PATH = DATA_DIR / "app_config.json"

DEFAULT_APP_CONFIG = {
    "service_account_json_path": str(CREDENTIALS_DIR / "service_account.json"),
    "spreadsheet_id": "",
    "output_dir": str(OUTPUT_DIR),
}


def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)


def _atomic_write_json(path: Path, data: dict):
    ensure_dirs()
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def load_company_profile() -> CompanyProfile:
    if not COMPANY_PROFILE_PATH.exists():
        return CompanyProfile()
    with open(COMPANY_PROFILE_PATH, "r", encoding="utf-8") as f:
        return CompanyProfile.from_dict(json.load(f))


def save_company_profile(profile: CompanyProfile):
    _atomic_write_json(COMPANY_PROFILE_PATH, profile.to_dict())


def load_app_config() -> dict:
    if not APP_CONFIG_PATH.exists():
        return dict(DEFAULT_APP_CONFIG)
    with open(APP_CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
    merged = dict(DEFAULT_APP_CONFIG)
    merged.update(config)
    return merged


def save_app_config(config: dict):
    _atomic_write_json(APP_CONFIG_PATH, config)
