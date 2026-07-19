import streamlit as st

from lib import config, db, pdf_generator, sheets_sync

st.set_page_config(page_title="請求書履歴", page_icon="📚", layout="wide")
db.init_db()

st.title("📚 請求書履歴")

app_config = config.load_app_config()
invoices = db.list_invoices()

if not invoices:
    st.info("まだ請求書がありません。「請求書作成」ページから作成してください。")
    st.stop()

for row in invoices:
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
        c1.markdown(f"**{row['invoice_no']}**　{row['client_name']}")
        c1.caption(row.get("subject") or "")
        c2.write(f"発行日: {row['issue_date']}")
        c2.write(f"支払期限: {row['due_date'] or '-'}")
        c3.write(f"合計: {pdf_generator.yen(row['total_amount'])}")
        if row["sheet_synced"]:
            c3.success("シート反映済み")
        else:
            c3.warning("未反映")

        b1, b2 = c4.columns(2)
        if b1.button("複製", key=f"dup_{row['invoice_no']}"):
            full = db.get_invoice(row["invoice_no"])
            st.session_state["prefill_invoice"] = {
                "client_name": full.client_name,
                "client_address": full.client_address,
                "subject": full.subject,
                "note": full.note,
                "items": full.items,
            }
            st.switch_page("pages/1_請求書作成.py")

        if not row["sheet_synced"]:
            if b2.button("再同期", key=f"sync_{row['invoice_no']}"):
                if not app_config.get("spreadsheet_id"):
                    st.error("スプレッドシートが未設定です。「設定」ページで設定してください。")
                else:
                    full = db.get_invoice(row["invoice_no"])
                    try:
                        sheets_sync.upsert_invoice(
                            app_config["service_account_json_path"],
                            app_config["spreadsheet_id"],
                            full,
                        )
                        db.set_sheet_synced(full.invoice_no, True)
                        st.success("再同期に成功しました。")
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"再同期に失敗しました: {e}")
