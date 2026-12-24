from __future__ import annotations

import re

import pytest

from csvftps import i18n


@pytest.fixture(autouse=True)
def restore_language():
    yield
    i18n.set_language("en")


def test_translations_keep_placeholders() -> None:
    for english, ukrainian in i18n.UK.items():
        assert sorted(re.findall(r"{\w+}", english)) == sorted(re.findall(r"{\w+}", ukrainian)), english


def test_switching_language() -> None:
    assert i18n.set_language("uk") == "uk"
    assert i18n.tr("Failed: {error}", error="x{y}") == "Помилка: x{y}"
    assert i18n.tr("not translated") == "not translated"
    i18n.set_language("en")
    assert i18n.tr("Start") == "Start"


def test_system_language_is_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(i18n, "system_language", lambda: "uk")
    assert i18n.set_language("") == "uk"
