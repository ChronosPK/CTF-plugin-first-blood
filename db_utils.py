from CTFd.models import db

from .models import NotifierConfig


class DBUtils:
    DEFAULT_CONFIG = [
        {"key": "discord_notifier", "value": "false"},
        {"key": "discord_webhook_url", "value": ""},
    ]

    @staticmethod
    def get(key):
        return NotifierConfig.query.filter_by(key=key).first()

    @staticmethod
    def get_notify_config():
        configs = NotifierConfig.query.all()
        result = {}
        for c in configs:
            result[str(c.key)] = str(c.value)
        return result

    @staticmethod
    def save_config(config):
        for c in config:
            q = db.session.query(NotifierConfig)
            q = q.filter(NotifierConfig.key == c[0])
            record = q.one_or_none()
            if record:
                record.value = c[1]
                db.session.commit()
            else:
                entry = NotifierConfig(key=c[0], value=c[1])
                db.session.add(entry)
                db.session.commit()
        db.session.close()

    @staticmethod
    def load_default():
        for cv in DBUtils.DEFAULT_CONFIG:
            k = DBUtils.get(cv["key"])
            if not k:
                c = NotifierConfig(key=cv["key"], value=cv["value"])
                db.session.add(c)
        db.session.commit()
