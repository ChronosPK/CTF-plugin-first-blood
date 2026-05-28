import requests as rq
from CTFd.utils.decorators import admins_only
from flask import Blueprint, render_template, request

from .db_utils import DBUtils

notifier_bp = Blueprint("first_blood", __name__, template_folder="templates")


def load_bp(plugin_route):
    @notifier_bp.route(plugin_route, methods=["GET"], endpoint="first_blood_get_config")
    @admins_only
    def get_config():
        config = DBUtils.get_notify_config()
        return render_template("ctfd_notifier/config.html", config=config)

    @notifier_bp.route(plugin_route, methods=["POST"], endpoint="first_blood_update_config")
    @admins_only
    def update_config():
        config = request.form.to_dict()
        config.pop("nonce", None)

        errors = _validate_config(config)

        if errors:
            return render_template(
                "ctfd_notifier/config.html",
                config=DBUtils.get_notify_config(),
                errors=errors,
            )

        DBUtils.save_config(config.items())
        return render_template(
            "ctfd_notifier/config.html",
            config=DBUtils.get_notify_config(),
            success="Configuration saved.",
        )

    return notifier_bp


def _validate_config(config):
    errors = []

    if config.get("discord_notifier") == "true":
        url = config.get("discord_webhook_url", "").strip()
        if not url.startswith("https://discord.com/api/webhooks/"):
            errors.append(
                "Webhook URL must start with https://discord.com/api/webhooks/"
            )
        else:
            try:
                r = rq.get(url, timeout=5)
                if r.status_code != 200:
                    errors.append(
                        f"Could not verify the webhook (HTTP {r.status_code}). "
                        "Check that the URL is correct and the webhook still exists."
                    )
            except rq.exceptions.RequestException as e:
                errors.append(f"Could not reach the webhook URL: {e}")

    return errors
