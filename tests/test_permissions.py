from bot.permissions import format_duration, hierarchy_problem, prettify_permission


def test_hierarchy_allows_when_strictly_above():
    assert (
        hierarchy_problem(actor_top_role=10, target_top_role=5, bot_top_role=20)
        is None
    )


def test_hierarchy_blocks_equal_roles():
    problem = hierarchy_problem(actor_top_role=5, target_top_role=5, bot_top_role=20)
    assert problem is not None and "highest role" in problem


def test_hierarchy_blocks_when_bot_role_too_low():
    problem = hierarchy_problem(actor_top_role=10, target_top_role=5, bot_top_role=5)
    assert problem is not None and "Move my role up" in problem


def test_guild_owner_cannot_be_moderated():
    problem = hierarchy_problem(
        actor_top_role=99,
        target_top_role=1,
        bot_top_role=99,
        target_is_guild_owner=True,
    )
    assert problem is not None and "owns the server" in problem


def test_guild_owner_actor_skips_role_compare_but_not_bot_compare():
    assert (
        hierarchy_problem(
            actor_top_role=1,
            target_top_role=50,
            bot_top_role=60,
            actor_is_guild_owner=True,
        )
        is None
    )
    problem = hierarchy_problem(
        actor_top_role=1,
        target_top_role=50,
        bot_top_role=50,
        actor_is_guild_owner=True,
    )
    assert problem is not None


def test_prettify_permission():
    assert prettify_permission("manage_messages") == "Manage Messages"
    assert prettify_permission("kick_members") == "Kick Members"


def test_format_duration():
    assert format_duration(1) == "1 second"
    assert format_duration(45) == "45 seconds"
    assert format_duration(60) == "1 minute"
    assert format_duration(125) == "2 minutes 5 seconds"
    assert format_duration(3600) == "1 hour"
    assert format_duration(3900) == "1 hour 5 minutes"
    assert format_duration(0) == "0 seconds"
