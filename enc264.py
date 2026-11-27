import argparse
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse


def is_url(path: str) -> bool:
    """Проверяет, является ли переданная строка HTTP/HTTPS/RTMP/RTSP ссылкой."""
    parsed = urlparse(path)
    return parsed.scheme in ("http", "https", "rtmp", "rtsp", "ftp")


def get_output_path(input_source: str, output_arg: str | None) -> Path:
    """Определяет итоговый путь для сохранения сконвертированного файла."""
    script_dir = Path(__file__).resolve().parent

    if is_url(input_source):
        if not output_arg:
            raise ValueError(
                "При передаче URL необходимо обязательно указать имя выходного файла через -o / --output."
            )
        out_path = Path(output_arg)
        # Если указано только имя файла без директории, сохраняем в папку со скриптом
        if out_path.parent == Path("."):
            out_path = script_dir / out_path
        # Добавляем расширение .mp4, если оно не указано
        if not out_path.suffix:
            out_path = out_path.with_suffix(".mp4")
        return out_path

    # Если передан локальный файл
    input_path = Path(input_source)
    if not input_path.is_file():
        raise FileNotFoundError(f"Входной файл не найден: {input_path}")

    if output_arg:
        out_path = Path(output_arg)
        if not out_path.suffix:
            out_path = out_path.with_suffix(".mp4")
        return out_path

    # Имя как у входного + _h264.mp4 в той же директории, где лежит исходный файл
    return input_path.with_name(f"{input_path.stem}_h264.mp4")


def convert_to_h264(input_source: str, output_path: Path, timecode_start=None,timecode_stop=None) -> None:
    """Запускает ffmpeg для конвертации в H.264 (MP4)."""
    # Создаем директорию назначения, если её еще нет
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",                  # Перезаписывать выходной файл без подтверждения
    ]
    if timecode_start is not None:
        cmd = cmd + ['-ss',timecode_start]
        cmd.append('-accurate_seek')

    if timecode_stop is not None:
        cmd = cmd + ['-to',timecode_stop]

    cmd = cmd + [ 
        "-i", input_source,    # Входной файл или URL
        "-c:v", "libx264",     # Видеокодек H.264
        "-preset", "slow",     # Баланс скорости и сжатия
        "-tune","film",
        "-crf", "23",          # Качество видео (18-28, меньше = лучше)
        "-pix_fmt", "yuv420p", # Максимальная совместимость с плеерами и браузерами
        "-c:a", "aac",         # Аудиокодек AAC (стандарт для MP4)
        "-b:a", "192k",        # Битрейт аудио
        "-movflags", "+faststart", # Оптимизация для веб-воспроизведения
        str(output_path),
    ]

    print(f"Запуск конвертации:\nВход:  {input_source}\nВыход: {output_path}\n")

    try:
        subprocess.run(cmd, check=True)
        print(f"\nГотово! Файл успешно сохранен: {output_path}")
    except FileNotFoundError:
        print("Ошибка: утилита ffmpeg не найдена. Убедитесь, что она установлена и добавлена в PATH.", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"\nОшибка при выполнении ffmpeg (код возврата {e.returncode}).", file=sys.stderr)
        sys.exit(e.returncode)


def main():
    parser = argparse.ArgumentParser(
        description="Конвертер видео в формат MP4 (H.264 + AAC) с помощью ffmpeg."
    )
    parser.add_argument(
        "input",
        help="Путь к локальному видеофайлу или прямой URL видеопотока/файла."
    )
    parser.add_argument(
        "-o", "--output",
        help="Имя или путь выходного файла. Обязателен, если на вход передан URL."
    )
    parser.add_argument('--start', type=str,required=False, help='timecode start')    
    parser.add_argument('--stop', type=str,required=False, help='timecode stop')    
    args = parser.parse_args()

    try:
        output_path = get_output_path(args.input, args.output)
    except (ValueError, FileNotFoundError) as e:
        parser.error(str(e))

    timecode_start=args.start
    timecode_stop=args.stop

    convert_to_h264(args.input, output_path,timecode_start,timecode_stop)


if __name__ == "__main__":
    main()
