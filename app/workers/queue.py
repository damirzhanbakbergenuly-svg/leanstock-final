from app.services.email_service import send_email

try:
    import redis
    from rq import Queue
    from app.core.config import settings
    redis_conn = redis.from_url(settings.REDIS_URL)
    email_queue = Queue("emails", connection=redis_conn)
except Exception:
    email_queue = None


def enqueue_email(to: str, subject: str, body: str):
    if email_queue:
        try:
            return email_queue.enqueue(send_email, to, subject, body, retry=2)
        except Exception as e:
            print(f"Redis queue unavailable, fallback to console email: {e}")
    return send_email(to, subject, body)
