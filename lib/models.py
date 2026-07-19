"""アプリ内で使うデータ構造の定義。"""
from dataclasses import dataclass, field, asdict


@dataclass
class CompanyProfile:
    name: str = ""
    address: str = ""
    phone: str = ""
    email: str = ""
    registration_number: str = ""  # インボイス制度 登録番号
    bank_name: str = ""
    bank_branch: str = ""
    bank_account_type: str = ""
    bank_account_number: str = ""
    bank_account_holder: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not data:
            return cls()
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)


@dataclass
class InvoiceItem:
    item_name: str = ""
    quantity: float = 1
    unit_price: float = 0
    tax_type: str = "10%"


@dataclass
class Invoice:
    invoice_no: str = ""
    issue_date: str = ""
    due_date: str = ""
    client_name: str = ""
    client_address: str = ""
    subject: str = ""
    note: str = ""
    items: list = field(default_factory=list)
    subtotal: int = 0
    tax_amount: int = 0
    total_amount: int = 0
    sheet_synced: int = 0
