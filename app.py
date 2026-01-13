import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import json

# --- 設定頁面資訊 ---
st.set_page_config(page_title="雲端記帳本", page_icon="☁️", layout="centered")

# --- 設定 Google Sheet 名稱 ---
SHEET_NAME = "我的雲端記帳本" # 確保跟你的試算表名稱一樣

# --- 定義類別 ---
CATEGORIES = {
    "Shopping": "🛍️",
    "Entertainments": "🎬",
    "Bills & Utilities": "💧",
    "Education": "📖",
    "Transport": "🚌",
    "Food": "🍴",
    "Health & Wellness": "💗",
    "Travel": "✈️",
    "保母": "👶",
    "才藝課": "🎨",
    "陪玩姐姐": "🧸",
    "Insurance": "📄",
    "寵物": "🐱"
}

# --- 連接 Google Sheet (雲端/本機雙用版) ---
def get_worksheet():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = None
    
    # 1. 優先嘗試從雲端保險箱 (Streamlit Secrets) 讀取
    if "gcp_json" in st.secrets:
        try:
            key_dict = json.loads(st.secrets["gcp_json"])
            creds = ServiceAccountCredentials.from_json_keyfile_dict(key_dict, scope)
        except Exception as e:
            st.error(f"雲端金鑰讀取失敗: {e}")
            return None
            
    # 2. 如果雲端沒有，就嘗試讀取本機的 key.json (你在電腦上測試用)
    else:
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name("key.json", scope)
        except Exception:
            pass # 本機也沒有，就讓下面報錯

    if not creds:
        st.error("找不到金鑰！請檢查 key.json 是否存在(本機)，或 Secrets 設定是否正確(雲端)。")
        return None

    try:
        client = gspread.authorize(creds)
        sheet = client.open(SHEET_NAME).sheet1
        return sheet
    except Exception as e:
        st.error(f"連線試算表失敗，請確認試算表名稱 '{SHEET_NAME}' 正確且已共用給機器人。\n錯誤: {e}")
        return None

# --- 讀取資料 ---
def load_data(sheet):
    try:
        data = sheet.get_all_records()
        if not data:
            return pd.DataFrame(columns=["日期", "類別", "金額", "備註"])
        return pd.DataFrame(data)
    except:
        return pd.DataFrame(columns=["日期", "類別", "金額", "備註"])

# --- 主程式 ---
def main():
    st.title("☁️ Google Sheet 雲端記帳")
    
    sheet = get_worksheet()
    if not sheet:
        st.stop()

    df = load_data(sheet)
    
    tab1, tab2, tab3 = st.tabs(["➕ 新增消費", "📊 統計看板", "📝 歷史紀錄"])

    with tab1:
        st.subheader("記一筆")
        col1, col2 = st.columns(2)
        with col1:
            cat_options = [f"{icon} {name}" for name, icon in CATEGORIES.items()]
            selected_option = st.selectbox("選擇類別", cat_options)
            category_name = selected_option.split(" ", 1)[1]
        with col2:
            amount = st.number_input("金額", min_value=0, step=100)

        note = st.text_input("備註")
        date_obj = st.date_input("日期", datetime.now())
        date_str = date_obj.strftime("%Y-%m-%d")

        if st.button("確認儲存", type="primary", use_container_width=True):
            if amount > 0:
                with st.spinner("寫入中..."):
                    sheet.append_row([date_str, category_name, amount, note])
                    st.success(f"已儲存：{category_name} ${amount}")
                    import time
                    time.sleep(1)
                    st.rerun()
            else:
                st.warning("金額需大於 0")

    with tab2:
        st.subheader("花費統計")
        if not df.empty:
            df["金額"] = pd.to_numeric(df["金額"], errors='coerce').fillna(0)
            total_spend = df["金額"].sum()
            st.metric("💰 總支出", f"${total_spend:,.0f}")
            st.divider()
            category_totals = df.groupby("類別")["金額"].sum()
            cols = st.columns(2)
            for idx, (name, icon) in enumerate(CATEGORIES.items()):
                val = category_totals.get(name, 0)
                with cols[idx % 2]:
                    st.metric(f"{icon} {name}", f"${val:,.0f}")

    with tab3:
        st.subheader("詳細清單")
        if not df.empty:
            st.dataframe(df.iloc[::-1], use_container_width=True)
            if st.button("刪除最後一筆"):
                with st.spinner("刪除中..."):
                    all_values = sheet.get_all_values()
                    if len(all_values) > 1:
                        sheet.delete_rows(len(all_values))
                        st.success("已刪除")
                        time.sleep(1)
                        st.rerun()

if __name__ == "__main__":
    main()