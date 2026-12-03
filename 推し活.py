import streamlit as st
import json
import calendar
from datetime import date, datetime

st.set_page_config(
    page_title="推しコレ - 推し活グッズ＆収支カレンダー",
    page_icon="💖",
    layout="centered"
)

PRESET_COLORS = ["#ff4d8d", "#e63946", "#3a86ff", "#2ec4b6", "#ffbe0b", "#8338ec", "#ff7b00", "#2b2d42"]

# セッション状態の初期化
if "initialized" not in st.session_state:
    st.session_state.initialized = True
    st.session_state.setup_done = False
    st.session_state.ob_step = 1
    st.session_state.theme_color = "#ff4d8d"
    st.session_state.current_group = "すべて"
    st.session_state.user_profile = {"name": "", "age": "", "bio": "", "hourly_wage": 1100}
    st.session_state.groups = []
    st.session_state.members = []  # [{"group": str, "name": str, "color": str}]
    st.session_state.goods = []    # [{"id": int, "group": str, "oshi": str, "series": str, "category": str, "name": str, "status": str, "count": int}]
    st.session_state.events = []   # [{"id": int, "date": str, "type": str, "title": str, "amount": int, "hours": float, "wage": int, "group": str, "memo": str}]
    st.session_state.ob_temp_group = ""
    st.session_state.ob_temp_members = [{"name": "", "color": "#ff4d8d"}]
    st.session_state.filter_oshi = "全員"

    today = date.today()
    st.session_state.cal_year = today.year
    st.session_state.cal_month = today.month
    st.session_state.selected_date = today.isoformat()

# 既存セッション互換用の補完
if "hourly_wage" not in st.session_state.user_profile:
    st.session_state.user_profile["hourly_wage"] = 1100
if "events" not in st.session_state:
    st.session_state.events = []
if "cal_year" not in st.session_state:
    today = date.today()
    st.session_state.cal_year = today.year
    st.session_state.cal_month = today.month
    st.session_state.selected_date = today.isoformat()

def get_all_groups():
    groups = list(st.session_state.groups)
    for m in st.session_state.members:
        if m.get("group") and m["group"] not in groups:
            groups.append(m["group"])
    for g in st.session_state.goods:
        if g.get("group") and g["group"] != "グループ未設定" and g["group"] not in groups:
            groups.append(g["group"])
    return groups

def get_member_color(oshi_name: str, group_name: str = None) -> str:
    if not oshi_name or oshi_name == "グループ全体":
        return st.session_state.theme_color
    for m in st.session_state.members:
        if m.get("name") == oshi_name:
            if not group_name or group_name == "すべて" or m.get("group") == group_name:
                return m.get("color", st.session_state.theme_color)
    return st.session_state.theme_color

def get_scoped_goods():
    cur = st.session_state.current_group
    if cur == "すべて":
        return st.session_state.goods
    return [g for g in st.session_state.goods if g.get("group") == cur]

# テーマカラーのカスタムCSS適用
theme = st.session_state.theme_color
st.markdown(f"""
<style>
    .stButton > button[kind="primary"] {{
        background-color: {theme} !important;
        border-color: {theme} !important;
        color: white !important;
        border-radius: 10px;
        font-weight: bold;
    }}
    div[data-testid="stMetricValue"] {{
        color: {theme} !important;
    }}
    .oshi-card {{
        background-color: #ffffff;
        border-radius: 12px;
        padding: 16px;
        border: 1px solid #eeeeee;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }}
</style>
""", unsafe_allow_html=True)

