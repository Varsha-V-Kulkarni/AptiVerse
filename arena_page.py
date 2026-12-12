"""Navigation page that groups all AptiVerse Arena modules."""

from localization import st
from datetime import date, timedelta

from arena_boss import display_boss_battles
from arena_daily import display_daily_challenges
from arena_quests import display_quest_board
from arena_tournament import display_weekly_tournament
from arena_rewards import display_reward_shop
from database.arena import get_arena_coin_balance
from database.gamification import get_gamification_profile


def display_arena(user_id, username):
    with st.container(key="aptiverse_arena_shell"):
        st.markdown("""
        <style>
          .st-key-aptiverse_arena_shell { padding-top: .35rem; }
          .arena-hero {
            position: relative; overflow: hidden; display: flex; align-items: center;
            justify-content: space-between; gap: 24px; min-height: 190px;
            padding: 30px 34px; margin: 0 0 18px; border-radius: 24px;
            border: 1px solid rgba(176, 158, 255, .36);
            background:
              radial-gradient(circle at 85% 18%, rgba(109, 92, 255, .30), transparent 28%),
              radial-gradient(circle at 65% 110%, rgba(58, 174, 255, .18), transparent 33%),
              linear-gradient(120deg, #171d37 0%, #201b46 52%, #152b49 100%);
            box-shadow: 0 16px 40px rgba(3, 6, 18, .36), 0 0 30px rgba(116, 87, 245, .12);
          }
          .arena-hero-copy { position: relative; z-index: 1; }
          .arena-hero-kicker { color:#B7A8FF; font-size:11px; font-weight:850; letter-spacing:2.5px; }
          .arena-hero h1 { margin:8px 0 7px; font-size:clamp(30px, 4vw, 43px); letter-spacing:-1.3px; }
          .arena-hero-copy > p { margin:0; max-width:650px; color:#C4C9DA; font-size:15px; }
          .arena-season-chip {
            display:inline-block; margin-top:18px; padding:7px 11px; border-radius:999px;
            color:#DAD4FF; background:rgba(155, 137, 255, .13);
            border:1px solid rgba(183, 168, 255, .28); font-size:11px;
            font-weight:750; letter-spacing:.5px;
          }
          .arena-hero-emblem {
            flex:0 0 112px; width:112px; height:112px; display:grid; place-items:center;
            border-radius:34px; transform:rotate(-8deg); font-size:52px;
            color:#EAE5FF; background:linear-gradient(145deg,rgba(179,160,255,.20),rgba(60,143,255,.10));
            border:1px solid rgba(208,196,255,.30); box-shadow:0 0 45px rgba(139,111,255,.22), inset 0 0 24px rgba(255,255,255,.05);
          }
          .st-key-aptiverse_arena_shell div[data-testid="stMetric"] {
            min-height:100px; border-color:#3B4568; background:linear-gradient(145deg,#1A2340,#171D32);
          }
          .st-key-aptiverse_arena_shell div[data-testid="stTabs"] [role="tablist"] {
            gap:8px; border-bottom:1px solid #2B3550; padding:4px 2px 10px;
          }
          .st-key-aptiverse_arena_shell div[data-testid="stTabs"] button[role="tab"] {
            border:1px solid transparent; border-radius:12px; padding:9px 14px;
            color:#AEB9D5; font-weight:700; background:rgba(21,30,51,.55);
            transition:all .18s ease;
          }
          .st-key-aptiverse_arena_shell div[data-testid="stTabs"] button[role="tab"]:hover {
            color:#F5F2FF; border-color:#574D87; background:#202945;
          }
          .st-key-aptiverse_arena_shell div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color:#F4F0FF; border-color:#8874FF;
            background:linear-gradient(135deg,rgba(116,87,245,.30),rgba(72,164,255,.13));
            box-shadow:0 4px 16px rgba(116,87,245,.16);
          }
          .st-key-aptiverse_arena_shell div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color:#394568 !important;
          }
          @media(max-width:700px) {
            .arena-hero { padding:23px 21px; min-height:150px; }
            .arena-hero-emblem { flex-basis:68px; width:68px; height:68px; border-radius:22px; font-size:34px; }
            .st-key-aptiverse_arena_shell div[data-testid="stTabs"] [role="tablist"] { overflow-x:auto; }
          }
        </style>
        """, unsafe_allow_html=True)

        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        st.markdown(f"""
        <section class="arena-hero">
          <div class="arena-hero-copy">
            <div class="arena-hero-kicker">APTIVERSE · PRACTICE · COMPETE · EARN</div>
            <h1>AptiVerse Arena</h1>
            <p>Turn focused practice into daily wins, boss clears, quests, and tournament rank.</p>
            <span class="arena-season-chip">WEEKLY SEASON · {week_start.strftime('%d %b')} – {(week_start + timedelta(days=6)).strftime('%d %b')}</span>
          </div>
          <div class="arena-hero-emblem">⚔️</div>
        </section>
        """, unsafe_allow_html=True)

        result = st.session_state.pop("arena_boss_result", None)
        if result:
            st.markdown("### Boss Battle Result")
            st.write(f"**{result['topic']} · {result['difficulty']}** — score: **{result['score']}/10**")
            if result["won"]:
                st.success(
                    f"Boss defeated! +{result['bonus_xp']} bonus XP · "
                    f"+{result.get('bonus_coins', 0)} AptiCoins · Boss Slayer: {result['topic']} badge."
                )
            else:
                st.info("Challenge submitted. You need 7/10 correct to defeat the boss.")

        tournament_result = st.session_state.pop("weekly_tournament_result", None)
        if tournament_result:
            st.markdown("### Weekly Tournament Result")
            st.success(
                f"Entry submitted · Score: **{tournament_result['score']}/{tournament_result['total']}** · "
                f"+{tournament_result.get('coins_awarded', 0)} AptiCoins"
            )

        profile = get_gamification_profile(user_id)
        coin_balance = get_arena_coin_balance(user_id)
        metrics = st.columns(4)
        metrics[0].metric("TOTAL XP", profile["xp"])
        metrics[1].metric("APTICOINS", coin_balance)
        metrics[2].metric("LEVEL", profile["level"])
        metrics[3].metric("STREAK", f"🔥 {profile['current_streak']}")

        daily_tab, boss_tab, quests_tab, tournament_tab, shop_tab = st.tabs([
            "🌟 Daily Challenges", "👹 Boss Battles", "🧭 Quest Board",
            "🏁 Weekly Tournament", "🪙 Reward Shop",
        ])
        with daily_tab:
            display_daily_challenges(user_id, username)
        with boss_tab:
            display_boss_battles(user_id)
        with quests_tab:
            display_quest_board(user_id)
        with tournament_tab:
            display_weekly_tournament(user_id)
        with shop_tab:
            display_reward_shop(user_id)
