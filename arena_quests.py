"""Daily and weekly Quest Board for AptiVerse Arena."""

from localization import st

from database.arena import claim_quest_reward, get_quest_progress


def _render_quest(quest, user_id):
    with st.container(border=True):
        status = "REWARD CLAIMED" if quest["claimed"] else (
            "COMPLETED" if quest["complete"] else "IN PROGRESS"
        )
        st.markdown(f"#### {quest['title']}  ·  {status}")
        st.write(quest["description"])
        progress = min(1.0, max(0.0, quest["value"] / quest["target"]))
        st.progress(progress)
        left, right = st.columns([3, 1])
        left.caption(quest["detail"])
        right.markdown(
            f"**+{quest['reward_xp']} XP** · **+{quest['reward_coins']} AptiCoins**"
        )

        if quest["claimed"]:
            st.caption(f"Claimed this period · +{quest['claimed_xp']} XP · +{quest['claimed_coins']} AptiCoins")
        elif quest["complete"]:
            if st.button(
                f"Claim +{quest['reward_xp']} XP · +{quest['reward_coins']} coins",
                key=f"quest_claim_{user_id}_{quest['id']}_{quest['period_start']}",
                use_container_width=True,
            ):
                awarded = claim_quest_reward(user_id, quest["id"])
                if awarded:
                    st.success(f"Quest reward claimed: +{awarded['xp']} XP · +{awarded['coins']} AptiCoins")
                    st.rerun()
                else:
                    st.warning("This quest reward is already claimed or the quest is not complete yet.")


def display_quest_board(user_id):
    quests = get_quest_progress(user_id)

    st.markdown("## 🧭 Quest Board")
    st.caption("Complete missions through your regular practice and claim each reward once per period.")
    daily, weekly = st.tabs(["☀️ Daily Missions", "📅 Weekly Missions"])
    with daily:
        st.caption("Daily missions reset at midnight using the app server's local date.")
        for quest in quests:
            if quest["period"] == "daily":
                _render_quest(quest, user_id)

    with weekly:
        st.caption("Weekly missions reset Monday using the app server's local date.")
        for quest in quests:
            if quest["period"] == "weekly":
                _render_quest(quest, user_id)
