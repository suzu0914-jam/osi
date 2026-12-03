import streamlit as st
import json
import os

st.set_page_config(
    page_title="推し活グッズ管理アプリ",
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
    st.session_state.user_profile = {"name": "", "age": "", "bio": ""}
    st.session_state.groups = []
    st.session_state.members = []  # [{"group": str, "name": str, "color": str}]
    st.session_state.goods = []    # [{"id": int, "group": str, "oshi": str, "series": str, "category": str, "name": str, "status": str, "count": int}]
    st.session_state.ob_temp_group = ""
    st.session_state.ob_temp_members = [{"name": "", "color": "#ff4d8d"}]
    st.session_state.filter_oshi = "全員"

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

        if st.button("次へ進む →", type="primary", use_container_width=True):
            st.session_state.user_profile["name"] = u_name.strip()
            st.session_state.user_profile["age"] = u_age.strip()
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
# 上部ヘッダー（グループ切り替え＆テーマカラー）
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

# 4つのタブ
tab_home, tab_oshi, tab_goods, tab_settings = st.tabs(["📊 記録", "💖 推し一覧", "📦 グッズ一覧", "⚙️ 設定"])

# ==================== 1. 記録タブ ====================
with tab_home:
    prof = st.session_state.user_profile
    u_name = prof.get("name") or "ゲスト"
    u_age = f"（{prof['age']}歳）" if prof.get("age") else ""
    u_bio = prof.get("bio") or "「⚙️ 設定」タブからプロフィールや一言メモを編集できます"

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

# ==================== 2. 推し一覧タブ ====================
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

# ==================== 3. グッズ一覧タブ ====================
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

    # 絞り込みフィルター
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
            m_col = get_member_color(g.get("oshi"), g.get("group"))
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

# ==================== 4. 設定タブ ====================
with tab_settings:
    st.subheader("👤 あなたのプロフィール")
    prof = st.session_state.user_profile
    with st.form("profile_form"):
        p_name = st.text_input("名前（ニックネーム）", value=prof.get("name", ""))
        p_age = st.text_input("年齢（任意）", value=prof.get("age", ""))
        p_bio = st.text_input("一言メモ・自己紹介", value=prof.get("bio", ""))
        if st.form_submit_button("プロフィールを保存する", type="primary", use_container_width=True):
            st.session_state.user_profile = {
                "name": p_name.strip(),
                "age": p_age.strip(),
                "bio": p_bio.strip()
            }
            st.success("プロフィールを保存しました！")
            st.rerun()

    st.subheader("💾 データのバックアップ・復元（JSON）")
    export_data = json.dumps({
        "theme_color": st.session_state.theme_color,
        "user_profile": st.session_state.user_profile,
        "groups": st.session_state.groups,
        "members": st.session_state.members,
        "goods": st.session_state.goods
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