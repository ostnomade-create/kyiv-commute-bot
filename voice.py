import logging
import os
import shutil
import subprocess
import tempfile
import wave
from typing import List

import imageio_ffmpeg
import requests
import speech_recognition as sr

logger = logging.getLogger("assistant_bot.voice")

MAX_AUDIO_BYTES = 20 * 1024 * 1024  # 20 MB Telegram Bot API file limit
CHUNK_SECONDS = 45  # Безпечна довжина чанку для Google Web Speech API


class VoiceTranscriptionError(Exception):
    """Помилка завантаження або розпізнавання голосового повідомлення."""


class VoiceUnintelligibleError(VoiceTranscriptionError):
    """Не вдалося розпізнати мову в аудіо (тиша або нерозбірливо)."""


def _get_ffmpeg_executable() -> str:
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def download_telegram_file(file_id: str, bot_token: str) -> bytes:
    """Завантажує файл із серверів Telegram за file_id."""
    if not bot_token:
        raise VoiceTranscriptionError("Не вказано токен Telegram-бота.")

    api_base = f"https://api.telegram.org/bot{bot_token}"
    try:
        meta_resp = requests.get(
            f"{api_base}/getFile",
            params={"file_id": file_id},
            timeout=(5, 15),
        )
        meta_resp.raise_for_status()
        meta = meta_resp.json()
    except Exception as e:
        raise VoiceTranscriptionError(f"Не вдалося отримати шлях до файлу: {e}") from e

    if not meta.get("ok") or not meta.get("result", {}).get("file_path"):
        raise VoiceTranscriptionError("Telegram не повернув посилання на аудіофайл.")

    file_path = meta["result"]["file_path"]
    file_url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"

    try:
        file_resp = requests.get(file_url, timeout=(5, 30))
        file_resp.raise_for_status()
        audio_bytes = file_resp.content
    except Exception as e:
        raise VoiceTranscriptionError(f"Помилка завантаження аудіо з Telegram: {e}") from e

    if not audio_bytes:
        raise VoiceTranscriptionError("Отримано порожній аудіофайл.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise VoiceTranscriptionError("Аудіофайл занадто великий для обробки.")

    return audio_bytes


def convert_audio_to_wav(audio_bytes: bytes, input_ext: str = "ogg") -> bytes:
    """Конвертує аудіо (.ogg/.oga/.mp3/.m4a) у 16kHz mono 16-bit PCM WAV."""
    safe_ext = "".join(c for c in (input_ext or "ogg").lower() if c.isalnum()) or "ogg"
    ffmpeg_exe = _get_ffmpeg_executable()

    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, f"input.{safe_ext}")
        out_path = os.path.join(tmpdir, "output.wav")

        with open(in_path, "wb") as f:
            f.write(audio_bytes)

        cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            in_path,
            "-ar",
            "16000",
            "-ac",
            "1",
            "-sample_fmt",
            "s16",
            "-f",
            "wav",
            out_path,
        ]
        try:
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30,
            )
        except Exception as e:
            raise VoiceTranscriptionError(f"Помилка запуску конвертера аудіо: {e}") from e

        if proc.returncode != 0 or not os.path.exists(out_path):
            stderr_tail = proc.stderr.decode("utf-8", errors="replace")[-300:]
            raise VoiceTranscriptionError(f"Не вдалося декодувати аудіо: {stderr_tail}")

        with open(out_path, "rb") as f:
            return f.read()


def _split_wav_chunks(wav_bytes: bytes, chunk_seconds: int = CHUNK_SECONDS) -> List[bytes]:
    """Розбиває довгий WAV на частини до chunk_seconds секунд без зовнішніх залежностей."""
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "full.wav")
        with open(src_path, "wb") as f:
            f.write(wav_bytes)

        with wave.open(src_path, "rb") as wf:
            params = wf.getparams()
            frame_rate = wf.getframerate()
            total_frames = wf.getnframes()
            frames_per_chunk = frame_rate * chunk_seconds

            if total_frames <= frames_per_chunk:
                return [wav_bytes]

            chunks: List[bytes] = []
            idx = 0
            while wf.tell() < total_frames:
                frames = wf.readframes(frames_per_chunk)
                if not frames:
                    break
                chunk_path = os.path.join(tmpdir, f"chunk_{idx}.wav")
                with wave.open(chunk_path, "wb") as cw:
                    cw.setparams(params)
                    cw.writeframes(frames)
                with open(chunk_path, "rb") as cf:
                    chunks.append(cf.read())
                idx += 1
            return chunks


def transcribe_wav_bytes(wav_bytes: bytes, language: str = "uk-UA") -> str:
    """Розпізнає текст із PCM WAV через Google Web Speech API."""
    recognizer = sr.Recognizer()
    chunks = _split_wav_chunks(wav_bytes)
    parts: List[str] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        for i, chunk_bytes in enumerate(chunks):
            chunk_path = os.path.join(tmpdir, f"c_{i}.wav")
            with open(chunk_path, "wb") as f:
                f.write(chunk_bytes)

            with sr.AudioFile(chunk_path) as source:
                audio = recognizer.record(source)

            try:
                text = recognizer.recognize_google(audio, language=language)
                if text and text.strip():
                    parts.append(text.strip())
            except sr.UnknownValueError:
                # Якщо це єдиний чанк або всі чанки порожні, кинемо помилку нижче
                continue
            except sr.RequestError as e:
                raise VoiceTranscriptionError(
                    f"Сервіс розпізнавання мовлення тимчасово недоступний: {e}"
                ) from e

    full_text = " ".join(parts).strip()
    if not full_text:
        raise VoiceUnintelligibleError("Не вдалося розпізнати слова в голосовому повідомленні.")

    return full_text


def transcribe_telegram_voice(
    file_id: str,
    bot_token: str,
    input_ext: str = "ogg",
    language: str = "uk-UA",
) -> str:
    """Повний цикл: завантажує голос із Telegram -> конвертує у WAV -> повертає текст."""
    audio_bytes = download_telegram_file(file_id, bot_token)
    wav_bytes = convert_audio_to_wav(audio_bytes, input_ext=input_ext)
    return transcribe_wav_bytes(wav_bytes, language=language)
