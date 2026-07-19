import streamlit as st

from lib import config, sheets_sync
from lib.models import CompanyProfile

st.set_page_config(page_title="設定", page_icon="⚙️", layout="wide")

st.title("⚙️ 設定")

company = config.load_company_profile()
app_config = config.load_app_config()

st.subheader("自社情報")
st.caption("ここで登録した情報は、請求書PDFの発行者情報として毎回自動的に使われます。")

with st.form("company_form"):
    name = st.text_input("事業者名／屋号", value=company.name)
    address = st.text_input("住所", value=company.address)
    phone = st.text_input("電話番号", value=company.phone)
    email = st.text_input("メールアドレス", value=company.email)
    registration_number = st.text_input(
        "インボイス登録番号", value=company.registration_number
    )

    st.markdown("**振込先情報**")
    bc1, bc2 = st.columns(2)
    with bc1:
        bank_name = st.text_input("銀行名", value=company.bank_name)
        bank_branch = st.text_input("支店名", value=company.bank_branch)
    with bc2:
        bank_account_type = st.text_input("口座種別", value=company.bank_account_type)
        bank_account_number = st.text_input("口座番号", value=company.bank_account_number)
    bank_account_holder = st.text_input("口座名義", value=company.bank_account_holder)

    if st.form_submit_button("自社情報を保存", type="primary"):
        config.save_company_profile(
            CompanyProfile(
                name=name,
                address=address,
                phone=phone,
                email=email,
                registration_number=registration_number,
                bank_name=bank_name,
                bank_branch=bank_branch,
                bank_account_type=bank_account_type,
                bank_account_number=bank_account_number,
                bank_account_holder=bank_account_holder,
            )
        )
        st.success("自社情報を保存しました。")

st.divider()

st.subheader("Googleスプレッドシート連携")
st.markdown(
    """
    **設定手順**
    1. Google Cloudでサービスアカウントを作成し、JSON鍵をダウンロードして
       `credentials/service_account.json` に配置する
    2. Googleスプレッドシートを自分のGoogleアカウントで新規作成する
    3. 下記に表示される「サービスアカウントのメールアドレス」を、そのスプレッドシートの
       共有設定に**編集者**として追加する
    4. スプレッドシートのURLからIDをコピーし、下の欄に入力して保存する
       （URLの `https://docs.google.com/spreadsheets/d/【ここがID】/edit` の部分）
    """
)

service_account_json_path = st.text_input(
    "サービスアカウントJSON鍵のパス",
    value=app_config["service_account_json_path"],
)

if service_account_json_path:
    try:
        email_for_share = sheets_sync.get_service_account_email(
            service_account_json_path
        )
        st.info(f"サービスアカウントのメールアドレス： `{email_for_share}`")
    except sheets_sync.SheetsSyncError as e:
        st.warning(str(e))

spreadsheet_id = st.text_input(
    "スプレッドシートID", value=app_config.get("spreadsheet_id", "")
)

col1, col2 = st.columns(2)
if col1.button("設定を保存", type="primary"):
    app_config["service_account_json_path"] = service_account_json_path
    app_config["spreadsheet_id"] = spreadsheet_id
    config.save_app_config(app_config)
    st.success("スプレッドシート連携の設定を保存しました。")

if col2.button("接続テスト"):
    ok, message = sheets_sync.test_connection(service_account_json_path, spreadsheet_id)
    if ok:
        st.success(message)
    else:
        st.error(message)