# ==================== 初期設定ウィザード（4ステップ） ====================
if not st.session_state.setup_done:
    step = st.session_state.ob_step
    st.progress(step / 4)
    st.caption(f"初期設定ステップ {step} / 4")

    if step == 1:
        st.title("👋 ようこそ！")
        st.write("まずはあなた自身のことを教えてください。（後から「⚙️ 設定」タブでいつでも変更できます）")
        u_name = st.text_input("あなたの名前（ニックネーム）", value=st.session_state.user_profile.get("name", ""), placeholder="例：ゆうな")
        u_age = st.text_input("年齢（任意）", value=st.session_state.user_profile.get("age", ""), placeholder="例：20")
        u_wage = st.number_input("基本のバイト時給（円・任意）", min_value=0, max_value=100000, step=10, value=int(st.session_state.user_profile.get("hourly_wage", 1100)))

        if st.button("次へ進む →", type="primary", use_container_width=True):
            st.session_state.user_profile["name"] = u_name.strip()
            st.session_state.user_profile["age"] = u_age.strip()
            st.session_state.user_profile["hourly_wage"] = int(u_wage)
            st.session_state.ob_step = 2
            st.rerun()

    elif step == 2:
        st.title("✨ 応援しているグループは？")
        st.write("推し活を記録したいグループ名（またはバンド名・作品名）を入力してください。")
        g_name = st.text_input("グループ・作品名（必須）", value=st.session_state.ob_temp_group, placeholder="例：Snow Man / 推しの子 など")

        col1, col2 = st.columns([1, 2])
        with col1:
            if st.button("← 戻る", use_container_width=True):
                st.session_state.ob_step = 1
                st.rerun()
        with col2:
            if st.button("次へ進む →", type="primary", use_container_width=True):
                if not g_name.strip():
                    st.warning("グループ名（または作品名）を入力してください！")
                else:
                    st.session_state.ob_temp_group = g_name.strip()
                    st.session_state.ob_step = 3
                    st.rerun()

    elif step == 3:
        st.title("💖 メンバーとメンカラを登録")
        st.write("メンバー名とメンバーカラーを何人分でも登録できます。")

        mode = st.radio(
            "登録方法を選択",
            ["🙋‍♂️ メンバーを登録する（メンカラも選択）", "🎸 スキップする（グループ全体でグッズを管理）"]
        )

        if mode.startswith("🙋‍♂️"):
            for i, row in enumerate(st.session_state.ob_temp_members):
                c1, c2, c3 = st.columns([4, 1, 1])
                with c1:
                    row["name"] = st.text_input(f"メンバー {i+1}", value=row["name"], key=f"ob_m_name_{i}", label_visibility="collapsed", placeholder="メンバー名を入力")
                with c2:
                    row["color"] = st.color_picker("色", value=row["color"], key=f"ob_m_col_{i}", label_visibility="collapsed")
                with c3:
                    if st.button("✕", key=f"ob_m_del_{i}") and len(st.session_state.ob_temp_members) > 1:
                        st.session_state.ob_temp_members.pop(i)
                        st.rerun()

            if st.button("＋ メンバー入力欄を追加する", use_container_width=True):
                next_col = PRESET_COLORS[len(st.session_state.ob_temp_members) % len(PRESET_COLORS)]
                st.session_state.ob_temp_members.append({"name": "", "color": next_col})
                st.rerun()

        st.divider()
        col1, col2 = st.columns([1, 2])
        with col1:
            if st.button("← 戻る", use_container_width=True):
                st.session_state.ob_step = 2
                st.rerun()
        with col2:
            if st.button("次へ進む →", type="primary", use_container_width=True):
                st.session_state.ob_use_members = mode.startswith("🙋‍♂️")
                st.session_state.ob_step = 4
                st.rerun()

    elif step == 4:
        st.title("🎨 テーマカラーを選ぼう")
        st.write("アプリの基本カラーを選んでください。（推し一覧でメンバーを選ぶと自動でそのメンカラに切り替わります！）")

        cols = st.columns(len(PRESET_COLORS))
        for idx, c in enumerate(PRESET_COLORS):
            with cols[idx]:
                if st.button("●", key=f"preset_{idx}", help=c):
                    st.session_state.theme_color = c
                    st.rerun()

        picked = st.color_picker("カスタムカラーを細かく選ぶ", value=st.session_state.theme_color)
        if picked != st.session_state.theme_color:
            st.session_state.theme_color = picked
            st.rerun()

        st.divider()
        col1, col2 = st.columns([1, 2])
        with col1:
            if st.button("← 戻る", use_container_width=True):
                st.session_state.ob_step = 3
                st.rerun()
        with col2:
            if st.button("✨ アプリを始める！", type="primary", use_container_width=True):
                g_name = st.session_state.ob_temp_group
                if g_name and g_name not in st.session_state.groups:
                    st.session_state.groups.append(g_name)

                if getattr(st.session_state, "ob_use_members", True):
                    for row in st.session_state.ob_temp_members:
                        m_name = row["name"].strip()
                        if m_name:
                            existing = next((m for m in st.session_state.members if m["group"] == g_name and m["name"] == m_name), None)
                            if existing:
                                existing["color"] = row["color"]
                            else:
                                st.session_state.members.append({"group": g_name, "name": m_name, "color": row["color"]})

                if g_name:
                    st.session_state.current_group = g_name
                st.session_state.ob_temp_group = ""
                st.session_state.ob_temp_members = [{"name": "", "color": "#ff4d8d"}]
                st.session_state.setup_done = True
                st.rerun()

    st.stop()

