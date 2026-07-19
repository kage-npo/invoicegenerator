import streamlit as st

from lib import config, db

st.set_page_config(page_title="請求書ジェネレーター", page_icon="🧾", layout="wide")

db.init_db()
config.ensure_dirs()

st.title("🧾 請求書ジェネレーター")
st.write("左のメニューから操作を選んでください。")

company = config.load_company_profile()
app_config = config.load_app_config()

col1, col2 = st.columns(2)
with col1:
    st.subheader("自社情報の設定状況")
    if company.name:
        st.success(f"設定済み：{company.name}")
    else:
        st.warning("未設定です。「設定」ページで登録してください。")

with col2:
    st.subheader("スプレッドシート連携の設定状況")
    if app_config.get("spreadsheet_id"):
        st.success("スプレッドシートIDが設定されています。")
    else:
        st.warning("未設定です。「設定」ページで連携設定を行ってください（未設定でもPDF出力・保存は可能です）。")

st.divider()
st.markdown(
    """
    ### 使い方
    1. **設定** ページで自社情報とスプレッドシート連携を設定する（初回のみ）
    2. **請求書作成** ページで請求書を入力し、PDF出力・保存する
    3. **履歴** ページで過去の請求書を確認・複製・再同期する
    """
)
