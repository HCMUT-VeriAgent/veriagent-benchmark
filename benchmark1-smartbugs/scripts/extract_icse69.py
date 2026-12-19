import json
import os
import re
import shutil

# 1. Đọc danh sách 69 đường dẫn từ ICSE2020_curated_69.txt
target_paths = set()
with open("ICSE2020_curated_69.txt", "r", encoding="utf-8") as f:
    for raw_line in f:
        line = raw_line.strip()
        if not line:
            continue
        moved_match = re.search(r"\[MOVED TO:\s*([^\]]+)\]", line)
        if moved_match:
            path = moved_match.group(1).strip()
        else:
            path = line
        path = path.lstrip("./").replace("\\", "/")
        if path.endswith(".sol"):
            target_paths.add(path)

# 2. Đọc toàn bộ ground truth từ vulnerabilities.json
with open("vulnerabilities.json", "r", encoding="utf-8") as f:
    all_vulns = json.load(f)

output_dir = "dataset_icse69"
os.makedirs(output_dir, exist_ok=True)

ground_truth_69 = []
missing_files = []

# 3. Lọc và copy các file khớp với danh sách
for item in all_vulns:
    rel_path = item["path"].replace("\\", "/")
    # Khớp theo đường dẫn đầy đủ hoặc phần sau "dataset/"
    short_path = rel_path.removeprefix("dataset/")
    if rel_path in target_paths or short_path in target_paths:
        if os.path.exists(rel_path):
            dst_path = os.path.join(output_dir, short_path)
            os.makedirs(os.path.dirname(dst_path), exist_ok=True)
            shutil.copy2(rel_path, dst_path)
            ground_truth_69.append(item)
        else:
            missing_files.append(rel_path)

# 4. Lưu file ground truth riêng cho 69 contract
with open(os.path.join(output_dir, "ground_truth_69.json"), "w", encoding="utf-8") as f:
    json.dump(ground_truth_69, f, indent=2)

print(f"Đã trích xuất thành công: {len(ground_truth_69)}/69 contracts vào '{output_dir}/'")
if missing_files:
    print("Các file không tìm thấy:", missing_files)