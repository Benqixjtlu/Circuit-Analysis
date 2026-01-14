import os
import shutil

# 源目录与目标目录
src_dir = "dataset"
dst_dir = "dataset_ls"

# 创建目标目录（如果不存在）
os.makedirs(dst_dir, exist_ok=True)

# 支持的图片后缀（可按需扩展）
img_exts = (".png", ".jpg", ".jpeg", ".bmp", ".json")

for filename in os.listdir(src_dir):
    if not filename.lower().endswith(img_exts):
        continue

    # 去掉 _Page1
    # new_filename = filename.replace("_Page1", "")

    src_path = os.path.join(src_dir, filename)
    dst_path = os.path.join(dst_dir, filename)

    # 拷贝并重命名
    shutil.copy2(src_path, dst_path)

    print(f"{filename}")

print("✅ 处理完成")
