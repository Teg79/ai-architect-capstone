import json
import os
import io
import hashlib
from typing import Dict, List, Optional
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from .config import settings

# OAuth scopes for Drive read-only
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def _ensure_dirs() -> None:
    Path(settings.raw_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.parsed_dir).mkdir(parents=True, exist_ok=True)
    Path(Path(settings.state_path).parent).mkdir(parents=True, exist_ok=True)
    Path(settings.credentials_dir).mkdir(parents=True, exist_ok=True)


def _load_state() -> Dict[str, Dict[str, str]]:
    if not os.path.exists(settings.state_path):
        return {}
    try:
        with open(settings.state_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_state(state: Dict[str, Dict[str, str]]) -> None:
    with open(settings.state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def _md5_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _get_credentials() -> Credentials:
    cred_dir = Path(settings.credentials_dir)
    token_path = cred_dir / "token.json"
    creds_path = cred_dir / "credentials.json"

    creds: Optional[Credentials] = None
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


def _build_service(creds: Credentials):
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _list_files_in_folders(service, folder_ids: List[str]) -> List[Dict]:
    files: List[Dict] = []
    for folder_id in folder_ids:
        page_token = None
        while True:
            response = (
                service.files()
                .list(
                    q=f"'{folder_id}' in parents and trashed = false",
                    spaces="drive",
                    fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
                    pageToken=page_token,
                )
                .execute()
            )
            files.extend(response.get("files", []))
            page_token = response.get("nextPageToken", None)
            if not page_token:
                break
    return files


# Mapping of Google mimeTypes to export mimeTypes and filename extensions
GOOGLE_EXPORTS = {
    "application/vnd.google-apps.document": ("application/pdf", ".pdf"),
    "application/vnd.google-apps.presentation": ("application/pdf", ".pdf"),
}


def _download_file(service, file_id: str, name: str, mime_type: str, out_path: str) -> None:
    Path(os.path.dirname(out_path)).mkdir(parents=True, exist_ok=True)
    if mime_type in GOOGLE_EXPORTS:
        export_mime, ext = GOOGLE_EXPORTS[mime_type]
        request = service.files().export_media(fileId=file_id, mimeType=export_mime)
        if not out_path.endswith(ext):
            out_path = out_path + ext
    else:
        request = service.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
    with open(out_path, "wb") as f:
        f.write(fh.getvalue())


def sync_drive() -> List[str]:
    """Sync files from Google Drive folders into RAW_DIR.

    Returns a list of file paths that were added or updated.
    """
    _ensure_dirs()
    if not settings.google_drive_folder_ids:
        return []

    creds = _get_credentials()
    service = _build_service(creds)

    files = _list_files_in_folders(service, settings.google_drive_folder_ids)
    state = _load_state()

    changed_paths: List[str] = []
    for fobj in files:
        file_id = fobj["id"]
        name = fobj["name"]
        mime_type = fobj.get("mimeType", "application/octet-stream")
        modified_time = fobj.get("modifiedTime", "")
        safe_name = name.replace("/", "-")
        out_base = os.path.join(settings.raw_dir, f"{file_id}_{safe_name}")

        prev = state.get(file_id)
        needs_download = prev is None or prev.get("modifiedTime") != modified_time

        if needs_download:
            out_path = out_base
            _download_file(service, file_id, name, mime_type, out_path)
            # If export changed extension, detect actual file path
            if os.path.exists(out_base):
                final_path = out_base
            else:
                # check common extensions
                final_path = None
                for ext in (".pdf", ".pptx", ".docx", ".txt"):
                    if os.path.exists(out_base + ext):
                        final_path = out_base + ext
                        break
                if final_path is None:
                    final_path = out_base
            md5 = _md5_file(final_path)
            state[file_id] = {"md5": md5, "modifiedTime": modified_time, "name": name}
            changed_paths.append(final_path)

    _save_state(state)
    return changed_paths
