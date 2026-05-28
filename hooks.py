import json

import CTFd.cache as cache
import requests as rq
from CTFd.models import Challenges, Solves, Teams, Users
from CTFd.utils.config import is_teams_mode
from sqlalchemy.event import listen

from ...utils.modes import get_model
from .db_utils import DBUtils


def _ordinal(n):
    n = int(n)
    if 11 <= n % 100 <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _get_solve_context(solve):
    cache.clear_standings()
    user = Users.query.filter_by(id=solve.user_id).first()
    challenge = Challenges.query.filter_by(id=solve.challenge_id).first()

    if is_teams_mode():
        team = Teams.query.filter_by(id=user.team_id).first()
        name = team.name
        score = team.get_score()
        place = team.get_place(numeric=True)
    else:
        name = user.name
        score = user.get_score()
        place = user.get_place(numeric=True)

    return name, score, place, challenge


def discord_notify(solve, webhook_url):
    name, score, place, challenge = _get_solve_context(solve)

    embed = {
        "title": "\U0001f9e8 First Blood",
        "color": 0xCC2200,
        "description": (
            f"**{name}** just drew first blood on **{challenge.name}**"
        ),
        "fields": [
            {"name": "Category", "value": challenge.category or "—", "inline": True},
            {"name": "Points", "value": str(challenge.value), "inline": True},
            {"name": "Rank", "value": _ordinal(place), "inline": True},
            {"name": "Score", "value": f"{score} pts", "inline": True},
        ],
        "footer": {"text": "CSCTF 2026 · Total Warfare"},
    }

    payload = {
        "username": "CSCTF 2026",
        "embeds": [embed],
    }

    try:
        rq.post(
            webhook_url,
            json=payload,
            timeout=5,
        )
    except rq.exceptions.RequestException as e:
        print(f"[first-blood] Discord webhook error: {e}")


def _get_solve_count(challenge_id):
    Model = get_model()
    return (
        Solves.query.join(Model, Solves.account_id == Model.id)
        .filter(
            Solves.challenge_id == challenge_id,
            Model.hidden == False,
            Model.banned == False,
        )
        .count()
    )


def on_solve(mapper, conn, solve):
    if _get_solve_count(solve.challenge_id) != 1:
        return

    config = DBUtils.get_notify_config()
    if config.get("discord_notifier") == "true":
        webhook_url = config.get("discord_webhook_url", "")
        if webhook_url:
            discord_notify(solve, webhook_url)


def load_hooks():
    listen(Solves, "after_insert", on_solve)
