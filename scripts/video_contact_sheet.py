from __future__ import annotations

import math
import sys
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont


def extract_frame(container: av.container.InputContainer, timestamp: float) -> Image.Image:
    container.seek(int(timestamp * av.time_base), any_frame=False, backward=True)
    stream = container.streams.video[0]
    selected = None
    for frame in container.decode(stream):
        selected = frame
        if frame.time is not None and float(frame.time) >= timestamp:
            break
    if selected is None:
        raise RuntimeError(f"No frame decoded at {timestamp:.2f}s")
    return selected.to_image().convert("RGB")


def main() -> None:
    source = Path(sys.argv[1])
    destination = Path(sys.argv[2])
    sample_count = int(sys.argv[3]) if len(sys.argv) > 3 else 12

    with av.open(str(source)) as container:
        duration = float(container.duration / av.time_base)
        timestamps = [duration * (index + 0.5) / sample_count for index in range(sample_count)]
        frames = [extract_frame(container, timestamp) for timestamp in timestamps]

    thumb_size = (480, 270)
    columns = 3
    rows = math.ceil(sample_count / columns)
    sheet = Image.new("RGB", (thumb_size[0] * columns, thumb_size[1] * rows), "#11151C")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=20)

    for index, (frame, timestamp) in enumerate(zip(frames, timestamps)):
        thumb = frame.resize(thumb_size, Image.Resampling.LANCZOS)
        x = index % columns * thumb_size[0]
        y = index // columns * thumb_size[1]
        sheet.paste(thumb, (x, y))
        badge = f" {timestamp:05.1f}s "
        box = draw.textbbox((x + 10, y + 10), badge, font=font)
        draw.rounded_rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), radius=5, fill="#000000CC")
        draw.text((x + 10, y + 10), badge, fill="white", font=font)

    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(destination)
    print(f"duration={duration:.2f}s")
    print(destination)


if __name__ == "__main__":
    main()

