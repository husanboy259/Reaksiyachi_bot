from app.core.constants import (
    DEFAULT_REACTIONS,
    VALID_REACTIONS,
    ReactionMode,
    is_valid_reaction,
)


def test_valid_reaction_accepts_known_emoji() -> None:
    assert is_valid_reaction("🔥")
    assert is_valid_reaction("👍")


def test_invalid_reaction_rejected() -> None:
    assert not is_valid_reaction("🚀")
    assert not is_valid_reaction("hello")


def test_defaults_are_subset_of_valid() -> None:
    assert set(DEFAULT_REACTIONS).issubset(set(VALID_REACTIONS))


def test_reaction_mode_values() -> None:
    assert ReactionMode.AUTO == "auto"
    assert ReactionMode.MANUAL == "manual"


def test_default_reaction_mode_normalization(monkeypatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "default_reaction_mode", " AUTO ")
    assert settings.default_reaction_mode_value == "auto"
    monkeypatch.setattr(settings, "default_reaction_mode", "invalid")
    assert settings.default_reaction_mode_value == "manual"


def test_translations_have_same_keys() -> None:
    from app.core.i18n import SUPPORTED_LANGUAGES, TRANSLATIONS

    reference = set(TRANSLATIONS[SUPPORTED_LANGUAGES[0]])
    for language in SUPPORTED_LANGUAGES[1:]:
        assert set(TRANSLATIONS[language]) == reference


def test_command_hints_have_no_literal_placeholder_tags() -> None:
    from app.core.i18n import TRANSLATIONS

    keys = (
        "admin_menu_body",
        "manage_chat_usage",
        "manage_user_usage",
        "manage_config_usage",
        "manage_reaction_usage",
    )
    for strings in TRANSLATIONS.values():
        for key in keys:
            assert "<" not in strings[key]
        assert "<emoji" not in strings["help"].lower()


def test_translation_resolves_and_formats() -> None:
    from app.core.i18n import t

    for language in ("uz", "ru", "en"):
        assert "🔥" in t("suggested_reaction", language, emoji="🔥")
        assert t("stat_users", language)
    assert t("missing_key", "en") == "missing_key"
