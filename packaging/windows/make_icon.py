"""Generate the FRReact_front application icon (build-time asset)."""
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    size = 256
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 244, 244), radius=44, fill=(18, 42, 58, 255))
    # Stylized voxel cube / CT slice grid.
    draw.polygon([(128, 38), (214, 86), (128, 134), (42, 86)],
                 fill=(72, 201, 196, 255))
    draw.polygon([(42, 86), (128, 134), (128, 220), (42, 172)],
                 fill=(30, 132, 150, 255))
    draw.polygon([(214, 86), (128, 134), (128, 220), (214, 172)],
                 fill=(22, 94, 120, 255))
    for i in range(1, 4):
        y = 86 + i * 24
        draw.line((44, y, 126, y + 46), fill=(173, 239, 232, 190), width=3)
        draw.line((130, y + 46, 212, y), fill=(173, 239, 232, 190), width=3)
    out = Path(__file__).with_name("frreact_front.ico")
    image.save(out, format="ICO", sizes=[(256, 256), (128, 128), (64, 64),
                                         (48, 48), (32, 32), (16, 16)])
    png = Path(__file__).with_name("frreact_front_256.png")
    image.save(png)
    print(out)


if __name__ == "__main__":
    main()