# ==================== メインアプリ画面 ====================
h_col1, h_col2, h_col3 = st.columns([3, 1.5, 1])
all_groups = ["すべて"] + get_all_groups()
if st.session_state.current_group not in all_groups:
    st.session_state.current_group = "すべて"

with h_col1:
    selected_group = st.selectbox(
        "表示中のグループ",
        all_groups,
        index=all_groups.index(st.session_state.current_group),
        label_visibility="collapsed"
    )
    if selected_group != st.session_state.current_group:
        st.session_state.current_group = selected_group
        st.rerun()

with h_col2:
    if st.button("＋ グループ追加", use_container_width=True):
        st.session_state.ob_temp_group = ""
        st.session_state.ob_temp_members = [{"name": "", "color": "#ff4d8d"}]
        st.session_state.ob_step = 2
        st.session_state.setup_done = False
        st.rerun()

with h_col3:
    new_theme = st.color_picker("テーマ色", value=st.session_state.theme_color, label_visibility="collapsed")
    if new_theme != st.session_state.theme_color:
        st.session_state.theme_color = new_theme
        st.rerun()

# 5つのタブ（カレンダー・収支を追加）
tab_home, tab_cal, tab_oshi, tab_goods, tab_settings = st.tabs([
    "📊 記録", "📅 カレンダー・収支", "💖 推し一覧", "📦 グッズ一覧", "⚙️ 設定"
])

# ==================== 1. 記録タブ ====================
with tab_home:
    prof = st.session_state.user_profile
    u_name = prof.get("name") or "ゲスト"
    u_age = f"（{prof['age']}歳）" if prof.get("age") else ""
    u_bio = prof.get("bio") or "「⚙️ 設定」タブからプロフィールや基本時給を編集できます"

    st.markdown(f"""
    <div class="oshi-card" style="border-left: 5px solid {theme};">
        <div style="font-weight:bold; font-size:1.05rem;">👤 {u_name}{u_age} の推し活手帳</div>
        <div style="color:#666; font-size:0.88rem; margin-top:4px;">{u_bio}</div>
    </div>
    """, unsafe_allow_html=True)

    scoped = get_scoped_goods()
    total_types = len(scoped)
    owned_types = len([g for g in scoped if g.get("status") == "owned" or g.get("count", 0) > 0])
    total_qty = sum(g.get("count", 0) for g in scoped)
    percent = 0 if total_types == 0 else round((owned_types / total_types) * 100)

    m1, m2, m3 = st.columns(3)
    m1.metric("登録グッズ種類", f"{total_types} 種")
    m2.metric("所持済み種類", f"{owned_types} 種")
    m3.metric("総所持個数", f"{total_qty} 個")

    # 今月の推し活収支サマリーも表示
    today = date.today()
    ym_prefix = f"{today.year}-{today.month:02d}"
    this_month_events = [e for e in st.session_state.events if e.get("date", "").startswith(ym_prefix)]
    m_income = sum(e.get("amount", 0) for e in this_month_events if e.get("type") == "バイト・収入")
    m_expense = sum(e.get("amount", 0) for e in this_month_events if e.get("type") == "推し活支出")
    m_balance = m_income - m_expense

    st.subheader(f"💰 今月（{today.month}月）の推し活収支")
    c_inc, c_exp, c_bal = st.columns(3)
    c_inc.metric("バイト・収入", f"+{m_income:,} 円")
    c_exp.metric("推し活支出", f"-{m_expense:,} 円")
    c_bal.metric("今月の収支差額", f"{m_balance:+,} 円")

    st.subheader(f"📊 コレクション達成率（{st.session_state.current_group}）")
    st.progress(percent / 100)
    st.caption(f"所持済み: {owned_types} / {total_types} 種 （{percent}%）")

    st.subheader("🎪 ツアー・イベント別の達成状況")
    series_names = list(dict.fromkeys([g.get("series") or "シリーズ未設定" for g in scoped]))
    if not series_names:
        st.info("まだグッズデータがありません。「📦 グッズ一覧」タブから登録してみましょう！")
    else:
        for s_name in series_names:
            items = [g for g in scoped if (g.get("series") or "シリーズ未設定") == s_name]
            own = len([g for g in items if g.get("status") == "owned" or g.get("count", 0) > 0])
            pct = round((own / len(items)) * 100)
            st.write(f"**{s_name}** — {own} / {len(items)} 種 ({pct}%)")
            st.progress(pct / 100)

