from datetime import date

import pandas as pd
import streamlit as st

from lib import config, db, calc, pdf_generator, sheets_sync
from lib.models import Invoice

st.set_page_config(page_title="請求書作成", page_icon="📝", layout="wide")
db.init_db()

st.title("📝 請求書作成")

company = config.load_company_profile()
app_config = config.load_app_config()

if not company.name:
    st.warning("自社情報が未設定です。先に「設定」ページで登録することをおすすめします。")

st.session_state.setdefault("item_editor_version", 0)

prefill = st.session_state.pop("prefill_invoice", None)
if prefill:
    st.session_state["client_name"] = prefill.get("client_name", "")
    st.session_state["client_address"] = prefill.get("client_address", "")
    st.session_state["subject"] = prefill.get("subject", "")
    st.session_state["note"] = prefill.get("note", "")
    if prefill.get("items"):
        st.session_state["item_editor_df"] = pd.DataFrame(prefill["items"])[
            ["item_name", "quantity", "unit_price", "tax_type"]
        ]
    # data_editorは同じkeyだと過去の編集状態を保持してしまうため、
    # 複製読み込み時はkeyを変えて強制的に初期データを反映させる
    st.session_state["item_editor_version"] += 1

today = date.today()
default_invoice_no = db.next_invoice_number(today.year)

st.subheader("基本情報")
c1, c2, c3 = st.columns(3)
with c1:
    invoice_no = st.text_input("請求書番号", value=default_invoice_no, key="invoice_no")
with c2:
    issue_date = st.date_input("発行日", value=today, key="issue_date")
with c3:
    due_date = st.date_input("支払期限", value=today, key="due_date")

c4, c5 = st.columns(2)
with c4:
    client_name = st.text_input("取引先名", key="client_name")
    client_address = st.text_input("取引先住所（任意）", key="client_address")
with c5:
    subject = st.text_input("件名", key="subject")

st.subheader("明細")

default_df = st.session_state.pop(
    "item_editor_df",
    pd.DataFrame([{"item_name": "", "quantity": 1, "unit_price": 0, "tax_type": "10%"}]),
)

edited_df = st.data_editor(
    default_df,
    num_rows="dynamic",
    use_container_width=True,
    key=f"item_editor_{st.session_state['item_editor_version']}",
    column_config={
        "item_name": st.column_config.TextColumn("品目"),
        "quantity": st.column_config.NumberColumn("数量", min_value=0, step=1),
        "unit_price": st.column_config.NumberColumn("単価（円）", min_value=0, step=1),
        "tax_type": st.column_config.SelectboxColumn("税区分", options=calc.TAX_TYPES),
    },
)

raw_items = edited_df.to_dict("records")
result = calc.calculate_totals(raw_items)

st.subheader("金額プレビュー")
p1, p2, p3 = st.columns(3)
p1.metric("小計", pdf_generator.yen(result["subtotal"]))
p2.metric("消費税", pdf_generator.yen(result["tax_amount"]))
p3.metric("合計", pdf_generator.yen(result["total_amount"]))

note = st.text_area("備考", key="note")

st.divider()

if st.button("確定して保存・PDF出力", type="primary"):
    if not client_name:
        st.error("取引先名を入力してください。")
    elif not result["items"]:
        st.error("明細を1行以上入力してください。")
    else:
        invoice = Invoice(
            invoice_no=invoice_no,
            issue_date=str(issue_date),
            due_date=str(due_date),
            client_name=client_name,
            client_address=client_address,
            subject=subject,
            note=note,
            items=result["items"],
            subtotal=result["subtotal"],
            tax_amount=result["tax_amount"],
            total_amount=result["total_amount"],
            sheet_synced=0,
        )

        db.save_invoice(invoice)
        pdf_path = pdf_generator.generate_invoice_pdf(
            invoice, company, app_config["output_dir"]
        )
        st.success(f"PDFを保存しました：{pdf_path}")

        with open(pdf_path, "rb") as f:
            st.download_button(
                "PDFをダウンロード",
                f,
                file_name=pdf_path.name,
                mime="application/pdf",
            )

        if app_config.get("spreadsheet_id"):
            try:
                sheets_sync.upsert_invoice(
                    app_config["service_account_json_path"],
                    app_config["spreadsheet_id"],
                    invoice,
                )
                db.set_sheet_synced(invoice.invoice_no, True)
                st.success("スプレッドシートへの反映も完了しました。")
            except Exception as e:  # noqa: BLE001 - オフライン等でも保存自体は継続させる
                st.warning(
                    "スプレッドシートへの反映に失敗しました"
                    "（PDF出力・保存自体は完了しています）。"
                    f" 詳細: {e}\n「履歴」ページから後で再同期できます。"
                )
        else:
            st.info("スプレッドシート連携が未設定のため、反映はスキップされました。")
