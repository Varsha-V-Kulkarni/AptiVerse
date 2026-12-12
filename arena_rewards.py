"""AptiCoins wallet and virtual reward shop."""

from localization import st

from database.arena import (
    ARENA_REWARDS,
    equip_profile_theme,
    get_active_profile_theme,
    get_arena_coin_balance,
    get_arena_coin_transactions,
    get_arena_inventory,
    purchase_arena_reward,
)


def display_reward_shop(user_id):
    balance = get_arena_coin_balance(user_id)
    inventory = get_arena_inventory(user_id)
    active_theme = get_active_profile_theme(user_id)

    st.markdown("## 🪙 AptiCoins & Reward Shop")
    st.metric("Your AptiCoin balance", balance)
    st.caption(
        "Earn coins from Daily Challenge completion, quests, Boss Battle wins, "
        "and weekly tournament entries. Redeemed items stay in your inventory."
    )

    categories = ("Profile Theme", "Avatar Accessory", "Profile Frame")
    for category in categories:
        st.markdown(f"### {category}s" if category != "Avatar Accessory" else "### Avatar Accessories")
        items = [
            (reward_id, item) for reward_id, item in ARENA_REWARDS.items()
            if item["category"] == category
        ]
        columns = st.columns(2)
        for index, (reward_id, item) in enumerate(items):
            with columns[index % 2]:
                with st.container(border=True):
                    st.markdown(f"### {item['icon']} {item['name']}")
                    st.write(item["description"])
                    st.write(f"**Cost:** {item['cost']} AptiCoins")
                    if reward_id in inventory:
                        if item["category"] == "Profile Theme":
                            if active_theme and active_theme["id"] == reward_id:
                                st.success("Active on your profile")
                            elif st.button(
                                "Apply to profile",
                                key=f"apply_theme_{user_id}_{reward_id}",
                                use_container_width=True,
                            ):
                                if equip_profile_theme(user_id, reward_id):
                                    st.rerun()
                            else:
                                st.caption("Owned · not currently active")
                        else:
                            st.success("Owned · in your inventory")
                    elif st.button(
                        f"Redeem for {item['cost']} coins",
                        key=f"redeem_{user_id}_{reward_id}",
                        disabled=balance < item["cost"],
                        use_container_width=True,
                    ):
                        result = purchase_arena_reward(user_id, reward_id)
                        if result["success"]:
                            st.success(
                                f"Redeemed {item['name']}!"
                                + (" It is now active on your profile." if item["category"] == "Profile Theme" else "")
                            )
                            st.rerun()
                        elif result["reason"] == "insufficient_funds":
                            st.error("You don't have enough AptiCoins for this item.")
                        elif result["reason"] == "already_owned":
                            st.info("This reward is already in your inventory.")
                        else:
                            st.error("This reward is not available.")

    st.markdown("### Your Inventory")
    if not inventory:
        st.info("Redeemed rewards will appear here.")
    else:
        owned_cols = st.columns(3)
        for index, reward_id in enumerate(inventory):
            item = ARENA_REWARDS.get(reward_id)
            if item:
                with owned_cols[index % 3]:
                    st.container(border=True).markdown(
                        f"{item['icon']} **{item['name']}**  \n"
                        f"{item['category']} · Redeemed for {inventory[reward_id]['coin_cost']} coins"
                    )

    transactions = get_arena_coin_transactions(user_id)
    with st.expander("Recent AptiCoin activity"):
        if transactions:
            st.dataframe(
                [
                    {
                        "AptiCoins": f"{row['amount']:+d}",
                        "Activity": row["description"],
                        "Date": row["created_at"],
                    }
                    for row in transactions
                ],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.caption("No coin activity yet.")
