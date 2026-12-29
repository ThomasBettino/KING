from pipelines.autoposter.connectors.instagram import Instagram
from pipelines.autoposter.connectors.tiktok import TikTok
from pipelines.autoposter.connectors.youtube import YouTube

CONNECTORS = {"tiktok": TikTok, "instagram": Instagram, "youtube": YouTube}
