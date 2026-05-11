"""HTTP smoke test — uploads a synthetic image to /api/analyze."""
import io
import json
import urllib.request
import urllib.parse
import mimetypes
from PIL import Image, ImageDraw

img = Image.new("RGB", (1200, 628), (10, 15, 28))
d = ImageDraw.Draw(img)
d.rectangle((120, 80, 720, 200), fill=(78, 166, 255))
d.rectangle((120, 240, 600, 280), fill=(223, 239, 255))
d.rectangle((120, 460, 380, 540), fill=(248, 113, 113))
d.rectangle((850, 100, 1100, 500), fill=(164, 139, 255))
d.ellipse((50, 50, 100, 100), fill=(250, 204, 21))
buf = io.BytesIO()
img.save(buf, format="PNG")
content = buf.getvalue()

boundary = "----omnivisionboundary"
body = []
body.append(f"--{boundary}".encode())
body.append(b'Content-Disposition: form-data; name="file"; filename="synthetic.png"')
body.append(b"Content-Type: image/png")
body.append(b"")
body.append(content)
body.append(f"--{boundary}".encode())
body.append(b'Content-Disposition: form-data; name="category"')
body.append(b"")
body.append(b"banner")
body.append(f"--{boundary}--".encode())
body.append(b"")
payload = b"\r\n".join(body)

req = urllib.request.Request(
    "http://127.0.0.1:8766/api/analyze",
    data=payload,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=20) as r:
    data = json.loads(r.read().decode())

print(f"status: HTTP {r.status}")
print(f"job_id: {data['job_id']}")
print(f"blocks: {len(data['omnivision']['blocks'])}")
print(f"types : {[b['type'] for b in data['omnivision']['blocks']]}")
print(f"score : {data['quality']['final_score']}")
print(f"agents: {sum(1 for a in data['agent_trace'] if a['ok'])}/{len(data['agent_trace'])}")

# Now hit /api/stats too
with urllib.request.urlopen("http://127.0.0.1:8766/api/stats", timeout=5) as r:
    stats = json.loads(r.read().decode())
print(f"stats : {stats}")
