"""Webhook registry foundation. No inbound endpoint is exposed by default."""
import os

def enabled(): return bool(os.getenv("INTERVISION_WEBHOOK_SECRET"))
