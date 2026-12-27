import pytest

from bot.config import ConfigError, invite_url, load_settings

GOOD = {
    "DISCORD_TOKEN": "abc.def.ghi",
    "CLIENT_ID": "123456789",
    "DEV_GUILD_ID": "987654321",
}


def test_minimal_good_config():
    settings = load_settings(GOOD)
    assert settings.sync_mode == "guild"
    assert settings.dev_guild_id == 987654321
    assert settings.log_json is False


def test_missing_token_and_bad_ids_reported_together():
    with pytest.raises(ConfigError) as excinfo:
        load_settings({"CLIENT_ID": "not-a-number", "SYNC_MODE": "everywhere"})
    text = str(excinfo.value)
    assert "DISCORD_TOKEN is missing" in text
    assert "CLIENT_ID" in text
    assert "SYNC_MODE" in text
    assert len(excinfo.value.problems) == 3


def test_token_with_spaces_is_rejected():
    with pytest.raises(ConfigError, match="contains spaces"):
        load_settings({**GOOD, "DISCORD_TOKEN": "token pasted wrong"})


def test_guild_sync_needs_dev_guild():
    env = {"DISCORD_TOKEN": "x.y.z", "SYNC_MODE": "guild"}
    with pytest.raises(ConfigError, match="DEV_GUILD_ID"):
        load_settings(env)


def test_global_sync_needs_no_dev_guild():
    settings = load_settings({"DISCORD_TOKEN": "x.y.z", "SYNC_MODE": "global"})
    assert settings.dev_guild_id is None


def test_owner_ids_parsed_and_bad_one_flagged():
    settings = load_settings({**GOOD, "OWNER_IDS": "111, 222"})
    assert settings.owner_ids == frozenset({111, 222})
    with pytest.raises(ConfigError, match="OWNER_IDS"):
        load_settings({**GOOD, "OWNER_IDS": "111,nope"})


def test_masked_token_never_shows_the_middle():
    settings = load_settings({**GOOD, "DISCORD_TOKEN": "abcdefghijklmnop"})
    assert settings.masked_token == "abcd...mnop"


def test_invite_url_has_both_scopes():
    url = invite_url(123456789)
    assert "client_id=123456789" in url
    # Without applications.commands the slash commands never appear.
    assert "applications.commands" in url
    assert "scope=bot" in url