# ==================== 2. カレンダー・収支タブ ====================
with tab_cal:
    cy = st.session_state.cal_year
    cm = st.session_state.cal_month
    default_wage = int(st.session_state.user_profile.get("hourly_wage", 1100))

    # 月切り替えナビゲーション
    nav1, nav2, nav3 = st.columns([1, 2, 1])
    with nav1:
        if st.button("◀ 前月", use_container_width=True):
            if cm == 1:
                st.session_state.cal_year -= 1
                st.session_state.cal_month = 12
            else:
                st.session_state.cal_month -= 1
            st.rerun()
    with nav2:
        st.markdown(f"<h3 style='text-align:center; margin:0;'>📅 {cy}年 {cm}月</h3>", unsafe_allow_html=True)
    with nav3:
        if st.button("翌月 ▶", use_container_width=True):
            if cm == 12:
                st.session_state.cal_year += 1
                st.session_state.cal_month = 1
            else:
                st.session_state.cal_month += 1
            st.rerun()

    # 表示月の収支集計
    ym_str = f"{cy}-{cm:02d}"
    month_events = [e for e in st.session_state.events if e.get("date", "").startswith(ym_str)]
    tot_inc = sum(e.get("amount", 0) for e in month_events if e.get("type") == "バイト・収入")
    tot_exp = sum(e.get("amount", 0) for e in month_events if e.get("type") == "推し活支出")
    tot_hrs = sum(e.get("hours", 0.0) for e in month_events if e.get("type") == "バイト・収入")
    tot_bal = tot_inc - tot_exp

    s1, s2, s3 = st.columns(3)
    s1.metric(f"収入計（{tot_hrs:g}h稼働）", f"+{tot_inc:,} 円")
    s2.metric("推し活支出計", f"-{tot_exp:,} 円")
    s3.metric("差し引き残高", f"{tot_bal:+,} 円")

    # カレンダーグリッド（日曜始まり）
    cal = calendar.Calendar(firstweekday=6)
    month_days = cal.monthdayscalendar(cy, cm)
    weekdays = ["日", "月", "火", "水", "木", "金", "土"]

    w_cols = st.columns(7)
    for idx, wd in enumerate(weekdays):
        color = "#e63946" if idx == 0 else ("#3a86ff" if idx == 6 else "#555555")
        w_cols[idx].markdown(f"<div style='text-align:center; font-weight:bold; color:{color}; font-size:0.85rem;'>{wd}</div>", unsafe_allow_html=True)

    for week in month_days:
        cols = st.columns(7)
        for idx, day_num in enumerate(week):
            with cols[idx]:
                if day_num == 0:
                    st.write("")
                else:
                    d_str = f"{cy}-{cm:02d}-{day_num:02d}"
                    day_evs = [e for e in month_events if e.get("date") == d_str]
                    has_inc = any(e.get("type") == "バイト・収入" for e in day_evs)
                    has_exp = any(e.get("type") == "推し活支出" for e in day_evs)
                    has_plan = any(e.get("type") == "予定・イベント" for e in day_evs)

                    badges = ""
                    if has_inc:
                        badges += "💰"
                    if has_exp:
                        badges += "💸"
                    if has_plan:
                        badges += "✨"

                    is_sel = (st.session_state.selected_date == d_str)
                    label = f"{day_num}\n{badges}" if badges else f"{day_num}"
                    btn_type = "primary" if is_sel else "secondary"
                    if st.button(label, key=f"cal_btn_{d_str}", type=btn_type, use_container_width=True):
                        st.session_state.selected_date = d_str
                        st.rerun()

    st.caption("凡例：💰バイト・収入 ／ 💸推し活支出 ／ ✨予定・イベント（日付をクリックして登録・確認）")
    st.divider()

    # 選択された日の詳細＆登録フォーム
    sel_d = st.session_state.selected_date
    st.subheader(f"📝 {sel_d} の予定・収支を登録")

    ev_type = st.radio(
        "登録する種類",
        ["バイト・収入", "推し活支出", "予定・イベント"],
        horizontal=True
    )

    if ev_type == "バイト・収入":
        c_w1, c_w2, c_w3 = st.columns([1.2, 1.2, 1.2])
        with c_w1:
            input_wage = st.number_input("時給（円）", min_value=0, max_value=100000, step=10, value=default_wage, key="cal_wage_in")
        with c_w2:
            input_hours = st.number_input("勤務時間（時間）", min_value=0.0, max_value=24.0, step=0.5, value=5.0, key="cal_hours_in")
        with c_w3:
            auto_pay = round(input_wage * input_hours)
            st.metric("自動計算された給料", f"{auto_pay:,} 円")

        with st.form("form_income", clear_on_submit=True):
            inc_title = st.text_input("バイト先・収入メモ", value="バイト代", placeholder="例：カフェバイト / メルカリ売上")
            final_amount = st.number_input("登録する金額（円・自動計算値から微調整も可）", min_value=0, max_value=10000000, step=100, value=int(auto_pay))
            if st.form_submit_button("💰 この日の収入を登録する", type="primary", use_container_width=True):
                new_id = max([e.get("id", 0) for e in st.session_state.events], default=0) + 1
                st.session_state.events.append({
                    "id": new_id,
                    "date": sel_d,
                    "type": "バイト・収入",
                    "title": inc_title.strip() or "バイト収入",
                    "amount": int(final_amount),
                    "hours": float(input_hours),
                    "wage": int(input_wage),
                    "group": "",
                    "memo": f"時給{input_wage:,}円 × {input_hours:g}時間"
                })
                st.rerun()

    elif ev_type == "推し活支出":
        with st.form("form_expense", clear_on_submit=True):
            ec1, ec2 = st.columns([2, 1])
            with ec1:
                exp_title = st.text_input("使った内容（必須）", placeholder="例：ツアーグッズ代 / チケット代 / 遠征新幹線")
            with ec2:
                exp_amount = st.number_input("支出金額（円）", min_value=0, max_value=10000000, step=100, value=1000)

            ec3, ec4 = st.columns(2)
            with ec3:
                exp_group = st.selectbox("関連グループ", ["指定なし"] + get_all_groups())
            with ec4:
                exp_memo = st.text_input("メモ（任意）", placeholder="例：缶バッジ5個分")

            # 時給換算プレビュー
            if default_wage > 0 and exp_amount > 0:
                need_hours = exp_amount / default_wage
                st.caption(f"💡 あなたの基本時給（{default_wage:,}円）で換算すると **約 {need_hours:.1f} 時間分** のバイト代です！")

            if st.form_submit_button("💸 この日の支出を登録する", type="primary", use_container_width=True):
                if not exp_title.strip():
                    st.warning("使った内容を入力してください！")
                else:
                    new_id = max([e.get("id", 0) for e in st.session_state.events], default=0) + 1
                    st.session_state.events.append({
                        "id": new_id,
                        "date": sel_d,
                        "type": "推し活支出",
                        "title": exp_title.strip(),
                        "amount": int(exp_amount),
                        "hours": 0.0,
                        "wage": 0,
                        "group": "" if exp_group == "指定なし" else exp_group,
                        "memo": exp_memo.strip()
                    })
                    st.rerun()

    else:  # 予定・イベント
        with st.form("form_plan", clear_on_submit=True):
            pc1, pc2 = st.columns([2, 1])
            with pc1:
                plan_title = st.text_input("予定・イベント名（必須）", placeholder="例：ドームツアー初日 / グッズ発売日 / 当落発表")
            with pc2:
                plan_group = st.selectbox("関連グループ", ["指定なし"] + get_all_groups())
            plan_memo = st.text_input("時間・場所・メモ（任意）", placeholder="例：17:00開演 東京ドーム")

            if st.form_submit_button("✨ この日の予定を登録する", type="primary", use_container_width=True):
                if not plan_title.strip():
                    st.warning("予定・イベント名を入力してください！")
                else:
                    new_id = max([e.get("id", 0) for e in st.session_state.events], default=0) + 1
                    st.session_state.events.append({
                        "id": new_id,
                        "date": sel_d,
                        "type": "予定・イベント",
                        "title": plan_title.strip(),
                        "amount": 0,
                        "hours": 0.0,
                        "wage": 0,
                        "group": "" if plan_group == "指定なし" else plan_group,
                        "memo": plan_memo.strip()
                    })
                    st.rerun()

    # 選択日の登録済みリスト
    day_list = [e for e in st.session_state.events if e.get("date") == sel_d]
    st.markdown(f"**📋 {sel_d} の登録一覧（{len(day_list)}件）**")
    if not day_list:
        st.info("この日の予定や収支はまだ登録されていません。")
    else:
        for ev in day_list:
            with st.container(border=True):
                lc1, lc2, lc3 = st.columns([3, 1.5, 0.7])
                with lc1:
                    icon = "💰" if ev["type"] == "バイト・収入" else ("💸" if ev["type"] == "推し活支出" else "✨")
                    grp_tag = f" `{ev['group']}`" if ev.get("group") else ""
                    st.markdown(f"{icon} **{ev['title']}**{grp_tag}")
                    if ev.get("memo"):
                        st.caption(ev["memo"])
                with lc2:
                    if ev["type"] == "バイト・収入":
                        st.markdown(f"<span style='color:#2ec4b6; font-weight:bold;'>+{ev['amount']:,} 円</span>", unsafe_allow_html=True)
                    elif ev["type"] == "推し活支出":
                        st.markdown(f"<span style='color:#e63946; font-weight:bold;'>-{ev['amount']:,} 円</span>", unsafe_allow_html=True)
                    else:
                        st.caption("予定")
                with lc3:
                    if st.button("🗑", key=f"del_ev_{ev['id']}", use_container_width=True):
                        st.session_state.events = [item for item in st.session_state.events if item["id"] != ev["id"]]
                        st.rerun()

