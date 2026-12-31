import os
import json
import zipfile
import sys
import subprocess
import traceback
from datetime import datetime, timedelta
from urllib.parse import urlparse
from urllib.request import urlopen, Request

PLUGIN_ROOT = os.path.dirname(os.path.abspath(__file__))
LIB_PATH = os.path.abspath(os.path.join(PLUGIN_ROOT, "..", "lib"))
PLUGIN_LOG = os.path.abspath(os.path.join(PLUGIN_ROOT, "..", "plugin.log"))
FFMPEG_SETUP_LOCK = os.path.join(PLUGIN_ROOT, "ffmpeg_setup.lock")
PLUGIN_SETUP_LOCK = os.path.join(PLUGIN_ROOT, "plugin_setup.lock")
YT_DLP_LAST_CHECK = os.path.join(LIB_PATH, ".ytdlp_last_check")
YT_DLP_LAST_SUCCESSFUL_UPDATE = os.path.join(
    LIB_PATH, ".ytdlp_last_successful_update"
)
YT_DLP_LEGACY_UPDATE_MARKER = os.path.join(LIB_PATH, ".ytdlp_last_update")


def log_message(message: str) -> None:
    """Write a diagnostic message without interrupting plugin execution."""
    try:
        timestamp = datetime.now().isoformat(timespec="seconds")
        with open(PLUGIN_LOG, "a", encoding="utf-8") as log_file:
            log_file.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass


def log_exception(message: str, error: Exception) -> None:
    """Write exception details without interrupting plugin execution."""
    log_message(f"{message}: {error}\n{traceback.format_exc()}")


