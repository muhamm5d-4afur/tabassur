import os
from PIL import Image, ImageDraw

os.makedirs("assets", exist_ok=True)
img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([36, 36, 476, 476], radius=96, fill=(24, 18, 54, 255))
d.rounded_rectangle([36, 36, 476, 476], radius=96, outline=(124, 92, 246, 255), width=10)
shield = [(256, 92), (388, 140), (388, 268), (256, 420), (124, 268), (124, 140)]
d.polygon(shield, fill=(38, 28, 82, 255), outline=(167, 139, 250, 255), width=8)
d.ellipse([166, 196, 346, 316], outline=(196, 181, 253, 255), width=14)
d.ellipse([226, 226, 286, 286], fill=(196, 181, 253, 255))
d.ellipse([244, 244, 268, 268], fill=(24, 18, 54, 255))
for x, y, r in [(110, 110, 7), (402, 104, 5), (420, 392, 6), (96, 398, 5), (256, 66, 4)]:
    d.ellipse([x - r, y - r, x + r, y + r], fill=(221, 214, 254, 255))
img.save("assets/icon.png")
img.save("assets/icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("icon done")
