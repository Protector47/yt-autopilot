"""YouTube Data API v3 upload and scheduling with the user's own OAuth client.

This module never ships credentials. The user supplies their own OAuth client
JSON downloaded from Google Cloud. By default uploads are private, and nothing
is published publicly unless the caller sets publish=True. There are no bulk
fake engagement features and nothing that works around the YouTube API terms.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
VALID_PRIVACY = {"private", "unlisted", "public"}


class YouTubeError(RuntimeError):
    """Raised for configuration or upload problems."""


@dataclass
class UploadPlan:
    """What an upload would do. Returned in dry run mode."""

    file: str
    title: str
    description: str
    tags: list[str]
    category_id: str
    privacy_status: str
    publish_at: str | None
    thumbnail: str | None
    dry_run: bool

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_publish_at(value: str | datetime | None) -> str | None:
    """Return an RFC 3339 UTC timestamp or None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_request_body(
    title: str,
    description: str,
    tags: list[str],
    category_id: str,
    privacy_status: str,
    publish_at: str | None,
) -> dict:
    if privacy_status not in VALID_PRIVACY:
        raise YouTubeError(f"privacy_status must be one of {sorted(VALID_PRIVACY)}")
    status: dict = {"privacyStatus": privacy_status, "selfDeclaredMadeForKids": False}
    if publish_at:
        if privacy_status != "private":
            raise YouTubeError("scheduling with publish_at requires privacy_status=private")
        status["publishAt"] = publish_at
    return {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": category_id,
        },
        "status": status,
    }


def get_credentials(client_secret: str | Path, token_path: str | Path):
    """Run or reuse the installed app OAuth flow. Requires google auth libs."""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except Exception as exc:
        raise YouTubeError(
            "google auth libraries are not installed. "
            "Install with: pip install 'yt-autopilot[youtube]'"
        ) from exc

    token_path = Path(token_path)
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
        return creds
    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
    creds = flow.run_local_server(port=0)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def build_service(credentials):
    try:
        from googleapiclient.discovery import build
    except Exception as exc:
        raise YouTubeError(
            "google-api-python-client is not installed. "
            "Install with: pip install 'yt-autopilot[youtube]'"
        ) from exc
    return build("youtube", "v3", credentials=credentials)


class YouTubeUploader:
    def __init__(self, service=None, dry_run: bool = True):
        self.service = service
        self.dry_run = dry_run

    def upload(
        self,
        file: str | Path,
        *,
        title: str,
        description: str = "",
        tags: list[str] | None = None,
        category_id: str = "27",
        privacy_status: str = "private",
        publish_at: str | datetime | None = None,
        thumbnail: str | Path | None = None,
    ) -> dict:
        tags = tags or []
        file = Path(file)
        publish_iso = normalize_publish_at(publish_at)
        plan = UploadPlan(
            file=str(file),
            title=title,
            description=description,
            tags=tags,
            category_id=category_id,
            privacy_status=privacy_status,
            publish_at=publish_iso,
            thumbnail=str(thumbnail) if thumbnail else None,
            dry_run=self.dry_run,
        )
        body = build_request_body(
            title, description, tags, category_id, privacy_status, publish_iso
        )
        if self.dry_run:
            result = plan.to_dict()
            result["request_body"] = body
            return result
        if self.service is None:
            raise YouTubeError("no YouTube service; authenticate first or use dry_run")
        if not file.exists():
            raise YouTubeError(f"video file not found: {file}")
        video_id = self._do_upload(file, body)
        if thumbnail:
            self._set_thumbnail(video_id, Path(thumbnail))
        return {
            "video_id": video_id,
            "url": f"https://youtu.be/{video_id}",
            "privacy_status": privacy_status,
            "publish_at": publish_iso,
            "dry_run": False,
        }

    def _do_upload(self, file: Path, body: dict) -> str:
        from googleapiclient.http import MediaFileUpload

        media = MediaFileUpload(str(file), chunksize=-1, resumable=True)
        request = self.service.videos().insert(
            part="snippet,status", body=body, media_body=media
        )
        response = None
        while response is None:
            _status, response = request.next_chunk()
        return response["id"]

    def _set_thumbnail(self, video_id: str, thumbnail: Path) -> None:
        from googleapiclient.http import MediaFileUpload

        media = MediaFileUpload(str(thumbnail))
        self.service.thumbnails().set(videoId=video_id, media_body=media).execute()