def numeric_value(value, default=0):
    """Convert yt-dlp numeric metadata to a sortable number."""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def as_bool(value, default=False) -> bool:
    """Convert Flow Launcher setting values to bool."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return default


def normalize_path(path: str) -> str:
    """Expand environment variables and user markers in a filesystem path."""
    # Windows' "Copy as path" wraps the path in double quotes.
    path = (path or "").strip().strip('"').strip()
    if not path:
        return ""
    return os.path.abspath(os.path.expanduser(os.path.expandvars(path)))


def is_valid_url(url: str) -> bool:
    """
    Check if the given URL has an HTTP(S) scheme and network location.

    Args:
        url (str): The URL string to validate.

    Returns:
        bool: True if the URL matches the regex pattern, False otherwise.
    """

    try:
        cleaned = url.strip()
        if not cleaned or any(char.isspace() for char in cleaned):
            return False
        parsed = urlparse(cleaned)
    except Exception:
        return False

    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def has_extractable_url_target(url: str) -> bool:
    """
    Returns True when a URL has more than just a scheme and domain.
    """
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False

    path = (parsed.path or "").strip("/")
    return bool(path or parsed.query or parsed.fragment)


def resolution_value(format):
    """
    Returns a sortable resolution tuple for a yt-dlp format dictionary.
    """
    resolution = str(format.get("resolution") or "")
    if resolution == "audio only":
        return (0, 0)

    width = numeric_value(format.get("width"), None)
    height = numeric_value(format.get("height"), None)
    if width and height:
        return (int(width), int(height))

    if "x" in resolution:
        try:
            width_text, height_text = resolution.lower().split("x", 1)
            return (int(width_text), int(height_text))
        except (TypeError, ValueError):
            return (0, 0)

    return (0, 0)


def sort_by_resolution(formats):
    """
    Sorts a list of video formats by their resolution in descending order.

    Returns:
        list of dict: The list of video formats sorted by resolution in descending order.
                      Audio-only formats are considered to have the lowest resolution.
    """

    return sorted(formats, key=resolution_value, reverse=True)


def sort_by_tbr(formats):
    """
    Sort a list of video formats by their 'tbr' (total bitrate) in descending order.

    Returns:
        list: The input list sorted by the 'tbr' value in descending order.
    """
    return sorted(formats, key=lambda x: numeric_value(x.get("tbr")), reverse=True)


def sort_by_fps(formats):
    """
    Sort a list of video formats by frames per second (fps) in descending order.

    Returns:
        list of dict: The list of video formats sorted by fps in descending order.
                      Formats with None fps values are placed at the end.
    """
    return sorted(
        formats,
        key=lambda x: (
            x.get("fps") is None,
            -numeric_value(x.get("fps"), float("-inf")),
        ),
    )


def sort_by_size(formats):
    """
    Sort a list of video formats by their file size in descending order.

    Returns:
        list of dict: The list of video formats sorted by file size in
                      descending order. Formats with no file size information
                      (None) are placed at the end of the list.
    """
    return sorted(
        formats,
        key=lambda x: (
            x.get("filesize") is None,
            -numeric_value(x.get("filesize"), float("-inf")),
        ),
    )


def safe_extract_zip(zip_ref, destination: str) -> None:
    """
    Extract a zip file only when every member stays inside destination.
    """
    destination = os.path.abspath(destination)

    for member in zip_ref.infolist():
        member_path = os.path.abspath(os.path.join(destination, member.filename))
        try:
            is_safe = os.path.commonpath([destination, member_path]) == destination
        except ValueError:
            is_safe = False
        if not is_safe:
            raise ValueError(f"Unsafe archive member path: {member.filename}")

    zip_ref.extractall(destination)


def _is_valid_executable(path: str) -> bool:
    """
    Returns True when the given path points to a non-empty executable file.
    """
    try:
        return os.path.isfile(path) and os.path.getsize(path) > 0
    except OSError:
        return False


def verify_ffmpeg_zip(return_reason: bool = False):
    """
    Checks if a valid ffmpeg.zip file exists in the plugin directory.

    Returns:
        Union[bool, Tuple[bool, Optional[str]]]: Validation status (and optional reason when
        return_reason=True).
    """
    ffmpeg_zip = os.path.join(PLUGIN_ROOT, "ffmpeg.zip")
    build = (
        (lambda ok, reason=None: (ok, reason))
        if return_reason
        else (lambda ok, _reason=None: ok)
    )

    if not os.path.exists(ffmpeg_zip):
        return build(False, "FFmpeg zip is missing.")

    try:
        if os.path.getsize(ffmpeg_zip) == 0:
            return build(False, "Downloaded FFmpeg archive is empty.")
    except OSError:
        return build(False, "Failed to read FFmpeg archive.")

    try:
        with zipfile.ZipFile(ffmpeg_zip, "r") as zip_ref:
            members = zip_ref.namelist()
            if not members:
                return build(False, "Downloaded FFmpeg archive is empty.")

            required = ("ffmpeg.exe", "ffprobe.exe")
            missing = [
                exe
                for exe in required
                if not any(os.path.basename(name) == exe for name in members)
            ]
            if missing:
                return build(False, f"FFmpeg archive is missing {', '.join(missing)}.")

            empty_binaries = [
                info.filename
                for info in zip_ref.infolist()
                if info.filename.lower().endswith(".exe") and info.file_size == 0
            ]
            if empty_binaries:
                return build(
                    False,
                    f"FFmpeg archive contains empty binaries: {', '.join(empty_binaries)}.",
                )
    except zipfile.BadZipFile:
        return build(False, "Downloaded FFmpeg archive is corrupted.")
    except Exception:
        return build(False, "Failed to read FFmpeg archive.")

    return build(True, None)


def verify_ffmpeg_binaries(return_reason: bool = False):
    """
    Verifies the presence of FFmpeg and FFprobe binaries.
    This function checks if the FFmpeg and FFprobe binaries are present in the
    plugin's root directory.
    Returns:
        bool | tuple[bool, str | None]: True when binaries are found (and reason when requested).
    """
    ffmpeg_path = os.path.join(PLUGIN_ROOT, "ffmpeg.exe")
    ffprobe_path = os.path.join(PLUGIN_ROOT, "ffprobe.exe")
    build = (
        (lambda ok, reason=None: (ok, reason))
        if return_reason
        else (lambda ok, _reason=None: ok)
    )
    ffmpeg_ok = _is_valid_executable(ffmpeg_path)
    ffprobe_ok = _is_valid_executable(ffprobe_path)
    issues = []

    if not ffmpeg_ok:
        if os.path.exists(ffmpeg_path):
            issues.append("ffmpeg.exe is empty or unreadable.")
        else:
            issues.append("ffmpeg.exe is missing.")

    if not ffprobe_ok:
        if os.path.exists(ffprobe_path):
            issues.append("ffprobe.exe is empty or unreadable.")
        else:
            issues.append("ffprobe.exe is missing.")

    if ffmpeg_ok and ffprobe_ok:
        return build(True, None)

    reason = (
        " ".join(issues)
        if issues
        else "FFmpeg/FFprobe executables are missing or empty."
    )
    return build(False, reason)


def get_binaries_paths():
    """
    Determines the path to the ffmpeg binaries.

    Returns:
        str: The directory path of the current file if ffmpeg binaries are verified,
             otherwise None.
    """
    if verify_ffmpeg_binaries():
        return os.path.dirname(__file__)
    return None


def verify_ffmpeg():
    """
    Verify the presence and integrity of FFmpeg.

    This function checks if the FFmpeg zip file and binaries are present and valid.
    It returns (True, None) if either the zip file or binaries are verified successfully,
    otherwise (False, <reason>) describing the failure.

    Returns:
        tuple[bool, str | None]: Validation status and reason when invalid.
    """
    if os.path.exists(FFMPEG_SETUP_LOCK):
        return False, "Please wait. FFmpeg setup in progress."

    binaries_ok, binaries_reason = verify_ffmpeg_binaries(return_reason=True)
    if binaries_ok:
        return True, None

    zip_ok, zip_reason = verify_ffmpeg_zip(return_reason=True)
    if zip_ok:
        return True, None

    return False, binaries_reason or zip_reason or "FFmpeg binaries not found."


def extract_ffmpeg():
    """
    Extracts the ffmpeg.zip file located in the plugin root directory.
    This function checks if the ffmpeg.zip file exists in the plugin root directory.
    If it exists, it extracts the contents of the zip file to the directory of the
    current script and then removes the zip file.
    Note:
        If the archive is missing or invalid, the function returns False with a reason.
    Raises:
        None
    """
    ffmpeg_zip = os.path.join(PLUGIN_ROOT, "ffmpeg.zip")

    if not os.path.exists(ffmpeg_zip):
        binaries_ok, binaries_reason = verify_ffmpeg_binaries(return_reason=True)
        if binaries_ok:
            return True, None
        return (
            False,
            binaries_reason or "FFmpeg archive missing and binaries not present.",
        )

    zip_ok, zip_reason = verify_ffmpeg_zip(return_reason=True)
    if not zip_ok:
        try:
            os.remove(ffmpeg_zip)
        except Exception:
            pass
        return False, zip_reason

    try:
        with zipfile.ZipFile(ffmpeg_zip, "r") as zip_ref:
            safe_extract_zip(zip_ref, os.path.dirname(__file__))
        os.remove(ffmpeg_zip)
    except Exception:
        return False, "Failed to extract FFmpeg archive."

    binaries_ok, binaries_reason = verify_ffmpeg_binaries(return_reason=True)
    if not binaries_ok:
        return False, binaries_reason

    return True, None


def check_ytdlp_version(check_interval_days=7):
    """
    Check if yt-dlp library needs updating by comparing installed version with PyPI.
    Only checks PyPI if the last check was more than check_interval_days ago.

    Returns:
        bool: True if update is available, False otherwise (including on errors).
    """
    update_lock = os.path.join(LIB_PATH, ".ytdlp_updating")

    try:
        # Skip if marker is fresh (checked recently)
        check_marker = (
            YT_DLP_LAST_CHECK
            if os.path.exists(YT_DLP_LAST_CHECK)
            else YT_DLP_LEGACY_UPDATE_MARKER
        )
        if os.path.exists(check_marker):
            last_check = datetime.fromtimestamp(os.path.getmtime(check_marker))
            if datetime.now() - last_check < timedelta(days=check_interval_days):
                return False

        # Skip if an update is already in progress
        if os.path.exists(update_lock):
            return False

        # Get installed version
        import yt_dlp
        installed_version = yt_dlp.version.__version__

        # Fetch latest version from PyPI
        pypi_url = "https://pypi.org/pypi/yt-dlp/json"
        req = Request(pypi_url, headers={"User-Agent": "AnyVideo-Downloader-Plugin"})
        with urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        latest_version = data.get("info", {}).get("version")

        if not latest_version:
            return False

        update_available = installed_version != latest_version

        if not update_available:
            os.makedirs(LIB_PATH, exist_ok=True)
            with open(YT_DLP_LAST_CHECK, "w") as f:
                f.write("checked")

        return update_available
    except Exception:
        return False


def update_ytdlp_library():
    """
    Launch the yt-dlp update script in a separate terminal window.
    The script runs independently so FL can close without interrupting the update.

    Returns:
        tuple: (success: bool, message: str)
    """

    update_script = os.path.join(PLUGIN_ROOT, "update_ytdlp.py")

    if not os.path.exists(update_script):
        return False, "Update script not found"

    try:
        # Launch script in a new console window, detached from parent process
        creationflags = (
            subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP
        )

        subprocess.Popen(
            [sys.executable, update_script],
            creationflags=creationflags,
            close_fds=True,
            start_new_session=True,
        )

        return True, "Update started in separate window"
    except Exception as e:
        return False, f"Failed to launch updater: {str(e)}"


def launch_plugin_setup():
    """
    Launch the combined plugin setup script in a visible terminal window.
    Creates the lock file BEFORE spawning to prevent race conditions.

    Returns:
        tuple: (success: bool, message: str)
    """
    setup_script = os.path.join(PLUGIN_ROOT, "setup_plugin.py")

    if not os.path.exists(setup_script):
        return False, "Setup script not found"

    # Create lock before spawning to prevent duplicate launches
    try:
        with open(PLUGIN_SETUP_LOCK, "w", encoding="utf-8") as f:
            f.write("in-progress")
    except Exception as e:
        return False, f"Failed to create setup lock file: {str(e)}"

    try:
        creationflags = (
            subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP
        )

        subprocess.Popen(
            [sys.executable, setup_script],
            creationflags=creationflags,
            close_fds=True,
            start_new_session=True,
        )

        return True, "Setup started in separate window"
    except Exception as e:
        try:
            if os.path.exists(PLUGIN_SETUP_LOCK):
                os.remove(PLUGIN_SETUP_LOCK)
        except Exception:
            pass
        return False, f"Failed to launch setup: {str(e)}"
