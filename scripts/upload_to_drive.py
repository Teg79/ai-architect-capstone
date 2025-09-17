import os
import sys
import mimetypes
import pathlib
import argparse
from typing import Iterable

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Reuse existing config loader
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))  # add project root
from src.assistant.config import settings  # noqa: E402

# Separate token for upload (write scope)
SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _get_credentials() -> Credentials:
    cred_dir = pathlib.Path(settings.credentials_dir)
    cred_dir.mkdir(parents=True, exist_ok=True)
    token_path = cred_dir / "token_upload.json"
    creds_path = cred_dir / "credentials.json"

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not creds_path.exists():
                raise FileNotFoundError(
                    f"credentials.json not found in {cred_dir}. See README to configure Google OAuth."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as token:
            token.write(creds.to_json())
    return creds


def _iter_files(path: str) -> Iterable[str]:
    p = pathlib.Path(path)
    if p.is_file():
        yield str(p)
    elif p.is_dir():
        for root, _dirs, files in os.walk(str(p)):
            for f in files:
                yield os.path.join(root, f)
    else:
        raise FileNotFoundError(f"Path not found: {path}")


def upload(folder_id: str, path: str) -> None:
    creds = _get_credentials()
    service = build("drive", "v3", credentials=creds, cache_discovery=False)

    count = 0
    for fpath in _iter_files(path):
        name = os.path.basename(fpath)
        mime, _ = mimetypes.guess_type(fpath)
        mime = mime or "application/octet-stream"
        file_metadata = {"name": name, "parents": [folder_id]}
        media = MediaFileUpload(fpath, mimetype=mime, resumable=True)
        created = service.files().create(body=file_metadata, media_body=media, fields="id").execute()
        count += 1
        print(f"Uploaded: {name} -> id={created['id']}")
    print(f"Done. Uploaded {count} file(s).")


def main():
    parser = argparse.ArgumentParser(description="Upload a file or directory to a Google Drive folder")
    parser.add_argument("--folder-id", required=True, help="Target Google Drive folder ID")
    parser.add_argument("--path", required=True, help="Local file or directory to upload")
    args = parser.parse_args()

    upload(args.folder_id, args.path)


if __name__ == "__main__":
    main()
