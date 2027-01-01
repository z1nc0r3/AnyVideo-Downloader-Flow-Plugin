# AnyVideo Downloader v2.6.1 - [2026-December-31]  🔻


![](https://github.com/user-attachments/assets/18a6cff4-ee86-4322-a72d-c6a02628503a)

## A Simple yet Powerful [Flow Launcher](https://github.com/Flow-Launcher/Flow.Launcher) plugin for downloading videos from literally thousands of websites.
### ⚡Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) module. Thank you for this amazing program!
![GitHub Release](https://img.shields.io/github/v/release/z1nc0r3/AnyVideo-Downloader-Flow-Plugin) ![GitHub Release Date](https://img.shields.io/github/release-date/z1nc0r3/AnyVideo-Downloader-Flow-Plugin) ![](https://img.shields.io/github/downloads/z1nc0r3/AnyVideo-Downloader-Flow-Plugin/total) ![GitHub Downloads (all assets, latest release)](https://img.shields.io/github/downloads/z1nc0r3/AnyVideo-Downloader-Flow-Plugin/latest/total)

<a href="https://www.buymeacoffee.com/z1nc0r3" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>

![JDpcNosMet](https://github.com/user-attachments/assets/5049273d-72f9-4d7b-86cb-1a924b0f5b21)


## What's New ✨
- Added video trimming support. Add start and end times after a URL to download only the part you need.
- Trimming is optional and disabled by default. You can enable `Download then trim` or `Native section download` from plugin settings.
- Download reliability was improved by retrying the selected video format with yt-dlp's best available video fallback when needed.
- Fixed crashes when Flow Launcher starts the plugin from a protected folder or when the install path contains an apostrophe.
- If plugin files are missing after an install, the plugin now asks you to reinstall it instead of crashing.
- Download folder and cookies file paths now work when pasted with quotes around them.


## Features 🪄
- Supports 1000+ websites
- Download videos in various formats
- Audio-only support
- Custom download location
- Preferred video/audio format selection
- Custom sorting of the result list
  - Sort by **Resolution**_(default)_
  - Sort by **File size** _(NB: The file size won't be available for some videos)_
  - Sort by **Total bitrate**
  - Sort by **FPS** _(NB: The FPS won't be available for some videos)_
- Optional partial downloads with start and end times
- Cookies support for websites that require login
- Editable yt-dlp command-line arguments, with Unicode filenames by default


## Usage 👤
- Install the **AnyVideo Downloader** plugin ([guide](https://github.com/Flow-Launcher/Flow.Launcher/?tab=readme-ov-file#-plugin-store))
- Use the command ```vd``` for start the plugin
- For new installations, you need to download ffmpeg binaries one time (only if your system don't have ffmpeg binaries installed already). The plugin will show a message and you can download it by clicking the link. New terminal will open and download the binaries. After that, you can use the plugin without any issues.
- Insert the URL of the video you want to download
- Select the video format you need
- It'll open a separate terminal which continues the download
- To download only part of a video, add start and end times after the URL:
  ```text
  vd <url> 1:00 2:30
  ```
  Video trimming is disabled by default. Enable a trim mode in plugin settings first:
  - `Download then trim`: downloads normally, trims the finished file with ffmpeg, and optionally deletes the original after a successful trim.
  - `Native section download`: uses yt-dlp's `--download-sections` support. yt-dlp delegates ranged downloads to ffmpeg, so this can be slower or show less progress output than normal downloads on some websites.


## Advanced yt-dlp arguments

Open **Flow Launcher → Settings → Plugins → AnyVideo Downloader → Advanced yt-dlp options** to edit the **yt-dlp arguments** field. It contains the default yt-dlp flags so you can remove, replace or append options, as suggested in [issue #35](https://github.com/z1nc0r3/AnyVideo-Downloader-Flow-Plugin/issues/35).

- Unicode filenames (including Cyrillic) now work by default: `--restrict-filenames` is not in the default flags. To require ASCII-only names, add it yourself. Keep `--windows-filenames` for Windows-safe output.
- You can change the filename template (e.g. `--output "%(title)s.%(ext)s"`), set retry limits or add `--embed-metadata`. Quote values containing spaces; for config files use yt-dlp's `--config-locations "C:\\path with spaces\\yt-dlp.conf"`.
- An empty field removes all optional defaults; older installations without the field continue to receive the new Unicode-safe defaults.
- Video/audio format, destination folder, cookies, trimming and progress remain managed by the existing plugin UI and download logic.
- These flags affect the download subprocess; the initial format search uses yt-dlp's Python API and does not read this field. They are parsed as an argument array, never executed by a shell. Invalid quotes abort the download and write an error to the plugin log. Custom yt-dlp arguments are intended for advanced users.

## Contribution 🤝
### Feel free to contribute to this project by creating a pull request or opening an issue. Any kind of contribution is welcome!

---
Created with ❤️ in Sri Lanka 🇱🇰
