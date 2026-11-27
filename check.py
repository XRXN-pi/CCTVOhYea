from pathlib import Path

root = Path("data/raw/100_cameras/cctv_images")
folders = sorted(p for p in root.iterdir() if p.is_dir())
print("จำนวนโฟลเดอร์กล้อง:", len(folders), "(ควรเป็น 100)")
print("ชื่อโฟลเดอร์ตัวอย่าง:", [p.name for p in folders[:5]])

files = [p for p in root.rglob("*") if p.is_file()]
ext_count = {}
for p in files:
    ext_count[p.suffix.lower()] = ext_count.get(p.suffix.lower(), 0) + 1
print("นามสกุลที่พบ:", ext_count)

nested = [p for p in files if len(p.relative_to(root).parts) > 2]
print("ไฟล์ที่ซ้อนลึกกว่าโฟลเดอร์กล้อง:", len(nested), nested[:3])