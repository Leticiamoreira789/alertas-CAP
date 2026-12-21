import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = "sentinela.duckdb"
    infodengue_url: str = "https://info.dengue.mat.br/api/alertcity"
    infodengue_timeout: float = 8.0
    cap_sender: str = "alertas@sentinela-cap.local"
    cap_sender_name: str = "Sentinela CAP - Vigilância Epidemiológica"
    sync_on_start: bool = True
    cors_origins: str = "*"
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_claim_email: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.getenv
        return cls(
            db_path=e("DB_PATH", cls.db_path),
            infodengue_url=e("INFODENGUE_URL", cls.infodengue_url),
            infodengue_timeout=float(e("INFODENGUE_TIMEOUT", cls.infodengue_timeout)),
            cap_sender=e("CAP_SENDER", cls.cap_sender),
            cap_sender_name=e("CAP_SENDER_NAME", cls.cap_sender_name),
            sync_on_start=e("SYNC_ON_START", "true").lower() == "true",
            cors_origins=e("CORS_ORIGINS", cls.cors_origins),
            vapid_public_key=e("VAPID_PUBLIC_KEY", "").strip(),
            vapid_private_key=e("VAPID_PRIVATE_KEY", "").strip(),
            vapid_claim_email=e("VAPID_CLAIM_EMAIL", "").strip(),
        )


def vapid_configured(s: "Settings") -> bool:
    return bool(s.vapid_public_key and s.vapid_private_key and s.vapid_claim_email)
