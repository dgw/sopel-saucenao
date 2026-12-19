"""sopel-saucenao

A Sopel plugin for looking up image links on SauceNAO
"""
from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from pylru import lrucache

from sopel import plugin
from sopel.config import types
from sopel.tools.memories import SopelIdentifierMemory

from .backend import find_sauce, SauceNAOError


if TYPE_CHECKING:
    from sopel.bot import Sopel, SopelWrapper
    from sopel.config import Config
    from sopel.trigger import Trigger


prefixed = plugin.output_prefix('[SauceNAO] ')
SEEN_URLS_KEY = 'sauce_url_memory'
RESULT_CACHE_KEY = 'sauce_result_cache'
CACHE_LOCK = threading.Lock()


class SauceNAOSection(types.StaticSection):
    api_key = types.SecretAttribute('api_key', default=types.NO_DEFAULT)
    """Your SauceNAO API key"""

    result_cache_limit = types.ValidatedAttribute(
        'result_cache_limit', int, default=32)
    """The maximum number of results to cache"""


def configure(config: Config):
    config.define_section('saucenao', SauceNAOSection, validate=False)
    config.saucenao.configure_setting('api_key', 'SauceNAO API key:')


def setup(bot: Sopel):
    bot.settings.define_section('saucenao', SauceNAOSection)

    bot.memory[SEEN_URLS_KEY] = SopelIdentifierMemory()
    bot.memory[RESULT_CACHE_KEY] = lrucache(
        bot.settings.saucenao.result_cache_limit)



def shutdown(bot: Sopel):
    for key in (SEEN_URLS_KEY, RESULT_CACHE_KEY):
        if key in bot.memory:
            del bot.memory[key]


@plugin.url(r'https?://\S+\.(?:jpg|jpeg|png|gif|webp)')
def collect_urls(bot: SopelWrapper, trigger: Trigger):
    """Collect the last-seen image URL per channel."""
    url = trigger.group(0)
    bot.memory[SEEN_URLS_KEY][trigger.sender] = url


@prefixed
@plugin.example('.sauce https://i.redd.it/abcdefghijk1.jpg')
@plugin.example('.sauce')
@plugin.command('sauce')
def sauce_nao(bot: SopelWrapper, trigger: Trigger):
    """Look up an image link on SauceNAO.

    If no URL is provided, fetch info for the last-seen image URL in the current
    context (channel or private message).
    """
    url = trigger.group(3) or bot.memory[SEEN_URLS_KEY].get(trigger.sender)
    if not url:
        bot.reply("No image URL provided and no recent image found.")
        return plugin.NOLIMIT

    # now that we have an image to look up: was it already looked up?
    if cached_result := (bot.memory[RESULT_CACHE_KEY].get(url)):
        result = cached_result
        say_result(bot, result)
        return

    # no cached result; look it up 'n save it for later
    try:
        result = find_sauce(
            api_key=bot.settings.saucenao.api_key,
            image_url=url,
        )
    except SauceNAOError as e:
        bot.reply(f"Error querying SauceNAO: {e}")
        return

    if result is None:
        bot.reply("No results found.")
        return

    with CACHE_LOCK:
        bot.memory[RESULT_CACHE_KEY][url] = result
    say_result(bot, result)


def say_result(bot: SopelWrapper, result):
    parts = [f"{result.title} ({result.similarity:.1f}%)"]

    if result.author:
        parts.append(f"Author: {result.author}")

    # choose links by preference
    if result.pixiv_url:
        parts.append(f"Pixiv: {result.pixiv_url}")

    if result.danbooru_url:
        parts.append(f"Danbooru: {result.danbooru_url}")
    if result.gelbooru_url:
        parts.append(f"Gelbooru: {result.gelbooru_url}")

    if result.fallback_url and not any([
        result.pixiv_url, result.danbooru_url, result.gelbooru_url,
    ]):
        parts.append(f"Best-effort source: {result.fallback_url}")

    bot.say(" | ".join(parts), truncation=' […]')
