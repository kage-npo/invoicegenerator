"""Googleスプレッドシートへの請求書データ同期（サービスアカウントで既存シートを開いてupsertするのみ）。"""
import json
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
]

HEADER = [
    "発行日",
    "請求書番号",
    "取引先名",
    "件名",
    "小計",
    "消費税",
    "合計金額",
    "支払期限",
    "備考",
]

INVOICE_NO_COL = 2  # HEADER内での「請求書番号」の列位置（1始まり）


class SheetsSyncError(Exception):
    pass


def get_service_account_email(service_account_json_path) -> str:
    path = Path(service_account_json_path)
    if not path.exists():
        raise SheetsSyncError(f"サービスアカウントの鍵ファイルが見つかりません: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    email = data.get("client_email")
    if not email:
        raise SheetsSyncError("鍵ファイルに client_email が含まれていません。")
    return email


def _get_client(service_account_json_path) -> gspread.Client:
    path = Path(service_account_json_path)
    if not path.exists():
        raise SheetsSyncError(
            f"サービスアカウントの鍵ファイルが見つかりません: {path}"
        )
    creds = Credentials.from_service_account_file(str(path), scopes=SCOPES)
    return gspread.authorize(creds)


def _get_worksheet(service_account_json_path, spreadsheet_id):
    if not spreadsheet_id:
        raise SheetsSyncError("スプレッドシートIDが設定されていません。")
    client = _get_client(service_account_json_path)
    try:
        spreadsheet = client.open_by_key(spreadsheet_id)
    except gspread.exceptions.APIError as e:
        raise SheetsSyncError(f"スプレッドシートを開けませんでした: {e}") from e
    worksheet = spreadsheet.sheet1
    _ensure_header(worksheet)
    return worksheet


def _ensure_header(worksheet):
    first_row = worksheet.row_values(1)
    if first_row != HEADER:
        worksheet.update("A1", [HEADER])


def test_connection(service_account_json_path, spreadsheet_id):
    """設定画面用の接続確認。成功時 (True, メッセージ) を返す。"""
    try:
        worksheet = _get_worksheet(service_account_json_path, spreadsheet_id)
        return True, f"接続に成功しました（シート名: {worksheet.title}）"
    except SheetsSyncError as e:
        return False, str(e)
    except Exception as e:  # noqa: BLE001 - 設定画面での明示的なエラー表示のため
        return False, f"接続に失敗しました: {e}"


def upsert_invoice(service_account_json_path, spreadsheet_id, invoice):
    """請求書番号で既存行を検索し、あれば更新・なければ追記する。"""
    worksheet = _get_worksheet(service_account_json_path, spreadsheet_id)

    row = [
        invoice.issue_date,
        invoice.invoice_no,
        invoice.client_name,
        invoice.subject,
        invoice.subtotal,
        invoice.tax_amount,
        invoice.total_amount,
        invoice.due_date,
        invoice.note,
    ]

    invoice_no_column = worksheet.col_values(INVOICE_NO_COL)
    target_row_index = None
    for idx, value in enumerate(invoice_no_column, start=1):
        if idx == 1:
            continue  # ヘッダー行
        if value == invoice.invoice_no:
            target_row_index = idx
            break

    if target_row_index:
        worksheet.update(f"A{target_row_index}", [row])
    else:
        worksheet.append_row(row, value_input_option="USER_ENTERED")