# ==================== 3. 推し一覧タブ ====================
with tab_oshi:
    cur_group = st.session_state.current_group
    with st.expander("＋ 新しいメンバー・メンカラを追加する", expanded=False):
        c1, c2, c3 = st.columns([4, 1, 1.5])
        with c1:
            add_m_name = st.text_input("メンバー名", key="direct_m_name", label_visibility="collapsed", placeholder="メンバー名を入力")
        with c2:
            add_m_col = st.color_picker("メンカラ", value=PRESET_COLORS[len(st.session_state.members) % len(PRESET_COLORS)], key="direct_m_col", label_visibility="collapsed")
        with c3:
            if st.button("追加", type="primary", use_container_width=True):
                if add_m_name.strip():
                    target_g = cur_group if cur_group != "すべて" else (st.session_state.groups[0] if st.session_state.groups else "グループ未設定")
                    existing = next((m for m in st.session_state.members if m["group"] == target_g and m["name"] == add_m_name.strip()), None)
                    if existing:
                        existing["color"] = add_m_col
                    else:
                        st.session_state.members.append({"group": target_g, "name": add_m_name.strip(), "color": add_m_col})
                    st.rerun()

    scoped_goods = get_scoped_goods()
    pre_members = [m["name"] for m in st.session_state.members if cur_group == "すべて" or m.get("group") == cur_group]
    goods_members = [g.get("oshi") for g in scoped_goods if g.get("oshi") and g.get("oshi") != "グループ全体"]
    unique_oshis = list(dict.fromkeys(pre_members + goods_members))

    if not unique_oshis:
        st.info("個別メンバーはまだ登録されていません。上の「＋ 新しいメンバー・メンカラを追加する」から登録できます！")
    else:
        cols = st.columns(2)
        for idx, oshi in enumerate(unique_oshis):
            items = [g for g in scoped_goods if g.get("oshi") == oshi]
            own = len([g for g in items if g.get("status") == "owned" or g.get("count", 0) > 0])
            qty = sum(g.get("count", 0) for g in items)
            pct = 0 if not items else round((own / len(items)) * 100)
            m_col = get_member_color(oshi, cur_group)

            with cols[idx % 2]:
                st.markdown(f"""
                <div class="oshi-card" style="border-top: 5px solid {m_col};">
                    <div style="font-weight:bold; font-size:1.05rem;">✨ {oshi} <span style="color:{m_col};">●</span></div>
                    <div style="color:#666; font-size:0.85rem; margin:6px 0;">所持: {own}/{len(items)}種 (計{qty}個) ｜ 達成率: {pct}%</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"🎨 {oshi} のテーマ色に切り替える", key=f"theme_oshi_{idx}", use_container_width=True):
                    st.session_state.theme_color = m_col
                    st.session_state.filter_oshi = oshi
                    st.rerun()

# ==================== 4. グッズ一覧タブ ====================
with tab_goods:
    cur_group = st.session_state.current_group
    with st.expander("＋ 新しいグッズを登録する", expanded=True):
        with st.form("add_goods_form", clear_on_submit=True):
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                f_group = st.text_input("グループ名", value="" if cur_group == "すべて" else cur_group, placeholder="例：Snow Man")
            with fc2:
                member_names = [m["name"] for m in st.session_state.members if cur_group == "すべて" or m.get("group") == cur_group]
                f_oshi_sel = st.selectbox("推し（登録済みから選択）", ["（手入力・グループ全体）"] + member_names)
                f_oshi_txt = st.text_input("推し名（手入力する場合）", placeholder="空欄ならグループ全体")
            with fc3:
                f_series = st.text_input("ツアー・シリーズ名", placeholder="例：ドームツアー2026")

            fc4, fc5, fc6, fc7 = st.columns([1.2, 2, 1.2, 0.8])
            with fc4:
                f_cat = st.selectbox("種類", ["缶バッジ", "トレカ・チェキ", "アクスタ", "ぬいぐるみ", "うちわ・ペンラ", "紙類", "その他"])
            with fc5:
                f_name = st.text_input("グッズ名（必須）", placeholder="例：ホログラム缶バッジ")
            with fc6:
                f_status = st.selectbox("状態", ["未所持", "所持済み", "交換求", "譲渡・出可"])
            with fc7:
                f_count = st.number_input("個数", min_value=0, max_value=999, value=0)

            submitted = st.form_submit_button("＋ リストに追加する", type="primary", use_container_width=True)
            if submitted:
                if not f_name.strip():
                    st.warning("グッズ名を入力してください！")
                else:
                    grp = f_group.strip() or (cur_group if cur_group != "すべて" else "グループ未設定")
                    oshi = f_oshi_txt.strip() if f_oshi_txt.strip() else (f_oshi_sel if f_oshi_sel != "（手入力・グループ全体）" else "グループ全体")
                    ser = f_series.strip() or "シリーズ未設定"
                    st_map = {"未所持": "unowned", "所持済み": "owned", "交換求": "trade", "譲渡・出可": "give"}
                    st_val = st_map[f_status]
                    cnt = int(f_count)
                    if st_val == "owned" and cnt == 0:
                        cnt = 1

                    if grp != "グループ未設定" and grp not in st.session_state.groups:
                        st.session_state.groups.append(grp)

                    new_id = max([g.get("id", 0) for g in st.session_state.goods], default=0) + 1
                    st.session_state.goods.insert(0, {
                        "id": new_id,
                        "group": grp,
                        "oshi": oshi,
                        "series": ser,
                        "category": f_cat,
                        "name": f_name.strip(),
                        "status": st_val,
                        "count": cnt
                    })
                    st.rerun()

    scoped = get_scoped_goods()
    oshis = ["全員"] + list(dict.fromkeys([g.get("oshi") or "グループ全体" for g in scoped]))
    series_opts = ["すべて"] + list(dict.fromkeys([g.get("series") or "シリーズ未設定" for g in scoped]))
    cats = ["すべて"] + list(dict.fromkeys([g.get("category") or "その他" for g in scoped]))

    if st.session_state.filter_oshi not in oshis:
        st.session_state.filter_oshi = "全員"

    fl1, fl2, fl3, fl4 = st.columns(4)
    with fl1:
        sel_oshi = st.selectbox("推しで絞る", oshis, index=oshis.index(st.session_state.filter_oshi))
        st.session_state.filter_oshi = sel_oshi
    with fl2:
        sel_series = st.selectbox("ツアーで絞る", series_opts)
    with fl3:
        sel_cat = st.selectbox("種類で絞る", cats)
    with fl4:
        sel_status = st.selectbox("状態で絞る", ["すべて", "未所持", "所持済み", "交換求", "譲渡・出可"])

    st_rev = {"unowned": "未所持", "owned": "所持済み", "trade": "交換求", "give": "譲渡・出可"}
    st_badge = {"unowned": "⬜ 未所持", "owned": "✅ 所持済み", "trade": "🔄 交換求", "give": "🎁 譲渡・出可"}

    filtered = []
    for g in scoped:
        if sel_oshi != "全員" and (g.get("oshi") or "グループ全体") != sel_oshi:
            continue
        if sel_series != "すべて" and (g.get("series") or "シリーズ未設定") != sel_series:
            continue
        if sel_cat != "すべて" and (g.get("category") or "その他") != sel_cat:
            continue
        if sel_status != "すべて" and st_rev.get(g.get("status", "unowned")) != sel_status:
            continue
        filtered.append(g)

    if not filtered:
        st.info("条件に一致するグッズがありません。")
    else:
        for g in filtered:
            st_key = g.get("status", "unowned")
            with st.container(border=True):
                top_c1, top_c2 = st.columns([3, 1.2])
                with top_c1:
                    st.markdown(f"**{g['name']}**  `{g['category']}`")
                    st.caption(f"🏷 {g['group']} ｜ ✨ {g['oshi']} ｜ 🎪 {g['series']}")
                with top_c2:
                    st.markdown(f"**{st_badge.get(st_key, '未所持')}** （**{g.get('count', 0)}個**）")

                b1, b2, b3, b4, b5 = st.columns(5)
                with b1:
                    if st.button("✅ 所持", key=f"own_{g['id']}", use_container_width=True):
                        g["status"] = "owned"
                        if g["count"] == 0:
                            g["count"] = 1
                        st.rerun()
                with b2:
                    if st.button("＋1個", key=f"inc_{g['id']}", use_container_width=True):
                        g["count"] = g.get("count", 0) + 1
                        if g["status"] == "unowned":
                            g["status"] = "owned"
                        st.rerun()
                with b3:
                    if st.button("－1個", key=f"dec_{g['id']}", use_container_width=True):
                        g["count"] = max(0, g.get("count", 0) - 1)
                        st.rerun()
                with b4:
                    if st.button("🔄 交換求", key=f"trd_{g['id']}", use_container_width=True):
                        g["status"] = "trade"
                        st.rerun()
                with b5:
                    if st.button("🗑 削除", key=f"del_{g['id']}", use_container_width=True):
                        st.session_state.goods = [item for item in st.session_state.goods if item["id"] != g["id"]]
                        st.rerun()

# ==================== 5. 設定タブ ====================
with tab_settings:
    st.subheader("👤 あなたのプロフィール・基本時給")
    prof = st.session_state.user_profile
    with st.form("profile_form"):
        p_name = st.text_input("名前（ニックネーム）", value=prof.get("name", ""))
        p_age = st.text_input("年齢（任意）", value=prof.get("age", ""))
        p_wage = st.number_input("基本のバイト時給（円）", min_value=0, max_value=100000, step=10, value=int(prof.get("hourly_wage", 1100)))
        p_bio = st.text_input("一言メモ・自己紹介", value=prof.get("bio", ""))
        if st.form_submit_button("プロフィール・時給を保存する", type="primary", use_container_width=True):
            st.session_state.user_profile = {
                "name": p_name.strip(),
                "age": p_age.strip(),
                "hourly_wage": int(p_wage),
                "bio": p_bio.strip()
            }
            st.success("設定を保存しました！")
            st.rerun()

    st.subheader("💾 データのバックアップ（JSON）")
    export_data = json.dumps({
        "theme_color": st.session_state.theme_color,
        "user_profile": st.session_state.user_profile,
        "groups": st.session_state.groups,
        "members": st.session_state.members,
        "goods": st.session_state.goods,
        "events": st.session_state.events
    }, ensure_ascii=False, indent=2)
    st.download_button(
        label="📥 現在のデータをJSONファイルでダウンロード",
        data=export_data,
        file_name="oshikatsu_backup.json",
        mime="application/json",
        use_container_width=True
    )

    st.subheader("🛠 アプリ管理・初期化")
    if st.button("🔄 最初の初期設定画面からやり直す", use_container_width=True):
        st.session_state.ob_step = 1
        st.session_state.setup_done = False
        st.rerun()

    if st.button("🗑 すべてのデータを消去して初期化する", use_container_width=True):
        st.session_state.clear()
        st.rerun()